using MySqlConnector;

namespace BookStore.Models.Code
{
    /// <summary>
    /// Tu dong dinh tuyen ket noi MySQL sang nut PRIMARY dang hoat dong trong cum Group Replication (PC1, PC2, PC3).
    /// Khi PC1 tat dich vu MySQL80, web tu dong chuyen sang PC2 hoac PC3 ma khong bi sap.
    /// </summary>
    public class MySqlClusterResolver
    {
        private static readonly string[] ClusterHosts =
        {
            "127.0.0.1",
            "10.179.137.14",
            "10.179.137.70"
        };

        private readonly string _baseConnectionString;
        private readonly object _lock = new();
        private string _activeHost = "127.0.0.1";
        private DateTime _lastCheckedUtc = DateTime.MinValue;
        private static readonly TimeSpan CacheDuration = TimeSpan.FromSeconds(3);

        public MySqlClusterResolver(string baseConnectionString)
        {
            _baseConnectionString = baseConnectionString;
        }

        public string ActiveHost => _activeHost;

        public string ResolveActiveConnectionString()
        {
            lock (_lock)
            {
                if ((DateTime.UtcNow - _lastCheckedUtc) < CacheDuration && !string.IsNullOrEmpty(_activeHost))
                {
                    return BuildConnectionString(_activeHost);
                }

                // 1. Uu tien kiem tra nut dang dung co con la PRIMARY (writable) khong
                if (ProbeHost(_activeHost) == HostProbeResult.WritablePrimary)
                {
                    _lastCheckedUtc = DateTime.UtcNow;
                    return BuildConnectionString(_activeHost);
                }

                // 2. Quet toan cum tim nut PRIMARY moi (PC1 -> PC2 -> PC3)
                string? firstReachable = null;
                foreach (var host in ClusterHosts)
                {
                    var state = ProbeHost(host);
                    if (state == HostProbeResult.WritablePrimary)
                    {
                        _activeHost = host;
                        _lastCheckedUtc = DateTime.UtcNow;
                        return BuildConnectionString(_activeHost);
                    }
                    if (state == HostProbeResult.ReadOnlySecondary && firstReachable == null)
                    {
                        firstReachable = host;
                    }
                }

                // 3. Neu tam thoi chua co PRIMARY (dang bau cu / mat Quorum), fallback sang nut doc duoc
                if (firstReachable != null)
                {
                    _activeHost = firstReachable;
                }

                _lastCheckedUtc = DateTime.UtcNow;
                return BuildConnectionString(_activeHost);
            }
        }

        private string BuildConnectionString(string host)
        {
            var builder = new MySqlConnectionStringBuilder(_baseConnectionString)
            {
                Server = host
            };
            return builder.ConnectionString;
        }

        private enum HostProbeResult
        {
            Unreachable,
            ReadOnlySecondary,
            WritablePrimary
        }

        private HostProbeResult ProbeHost(string host)
        {
            try
            {
                var builder = new MySqlConnectionStringBuilder(_baseConnectionString)
                {
                    Server = host,
                    ConnectionTimeout = 2,
                    DefaultCommandTimeout = 2,
                    Pooling = false
                };
                using var conn = new MySqlConnection(builder.ConnectionString);
                conn.Open();
                using var cmd = conn.CreateCommand();
                cmd.CommandText = "SELECT @@super_read_only;";
                var val = Convert.ToInt32(cmd.ExecuteScalar());
                return val == 0 ? HostProbeResult.WritablePrimary : HostProbeResult.ReadOnlySecondary;
            }
            catch
            {
                return HostProbeResult.Unreachable;
            }
        }
    }
}
