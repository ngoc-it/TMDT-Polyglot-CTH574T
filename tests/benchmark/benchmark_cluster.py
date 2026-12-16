r"""
BENCHMARK HIEU NANG & DO REPLICATION LAG TREN CUM PHAN TAN 5 MAY (MYSQL GR + MONGODB RS)
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33, Dai hoc Can Tho

Cach dung:
  .\.venv\Scripts\python.exe tests/benchmark/benchmark_cluster.py
Ket qua xuat ra console va file: tests/benchmark/benchmark_results.csv
"""
import argparse
import csv
import math
import os
import statistics
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timezone

import mysql.connector
from pymongo import MongoClient, ReadPreference

class _MySqlSettings:
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", r"Abc@123456")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ecommerce_db")


settings = _MySqlSettings()

RESULTS_CSV = os.path.join(os.path.dirname(__file__), "benchmark_results.csv")


def percentile(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def summarize(name, category, target, samples_ms, total_wall_sec=None):
    s = sorted(samples_ms)
    n = len(s)
    avg_ms = statistics.mean(s) if n else 0.0
    p50_ms = percentile(s, 50)
    p95_ms = percentile(s, 95)
    min_ms = s[0] if n else 0.0
    max_ms = s[-1] if n else 0.0
    rps = (n / total_wall_sec) if (total_wall_sec and total_wall_sec > 0) else (1000.0 / avg_ms if avg_ms > 0 else 0.0)
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "category": category,
        "test_name": name,
        "target": target,
        "samples": n,
        "avg_ms": round(avg_ms, 2),
        "p50_ms": round(p50_ms, 2),
        "p95_ms": round(p95_ms, 2),
        "min_ms": round(min_ms, 2),
        "max_ms": round(max_ms, 2),
        "rps": round(rps, 2),
    }


def connect_mysql(host, timeout=4):
    return mysql.connector.connect(
        host=host,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DATABASE,
        connection_timeout=timeout,
    )


def bench_mysql_reads(host, label, iterations=40):
    conn = connect_mysql(host)
    cur = conn.cursor()
    # Warm-up
    cur.execute("SELECT Id, BookName, Price, Quantity FROM Books WHERE Quantity > 0 ORDER BY Id LIMIT 10;")
    cur.fetchall()

    samples = []
    t_wall0 = time.perf_counter()
    for _ in range(iterations):
        t0 = time.perf_counter()
        cur.execute("SELECT Id, BookName, Price, Quantity FROM Books WHERE Quantity > 0 ORDER BY Id LIMIT 10;")
        cur.fetchall()
        samples.append((time.perf_counter() - t0) * 1000.0)
    wall = time.perf_counter() - t_wall0
    cur.close()
    conn.close()
    return summarize(f"MySQL Read ({label})", "MySQL_Read", host, samples, wall)


def bench_mysql_paxos_writes(primary_host, iterations=15):
    conn = connect_mysql(primary_host)
    cur = conn.cursor()
    samples = []
    codes = []
    t_wall0 = time.perf_counter()
    for _ in range(iterations):
        code = f"BENCH_WR_{uuid.uuid4().hex[:8].upper()}"
        codes.append(code)
        t0 = time.perf_counter()
        cur.execute(
            """
            INSERT INTO Vouchers (VoucherCode, VoucherName, Quantity, UsedNumber, Discount, MinAmount, IsActive, CreatedDate, UpdatedDate)
            VALUES (%s, 'Benchmark Paxos Write', 1, 0, 1000, 0, 0, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6));
            """,
            (code,),
        )
        conn.commit()
        samples.append((time.perf_counter() - t0) * 1000.0)
    wall = time.perf_counter() - t_wall0

    # Cleanup
    cur.execute("DELETE FROM Vouchers WHERE VoucherCode LIKE 'BENCH_WR_%';")
    conn.commit()
    cur.close()
    conn.close()
    return summarize("MySQL 3-Node Paxos Write (INSERT+COMMIT)", "MySQL_Write", primary_host, samples, wall)


def bench_mysql_replication_lag(primary_host, secondaries, iterations=12):
    conn_p = connect_mysql(primary_host)
    cur_p = conn_p.cursor()
    sec_conns = {}
    for sec in secondaries:
        try:
            c = connect_mysql(sec)
            c.autocommit = True
            sec_conns[sec] = c
        except Exception as e:
            print(f"[WARN] Khong ket noi duoc MySQL Secondary {sec}: {e}")

    lag_map = {sec: [] for sec in sec_conns}
    for _ in range(iterations):
        code = f"BENCH_LAG_{uuid.uuid4().hex[:8].upper()}"
        cur_p.execute(
            """
            INSERT INTO Vouchers (VoucherCode, VoucherName, Quantity, UsedNumber, Discount, MinAmount, IsActive, CreatedDate, UpdatedDate)
            VALUES (%s, 'Lag Test', 1, 0, 1000, 0, 0, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6));
            """,
            (code,),
        )
        conn_p.commit()
        t_commit = time.perf_counter()

        pending = set(sec_conns.keys())
        while pending and (time.perf_counter() - t_commit) < 5.0:
            for sec in list(pending):
                cur_s = sec_conns[sec].cursor()
                cur_s.execute("SELECT 1 FROM Vouchers WHERE VoucherCode = %s LIMIT 1;", (code,))
                if cur_s.fetchone() is not None:
                    lag_map[sec].append((time.perf_counter() - t_commit) * 1000.0)
                    pending.remove(sec)
                cur_s.close()
            if pending:
                time.sleep(0.005)

    # Cleanup
    cur_p.execute("DELETE FROM Vouchers WHERE VoucherCode LIKE 'BENCH_LAG_%';")
    conn_p.commit()
    cur_p.close()
    conn_p.close()
    for c in sec_conns.values():
        c.close()

    results = []
    for sec, samples in lag_map.items():
        if samples:
            results.append(summarize(f"MySQL Replication Lag (PC1 -> {sec})", "Replication_Lag", f"{primary_host}->{sec}", samples))
    return results


def bench_mongo_aggregation(host, label, is_secondary=False, iterations=40):
    rp = "secondaryPreferred" if is_secondary else "primary"
    client = MongoClient(f"mongodb://{host}:27017/", directConnection=True, readPreference=rp, serverSelectionTimeoutMS=4000)
    db = client.get_database("ecommerce_nosql", read_preference=ReadPreference.SECONDARY_PREFERRED if is_secondary else ReadPreference.PRIMARY)
    pipeline = [
        {"$match": {"Status": 1}},
        {"$group": {"_id": "$BookId", "avgRating": {"$avg": "$Rating"}, "count": {"$sum": 1}}},
    ]
    # Warm-up
    list(db["book_reviews"].aggregate(pipeline))

    samples = []
    t_wall0 = time.perf_counter()
    for _ in range(iterations):
        t0 = time.perf_counter()
        list(db["book_reviews"].aggregate(pipeline))
        samples.append((time.perf_counter() - t0) * 1000.0)
    wall = time.perf_counter() - t_wall0
    client.close()
    return summarize(f"MongoDB Aggregation ({label})", "MongoDB_Read", host, samples, wall)


def bench_mongo_replication_lag(primary_host, secondaries, iterations=12):
    c_p = MongoClient(f"mongodb://{primary_host}:27017/", directConnection=True, serverSelectionTimeoutMS=4000)
    db_p = c_p["ecommerce_nosql"]

    # Wait up to 8s if Primary election just completed
    for _ in range(8):
        if c_p.admin.command("hello").get("isWritablePrimary"):
            break
        time.sleep(1)

    if not c_p.admin.command("hello").get("isWritablePrimary"):
        print("[WARN] MongoDB PC1 chua phai PRIMARY (dang cho Quorum), bo qua do MongoDB Replication Lag.")
        c_p.close()
        return []

    sec_dbs = {}
    for sec in secondaries:
        try:
            c_s = MongoClient(f"mongodb://{sec}:27017/", directConnection=True, readPreference="secondaryPreferred", serverSelectionTimeoutMS=4000)
            c_s.admin.command("ping")
            db_s = c_s.get_database("ecommerce_nosql", read_preference=ReadPreference.SECONDARY_PREFERRED)
            db_s["contacts"].count_documents({})
            sec_dbs[sec] = (c_s, db_s)
        except Exception as e:
            print(f"[WARN] Bo qua MongoDB Secondary {sec} (chua san sang): {e}")

    if not sec_dbs:
        c_p.close()
        return []

    lag_map = {sec: [] for sec in sec_dbs}
    for _ in range(iterations):
        marker = f"BENCH_LAG_{uuid.uuid4().hex[:8].upper()}"
        db_p["contacts"].insert_one({
            "FullName": "Benchmark",
            "Email": "bench@ctu.edu.vn",
            "Subject": marker,
            "Message": "Replication Lag Test",
            "CreatedDate": datetime.now(timezone.utc),
        })
        t_write = time.perf_counter()

        pending = set(sec_dbs.keys())
        while pending and (time.perf_counter() - t_write) < 5.0:
            for sec in list(pending):
                _, db_s = sec_dbs[sec]
                if db_s["contacts"].find_one({"Subject": marker}, {"_id": 1}) is not None:
                    lag_map[sec].append((time.perf_counter() - t_write) * 1000.0)
                    pending.remove(sec)
            if pending:
                time.sleep(0.005)

    # Cleanup
    db_p["contacts"].delete_many({"Subject": {"$regex": "^BENCH_LAG_"}})
    c_p.close()
    for c_s, _ in sec_dbs.values():
        c_s.close()

    results = []
    for sec, samples in lag_map.items():
        if samples:
            results.append(summarize(f"MongoDB Replication Lag (PC1 -> {sec})", "Replication_Lag", f"{primary_host}->{sec}", samples))
    return results


def bench_http_endpoint(base_url, path, label, iterations=25):
    url = base_url.rstrip("/") + path
    # Warm-up
    with urllib.request.urlopen(url, timeout=5) as resp:
        resp.read()

    samples = []
    t_wall0 = time.perf_counter()
    for _ in range(iterations):
        t0 = time.perf_counter()
        with urllib.request.urlopen(url, timeout=5) as resp:
            resp.read()
        samples.append((time.perf_counter() - t0) * 1000.0)
    wall = time.perf_counter() - t_wall0
    return summarize(f"HTTP {label} ({path})", "Polyglot_API", url, samples, wall)


def save_csv(rows):
    fieldnames = [
        "timestamp_utc", "category", "test_name", "target",
        "samples", "avg_ms", "p50_ms", "p95_ms", "min_ms", "max_ms", "rps"
    ]
    with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Benchmark hieu nang & Replication Lag cum 5 may")
    parser.add_argument("--mysql-primary", default="10.179.137.150")
    parser.add_argument("--mysql-secondaries", default="10.179.137.14,10.179.137.70")
    parser.add_argument("--mongo-primary", default="10.179.137.150")
    parser.add_argument("--mongo-secondaries", default="10.179.137.231,10.179.137.99")
    parser.add_argument("--web-url", default="http://127.0.0.1:5000")
    args = parser.parse_args()

    mysql_secs = [ip.strip() for ip in args.mysql_secondaries.split(",") if ip.strip()]
    mongo_secs = [ip.strip() for ip in args.mongo_secondaries.split(",") if ip.strip()]

    print("=" * 92)
    print("   BENCHMARK HIEU NANG & DO REPLICATION LAG - CUM PHAN TAN POLYGLOT (CTH574T)")
    print("=" * 92)

    rows = []

    print("[1/5] Do toc do doc MySQL (Primary Local vs Secondary ZeroTier)...", flush=True)
    rows.append(bench_mysql_reads(args.mysql_primary, "PC1 Primary Local", iterations=40))
    for idx, sec in enumerate(mysql_secs, start=2):
        try:
            rows.append(bench_mysql_reads(sec, f"PC{idx} Secondary ZeroTier", iterations=15))
        except Exception as e:
            print(f"  [WARN] Bo qua MySQL Read {sec}: {e}", flush=True)

    print("[2/5] Do toc do ghi MySQL Group Replication (Paxos Consensus)...", flush=True)
    rows.append(bench_mysql_paxos_writes(args.mysql_primary, iterations=12))

    print("[3/5] Do MySQL Replication Lag (PC1 Primary -> Secondary)...", flush=True)
    rows.extend(bench_mysql_replication_lag(args.mysql_primary, mysql_secs, iterations=8))

    print("[4/5] Do MongoDB Aggregation & Replication Lag (PC1 -> Secondary)...", flush=True)
    rows.append(bench_mongo_aggregation(args.mongo_primary, "PC1 Primary Local", is_secondary=False, iterations=40))
    for sec in mongo_secs:
        try:
            rows.append(bench_mongo_aggregation(sec, f"Secondary {sec}", is_secondary=True, iterations=12))
        except Exception as e:
            print(f"  [WARN] Bo qua MongoDB Read {sec}: {e}", flush=True)
    rows.extend(bench_mongo_replication_lag(args.mongo_primary, mongo_secs, iterations=8))

    print("[5/5] Do Polyglot Web API (IBookStore ASP.NET Core 8 - MySQL + MongoDB)...", flush=True)
    for path, label in [
        ("/api/health", "Cluster Health"),
        ("/api/admin/dashboard", "Polyglot Dashboard"),
        ("/Home/Detail/1", "Product Detail Polyglot"),
    ]:
        try:
            rows.append(bench_http_endpoint(args.web_url, path, label, iterations=15))
        except Exception as e:
            print(f"  [WARN] Bo qua HTTP {path}: {e}", flush=True)

    save_csv(rows)

    print("\n" + "=" * 92)
    print(f"{'TEST NAME':<44} | {'N':>3} | {'AVG(ms)':>8} | {'P95(ms)':>8} | {'MIN':>6} | {'MAX':>7} | {'RPS':>7}")
    print("-" * 92)
    for r in rows:
        print(
            f"{r['test_name']:<44} | {r['samples']:>3} | {r['avg_ms']:>8.2f} | {r['p95_ms']:>8.2f} | "
            f"{r['min_ms']:>6.1f} | {r['max_ms']:>7.1f} | {r['rps']:>7.1f}"
        )
    print("=" * 92)
    print(f"[HOAN TAT] Da xuat bang so lieu CSV tai: {RESULTS_CSV}")


if __name__ == "__main__":
    main()
