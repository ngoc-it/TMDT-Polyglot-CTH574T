r"""
KIEM THU CHIU LOI & DO THOI GIAN BAU CU PRIMARY MOI - MYSQL GROUP REPLICATION
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33

Cach dung:
  .\.venv\Scripts\python.exe tests/failover/test_mysql_failover.py --nodes 10.179.137.150,10.179.137.151,10.179.137.152
Hoac chay truc tiep khong tham so de nhap IP tu ban phim.
"""
import argparse
import csv
import os
import sys
import time
import uuid
from datetime import datetime, timezone
import mysql.connector

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.core.config import settings

RESULTS_CSV = os.path.join(os.path.dirname(__file__), "failover_results.csv")


def connect_mysql(host: str, timeout: int = 2):
    return mysql.connector.connect(
        host=host,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DATABASE,
        connection_timeout=timeout,
    )


def get_primary_from_nodes(nodes):
    """Do tim node PRIMARY hien tai tu danh sach cac node con song."""
    for ip in nodes:
        try:
            conn = connect_mysql(ip, timeout=2)
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT MEMBER_ID, MEMBER_HOST, MEMBER_STATE, MEMBER_ROLE
                FROM performance_schema.replication_group_members
                WHERE MEMBER_STATE = 'ONLINE';
            """)
            members = cur.fetchall()
            cur.close()
            conn.close()
            primaries = [m for m in members if m["MEMBER_ROLE"] == "PRIMARY"]
            if primaries:
                return primaries[0]["MEMBER_HOST"], ip, members
        except Exception:
            continue
    return None, None, []


def is_node_reachable(ip: str) -> bool:
    try:
        conn = connect_mysql(ip, timeout=1)
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        cur.fetchone()
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


def write_marker_payment(host: str, prefix: str):
    txn_code = f"{prefix}_{uuid.uuid4().hex[:8].upper()}"
    conn = connect_mysql(host, timeout=3)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (user_id, total_amount, order_status) VALUES (1, 1000000.00, 'PAID');"
    )
    order_id = cur.lastrowid
    cur.execute(
        "INSERT INTO payments (order_id, amount, payment_method, payment_status, transaction_code) "
        "VALUES (%s, 1000000.00, 'MOCK_BANKING', 'SUCCESS', %s);",
        (order_id, txn_code),
    )
    conn.commit()
    cur.close()
    conn.close()
    return order_id, txn_code


def verify_marker_exists(host: str, txn_code: str) -> bool:
    conn = connect_mysql(host, timeout=3)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM payments WHERE transaction_code = %s;", (txn_code,))
    exists = cur.fetchone() is not None
    cur.close()
    conn.close()
    return exists


def append_csv(row: dict):
    file_exists = os.path.exists(RESULTS_CSV)
    fieldnames = [
        "timestamp_utc",
        "cluster_type",
        "total_nodes",
        "old_primary",
        "new_primary",
        "failover_duration_ms",
        "zero_data_loss",
        "post_failover_write_ok",
        "notes",
    ]
    with open(RESULTS_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def run_mysql_failover_test(nodes):
    print("=" * 78)
    print("   KIEM THU FAILOVER & QUORUM - MYSQL GROUP REPLICATION (PAXOS)")
    print("=" * 78)
    print(f"Danh sach nodes: {', '.join(nodes)}")

    if len(nodes) < 3:
        print("[CANH BAO CAP/QUORUM] Cum MySQL Group Replication can toi thieu 3 node de tu bau Primary moi!")
        print("Voi 2 node, khi 1 node sap se mat Quorum (1/2 khong dat da so) va cum chuyen sang read-only.")

    # 1. Xac dinh Primary ban dau
    old_primary_host, observer_ip, members = get_primary_from_nodes(nodes)
    if not old_primary_host:
        print("[LOI] Khong tim thay cụm MySQL Group Replication nao dang ONLINE.")
        return

    print(f"\n[BUOC 1] Trang thai ban dau ({len(members)} node ONLINE):")
    for m in members:
        print(f"  - {m['MEMBER_HOST']:<20} | {m['MEMBER_ROLE']:<10} | {m['MEMBER_STATE']}")

    # Xac dinh IP cua Primary de ghi du lieu kiem chung
    old_primary_ip = next((ip for ip in nodes if ip == old_primary_host), nodes[0])
    remaining_nodes = [ip for ip in nodes if ip != old_primary_ip]
    if not remaining_nodes:
        print("[LOI] Can it nhat 2 node de thuc hien kiem thu failover.")
        return

    # 2. Ghi ban ghi truoc su co (PRE-FAILOVER)
    print(f"\n[BUOC 2] Ghi ban ghi kiem chung truoc su co vao Primary ({old_primary_ip})...")
    pre_order_id, pre_txn = write_marker_payment(old_primary_ip, "FO_PRE")
    print(f"  -> Da ghi Order #{pre_order_id} ({pre_txn}) thanh cong.")

    # 3. Huong dan nguoi van hanh ngat Primary
    print("\n" + "-" * 78)
    print(f"[BUOC 3] HANH DONG: Hay TAT dich vu MySQL80 (hoac ngat Wi-Fi) tren Primary ({old_primary_ip})!")
    print("Script dang theo doi lien tuc (chu ky 200ms) va se tu dong bam gio khi Primary mat ket noi...")
    print("-" * 78)

    # Cho den khi Primary cu mat ket noi
    while is_node_reachable(old_primary_ip):
        time.sleep(0.2)

    t_down = time.perf_counter()
    print(f"[{datetime.now().strftime('%H:%M:%S')}] PHAT HIEN Primary cu ({old_primary_ip}) MAT KET NOI! Bat dau bam gio bau cu...")

    # 4. Cho cum bau Primary moi
    new_primary_host = None
    new_primary_ip = None
    max_wait_sec = 60.0

    while (time.perf_counter() - t_down) < max_wait_sec:
        cand_host, found_ip, live_members = get_primary_from_nodes(remaining_nodes)
        if cand_host and cand_host != old_primary_host:
            new_primary_host = cand_host
            new_primary_ip = next((ip for ip in remaining_nodes if ip == cand_host), found_ip)
            break
        time.sleep(0.2)

    failover_ms = (time.perf_counter() - t_down) * 1000

    if not new_primary_host:
        print(f"[THAT BAI] Sau {max_wait_sec:.0f}s van chua bau duoc Primary moi (Kiem tra lai Quorum >= 3 node).")
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] BAU CU THANH CONG! Primary moi la: {new_primary_host} ({new_primary_ip})")
    print(f"  -> Thoi gian chuyen doi (Failover Duration): {failover_ms:.2f} ms ({failover_ms / 1000:.2f} giay)")

    # 5. Kiem tra toan ven du lieu (Zero Data Loss) & Kha nang ghi moi
    print(f"\n[BUOC 4] Kiem tra tinh toan ven du lieu tren Primary moi ({new_primary_ip})...")
    zero_data_loss = verify_marker_exists(new_primary_ip, pre_txn)
    print(f"  -> Du lieu truoc su co ({pre_txn}) con nguyen ven?: {'CO (RPO = 0)' if zero_data_loss else 'KHONG'}")

    post_write_ok = False
    try:
        post_order_id, post_txn = write_marker_payment(new_primary_ip, "FO_POST")
        post_write_ok = True
        print(f"  -> Ghi giao dich moi tren Primary moi thanh cong: Order #{post_order_id} ({post_txn})")
    except Exception as e:
        print(f"  -> [LOI] Khong the ghi tren Primary moi: {e}")

    # 6. Luu CSV phuc vu bao cao
    append_csv({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cluster_type": "MySQL_Group_Replication",
        "total_nodes": len(nodes),
        "old_primary": old_primary_host,
        "new_primary": new_primary_host,
        "failover_duration_ms": round(failover_ms, 2),
        "zero_data_loss": zero_data_loss,
        "post_failover_write_ok": post_write_ok,
        "notes": f"Pre={pre_txn}",
    })
    print("\n" + "=" * 78)
    print(f"[HOAN TAT] Da luu ket qua thuc nghiem vao: {RESULTS_CSV}")
    print("=" * 78)


def main():
    parser = argparse.ArgumentParser(description="Do thoi gian Failover MySQL Group Replication")
    parser.add_argument("--nodes", type=str, help="Danh sach IP cac node MySQL, cach nhau boi dau phay")
    args = parser.parse_args()

    raw_nodes = args.nodes
    if not raw_nodes:
        raw_nodes = input("Nhap danh sach IP cac node MySQL (VD: 10.179.137.150,10.179.137.151,10.179.137.152): ").strip()

    nodes = [ip.strip() for ip in raw_nodes.split(",") if ip.strip()]
    if not nodes:
        print("[LOI] Chua cung cap danh sach IP node.")
        return

    run_mysql_failover_test(nodes)


if __name__ == "__main__":
    main()
