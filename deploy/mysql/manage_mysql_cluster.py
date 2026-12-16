"""
CHUONG TRINH QUAN LY CUM MYSQL GROUP REPLICATION (HO TRO LINH HOAT 2 - 5 NODES)
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33
"""
import os
import sys
import time
import uuid
import socket
import mysql.connector

class _MySqlSettings:
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", r"Abc@123456")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "ecommerce_db")


settings = _MySqlSettings()


def get_mysql_conn(host=None, port=3306, user=None, password=None, database=None):
    return mysql.connector.connect(
        host=host or settings.MYSQL_HOST,
        port=port,
        user=user or settings.MYSQL_USER,
        password=password or settings.MYSQL_PASSWORD,
        database=database or settings.MYSQL_DATABASE,
        connection_timeout=5,
    )


def check_tcp_port(ip: str, port: int, timeout: float = 2.0) -> bool:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def parse_ip_list(raw: str):
    return [ip.strip() for ip in raw.split(",") if ip.strip()]


def show_mysql_cluster_status(target_host=None):
    print("\n" + "=" * 80)
    print("   TRANG THAI CUM MYSQL GROUP REPLICATION (PAXOS)")
    print("=" * 80)
    try:
        conn = get_mysql_conn(host=target_host)
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT MEMBER_ID, MEMBER_HOST, MEMBER_PORT, MEMBER_STATE, MEMBER_ROLE, MEMBER_VERSION
            FROM performance_schema.replication_group_members
            ORDER BY MEMBER_ROLE ASC, MEMBER_HOST ASC;
        """)
        rows = cur.fetchall()
        cur.close()
        conn.close()

        if not rows:
            print("[THONG BAO] Cum chua khoi dong hoac node nay chua tham gia Group Replication.")
            return []

        online_count = sum(1 for r in rows if r["MEMBER_STATE"] == "ONLINE")
        quorum = (len(rows) // 2) + 1
        print(f"Tong so thanh vien: {len(rows)} | ONLINE: {online_count} | Quorum toi thieu: {quorum}")
        print("-" * 80)
        print(f"{'Member ID':<38} {'Host:Port':<22} {'Vai tro':<10} {'Trang thai':<10}")
        print("-" * 80)
        for r in rows:
            host_port = f"{r['MEMBER_HOST']}:{r['MEMBER_PORT']}"
            print(f"{r['MEMBER_ID']:<38} {host_port:<22} {r['MEMBER_ROLE']:<10} {r['MEMBER_STATE']:<10}")
        print("=" * 80)
        return rows
    except Exception as e:
        print(f"[LOI] Khong the lay thong tin cum: {e}")
        return []


def ensure_replication_user(cur):
    cur.execute("SET SQL_LOG_BIN=0;")
    cur.execute("CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED BY 'Abc@123456';")
    cur.execute(
        "GRANT REPLICATION SLAVE, BACKUP_ADMIN, CLONE_ADMIN, SYSTEM_VARIABLES_ADMIN ON *.* TO 'repl'@'%';"
    )
    cur.execute("FLUSH PRIVILEGES;")
    cur.execute("SET SQL_LOG_BIN=1;")
    try:
        cur.execute("INSTALL PLUGIN clone SONAME 'mysql_clone.dll';")
    except Exception:
        pass
    cur.execute("SET GLOBAL group_replication_recovery_get_public_key=ON;")
    cur.execute(
        "CHANGE REPLICATION SOURCE TO SOURCE_USER='repl', SOURCE_PASSWORD='Abc@123456' "
        "FOR CHANNEL 'group_replication_recovery';"
    )


def bootstrap_node1():
    print("\n" + "-" * 80)
    print("   KHOI SINH CUM GROUP REPLICATION TREN NODE 1 (BOOTSTRAP PRIMARY)")
    print("-" * 80)
    try:
        conn = get_mysql_conn()
        cur = conn.cursor()

        print("[1/3] Kiem tra GTID va plugin group_replication...")
        cur.execute("SELECT @@gtid_mode;")
        gtid_mode = cur.fetchone()[0]
        if gtid_mode != "ON":
            print(f"[LOI] gtid_mode dang la '{gtid_mode}'. Hay chay enable_mysql_group_replication.bat truoc!")
            cur.close()
            conn.close()
            return

        print("[2/3] Cau hinh tai khoan replication 'repl' va kenh recovery...")
        ensure_replication_user(cur)

        print("[3/3] Kich hoat Group Replication Bootstrap tren Node 1...")
        cur.execute("SET GLOBAL group_replication_bootstrap_group=ON;")
        cur.execute("START GROUP_REPLICATION;")
        cur.execute("SET GLOBAL group_replication_bootstrap_group=OFF;")

        print("[OK] Bootstrap thanh cong! Node 1 da tro thanh PRIMARY cua cum.")
        cur.close()
        conn.close()
        time.sleep(2)
        show_mysql_cluster_status()
    except Exception as e:
        print(f"[LOI] Bootstrap that bai: {e}")


def join_multiple_nodes():
    print("\n" + "-" * 80)
    print("   GIA NHAP CAC NODE SECONDARY VAO CUM (HO TRO NHIEU MAY CUNG LUC)")
    print("-" * 80)
    raw = input("Nhap danh sach IP cac node Secondary (VD ZeroTier: 10.179.137.151,10.179.137.152): ").strip()
    ips = parse_ip_list(raw)
    if not ips:
        print("[HUY] Chua nhap IP nao.")
        return

    for node_ip in ips:
        print(f"\n--- Xu ly node {node_ip} ---")
        p3306 = check_tcp_port(node_ip, 3306)
        p33061 = check_tcp_port(node_ip, 33061)
        if not p3306:
            print(f"[LOI] Port 3306 tren {node_ip} chua mo hoac MySQL chua chay. Bo qua node nay.")
            continue
        if not p33061:
            print(f"[CANH BAO] Port 33061 (Paxos) tren {node_ip} chua mo. Kiem tra setup_firewall.bat!")

        try:
            conn = get_mysql_conn(host=node_ip)
            cur = conn.cursor()
            print(f"[1/2] Cau hinh user 'repl' va channel recovery tren {node_ip}...")
            ensure_replication_user(cur)
            print(f"[2/2] Gui lenh START GROUP_REPLICATION tren {node_ip}...")
            cur.execute("START GROUP_REPLICATION;")
            print(f"[OK] Node {node_ip} da gia nhap cum thanh cong!")
            cur.close()
            conn.close()
        except Exception as e:
            print(f"[LOI] Khong the gia nhap node {node_ip}: {e}")

    print("\nDang cho dong bo trang thai cum (3 giay)...")
    time.sleep(3)
    show_mysql_cluster_status()


def test_sync_all_secondaries():
    print("\n" + "-" * 80)
    print("   KIEM THU SAO CHEP GIAO DICH ACID SANG TAT CA CAC NODE SECONDARY")
    print("-" * 80)
    raw = input("Nhap danh sach IP cac node Secondary can kiem tra (VD: 10.179.137.151,10.179.137.152): ").strip()
    secondary_ips = parse_ip_list(raw)
    if not secondary_ips:
        print("[HUY] Chua nhap IP node Secondary nao.")
        return

    txn_code = f"TXN_SYNC_{uuid.uuid4().hex[:10].upper()}"
    print(f"\n[1] Ghi 1 don hang test tren PRIMARY voi ma giao dich: {txn_code}...")
    try:
        conn1 = get_mysql_conn()
        cur1 = conn1.cursor()
        t0 = time.perf_counter()
        cur1.execute(
            "INSERT INTO orders (user_id, total_amount, order_status) VALUES (1, 7490000.00, 'PAID');"
        )
        order_id = cur1.lastrowid
        cur1.execute(
            "INSERT INTO payments (order_id, amount, payment_method, payment_status, transaction_code) "
            "VALUES (%s, 7490000.00, 'MOCK_BANKING', 'SUCCESS', %s);",
            (order_id, txn_code),
        )
        conn1.commit()
        write_ms = (time.perf_counter() - t0) * 1000
        cur1.close()
        conn1.close()
        print(f"    -> Ghi thanh cong vao PRIMARY (Order #{order_id}) trong {write_ms:.2f} ms")
    except Exception as e:
        print(f"[LOI] Ghi vao PRIMARY that bai: {e}")
        return

    print("\n[2] Do do tre nhan ban (Replication Lag) tren tung node Secondary:")
    print("-" * 80)
    for sec_ip in secondary_ips:
        try:
            conn2 = get_mysql_conn(host=sec_ip)
            cur2 = conn2.cursor(dictionary=True)
            poll_start = time.perf_counter()
            found = False
            lag_ms = 0.0
            for _ in range(100):
                cur2.execute(
                    "SELECT payment_id, transaction_code FROM payments WHERE transaction_code = %s",
                    (txn_code,),
                )
                if cur2.fetchone():
                    found = True
                    lag_ms = (time.perf_counter() - poll_start) * 1000
                    break
                time.sleep(0.03)
            cur2.close()
            conn2.close()
            if found:
                print(f"    -> [OK] {sec_ip:<18} | Da nhan Order #{order_id} | Replication Lag = {lag_ms:.2f} ms")
            else:
                print(f"    -> [CHUA NHAN] {sec_ip:<18} | Khong thay giao dich sau 3 giay.")
        except Exception as e:
            print(f"    -> [LOI] {sec_ip:<18} | {e}")
    print("-" * 80)


def check_lan_connectivity():
    print("\n" + "-" * 80)
    print("   KIEM TRA THONG MANG LAN (PORT 3306 & 33061)")
    print("-" * 80)
    raw = input("Nhap danh sach IP cac may can kiem tra (cach nhau boi dau phay): ").strip()
    ips = parse_ip_list(raw)
    for ip in ips:
        p3306 = "OPEN" if check_tcp_port(ip, 3306) else "CLOSED"
        p33061 = "OPEN" if check_tcp_port(ip, 33061) else "CLOSED"
        print(f"  - {ip:<18} | MySQL SQL (3306): {p3306:<6} | Paxos GR (33061): {p33061:<6}")


def main_menu():
    while True:
        print("\n" + "=" * 80)
        print("   CONG CU QUAN LY CUM MYSQL GROUP REPLICATION (2 - 5 MAY LAN)")
        print("=" * 80)
        print("  1. Xem trang thai va danh sach thanh vien trong cum (Paxos)")
        print("  2. Khoi sinh cum tren Node 1 (Bootstrap Primary)")
        print("  3. Gia nhap cac node Secondary vao cum (PC2, PC3, ...)")
        print("  4. Kiem thu sao chep don hang ACID sang tat ca node Secondary")
        print("  5. Kiem tra thong mang LAN (Port 3306 & 33061)")
        print("  0. Thoat")
        print("-" * 80)
        choice = input("Chon thao tac (0 - 5): ").strip()

        if choice == "1":
            show_mysql_cluster_status()
        elif choice == "2":
            bootstrap_node1()
        elif choice == "3":
            join_multiple_nodes()
        elif choice == "4":
            test_sync_all_secondaries()
        elif choice == "5":
            check_lan_connectivity()
        elif choice == "0":
            print("Tam biet!")
            break
        else:
            print("Lua chon khong hop le.")


if __name__ == "__main__":
    main_menu()
