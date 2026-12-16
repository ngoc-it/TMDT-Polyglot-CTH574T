using System.Diagnostics;
using System.Net.Sockets;
using BookStore.Models.Code;
using BookStore.Models.Service;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using MongoDB.Bson;
using MongoDB.Driver;

namespace BookStore.Controllers
{
    [AllowAnonymous]
    [ApiController]
    [Route("api")]
    public class ClusterApiController : ControllerBase
    {
        private readonly AppDbContext _db;
        private readonly MongoDbContext _mongo;
        private readonly IServiceScopeFactory _scopeFactory;
        private readonly ILogger<ClusterApiController> _logger;

        public ClusterApiController(
            AppDbContext db,
            MongoDbContext mongo,
            IServiceScopeFactory scopeFactory,
            ILogger<ClusterApiController> logger)
        {
            _db = db;
            _mongo = mongo;
            _scopeFactory = scopeFactory;
            _logger = logger;
        }

        [HttpGet("health")]
        public async Task<IActionResult> CheckHealth()
        {
            string mysqlStatus;
            object? mysqlDetails = null;
            try
            {
                await _db.Database.OpenConnectionAsync();
                using var cmd = _db.Database.GetDbConnection().CreateCommand();
                cmd.CommandText = "SELECT @@hostname, @@server_id, VERSION();";
                using var reader = await cmd.ExecuteReaderAsync();
                string hostname = "", version = "";
                int serverId = 0;
                if (await reader.ReadAsync())
                {
                    hostname = reader.GetString(0);
                    serverId = reader.GetInt32(1);
                    version = reader.GetString(2);
                }
                await reader.CloseAsync();

                string grRole = "STANDALONE";
                try
                {
                    cmd.CommandText = "SELECT MEMBER_ROLE, MEMBER_STATE FROM performance_schema.replication_group_members WHERE MEMBER_ID = @@server_uuid;";
                    using var grReader = await cmd.ExecuteReaderAsync();
                    if (await grReader.ReadAsync())
                    {
                        grRole = $"GROUP_REPL ({grReader.GetString(0)}:{grReader.GetString(1)})";
                    }
                }
                catch { }

                mysqlStatus = $"UP (ONLINE - {grRole})";
                mysqlDetails = new { hostname, server_id = serverId, version };
            }
            catch (Exception ex)
            {
                mysqlStatus = $"DEGRADED / DOWN: {ex.Message}";
            }

            string mongoStatus;
            object? mongoDetails = null;
            try
            {
                await _mongo.Database.RunCommandAsync<BsonDocument>(new BsonDocument("ping", 1));
                string rsRole = "STANDALONE";
                int membersCount = 1;
                try
                {
                    var rsRes = await _mongo.Client.GetDatabase("admin")
                        .RunCommandAsync<BsonDocument>(new BsonDocument("replSetGetStatus", 1));
                    membersCount = rsRes["members"].AsBsonArray.Count;
                    rsRole = $"REPL_SET ({rsRes["set"].AsString} - {membersCount} node)";
                }
                catch { }

                mongoStatus = $"UP (ONLINE - {rsRole})";
                mongoDetails = new { ok = 1.0, members = membersCount };
            }
            catch (Exception ex)
            {
                mongoStatus = $"DEGRADED / DOWN: {ex.Message}";
            }

            return Ok(new
            {
                success = true,
                status = new
                {
                    mysql = mysqlStatus,
                    mysql_details = mysqlDetails,
                    mongodb = mongoStatus,
                    mongodb_details = mongoDetails
                }
            });
        }

        [HttpGet("admin/dashboard")]
        public async Task<IActionResult> GetPolyglotDashboard()
        {
            var sw = Stopwatch.StartNew();

            var totalBooks = await _db.Books.CountAsync(b => b.IsActive);
            var totalInventory = await _db.Books.Where(b => b.IsActive).SumAsync(b => (long)b.Quantity);
            var totalOrders = await _db.Orders.CountAsync();
            var totalRevenue = await _db.Payments.Where(p => p.PaymentStatus == "SUCCESS").SumAsync(p => p.Amount);
            var pendingOutbox = await _db.OutboxEvents.CountAsync(o => o.Status == "PENDING");

            object mongoStats;
            try
            {
                var reviews = await _mongo.BookReviews.Find(Builders<BookStore.Models.Data.BookReview>.Filter.Empty).ToListAsync();
                var totalReviews = reviews.Count;
                var avgRating = totalReviews > 0 ? Math.Round(reviews.Average(r => r.Rating), 2) : 0.0;
                var totalContacts = await _mongo.Contacts.CountDocumentsAsync(Builders<BookStore.Models.Data.Contact>.Filter.Empty);
                var totalNews = await _mongo.News.CountDocumentsAsync(Builders<BookStore.Models.Data.News>.Filter.Empty);
                var catalogSynced = await _mongo.CatalogView.CountDocumentsAsync(Builders<BsonDocument>.Filter.Empty);

                mongoStats = new
                {
                    status = "ONLINE",
                    total_reviews = totalReviews,
                    average_rating = avgRating,
                    total_contacts = totalContacts,
                    total_news = totalNews,
                    catalog_synced_count = catalogSynced
                };
            }
            catch (Exception ex)
            {
                mongoStats = new
                {
                    status = $"DEGRADED: {ex.Message}",
                    total_reviews = 0,
                    average_rating = 0.0,
                    total_contacts = 0,
                    total_news = 0,
                    catalog_synced_count = 0
                };
            }

            sw.Stop();
            return Ok(new
            {
                success = true,
                data = new
                {
                    mysql = new
                    {
                        total_books = totalBooks,
                        total_inventory_units = totalInventory,
                        total_orders = totalOrders,
                        total_revenue = totalRevenue,
                        pending_outbox = pendingOutbox
                    },
                    mongodb = mongoStats,
                    query_time_ms = Math.Round(sw.Elapsed.TotalMilliseconds, 2)
                }
            });
        }

        [HttpGet("admin/outbox")]
        public async Task<IActionResult> GetOutboxEvents()
        {
            var events = await _db.OutboxEvents
                .OrderByDescending(e => e.CreatedAt)
                .Take(30)
                .ToListAsync();
            return Ok(new { success = true, count = events.Count, data = events });
        }

        [HttpPost("admin/outbox/sync-now")]
        public async Task<IActionResult> TriggerSyncNow()
        {
            var count = await OutboxBackgroundService.ProcessPendingBatchAsync(_scopeFactory, _logger);
            return Ok(new { success = true, processed_count = count });
        }

        private static async Task<(bool open, double latencyMs)> ProbePortAsync(string host, int port, int timeoutMs = 1500)
        {
            var sw = Stopwatch.StartNew();
            try
            {
                using var tcp = new TcpClient();
                using var cts = new CancellationTokenSource(timeoutMs);
                await tcp.ConnectAsync(host, port, cts.Token);
                sw.Stop();
                return (true, Math.Round(sw.Elapsed.TotalMilliseconds, 1));
            }
            catch
            {
                sw.Stop();
                return (false, -1);
            }
        }

        [HttpGet("admin/cluster-nodes")]
        public async Task<IActionResult> GetClusterNodes()
        {
            var sw = Stopwatch.StartNew();

            // 1. Live MySQL Group Replication members
            var mysqlMembers = new List<object>();
            var mysqlOnlineCount = 0;
            try
            {
                await _db.Database.OpenConnectionAsync();
                using var cmd = _db.Database.GetDbConnection().CreateCommand();
                cmd.CommandText = @"
                    SELECT MEMBER_HOST, MEMBER_PORT, MEMBER_STATE, MEMBER_ROLE, MEMBER_VERSION
                    FROM performance_schema.replication_group_members
                    ORDER BY MEMBER_ROLE ASC, MEMBER_HOST ASC;";
                using var reader = await cmd.ExecuteReaderAsync();
                while (await reader.ReadAsync())
                {
                    var state = reader.IsDBNull(2) ? "OFFLINE" : reader.GetString(2);
                    if (state == "ONLINE") mysqlOnlineCount++;
                    mysqlMembers.Add(new
                    {
                        host = reader.IsDBNull(0) ? "" : reader.GetString(0),
                        port = reader.IsDBNull(1) ? 3306 : reader.GetInt32(1),
                        state,
                        role = reader.IsDBNull(3) ? "" : reader.GetString(3),
                        version = reader.IsDBNull(4) ? "" : reader.GetString(4)
                    });
                }
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "Could not query MySQL GR members");
            }

            // 2. Live MongoDB Replica Set rs0 members
            var mongoMembers = new List<object>();
            var mongoHealthyCount = 0;
            var mongoRoleByHost = new Dictionary<string, (string state, bool healthy)>();
            try
            {
                var rsDoc = await _mongo.Client.GetDatabase("admin")
                    .RunCommandAsync<BsonDocument>(new BsonDocument("replSetGetStatus", 1));
                foreach (var m in rsDoc["members"].AsBsonArray)
                {
                    var doc = m.AsBsonDocument;
                    var name = doc["name"].AsString;
                    var stateStr = doc["stateStr"].AsString;
                    var healthy = doc["health"].ToDouble() >= 1.0;
                    if (healthy) mongoHealthyCount++;
                    var ipOnly = name.Split(':')[0];
                    mongoRoleByHost[ipOnly] = (stateStr, healthy);
                    mongoMembers.Add(new
                    {
                        id = doc["_id"].ToInt32(),
                        host = name,
                        state = stateStr,
                        healthy
                    });
                }
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "Could not query MongoDB rs0 status");
            }

            // 3. Parallel TCP probes for all 5 ZeroTier machines
            var nodeSpecs = new[]
            {
                new { Id = "PC1", Name = "PC1 - Kim Ngọc", Ip = "10.179.137.150", Cluster = "MySQL + MongoDB", Ports = new[] { 3306, 33061, 27017 } },
                new { Id = "PC2", Name = "PC2 - Quoc Huy", Ip = "10.179.137.14", Cluster = "MySQL Group Replication", Ports = new[] { 3306, 33061 } },
                new { Id = "PC3", Name = "PC3 - Minh Đức", Ip = "10.179.137.70", Cluster = "MySQL Group Replication", Ports = new[] { 3306, 33061 } },
                new { Id = "PC4", Name = "PC4 - Cẩm Ký", Ip = "10.179.137.99", Cluster = "MongoDB Replica Set", Ports = new[] { 27017 } },
                new { Id = "PC5", Name = "PC5 - Tấn Lộc", Ip = "10.179.137.231", Cluster = "MongoDB Replica Set", Ports = new[] { 27017 } }
            };

            var nodeTasks = nodeSpecs.Select(async spec =>
            {
                var portTasks = spec.Ports.Select(async p =>
                {
                    // Avoid raw TCP probes on local MySQL 3306 (triggers MySQL max_connect_errors)
                    if (spec.Id == "PC1" && p == 3306)
                    {
                        return new { port = p, open = mysqlOnlineCount > 0, latency_ms = 0.5 };
                    }
                    var (open, ms) = await ProbePortAsync(spec.Ip, p);
                    return new { port = p, open, latency_ms = ms };
                });
                var portResults = await Task.WhenAll(portTasks);
                var isOnline = portResults.Any(p => p.open);
                var openLatencies = portResults.Where(p => p.open && p.latency_ms >= 0).Select(p => p.latency_ms).ToList();
                var avgLatency = openLatencies.Count > 0 ? Math.Round(openLatencies.Average(), 1) : -1;

                string roleLabel = "OFFLINE";
                if (spec.Id == "PC1")
                {
                    roleLabel = "PRIMARY (MySQL + MongoDB)";
                }
                else if (spec.Cluster.StartsWith("MySQL"))
                {
                    roleLabel = isOnline ? "SECONDARY (MySQL)" : "OFFLINE";
                }
                else if (mongoRoleByHost.TryGetValue(spec.Ip, out var mInfo))
                {
                    roleLabel = mInfo.healthy ? $"{mInfo.state} (MongoDB)" : "UNREACHABLE";
                }
                else
                {
                    roleLabel = isOnline ? "STANDBY (MongoDB)" : "OFFLINE";
                }

                return new
                {
                    id = spec.Id,
                    name = spec.Name,
                    ip = spec.Ip,
                    cluster = spec.Cluster,
                    online = isOnline,
                    role = roleLabel,
                    latency_ms = avgLatency,
                    ports = portResults
                };
            });

            var nodes = await Task.WhenAll(nodeTasks);

            // 4. Polyglot quick counts
            var totalBooks = await _db.Books.CountAsync(b => b.IsActive);
            var totalOrders = await _db.Orders.CountAsync();
            var pendingOutbox = await _db.OutboxEvents.CountAsync(o => o.Status == "PENDING");
            long totalReviews = 0;
            long catalogSynced = 0;
            try
            {
                totalReviews = await _mongo.BookReviews.CountDocumentsAsync(Builders<BookStore.Models.Data.BookReview>.Filter.Empty);
                catalogSynced = await _mongo.CatalogView.CountDocumentsAsync(Builders<BsonDocument>.Filter.Empty);
            }
            catch { }

            sw.Stop();
            return Ok(new
            {
                success = true,
                checked_at = DateTime.Now.ToString("HH:mm:ss dd/MM/yyyy"),
                probe_time_ms = Math.Round(sw.Elapsed.TotalMilliseconds, 1),
                summary = new
                {
                    nodes_online = nodes.Count(n => n.online),
                    nodes_total = nodes.Length,
                    mysql_online = mysqlOnlineCount,
                    mysql_total = 3,
                    mongo_healthy = mongoHealthyCount,
                    mongo_total = 3,
                    total_books = totalBooks,
                    total_orders = totalOrders,
                    total_reviews = totalReviews,
                    catalog_synced = catalogSynced,
                    pending_outbox = pendingOutbox
                },
                nodes,
                mysql_members = mysqlMembers,
                mongo_members = mongoMembers
            });
        }
    }
}
