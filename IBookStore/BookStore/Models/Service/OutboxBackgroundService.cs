using System.Text.Json;
using BookStore.Models.Code;
using Microsoft.EntityFrameworkCore;
using MongoDB.Bson;
using MongoDB.Driver;

namespace BookStore.Models.Service
{
    /// <summary>
    /// Transactional Outbox Background Worker
    /// Quet bang OutboxEvents trong MySQL bang FOR UPDATE SKIP LOCKED va dong bo sang MongoDB book_catalog_view.
    /// </summary>
    public class OutboxBackgroundService : BackgroundService
    {
        private readonly IServiceScopeFactory _scopeFactory;
        private readonly ILogger<OutboxBackgroundService> _logger;

        public OutboxBackgroundService(IServiceScopeFactory scopeFactory, ILogger<OutboxBackgroundService> logger)
        {
            _scopeFactory = scopeFactory;
            _logger = logger;
        }

        protected override async Task ExecuteAsync(CancellationToken stoppingToken)
        {
            while (!stoppingToken.IsCancellationRequested)
            {
                try
                {
                    await ProcessPendingBatchAsync(_scopeFactory, _logger, stoppingToken);
                }
                catch (Exception ex)
                {
                    _logger.LogWarning("Outbox worker tam nghi do CSDL chua san sang: {Message}", ex.Message);
                }
                await Task.Delay(TimeSpan.FromSeconds(3), stoppingToken);
            }
        }

        public static async Task<int> ProcessPendingBatchAsync(
            IServiceScopeFactory scopeFactory,
            ILogger logger,
            CancellationToken ct = default)
        {
            using var scope = scopeFactory.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
            var mongo = scope.ServiceProvider.GetRequiredService<MongoDbContext>();

            var strategy = db.Database.CreateExecutionStrategy();
            return await strategy.ExecuteAsync(async () =>
            {
                int processedCount = 0;

                await using var tx = await db.Database.BeginTransactionAsync(ct);
                var pending = await db.OutboxEvents
                    .FromSqlRaw(
                        "SELECT EventId, AggregateType, AggregateId, EventType, Payload, Status, RetryCount, CreatedAt, ProcessedAt " +
                        "FROM OutboxEvents WHERE Status = 'PENDING' AND RetryCount < 5 " +
                        "ORDER BY CreatedAt ASC LIMIT 25 FOR UPDATE SKIP LOCKED")
                    .ToListAsync(ct);

                if (pending.Count == 0)
                {
                    await tx.RollbackAsync(ct);
                    return 0;
                }

                foreach (var ev in pending)
                {
                    try
                    {
                        using var doc = JsonDocument.Parse(ev.Payload);
                        var root = doc.RootElement;

                        if (ev.EventType == "ORDER_COMPLETED" && root.TryGetProperty("items", out var items))
                        {
                            foreach (var item in items.EnumerateArray())
                            {
                                int bookId = item.GetProperty("book_id").GetInt32();
                                int qty = item.GetProperty("quantity").GetInt32();
                                string bookName = item.TryGetProperty("book_name", out var bn) ? bn.GetString() ?? "" : "";

                                var filter = Builders<BsonDocument>.Filter.Eq("_id", bookId);
                                var update = Builders<BsonDocument>.Update
                                    .Inc("total_sold", qty)
                                    .Set("book_name", bookName)
                                    .Set("last_synced_at", DateTime.UtcNow);

                                await mongo.CatalogView.UpdateOneAsync(filter, update, new UpdateOptions { IsUpsert = true }, ct);
                            }
                        }
                        else if (ev.EventType == "BOOK_CREATED" || ev.EventType == "BOOK_UPDATED")
                        {
                            int bookId = root.GetProperty("book_id").GetInt32();
                            string bookName = root.GetProperty("book_name").GetString() ?? "";
                            int price = root.GetProperty("price").GetInt32();

                            var filter = Builders<BsonDocument>.Filter.Eq("_id", bookId);
                            var update = Builders<BsonDocument>.Update
                                .Set("book_name", bookName)
                                .Set("price", price)
                                .Set("last_synced_at", DateTime.UtcNow);

                            await mongo.CatalogView.UpdateOneAsync(filter, update, new UpdateOptions { IsUpsert = true }, ct);
                        }

                        ev.Status = "PROCESSED";
                        ev.ProcessedAt = DateTime.UtcNow;
                        processedCount++;
                    }
                    catch (Exception ex)
                    {
                        ev.RetryCount += 1;
                        if (ev.RetryCount >= 5) ev.Status = "FAILED";
                        logger.LogWarning(ex, "Failed to sync outbox event {EventId}", ev.EventId);
                    }
                }

                await db.SaveChangesAsync(ct);
                await tx.CommitAsync(ct);
                return processedCount;
            });
        }
    }
}
