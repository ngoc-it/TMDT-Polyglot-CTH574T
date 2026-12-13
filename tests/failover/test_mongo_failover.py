r"""
KIEM THU CHIU LOI & DO THOI GIAN BAU CU PRIMARY MOI - MONGODB REPLICA SET (rs0)
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33

Ho tro 2 che do:
  1. Graceful StepDown (tu dong gui lenh replSetStepDown de do toc do bau cu Raft)
  2. Hard Crash (nguoi dung chu dong tat dich vu MongoDB hoac ngat mang tren Primary)

Cach dung:
  .\.venv\Scripts\python.exe tests/failover/test_mongo_failover.py --nodes 10.179.137.150,10.179.137.154,10.179.137.155 --mode stepdown
"""
import argparse
import csv
import os
import time
import uuid
from datetime import datetime, timezone
from pymongo import MongoClient

RESULTS_CSV = os.path.join(os.path.dirname(__file__), "failover_results.csv")


def get_mongo_primary(nodes):
    for ip in nodes:
        try:
            client = MongoClient(f"mongodb://{ip}:27017/?directConnection=true", serverSelectionTimeoutMS=1500)
            st = client.admin.command("replSetGetStatus")
            members = st.get("members", [])
            client.close()
            for m in members:
                if m.get("stateStr") == "PRIMARY" and m.get("health") == 1:
                    return m.get("name"), members
        except Exception:
            continue
    return None, []


def is_mongo_alive(host_port: str) -> bool:
    try:
        client = MongoClient(f"mongodb://{host_port}/?directConnection=true", serverSelectionTimeoutMS=800)
        client.admin.command("ping")
        client.close()
        return True
    except Exception:
        return False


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


def run_mongo_failover_test(nodes, mode: str):
    print("=" * 78)
    print("   KIEM THU FAILOVER & QUORUM - MONGODB REPLICA SET (rs0)")
    print("=" * 78)
    print(f"Danh sach nodes: {', '.join(nodes)} | Che do: {mode.upper()}")

    if len(nodes) < 3:
        print("[CANH BAO CAP/QUORUM] MongoDB Replica Set can toi thieu 3 node de tu bau Primary khi 1 node sap!")

    old_primary, members = get_mongo_primary(nodes)
    if not old_primary:
        print("[LOI] Khong tim thay Primary nao trong Replica Set rs0.")
        return

    print(f"\n[BUOC 1] Trang thai ban dau ({len(members)} thanh vien):")
    for m in members:
        print(f"  - {m.get('name'):<22} | {m.get('stateStr'):<12} | health={m.get('health')}")

    # Ghi document kiem chung truoc su co
    pre_id = f"FO_PRE_{uuid.uuid4().hex[:8].upper()}"
    print(f"\n[BUOC 2] Ghi ban ghi kiem chung truoc su co ({pre_id}) vao Primary ({old_primary})...")
    c_old = MongoClient(f"mongodb://{old_primary}/?directConnection=true", serverSelectionTimeoutMS=3000)
    c_old.ecommerce_nosql.product_reviews.insert_one({
        "_id": pre_id,
        "product_id": 101,
        "user_name": "Failover Verifier",
        "rating": 5,
        "title": "Pre-Failover Marker",
        "comment": "Kiem chung tinh toan ven du lieu truoc su co failover",
        "images": [],
        "created_at": datetime.now(timezone.utc),
    })

    old_ip = old_primary.split(":")[0]
    remaining_nodes = [ip for ip in nodes if ip != old_ip]
    if not remaining_nodes:
        print("[LOI] Can it nhat 2 node de kiem thu failover.")
        c_old.close()
        return

    # Kich hoat su co theo che do
    if mode == "stepdown":
        print(f"\n[BUOC 3] Gui lenh replSetStepDown(30) len Primary ({old_primary}) va bat dau bam gio...")
        t_start = time.perf_counter()
        try:
            c_old.admin.command("replSetStepDown", 30)
        except Exception:
            # Connection thuong bi dong ngay khi Primary step down - day la hanh vi binh thuong
            pass
        c_old.close()
    else:
        c_old.close()
        print("\n" + "-" * 78)
        print(f"[BUOC 3] HANH DONG: Hay TAT dich vu MongoDB (hoac ngat Wi-Fi) tren Primary ({old_primary})!")
        print("Script dang theo doi lien tuc (chu ky 200ms) va se tu dong bam gio khi Primary mat ket noi...")
        print("-" * 78)
        while is_mongo_alive(old_primary):
            time.sleep(0.2)
        t_start = time.perf_counter()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] PHAT HIEN Primary cu ({old_primary}) MAT KET NOI! Bat dau bam gio bau cu...")

    # Cho cum bau Primary moi
    new_primary = None
    max_wait_sec = 45.0
    while (time.perf_counter() - t_start) < max_wait_sec:
        cand, _ = get_mongo_primary(remaining_nodes)
        if cand and cand != old_primary:
            new_primary = cand
            break
        time.sleep(0.2)

    failover_ms = (time.perf_counter() - t_start) * 1000
    if not new_primary:
        print(f"[THAT BAI] Sau {max_wait_sec:.0f}s chua bau duoc Primary moi (Kiem tra lai Quorum >= 3 node).")
        return

    print(f"[{datetime.now().strftime('%H:%M:%S')}] BAU CU THANH CONG! Primary moi la: {new_primary}")
    print(f"  -> Thoi gian chuyen doi (Failover Duration): {failover_ms:.2f} ms ({failover_ms / 1000:.2f} giay)")

    # Kiem chung toan ven du lieu & ghi sau su co
    print(f"\n[BUOC 4] Kiem tra toan ven du lieu va kha nang ghi tren Primary moi ({new_primary})...")
    c_new = MongoClient(f"mongodb://{new_primary}/?directConnection=true", serverSelectionTimeoutMS=3000)
    zero_data_loss = c_new.ecommerce_nosql.product_reviews.find_one({"_id": pre_id}) is not None
    print(f"  -> Du lieu truoc su co ({pre_id}) con nguyen ven?: {'CO (RPO = 0)' if zero_data_loss else 'KHONG'}")

    post_write_ok = False
    post_id = f"FO_POST_{uuid.uuid4().hex[:8].upper()}"
    try:
        c_new.ecommerce_nosql.product_reviews.insert_one({
            "_id": post_id,
            "product_id": 101,
            "user_name": "Failover Verifier",
            "rating": 5,
            "title": "Post-Failover Write Test",
            "comment": "Kiem chung kha nang ghi tren Primary moi sau failover",
            "images": [],
            "created_at": datetime.now(timezone.utc),
        })
        post_write_ok = True
        print(f"  -> Ghi ban ghi moi tren Primary moi thanh cong: {post_id}")
    except Exception as e:
        print(f"  -> [LOI] Khong the ghi tren Primary moi: {e}")
    c_new.close()

    append_csv({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cluster_type": f"MongoDB_ReplicaSet_{mode}",
        "total_nodes": len(nodes),
        "old_primary": old_primary,
        "new_primary": new_primary,
        "failover_duration_ms": round(failover_ms, 2),
        "zero_data_loss": zero_data_loss,
        "post_failover_write_ok": post_write_ok,
        "notes": f"Pre={pre_id}, Post={post_id}",
    })
    print("\n" + "=" * 78)
    print(f"[HOAN TAT] Da luu ket qua thuc nghiem vao: {RESULTS_CSV}")
    print("=" * 78)


def main():
    parser = argparse.ArgumentParser(description="Do thoi gian Failover MongoDB Replica Set")
    parser.add_argument("--nodes", type=str, help="Danh sach IP cac node MongoDB, cach nhau boi dau phay")
    parser.add_argument("--mode", choices=["stepdown", "crash"], default="stepdown", help="Che do test: stepdown hoac crash")
    args = parser.parse_args()

    raw_nodes = args.nodes
    if not raw_nodes:
        raw_nodes = input("Nhap danh sach IP cac node MongoDB (VD: 10.179.137.150,10.179.137.154,10.179.137.155): ").strip()

    nodes = [ip.strip() for ip in raw_nodes.split(",") if ip.strip()]
    if not nodes:
        print("[LOI] Chua cung cap danh sach IP node.")
        return

    run_mongo_failover_test(nodes, args.mode)


if __name__ == "__main__":
    main()
