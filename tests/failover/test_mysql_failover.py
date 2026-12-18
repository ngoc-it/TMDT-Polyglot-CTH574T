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

class _MySqlSettings:
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", r"Abc@123456")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ecommerce_db")


settings = _MySqlSettings()

RESULTS_CSV = os.path.join(os.path.dirname(__file__), "failover_results.csv")


def connect_mysql(host: str, timeout: int = 5):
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


def resolve_writable_primary_ip(nodes):
    """Tim IP cua node dang la PRIMARY (read_only = 0) trong danh sach IP."""
    for ip in nodes:
        try:
            conn = connect_mysql(ip, timeout=2)
            cur = conn.cursor()
            cur.execute("SELECT @@super_read_only, @@hostname, @@report_host;")
            ro, hostname, report_host = cur.fetchone()
            cur.close()
            conn.close()
            if ro == 0:
                return ip, (report_host or hostname)
        except Exception:
            continue
    return None, None


def write_marker_payment(host: str, prefix: str):
    txn_code = f"{prefix}_{uuid.uuid4().hex[:8].upper()}"
    order_code = f"ORD_{txn_code}"
    conn = connect_mysql(host, timeout=8)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO Orders (
            UserId, OrderCode, DeliveryId, ShipCost, VoucherId, Discount,
            TotalMoney, Status, CustomerName, PhoneNumber, CustomerAddress,
            OrderNote, PaymentType, PaymentName, CreatedDate, UpdatedDate
        ) VALUES (
            2, %s, 1, 20000, NULL, 0,
            250000, 1, 'Failover Test', '0900000000', 'Can Tho',
            'Automated Failover Marker', 1, 'COD', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6)
        );
        """,
        (order_code,),
    )
    order_id = cur.lastrowid
    cur.execute(
        """
        INSERT INTO Payments (
            OrderId, Amount, PaymentMethod, PaymentStatus, TransactionCode,
            CreatedDate, UpdatedDate
        ) VALUES (%s, 250000.00, 'MOCK_BANKING', 'SUCCESS', %s, UTC_TIMESTAMP(6), UTC_TIMESTAMP(6));
        """,
        (order_id, txn_code),
    )
    conn.commit()
    cur.close()
    conn.close()
    return order_id, txn_code


def cleanup_marker_orders(host: str, txn_codes):
    if not txn_codes:
        return
    conn = connect_mysql(host, timeout=8)
    cur = conn.cursor()
    for txn in txn_codes:
        cur.execute("SELECT OrderId FROM Payments WHERE TransactionCode = %s;", (txn,))
        row = cur.fetchone()
        if row:
            order_id = row[0]
            cur.execute("DELETE FROM Payments WHERE TransactionCode = %s;", (txn,))
            cur.execute("DELETE FROM Orders WHERE Id = %s;", (order_id,))
    conn.commit()
    cur.close()
    conn.close()


def verify_marker_exists(host: str, txn_code: str) -> bool:
    conn = connect_mysql(host, timeout=8)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM Payments WHERE TransactionCode = %s;", (txn_code,))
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


def run_mysql_failover_test(nodes, auto_mode: bool = False):
    print("=" * 78)
    print("   KIEM THU FAILOVER & QUORUM - MYSQL GROUP REPLICATION (PAXOS)")
    print("=" * 78)
    print(f"Danh sach nodes: {', '.join(nodes)} | Che do: {'AUTO (STOP GR)' if auto_mode else 'MANUAL'}")

    if len(nodes) < 3:
        print("[CANH BAO CAP/QUORUM] Cum MySQL Group Replication can toi thieu 3 node de tu bau Primary moi!")
        print("Voi 2 node, khi 1 node sap se mat Quorum (1/2 khong dat da so) va cum chuyen sang read-only.")

    # 1. Xac dinh Primary ban dau
    old_primary_host, observer_ip, members = get_primary_from_nodes(nodes)
    if not old_primary_host:
        print("[LOI] Khong tim thay cum MySQL Group Replication nao dang ONLINE.")
        return

    print(f"\n[BUOC 1] Trang thai ban dau ({len(members)} node ONLINE):")
    for m in members:
        print(f"  - {m['MEMBER_HOST']:<20} | {m['MEMBER_ROLE']:<10} | {m['MEMBER_STATE']}")

    old_primary_ip, _ = resolve_writable_primary_ip(nodes)
    if not old_primary_ip:
        old_primary_ip = next((ip for ip in nodes if ip == old_primary_host), nodes[0])
    remaining_nodes = [ip for ip in nodes if ip != old_primary_ip]
    if not remaining_nodes:
        print("[LOI] Can it nhat 2 node de thuc hien kiem thu failover.")
        return

    # 2. Ghi ban ghi truoc su co (PRE-FAILOVER)
    print(f"\n[BUOC 2] Ghi ban ghi kiem chung truoc su co vao Primary ({old_primary_ip})...")
    pre_order_id, pre_txn = write_marker_payment(old_primary_ip, "FO_PRE")
    print(f"  -> Da ghi Order #{pre_order_id} ({pre_txn}) thanh cong.")
    created_txns = [pre_txn]

    # 3. Ngat Primary (tu dong STOP GROUP_REPLICATION hoac cho thu cong)
    print("\n" + "-" * 78)
    if auto_mode:
        print(f"[BUOC 3] TU DONG ngat Primary ({old_primary_ip}) bang lenh STOP GROUP_REPLICATION...")
        t_down = time.perf_counter()
        conn_stop = connect_mysql(old_primary_ip, timeout=5)
        conn_stop.autocommit = True
        cur_stop = conn_stop.cursor()
        cur_stop.execute("STOP GROUP_REPLICATION;")
        cur_stop.close()
        conn_stop.close()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Da ngat Primary cu ({old_primary_ip})! Dang bam gio bau cu...")
    else:
        print(f"[BUOC 3] HANH DONG: Hay TAT dich vu MySQL80 (hoac ngat Wi-Fi) tren Primary ({old_primary_ip})!")
        print("Script dang theo doi lien tuc (chu ky 200ms) va se tu dong bam gio khi Primary mat ket noi...")
        while is_node_reachable(old_primary_ip):
            time.sleep(0.2)
        t_down = time.perf_counter()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] PHAT HIEN Primary cu ({old_primary_ip}) MAT KET NOI! Bat dau bam gio bau cu...")
    print("-" * 78)

    # 4. Cho cum bau Primary moi
    new_primary_host = None
    new_primary_ip = None
    max_wait_sec = 60.0

    while (time.perf_counter() - t_down) < max_wait_sec:
        cand_ip, cand_host = resolve_writable_primary_ip(remaining_nodes)
        if cand_ip and cand_host != old_primary_host:
            new_primary_ip = cand_ip
            new_primary_host = cand_host
            break
        time.sleep(0.15)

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
        created_txns.append(post_txn)
        post_write_ok = True
        print(f"  -> Ghi giao dich moi tren Primary moi thanh cong: Order #{post_order_id} ({post_txn})")
    except Exception as e:
        print(f"  -> [LOI] Khong the ghi tren Primary moi: {e}")

    # Don dep ban ghi kiem thu
    try:
        cleanup_marker_orders(new_primary_ip, created_txns)
        print("  -> Da don dep ban ghi kiem thu tam thoi.")
    except Exception as e:
        print(f"  -> [CANH BAO] Chua don dep duoc ban ghi tam: {e}")

    # Neu o che do --auto, khoi phuc lai node cu vao cum va chuyen lai Primary ve node cu
    if auto_mode:
        print(f"\n[BUOC 5] Khoi phuc node cu ({old_primary_ip}) quay lai cum...")
        try:
            conn_rejoin = connect_mysql(old_primary_ip, timeout=10)
            conn_rejoin.autocommit = True
            cur_rejoin = conn_rejoin.cursor()
            cur_rejoin.execute("START GROUP_REPLICATION;")
            cur_rejoin.execute("SELECT @@server_uuid;")
            old_uuid = cur_rejoin.fetchone()[0]
            cur_rejoin.close()
            conn_rejoin.close()
            time.sleep(3)
            conn_switch = connect_mysql(new_primary_ip, timeout=10)
            conn_switch.autocommit = True
            cur_switch = conn_switch.cursor()
            cur_switch.execute("SELECT group_replication_set_as_primary(%s);", (old_uuid,))
            cur_switch.fetchall()
            cur_switch.close()
            conn_switch.close()
            print(f"  -> Da dua {old_primary_ip} quay lai cum va chuyen quyen PRIMARY ve {old_primary_ip} thanh cong!")
        except Exception as e:
            print(f"  -> [CANH BAO] Loi khi khoi phuc node cu: {e}")

    # 6. Luu CSV phuc vu bao cao
    append_csv({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cluster_type": "MySQL_Group_Replication",
        "total_nodes": len(nodes),
        "old_primary": f"{old_primary_host} ({old_primary_ip})",
        "new_primary": f"{new_primary_host} ({new_primary_ip})",
        "failover_duration_ms": round(failover_ms, 2),
        "zero_data_loss": zero_data_loss,
        "post_failover_write_ok": post_write_ok,
        "notes": f"Mode={'AUTO' if auto_mode else 'MANUAL'}; Pre={pre_txn}",
    })
    print("\n" + "=" * 78)
    print(f"[HOAN TAT] Da luu ket qua thuc nghiem vao: {RESULTS_CSV}")
    print("=" * 78)


def main():
    parser = argparse.ArgumentParser(description="Do thoi gian Failover MySQL Group Replication")
    parser.add_argument("--nodes", type=str, help="Danh sach IP cac node MySQL, cach nhau boi dau phay")
    parser.add_argument("--auto", action="store_true", help="Tu dong STOP GROUP_REPLICATION tren Primary, do bau cu va tu khoi phuc lai")
    args = parser.parse_args()

    raw_nodes = args.nodes
    if not raw_nodes:
        raw_nodes = input("Nhap danh sach IP cac node MySQL (VD: 10.179.137.150,10.179.137.14,10.179.137.70): ").strip()

    nodes = [ip.strip() for ip in raw_nodes.split(",") if ip.strip()]
    if not nodes:
        print("[LOI] Chua cung cap danh sach IP node.")
        return

    run_mysql_failover_test(nodes, auto_mode=args.auto)


if __name__ == "__main__":
    main()
