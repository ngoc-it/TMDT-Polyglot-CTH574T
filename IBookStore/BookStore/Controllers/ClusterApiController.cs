using System.Diagnostics;
using System.Net.Sockets;
using System.Text.Json;
using BookStore.Constant;
using BookStore.Models.Code;
using BookStore.Models.Data;
using BookStore.Models.Service;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using MongoDB.Bson;
using MongoDB.Driver;
using MySqlConnector;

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

            // 1. Live MySQL Group Replication members (fallback sang PC2/PC3 neu PC1 MySQL dang tat)
            var mysqlMembers = new List<object>();
            var mysqlOnlineCount = 0;
            var localMysqlUp = false;
            var baseMySqlConn = _db.Database.GetConnectionString();
            var mysqlCandidates = new[] { "127.0.0.1", "10.179.137.14", "10.179.137.70" };
            foreach (var candidateHost in mysqlCandidates)
            {
                if (string.IsNullOrWhiteSpace(baseMySqlConn)) break;
                try
                {
                    var cb = new MySqlConnectionStringBuilder(baseMySqlConn)
                    {
                        Server = candidateHost,
                        ConnectionTimeout = 2,
                        DefaultCommandTimeout = 3
                    };
                    await using var conn = new MySqlConnection(cb.ConnectionString);
                    await conn.OpenAsync();
                    if (candidateHost == "127.0.0.1") localMysqlUp = true;

                    await using var cmd = conn.CreateCommand();
                    cmd.CommandText = @"
                        SELECT MEMBER_HOST, MEMBER_PORT, MEMBER_STATE, MEMBER_ROLE, MEMBER_VERSION
                        FROM performance_schema.replication_group_members
                        ORDER BY MEMBER_ROLE ASC, MEMBER_HOST ASC;";
                    var candidateMembers = new List<object>();
                    var candidateOnline = 0;
                    await using var reader = await cmd.ExecuteReaderAsync();
                    while (await reader.ReadAsync())
                    {
                        var rawHost = reader.IsDBNull(0) ? "" : reader.GetString(0);
                        var displayHost = rawHost.Equals("MSI", StringComparison.OrdinalIgnoreCase)
                            ? "10.179.137.14"
                            : rawHost;
                        var state = reader.IsDBNull(2) ? "OFFLINE" : reader.GetString(2);
                        if (state == "ONLINE") candidateOnline++;
                        candidateMembers.Add(new
                        {
                            host = displayHost,
                            port = reader.IsDBNull(1) ? 3306 : reader.GetInt32(1),
                            state,
                            role = reader.IsDBNull(3) ? "" : reader.GetString(3),
                            version = reader.IsDBNull(4) ? "" : reader.GetString(4)
                        });
                    }
                    if (candidateOnline > 0)
                    {
                        mysqlMembers = candidateMembers;
                        mysqlOnlineCount = candidateOnline;
                        break;
                    }
                    if (mysqlMembers.Count == 0)
                    {
                        mysqlMembers = candidateMembers;
                    }
                }
                catch (Exception ex)
                {
                    _logger.LogWarning(ex, "Could not query MySQL GR members from {Host}", candidateHost);
                }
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
                new { Id = "PC2", Name = "PC2 - Quốc Huy", Ip = "10.179.137.14", Cluster = "Cụm MySQL", Ports = new[] { 3306, 33061 } },
                new { Id = "PC3", Name = "PC3 - Minh Đức", Ip = "10.179.137.70", Cluster = "Cụm MySQL", Ports = new[] { 3306, 33061 } },
                new { Id = "PC4", Name = "PC4 - Cẩm Ký", Ip = "10.179.137.99", Cluster = "Cụm MongoDB", Ports = new[] { 27017 } },
                new { Id = "PC5", Name = "PC5 - Tấn Lộc", Ip = "10.179.137.231", Cluster = "Cụm MongoDB", Ports = new[] { 27017 } }
            };

            var nodeTasks = nodeSpecs.Select(async spec =>
            {
                var portTasks = spec.Ports.Select(async p =>
                {
                    // Avoid raw TCP probes on local MySQL 3306 (triggers MySQL max_connect_errors)
                    if (spec.Id == "PC1" && p == 3306)
                    {
                        return new { port = p, open = localMysqlUp, latency_ms = localMysqlUp ? 0.5 : -1 };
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
                    roleLabel = "Nút chính";
                }
                else if (spec.Cluster.Contains("MySQL"))
                {
                    roleLabel = isOnline ? "Nút phụ" : "OFFLINE";
                }
                else if (mongoRoleByHost.TryGetValue(spec.Ip, out var mInfo))
                {
                    roleLabel = mInfo.healthy
                        ? (mInfo.state == "PRIMARY" ? "Nút chính" : "Nút phụ")
                        : "Mất kết nối";
                }
                else
                {
                    roleLabel = isOnline ? "Chờ ghép" : "OFFLINE";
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

            // 4. Polyglot quick counts (tu dong dung nut MySQL dang song qua _db)
            int totalBooks = 0, totalOrders = 0, pendingOutbox = 0;
            try
            {
                totalBooks = await _db.Books.CountAsync(b => b.IsActive);
                totalOrders = await _db.Orders.CountAsync();
                pendingOutbox = await _db.OutboxEvents.CountAsync(o => o.Status == "PENDING");
            }
            catch { }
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

        [HttpPost("admin/cluster-recover-mysql")]
        public async Task<IActionResult> RecoverMysqlCluster()
        {
            var baseConnStr = _db.Database.GetConnectionString();
            if (string.IsNullOrWhiteSpace(baseConnStr))
            {
                return BadRequest(new { success = false, message = "Không tìm thấy chuỗi kết nối MySQL." });
            }

            var baseBuilder = new MySqlConnectionStringBuilder(baseConnStr);
            var peers = new[]
            {
                new { Name = "PC2 - Quốc Huy", Ip = "10.179.137.14" },
                new { Name = "PC3 - Minh Đức", Ip = "10.179.137.70" }
            };

            string BuildConnStr(string host, uint timeoutSec = 4)
            {
                var b = new MySqlConnectionStringBuilder(baseBuilder.ConnectionString)
                {
                    Server = host,
                    ConnectionTimeout = timeoutSec,
                    DefaultCommandTimeout = 12
                };
                return b.ConnectionString;
            }

            async Task<int> CountOnlineMembersAsync(string host)
            {
                await using var conn = new MySqlConnection(BuildConnStr(host, 3));
                await conn.OpenAsync();
                await using var cmd = conn.CreateCommand();
                cmd.CommandText = "SELECT COUNT(*) FROM performance_schema.replication_group_members WHERE MEMBER_STATE = 'ONLINE';";
                var res = await cmd.ExecuteScalarAsync();
                return Convert.ToInt32(res);
            }

            async Task ExecSqlAsync(string host, params string[] statements)
            {
                await using var conn = new MySqlConnection(BuildConnStr(host, 4));
                await conn.OpenAsync();
                foreach (var sql in statements)
                {
                    await using var cmd = conn.CreateCommand();
                    cmd.CommandText = sql;
                    await cmd.ExecuteNonQueryAsync();
                }
            }

            var steps = new List<string>();
            try
            {
                var localOnline = await CountOnlineMembersAsync("127.0.0.1");

                if (localOnline == 0)
                {
                    // Kiem tra xem co nut ngang hang nao dang ONLINE san khong (tranh split-brain)
                    string? activePeer = null;
                    foreach (var p in peers)
                    {
                        try
                        {
                            if (await CountOnlineMembersAsync(p.Ip) > 0)
                            {
                                activePeer = p.Name;
                                break;
                            }
                        }
                        catch { }
                    }

                    if (activePeer != null)
                    {
                        await ExecSqlAsync("127.0.0.1", "STOP GROUP_REPLICATION;", "START GROUP_REPLICATION;");
                        steps.Add($"PC1 đã gia nhập lại cụm đang hoạt động từ {activePeer}.");
                    }
                    else
                    {
                        await ExecSqlAsync(
                            "127.0.0.1",
                            "STOP GROUP_REPLICATION;",
                            "SET GLOBAL group_replication_bootstrap_group = ON;",
                            "START GROUP_REPLICATION;",
                            "SET GLOBAL group_replication_bootstrap_group = OFF;");
                        steps.Add("PC1 đã khởi tạo (bootstrap) lại cụm MySQL làm PRIMARY.");
                    }
                }
                else
                {
                    steps.Add($"PC1 đang ONLINE ({localOnline} thành viên).");
                }

                // Tu dong keo cac may thanh vien dang bat vao lai cum
                foreach (var p in peers)
                {
                    try
                    {
                        var peerOnline = await CountOnlineMembersAsync(p.Ip);
                        if (peerOnline > 0)
                        {
                            steps.Add($"{p.Name}: đã ONLINE.");
                        }
                        else
                        {
                            await ExecSqlAsync(p.Ip, "STOP GROUP_REPLICATION;", "START GROUP_REPLICATION;");
                            steps.Add($"{p.Name}: đã gửi lệnh gia nhập lại cụm.");
                        }
                    }
                    catch (Exception ex)
                    {
                        steps.Add($"{p.Name}: bỏ qua ({ex.Message.Split('\n')[0]}).");
                    }
                }

                await Task.Delay(2000);
                var finalOnline = await CountOnlineMembersAsync("127.0.0.1");
                return Ok(new
                {
                    success = true,
                    online_count = finalOnline,
                    message = $"Đã khôi phục xong cụm MySQL ({finalOnline}/3 máy ONLINE).",
                    steps
                });
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Loi khoi phuc cum MySQL");
                return StatusCode(500, new
                {
                    success = false,
                    message = $"Lỗi khôi phục cụm MySQL: {ex.Message}",
                    steps
                });
            }
        }

        [HttpPost("admin/cluster-recover-mongo")]
        public async Task<IActionResult> RecoverMongoCluster()
        {
            async Task<bool> IsPortOpenAsync(string host, int port, int timeoutMs = 2000)
            {
                try
                {
                    using var tcp = new TcpClient();
                    var connectTask = tcp.ConnectAsync(host, port);
                    var done = await Task.WhenAny(connectTask, Task.Delay(timeoutMs));
                    if (done == connectTask && tcp.Connected)
                    {
                        return true;
                    }
                }
                catch { }
                return false;
            }

            try
            {
                var pc4Task = IsPortOpenAsync("10.179.137.99", 27017);
                var pc5Task = IsPortOpenAsync("10.179.137.231", 27017);
                await Task.WhenAll(pc4Task, pc5Task);
                var pc4Online = pc4Task.Result;
                var pc5Online = pc5Task.Result;

                var directClient = new MongoClient("mongodb://127.0.0.1:27017/?directConnection=true&serverSelectionTimeoutMS=3000");
                var adminDb = directClient.GetDatabase("admin");
                var statusDoc = await adminDb.RunCommandAsync<BsonDocument>(new BsonDocument("replSetGetStatus", 1));
                var myState = statusDoc.Contains("myState") ? statusDoc["myState"].ToInt32() : 0; // 1 = PRIMARY

                var cfgRes = await adminDb.RunCommandAsync<BsonDocument>(new BsonDocument("replSetGetConfig", 1));
                var cfg = cfgRes["config"].AsBsonDocument;
                cfg["version"] = cfg["version"].ToInt32() + 1;

                string mode;
                if (pc4Online || pc5Online)
                {
                    cfg["members"] = new BsonArray
                    {
                        new BsonDocument { { "_id", 0 }, { "host", "10.179.137.150:27017" }, { "priority", 2 } },
                        new BsonDocument { { "_id", 1 }, { "host", "10.179.137.99:27017" },  { "priority", 1 } },
                        new BsonDocument { { "_id", 2 }, { "host", "10.179.137.231:27017" }, { "priority", 1 } }
                    };
                    var reconfigCmd = new BsonDocument("replSetReconfig", cfg);
                    if (myState != 1)
                    {
                        reconfigCmd["force"] = true;
                    }
                    await adminDb.RunCommandAsync<BsonDocument>(reconfigCmd);
                    mode = "CLUSTER_3_NODES";
                }
                else
                {
                    cfg["members"] = new BsonArray
                    {
                        new BsonDocument { { "_id", 0 }, { "host", "10.179.137.150:27017" }, { "priority", 2 } }
                    };
                    var reconfigCmd = new BsonDocument
                    {
                        { "replSetReconfig", cfg },
                        { "force", true }
                    };
                    await adminDb.RunCommandAsync<BsonDocument>(reconfigCmd);
                    mode = "SOLO_PC1";
                }

                await Task.Delay(2500);
                var afterStatus = await adminDb.RunCommandAsync<BsonDocument>(new BsonDocument("replSetGetStatus", 1));
                var membersArr = afterStatus["members"].AsBsonArray;
                var healthyCount = membersArr.Count(m => m.AsBsonDocument["health"].ToDouble() >= 1.0);
                var primaryHost = membersArr
                    .Select(m => m.AsBsonDocument)
                    .FirstOrDefault(m => m["stateStr"].AsString == "PRIMARY")?["name"].AsString ?? "Đang bầu chọn";

                var msg = mode == "CLUSTER_3_NODES"
                    ? $"Đã ghép cụm MongoDB rs0 ({healthyCount}/3 máy HEALTHY, PRIMARY: {primaryHost})."
                    : $"PC4 & PC5 đang tắt — đã chuyển tạm MongoDB rs0 về chế độ 1 máy PC1 (PRIMARY: {primaryHost}) để ghi bình thường.";

                return Ok(new
                {
                    success = true,
                    mode,
                    healthy_count = healthyCount,
                    primary = primaryHost,
                    message = msg
                });
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Loi khoi phuc cum MongoDB");
                return StatusCode(500, new
                {
                    success = false,
                    message = $"Lỗi khôi phục cụm MongoDB: {ex.Message}"
                });
            }
        }

        public class BulkSeedRequest
        {
            public int Count { get; set; } = 100;
            public string Target { get; set; } = "both"; // both | mysql | mongo
        }

        [HttpPost("admin/bulk-seed")]
        public async Task<IActionResult> BulkSeedData([FromBody] BulkSeedRequest? req)
        {
            var count = Math.Clamp(req?.Count ?? 100, 1, 500);
            var target = (req?.Target ?? "both").ToLowerInvariant();
            var doMysql = target is "both" or "mysql";
            var doMongo = target is "both" or "mongo";

            var customerNames = new[]
            {
                "Nguyễn Văn An", "Trần Thị Bình", "Lê Hoàng Minh", "Phạm Minh Châu",
                "Huỳnh Quốc Bảo", "Võ Thị Ngọc Hân", "Đặng Gia Huy", "Bùi Thảo Vy",
                "Đỗ Thanh Tùng", "Ngô Phương Linh"
            };
            var addresses = new[]
            {
                "Ninh Kiều, Cần Thơ", "Cái Răng, Cần Thơ", "Bình Thủy, Cần Thơ",
                "Quận 1, TP.HCM", "Thủ Đức, TP.HCM", "Long Xuyên, An Giang"
            };
            var reviewTemplates = new[]
            {
                "Sách in đẹp, giấy thơm, giao hàng rất nhanh!",
                "Nội dung cuốn hút, rất đáng đọc và sưu tầm.",
                "Đóng gói cẩn thận, không bị móp góc, 5 sao.",
                "Giá hợp lý, kiến thức trình bày rõ ràng dễ hiểu.",
                "Mua lần hai ở IBookStore vẫn rất hài lòng."
            };

            var books = await _db.Books.AsNoTracking().Where(b => b.IsActive).Take(50).ToListAsync();
            if (!books.Any())
            {
                return BadRequest(new { success = false, message = "Chưa có dữ liệu sách trong MySQL để sinh dữ liệu thử." });
            }

            var firstUserId = await _db.Users.AsNoTracking().Select(u => u.Id).FirstOrDefaultAsync();
            if (firstUserId <= 0) firstUserId = 1;
            var firstDeliveryId = await _db.Deliveries.AsNoTracking().Select(d => d.Id).FirstOrDefaultAsync();
            if (firstDeliveryId <= 0) firstDeliveryId = 1;

            var rnd = Random.Shared;
            var batchTag = Guid.NewGuid().ToString("N")[..6].ToUpperInvariant();
            var now = DateTime.Now;

            int mysqlInserted = 0;
            long mysqlMs = 0;
            string? mysqlError = null;

            if (doMysql)
            {
                var sw = Stopwatch.StartNew();
                try
                {
                    var strategy = _db.Database.CreateExecutionStrategy();
                    await strategy.ExecuteAsync(async () =>
                    {
                        await using var tx = await _db.Database.BeginTransactionAsync();
                        var newOrders = new List<(Order order, Book book, string txnCode)>(count);

                        for (int i = 1; i <= count; i++)
                        {
                            var book = books[rnd.Next(books.Count)];
                            var unitPrice = (book.PriceDiscount != null && book.PriceDiscount > 0) ? (int)book.PriceDiscount : book.Price;
                            var custName = customerNames[rnd.Next(customerNames.Length)];
                            var addr = addresses[rnd.Next(addresses.Length)];
                            var txnCode = $"TXN_BULK_{batchTag}_{i:D3}";

                            var order = new Order
                            {
                                UserId = firstUserId,
                                OrderCode = $"BULK_{batchTag}_{i:D3}",
                                PaymentType = Enumerations.PaymentType.Cod,
                                DeliveryId = firstDeliveryId,
                                CustomerName = custName,
                                CustomerAddress = addr,
                                PhoneNumber = $"09{rnd.Next(10000000, 99999999)}",
                                OrderNote = "Đơn nạp thử nghiệm phân tán",
                                Discount = 0,
                                ShipCost = 15000,
                                TotalMoney = unitPrice + 15000,
                                Status = Enumerations.OrderStatus.Waiting,
                                CancelReason = string.Empty,
                                CreatedDate = now,
                                UpdatedDate = now
                            };
                            _db.Orders.Add(order);
                            newOrders.Add((order, book, txnCode));
                        }

                        await _db.SaveChangesAsync();

                        foreach (var (order, book, txnCode) in newOrders)
                        {
                            var unitPrice = (book.PriceDiscount != null && book.PriceDiscount > 0) ? (int)book.PriceDiscount : book.Price;
                            _db.OrderDetails.Add(new OrderDetail
                            {
                                UserId = firstUserId,
                                OrderId = order.Id,
                                BookId = book.Id,
                                Quantity = 1,
                                BookImage = book.BookImage,
                                BookName = book.BookName,
                                PriceBuy = unitPrice,
                                CreatedDate = now,
                                UpdatedDate = now
                            });

                            _db.Payments.Add(new Payment
                            {
                                OrderId = order.Id,
                                Amount = order.TotalMoney,
                                PaymentMethod = "COD",
                                PaymentStatus = "SUCCESS",
                                TransactionCode = txnCode,
                                CreatedDate = now,
                                UpdatedDate = now
                            });

                            _db.OutboxEvents.Add(new OutboxEvent
                            {
                                EventId = Guid.NewGuid().ToString(),
                                AggregateType = "ORDER",
                                AggregateId = order.Id.ToString(),
                                EventType = "ORDER_COMPLETED",
                                Payload = JsonSerializer.Serialize(new
                                {
                                    order_id = order.Id,
                                    transaction_code = txnCode,
                                    total_amount = order.TotalMoney,
                                    items = new[] { new { book_id = book.Id, book_name = book.BookName, quantity = 1 } }
                                }),
                                Status = "PENDING",
                                RetryCount = 0,
                                CreatedAt = DateTime.UtcNow
                            });
                        }

                        await _db.SaveChangesAsync();
                        await tx.CommitAsync();
                    });

                    mysqlInserted = count;
                }
                catch (Exception ex)
                {
                    mysqlError = ex.Message.Split('\n')[0];
                    _logger.LogWarning(ex, "BulkSeed MySQL failed");
                }
                sw.Stop();
                mysqlMs = sw.ElapsedMilliseconds;
            }

            int mongoInserted = 0;
            long mongoMs = 0;
            string? mongoError = null;

            if (doMongo)
            {
                var sw = Stopwatch.StartNew();
                try
                {
                    var latest = await _mongo.BookReviews
                        .Find(_ => true)
                        .SortByDescending(r => r.Id)
                        .Limit(1)
                        .FirstOrDefaultAsync();
                    int nextId = (latest?.Id ?? 0) + 1;

                    var reviews = new List<BookReview>(count);
                    for (int i = 0; i < count; i++)
                    {
                        var book = books[rnd.Next(books.Count)];
                        reviews.Add(new BookReview
                        {
                            Id = nextId + i,
                            BookId = book.Id,
                            UserId = firstUserId,
                            UserName = customerNames[rnd.Next(customerNames.Length)],
                            Rating = rnd.Next(4, 6),
                            Comment = $"{reviewTemplates[rnd.Next(reviewTemplates.Length)]} [BULK_{batchTag}]",
                            Status = Enumerations.ApproveStatus.Approve,
                            CreatedDate = now,
                            UpdatedDate = now
                        });
                    }

                    await _mongo.BookReviews.InsertManyAsync(reviews);
                    mongoInserted = count;
                }
                catch (Exception ex)
                {
                    mongoError = ex.Message.Split('\n')[0];
                    _logger.LogWarning(ex, "BulkSeed MongoDB failed");
                }
                sw.Stop();
                mongoMs = sw.ElapsedMilliseconds;
            }

            var parts = new List<string>();
            if (doMysql)
            {
                parts.Add(mysqlError == null
                    ? $"MySQL: +{mysqlInserted} đơn hàng & Outbox ({mysqlMs} ms)"
                    : $"MySQL lỗi: {mysqlError}");
            }
            if (doMongo)
            {
                parts.Add(mongoError == null
                    ? $"MongoDB: +{mongoInserted} đánh giá ({mongoMs} ms)"
                    : $"MongoDB lỗi: {mongoError}");
            }

            var ok = (mysqlInserted > 0 || !doMysql) && (mongoInserted > 0 || !doMongo);
            return Ok(new
            {
                success = ok,
                mysql_inserted = mysqlInserted,
                mysql_ms = mysqlMs,
                mongo_inserted = mongoInserted,
                mongo_ms = mongoMs,
                message = "Đã nạp dữ liệu thử — " + string.Join(" | ", parts)
            });
        }

        [HttpPost("admin/bulk-cleanup")]
        public async Task<IActionResult> BulkCleanupData()
        {
            int mysqlDeleted = 0;
            long mongoDeleted = 0;
            var notes = new List<string>();

            try
            {
                var bulkOrderIds = await _db.Orders
                    .Where(o => o.OrderCode.StartsWith("BULK_"))
                    .Select(o => o.Id)
                    .ToListAsync();

                if (bulkOrderIds.Count > 0)
                {
                    var idStrings = bulkOrderIds.Select(id => id.ToString()).ToList();
                    var strategy = _db.Database.CreateExecutionStrategy();
                    await strategy.ExecuteAsync(async () =>
                    {
                        await using var tx = await _db.Database.BeginTransactionAsync();
                        var outboxes = await _db.OutboxEvents.Where(e => idStrings.Contains(e.AggregateId)).ToListAsync();
                        var payments = await _db.Payments.Where(p => bulkOrderIds.Contains(p.OrderId)).ToListAsync();
                        var details = await _db.OrderDetails.Where(d => bulkOrderIds.Contains(d.OrderId)).ToListAsync();
                        var orders = await _db.Orders.Where(o => bulkOrderIds.Contains(o.Id)).ToListAsync();

                        _db.OutboxEvents.RemoveRange(outboxes);
                        _db.Payments.RemoveRange(payments);
                        _db.OrderDetails.RemoveRange(details);
                        await _db.SaveChangesAsync();

                        _db.Orders.RemoveRange(orders);
                        await _db.SaveChangesAsync();
                        await tx.CommitAsync();
                    });
                    mysqlDeleted = bulkOrderIds.Count;
                }
                notes.Add($"MySQL: đã xóa {mysqlDeleted} đơn thử");
            }
            catch (Exception ex)
            {
                notes.Add($"MySQL lỗi: {ex.Message.Split('\n')[0]}");
            }

            try
            {
                var filter = Builders<BookReview>.Filter.Regex(r => r.Comment, new BsonRegularExpression(@"\[BULK_"));
                var delRes = await _mongo.BookReviews.DeleteManyAsync(filter);
                mongoDeleted = delRes.DeletedCount;
                notes.Add($"MongoDB: đã xóa {mongoDeleted} đánh giá thử");
            }
            catch (Exception ex)
            {
                notes.Add($"MongoDB lỗi: {ex.Message.Split('\n')[0]}");
            }

            return Ok(new
            {
                success = true,
                mysql_deleted = mysqlDeleted,
                mongo_deleted = mongoDeleted,
                message = "Đã dọn dữ liệu thử — " + string.Join(" | ", notes)
            });
        }
    }
}
