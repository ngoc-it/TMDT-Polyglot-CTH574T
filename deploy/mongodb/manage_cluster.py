"""
CHUONG TRINH QUAN LY CUM MONGODB REPLICA SET (TU 2 DEN 7 NODES)
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33
Tac gia: Truong nhom (PC1)
"""
import sys
import time
import socket
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, OperationFailure

LOCAL_URI = "mongodb://127.0.0.1:27017/?directConnection=true"

def get_client():
    return MongoClient(LOCAL_URI, serverSelectionTimeoutMS=3000)

def check_tcp_port(ip, port=27017, timeout=2.0):
    """Kiem tra xem port 27017 tren may do co dang mo khong"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except Exception:
        return False

def show_cluster_status():
    print("\n" + "=" * 70)
    print("   TRANG THAI HIEN TAI CUA CUM MONGODB (rs0)")
    print("=" * 70)
    try:
        client = get_client()
        status = client.admin.command("replSetGetStatus")
        print(f"Ten Cum: {status.get('set')} | Tong so Node: {len(status.get('members', []))}")
        print("-" * 70)
        print(f"{'Node ID':<8} {'Dia chi Host (IP:Port)':<24} {'Vai tro':<14} {'Suc khoe':<10} {'Uptime':<8}")
        print("-" * 70)
        for m in status.get("members", []):
            health = "ALIVE" if m.get("health") == 1 else "DEAD"
            uptime_str = f"{m.get('uptime', 0)}s"
            print(f"[{m.get('_id')}]     {m.get('name'):<24} {m.get('stateStr'):<14} {health:<10} {uptime_str:<8}")
        print("=" * 70)
    except Exception as e:
        print(f"[LOI] Khong the lay trang thai cum: {e}")

def add_new_node():
    print("\n" + "-" * 70)
    print("   THEM MOT MAY MOI VAO CUM REPLICA SET")
    print("-" * 70)
    new_ip = input("Nhap dia chi IP cua may moi can them (VD IP ZeroTier: 10.179.137.xxx): ").strip()
    if not new_ip:
        print("[HUY] Khong co IP duoc nhap.")
        return

    print(f"\n[1] Dang kiem tra ket noi TCP toi {new_ip}:27017...")
    if not check_tcp_port(new_ip, 27017):
        print(f"[CANH BAO] Khong the ket noi toi {new_ip}:27017!")
        print("Vui long dam bao may do da:")
        print("  1. Chay file setup_firewall.bat (Run as admin)")
        print("  2. Chay file enable_mongo_replica_set.bat (Run as admin)")
        cont = input("Ban co muon tiep tuc them khong? (y/N): ").strip().lower()
        if cont != "y":
            return

    try:
        client = get_client()
        admin_db = client.admin
        cfg = admin_db.command("replSetGetConfig")["config"]

        members = cfg.get("members", [])
        existing_hosts = [m.get("host") for m in members]
        target_host = f"{new_ip}:27017"

        if target_host in existing_hosts:
            print(f"[THONG BAO] May {target_host} da ton tai trong cum tu truoc!")
            return

        next_id = max([m.get("_id") for m in members]) + 1
        cfg["members"].append({
            "_id": next_id,
            "host": target_host,
            "priority": 1
        })
        cfg["version"] = int(cfg.get("version", 1)) + 1

        print(f"\n[2] Dang gui lenh replSetReconfig (v{cfg['version']}) them Node [{next_id}] ({target_host})...")
        admin_db.command("replSetReconfig", cfg)
        print(f"[THANH CONG] Da them {target_host} vao cum!")
        print("Dang doi dong bo Oplog ban dau (3 giay)...")
        time.sleep(3)
        show_cluster_status()
    except Exception as e:
        print(f"[LOI] Khong the them node vao cum: {e}")

def remove_node():
    print("\n" + "-" * 70)
    print("   XOA MOT MAY RA KHOI CUM")
    print("-" * 70)
    show_cluster_status()
    node_id_str = input("Nhap ID cua Node can xoa (khong duoc xoa Node 0 - Primary): ").strip()
    try:
        node_id = int(node_id_str)
        if node_id == 0:
            print("[LOI] Khong the xoa Node 0 khoi cum!")
            return
    except ValueError:
        print("[LOI] ID khong hop le.")
        return

    try:
        client = get_client()
        admin_db = client.admin
        cfg = admin_db.command("replSetGetConfig")["config"]
        cfg["members"] = [m for m in cfg.get("members", []) if m.get("_id") != node_id]
        cfg["version"] = int(cfg.get("version", 1)) + 1

        admin_db.command("replSetReconfig", cfg)
        print(f"[THANH CONG] Da xoa Node [{node_id}] ra khoi cum!")
        show_cluster_status()
    except Exception as e:
        print(f"[LOI] Khong the xoa node: {e}")

def reset_primary_ip():
    print("\n" + "-" * 70)
    print("   RESET CUM VE 1 NODE PRIMARY THEO IP MOI (ZEROTIER / WI-FI MOI)")
    print("-" * 70)
    new_ip = input("Nhap IP moi cua may nay (VD IP ZeroTier 10.179.137.150): ").strip()
    if not new_ip:
        print("[HUY] Chua nhap IP.")
        return
    try:
        client = get_client()
        admin_db = client.admin
        old_doc = client.local.system.replset.find_one()
        new_ver = int(old_doc.get("version", 1)) + 1 if old_doc else 1
        new_cfg = {
            "_id": "rs0",
            "version": new_ver,
            "members": [
                {"_id": 0, "host": f"{new_ip}:27017", "priority": 2}
            ]
        }
        admin_db.command("replSetReconfig", new_cfg, force=True)
        print(f"[THANH CONG] Da cap nhat Node 0 thanh {new_ip}:27017. Dang doi bau PRIMARY (3 giay)...")
        time.sleep(3)
        show_cluster_status()
    except Exception as e:
        print(f"[LOI] Khong the reset IP Primary: {e}")

def test_replication_all():
    print("\n" + "-" * 70)
    print("   KIEM THU DONG BO DU LIEU SANG TOAN BO CAC NODE SECONDARY")
    print("-" * 70)
    try:
        client = get_client()
        status = client.admin.command("replSetGetStatus")
        members = status.get("members", [])
        
        test_id = f"BROADCAST_{int(time.time())}"
        test_doc = {
            "_id": test_id,
            "title": "Kiem thu sao chep da may (Multi-node Replication)",
            "comment": f"Ban ghi kiem thu broadcast luc {time.ctime()}",
            "created_at": time.time()
        }

        print(f"[1] Dang ghi 1 ban ghi moi vao PRIMARY (Node 0)...")
        start = time.perf_counter()
        client.ecommerce_nosql.product_reviews.insert_one(test_doc)
        print(f"    -> Ghi vao Primary thanh cong trong {(time.perf_counter() - start)*1000:.2f} ms")

        print(f"\n[2] Dang kiem tra su hien dien cua du lieu tren tung node Secondary:")
        for m in members:
            host = m.get("name")
            if m.get("stateStr") == "PRIMARY":
                continue
            
            node_ip = host.split(":")[0]
            poll_start = time.perf_counter()
            found = False
            try:
                sec_client = MongoClient(f"mongodb://{host}/?directConnection=true", serverSelectionTimeoutMS=2000)
                doc = sec_client.ecommerce_nosql.product_reviews.find_one({"_id": test_id})
                if doc:
                    lag = (time.perf_counter() - poll_start) * 1000
                    print(f"    -> [OK] Node [{m.get('_id')}] ({host}): Da nhan du lieu! Replication Lag = {lag:.2f} ms")
                else:
                    print(f"    -> [CHUA NHAN] Node [{m.get('_id')}] ({host}): Chua thay du lieu!")
            except Exception as conn_err:
                print(f"    -> [LOI KET NOI] Node [{m.get('_id')}] ({host}): {conn_err}")
    except Exception as e:
        print(f"[LOI] Kiem thu that bai: {e}")

def main_menu():
    while True:
        print("\n" + "=" * 70)
        print("   CONG CU QUAN LY CUM MONGODB REPLICA SET (rs0)")
        print("   Ho tro mo rong tu 2 den 7 May tinh LAN")
        print("=" * 70)
        print("  1. Xem trang thai va danh sach tat ca cac may trong cum")
        print("  2. Them mot may moi vao cum (Ket noi them ban trong nhom)")
        print("  3. Kiem thu sao chep du lieu sang tat ca cac may (Do Replication Lag)")
        print("  4. Xoa mot may ra khoi cum")
        print("  5. Cap nhat IP Primary moi (khi doi Wi-Fi / dung ZeroTier)")
        print("  0. Thoat")
        print("-" * 70)
        choice = input("Chon thao tac (0 - 5): ").strip()

        if choice == "1":
            show_cluster_status()
        elif choice == "2":
            add_new_node()
        elif choice == "3":
            test_replication_all()
        elif choice == "4":
            remove_node()
        elif choice == "5":
            reset_primary_ip()
        elif choice == "0":
            print("Tam biet!")
            break
        else:
            print("Lua chon khong hop le.")

if __name__ == "__main__":
    main_menu()
