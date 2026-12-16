r"""
BO KIEM THU TOAN DIEN 18 TEST CASES (CRUD + AUTH + ACID + OUTBOX + POLYGLOT + ADMIN)
He thong: IBookStore Polyglot (ASP.NET Core 8 + MySQL 8.0 GR + MongoDB 9.0 rs0)

Cach chay:
  .\.venv\Scripts\python.exe tests/integration/test_full_crud_suite.py
Script tu dong khoi dong tam BookStore.exe (neu chua chay), chay 18 test case,
xac thuc truc tiep trong MySQL & MongoDB, don sach du lieu test, va xuat ket qua CSV.
"""
import csv
import io
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

import mysql.connector
import requests
from pymongo import MongoClient

BASE_URL = "http://127.0.0.1:5000"
MYSQL_CFG = dict(host="127.0.0.1", port=3306, user="root", password=r"Abc@123456", database="ecommerce_db")
MONGO_URI = "mongodb://127.0.0.1:27017/?directConnection=true&readPreference=secondaryPreferred"
RESULTS_CSV = os.path.join(os.path.dirname(__file__), "test_cases_results.csv")

# 1x1 valid PNG bytes for real upload test
PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
)


def mysql_query(sql, params=None, fetch="all", commit=False):
    conn = mysql.connector.connect(**MYSQL_CFG, connection_timeout=5)
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    res = None
    if not commit:
        res = cur.fetchone() if fetch == "one" else cur.fetchall()
    else:
        conn.commit()
        res = cur.rowcount
    cur.close()
    conn.close()
    return res


def extract_antiforgery(html: str) -> str:
    m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
    return m.group(1) if m else ""


def login_session(username: str, password: str) -> requests.Session:
    s = requests.Session()
    r_get = s.get(f"{BASE_URL}/Account/Login", timeout=5)
    token = extract_antiforgery(r_get.text)
    data = {"UserName": username, "Password": password}
    if token:
        data["__RequestVerificationToken"] = token
    s.post(f"{BASE_URL}/Account/Login", data=data, allow_redirects=True, timeout=5)
    return s


def ensure_server():
    try:
        r = requests.get(f"{BASE_URL}/api/health", timeout=2)
        if r.status_code == 200:
            return None
    except Exception:
        pass
    exe = r"d:\Cao học K33\CSDL nâng cao\Đồ án\TMDT\IBookStore\BookStore\bin\Debug\net8.0\BookStore.exe"
    cwd = r"d:\Cao học K33\CSDL nâng cao\Đồ án\TMDT\IBookStore\BookStore"
    proc = subprocess.Popen([exe], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(30):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=2)
            if r.status_code == 200:
                return proc
        except Exception:
            time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("Khong khoi dong duoc BookStore.exe tren cong 5000")


class TestRunner:
    def __init__(self):
        self.rows = []
        self.passed = 0
        self.failed = 0

    def run(self, tc_id, module, name, fn):
        t0 = time.perf_counter()
        try:
            detail = fn()
            ms = round((time.perf_counter() - t0) * 1000, 1)
            self.passed += 1
            print(f"[PASS] {tc_id} | {module:<12} | {name} ({ms} ms) -> {detail}", flush=True)
            self.rows.append({
                "tc_id": tc_id, "module": module, "test_case": name,
                "status": "PASS", "duration_ms": ms, "detail": detail,
                "timestamp_utc": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            ms = round((time.perf_counter() - t0) * 1000, 1)
            self.failed += 1
            print(f"[FAIL] {tc_id} | {module:<12} | {name} ({ms} ms) -> {e}", flush=True)
            self.rows.append({
                "tc_id": tc_id, "module": module, "test_case": name,
                "status": "FAIL", "duration_ms": ms, "detail": str(e),
                "timestamp_utc": datetime.now(timezone.utc).isoformat()
            })

    def save_csv(self):
        with open(RESULTS_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["tc_id", "module", "test_case", "status", "duration_ms", "detail", "timestamp_utc"]
            )
            writer.writeheader()
            writer.writerows(self.rows)


def main():
    proc = ensure_server()
    runner = TestRunner()
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=4000)
    mongo_db = mongo_client["ecommerce_nosql"]

    try:
        # ---------------- NHOM 1: HA TANG CUM & API POLYGLOT ----------------
        def tc01():
            r = requests.get(f"{BASE_URL}/api/health", timeout=5)
            assert r.status_code == 200
            d = r.json()
            assert d["success"] and "UP" in d["status"]["mysql"] and "UP" in d["status"]["mongodb"]
            return f"MySQL={d['status']['mysql']} | Mongo={d['status']['mongodb']}"

        def tc02():
            r = requests.get(f"{BASE_URL}/api/admin/cluster-nodes", timeout=10)
            assert r.status_code == 200
            d = r.json()
            assert d["success"] and len(d["nodes"]) == 5
            return f"5 nodes returned, {d['summary']['nodes_online']}/5 ONLINE ({d['probe_time_ms']} ms)"

        def tc03():
            r = requests.get(f"{BASE_URL}/api/admin/dashboard", timeout=5)
            assert r.status_code == 200
            d = r.json()["data"]
            assert d["mysql"]["total_books"] >= 1 and d["mongodb"]["status"] == "ONLINE"
            return f"Books={d['mysql']['total_books']}, Reviews={d['mongodb']['total_reviews']}, {d['query_time_ms']} ms"

        runner.run("TC-01", "Cluster_API", "Health API (MySQL GR + MongoDB rs0)", tc01)
        runner.run("TC-02", "Cluster_API", "Giam sat Cum 5 May (/api/admin/cluster-nodes)", tc02)
        runner.run("TC-03", "Cluster_API", "Thong ke da mo hinh (/api/admin/dashboard)", tc03)

        # ---------------- NHOM 2: KHACH HANG & REVIEW + UPLOAD ANH ----------------
        def tc04():
            r1 = requests.get(f"{BASE_URL}/", timeout=5)
            r2 = requests.get(f"{BASE_URL}/Home/Search", params={"keyword": "SQL"}, timeout=5)
            assert r1.status_code == 200 and r2.status_code == 200
            return f"Home=200 ({len(r1.text)}B), Search=200"

        def tc05():
            r = requests.get(f"{BASE_URL}/Home/Detail/1", timeout=5)
            assert r.status_code == 200 and "Đánh giá" in r.text
            return f"Detail/1=200 (MySQL Book + MongoDB Reviews)"

        def tc06():
            marker = f"AUTO_TEST_REVIEW_{int(time.time())}"
            files = [("imageFiles", ("test_review.png", io.BytesIO(PNG_1X1), "image/png"))]
            data = {"bookId": "1", "rating": "5", "comment": marker, "userName": "AutoTester"}
            r = requests.post(f"{BASE_URL}/Home/AddReview", data=data, files=files, allow_redirects=True, timeout=5)
            assert r.status_code == 200
            doc = mongo_db["book_reviews"].find_one({"Comment": marker})
            assert doc is not None, "Khong tim thay review trong MongoDB"
            assert doc.get("Images") and len(doc["Images"]) == 1, "Khong luu duoc anh upload"
            img_rel = doc["Images"][0].lstrip("/")
            img_path = os.path.join(r"d:\Cao học K33\CSDL nâng cao\Đồ án\TMDT\IBookStore\BookStore\wwwroot", img_rel.replace("/", os.sep))
            assert os.path.exists(img_path), f"Khong thay file anh tren dia: {img_path}"
            # Cleanup
            mongo_db["book_reviews"].delete_one({"_id": doc["_id"]})
            os.remove(img_path)
            return f"Saved _id={doc['_id']} + PNG uploaded & cleaned"

        runner.run("TC-04", "Storefront", "Trang chu & Tim kiem sach", tc04)
        runner.run("TC-05", "Storefront", "Chi tiet sach da mo hinh (MySQL + MongoDB)", tc05)
        runner.run("TC-06", "MongoDB_UGC", "Gui danh gia + Upload anh PNG that vao MongoDB", tc06)

        # ---------------- NHOM 3: XAC THUC & PHAN QUYEN ----------------
        def tc07():
            s_bad = login_session("nguyenvana", "wrong_pass_999")
            r_bad = s_bad.get(f"{BASE_URL}/Account/Infomation", allow_redirects=False, timeout=5)
            assert r_bad.status_code in (301, 302), "Sai mat khau van cho vao!"
            s_ok = login_session("nguyenvana", "123")
            r_ok = s_ok.get(f"{BASE_URL}/Account/Infomation", allow_redirects=False, timeout=5)
            assert r_ok.status_code == 200
            return "Wrong password blocked; valid User login=200"

        def tc08():
            s_user = login_session("nguyenvana", "123")
            r = s_user.get(f"{BASE_URL}/Admin/ClusterMonitor", allow_redirects=False, timeout=5)
            assert r.status_code in (302, 403)
            return f"User blocked from Admin (HTTP {r.status_code})"

        admin_session = login_session("admin", "123")

        def tc09():
            r1 = admin_session.get(f"{BASE_URL}/Admin/Dashboard", timeout=5)
            r2 = admin_session.get(f"{BASE_URL}/Admin/ClusterMonitor", timeout=5)
            assert r1.status_code == 200 and r2.status_code == 200
            assert "cluster-nodes" in r2.text and "nodesGrid" in r2.text
            return "Admin Dashboard=200, ClusterMonitor=200"

        runner.run("TC-07", "Auth", "Dang nhap sai bi chan & Dang nhap User thanh cong", tc07)
        runner.run("TC-08", "Security", "Phan quyen: User thuong bi chan vao trang Admin", tc08)
        runner.run("TC-09", "Auth_Admin", "Dang nhap Admin & mo Dashboard + ClusterMonitor", tc09)

        # ---------------- NHOM 4: GIO HANG & DAT HANG ACID + OUTBOX ----------------
        user_session = login_session("nguyenvana", "123")

        def tc10():
            # Clean user cart first
            mysql_query("DELETE FROM Carts WHERE UserId = 2", commit=True)
            r_add = user_session.get(f"{BASE_URL}/Cart/AddToCart", params={"bookId": 1, "quantity": 1}, timeout=5)
            assert r_add.status_code == 200
            cart = mysql_query("SELECT Id, Quantity FROM Carts WHERE UserId = 2 AND BookId = 1 LIMIT 1", fetch="one")
            assert cart is not None and cart["Quantity"] == 1
            r_chg = user_session.put(f"{BASE_URL}/Cart/ChangeQuantity", params={"id": cart["Id"], "quantity": 2}, timeout=5)
            assert r_chg.status_code == 200
            cart2 = mysql_query("SELECT Quantity FROM Carts WHERE Id = %s", (cart["Id"],), fetch="one")
            assert cart2["Quantity"] == 2
            r_del = user_session.delete(f"{BASE_URL}/Cart/RemoveBook", params={"id": cart["Id"]}, timeout=5)
            assert r_del.status_code == 200
            cart3 = mysql_query("SELECT Id FROM Carts WHERE Id = %s", (cart["Id"],), fetch="one")
            assert cart3 is None
            return "Add(1) -> Update(2) -> Delete(0) verified in MySQL Carts"

        created_order_id = None
        orig_book = mysql_query("SELECT Quantity, SoldQuantity FROM Books WHERE Id = 1", fetch="one")

        def tc11():
            nonlocal created_order_id
            mysql_query("DELETE FROM Carts WHERE UserId = 2", commit=True)
            user_session.get(f"{BASE_URL}/Cart/AddToCart", params={"bookId": 1, "quantity": 1}, timeout=5)
            r_get = user_session.get(f"{BASE_URL}/Cart/ConfirmOrder", params={"deliveryId": 1}, timeout=5)
            assert r_get.status_code == 200
            token = extract_antiforgery(r_get.text)
            payload = {
                "OrderCode": f"AUTO_{int(time.time())}",
                "DeliveryId": "1",
                "PaymentType": "1",
                "CustomerName": "Auto Test ACID",
                "PhoneNumber": "0909123456",
                "CustomerAddress": "Can Tho",
                "OrderNote": "Full CRUD Test",
                "Discount": "0",
                "ShipCost": "25000",
                "TotalMoney": "250000",
            }
            if token:
                payload["__RequestVerificationToken"] = token
            r_post = user_session.post(f"{BASE_URL}/Cart/ConfirmOrder", data=payload, allow_redirects=True, timeout=10)
            assert r_post.status_code == 200
            order = mysql_query("SELECT Id, OrderCode, Status FROM Orders WHERE CustomerName = 'Auto Test ACID' ORDER BY Id DESC LIMIT 1", fetch="one")
            assert order is not None, "Khong tao duoc Order trong MySQL"
            created_order_id = order["Id"]
            pay = mysql_query("SELECT PaymentStatus, TransactionCode FROM Payments WHERE OrderId = %s", (created_order_id,), fetch="one")
            assert pay is not None and pay["PaymentStatus"] == "SUCCESS"
            book_after = mysql_query("SELECT Quantity, SoldQuantity FROM Books WHERE Id = 1", fetch="one")
            assert book_after["Quantity"] == orig_book["Quantity"] - 1
            # Trigger Outbox sync
            r_sync = requests.post(f"{BASE_URL}/api/admin/outbox/sync-now", timeout=5)
            assert r_sync.status_code == 200
            outbox = mysql_query("SELECT Status FROM OutboxEvents WHERE AggregateId = %s ORDER BY EventId DESC LIMIT 1", (str(created_order_id),), fetch="one")
            assert outbox is not None and outbox["Status"] == "PROCESSED"
            cv = mongo_db["book_catalog_view"].find_one({"_id": 1})
            assert cv is not None
            return f"Order #{created_order_id} + Payment SUCCESS + Stock-1 + Outbox PROCESSED -> Mongo"

        def tc12():
            assert created_order_id is not None
            r1 = admin_session.put(f"{BASE_URL}/Cart/UpdateOrderStatus", params={"orderId": created_order_id, "status": 2}, timeout=5)
            assert r1.status_code == 200
            o1 = mysql_query("SELECT Status FROM Orders WHERE Id = %s", (created_order_id,), fetch="one")
            assert o1["Status"] == 2
            r2 = admin_session.put(f"{BASE_URL}/Cart/UpdateOrderStatus", params={"orderId": created_order_id, "status": 3}, timeout=5)
            assert r2.status_code == 200
            o2 = mysql_query("SELECT Status FROM Orders WHERE Id = %s", (created_order_id,), fetch="one")
            assert o2["Status"] == 3
            # Cleanup test order & restore stock
            mysql_query("DELETE FROM OutboxEvents WHERE AggregateId = %s", (str(created_order_id),), commit=True)
            mysql_query("DELETE FROM Payments WHERE OrderId = %s", (created_order_id,), commit=True)
            mysql_query("DELETE FROM OrderDetails WHERE OrderId = %s", (created_order_id,), commit=True)
            mysql_query("DELETE FROM Orders WHERE Id = %s", (created_order_id,), commit=True)
            mysql_query("UPDATE Books SET Quantity = %s, SoldQuantity = %s WHERE Id = 1", (orig_book["Quantity"], orig_book["SoldQuantity"]), commit=True)
            return f"Order #{created_order_id}: Status 1 -> 2 -> 3 verified & cleaned"

        runner.run("TC-10", "Cart_CRUD", "Gio hang: Them -> Sua so luong -> Xoa sach", tc10)
        runner.run("TC-11", "ACID_Outbox", "Dat hang ACID + Payment + Tru kho + Outbox -> MongoDB", tc11)
        runner.run("TC-12", "Order_Flow", "Cap nhat trang thai don hang (Cho -> Dang giao -> Hoan tat)", tc12)

        # ---------------- NHOM 5: ADMIN CRUD (THEM / SUA / XOA) ----------------
        def tc13():
            mysql_query("DELETE FROM Categories WHERE CategoryCode = 9991", commit=True)
            # Create (with empty description & string code to test JSON binding!)
            r_ins = admin_session.post(
                f"{BASE_URL}/Admin/InsertCategory",
                json={"CategoryCode": "9991", "CategoryName": "DM Test Auto", "Description": "", "IsActive": True},
                timeout=5,
            )
            assert r_ins.status_code == 200 and r_ins.json()["status"] == "Success", r_ins.text
            cat = mysql_query("SELECT Id, CategoryName FROM Categories WHERE CategoryCode = 9991", fetch="one")
            assert cat is not None
            # Update
            r_upd = admin_session.put(
                f"{BASE_URL}/Admin/UpdateCategory",
                json={"Id": cat["Id"], "CategoryCode": "9991", "CategoryName": "DM Test Updated", "Description": "Mo ta moi", "IsActive": True},
                timeout=5,
            )
            assert r_upd.status_code == 200 and r_upd.json()["status"] == "Success", r_upd.text
            cat2 = mysql_query("SELECT CategoryName FROM Categories WHERE Id = %s", (cat["Id"],), fetch="one")
            assert cat2["CategoryName"] == "DM Test Updated"
            # Delete
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteCategory", params={"id": cat["Id"]}, timeout=5)
            assert r_del.status_code == 200 and r_del.json()["status"] == "Success", r_del.text
            assert mysql_query("SELECT Id FROM Categories WHERE Id = %s", (cat["Id"],), fetch="one") is None
            return f"Category Id={cat['Id']}: INSERT -> UPDATE -> DELETE OK"

        def tc14():
            mysql_query("DELETE FROM Vouchers WHERE VoucherCode = 'AUTOTEST99'", commit=True)
            r_ins = admin_session.post(
                f"{BASE_URL}/Admin/InsertVoucher",
                json={"VoucherCode": "AUTOTEST99", "VoucherName": "Giam test", "Quantity": "10", "UsedNumber": "0", "Discount": "15000", "MinAmount": "100000", "IsActive": True},
                timeout=5,
            )
            assert r_ins.status_code == 200 and r_ins.json()["status"] == "Success", r_ins.text
            v = mysql_query("SELECT Id FROM Vouchers WHERE VoucherCode = 'AUTOTEST99'", fetch="one")
            assert v is not None
            r_upd = admin_session.put(
                f"{BASE_URL}/Admin/UpdateVoucher",
                json={"Id": v["Id"], "VoucherCode": "AUTOTEST99", "VoucherName": "Giam test sua", "Quantity": "20", "UsedNumber": "0", "Discount": "25000", "MinAmount": "100000", "IsActive": True},
                timeout=5,
            )
            assert r_upd.status_code == 200 and r_upd.json()["status"] == "Success", r_upd.text
            v2 = mysql_query("SELECT Discount FROM Vouchers WHERE Id = %s", (v["Id"],), fetch="one")
            assert v2["Discount"] == 25000
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteVoucher", params={"id": v["Id"]}, timeout=5)
            assert r_del.status_code == 200 and r_del.json()["status"] == "Success", r_del.text
            assert mysql_query("SELECT Id FROM Vouchers WHERE Id = %s", (v["Id"],), fetch="one") is None
            return f"Voucher Id={v['Id']}: INSERT -> UPDATE -> DELETE OK"

        def tc15():
            mysql_query("DELETE FROM Deliveries WHERE DeliveryCode = 999", commit=True)
            r_ins = admin_session.post(
                f"{BASE_URL}/Admin/InsertDelivery",
                json={"DeliveryCode": "999", "DeliveryName": "Giao Test Auto", "Cost": "25000", "IsActive": True},
                timeout=5,
            )
            assert r_ins.status_code == 200 and r_ins.json()["status"] == "Success", r_ins.text
            dv = mysql_query("SELECT Id FROM Deliveries WHERE DeliveryCode = 999", fetch="one")
            assert dv is not None
            r_upd = admin_session.put(
                f"{BASE_URL}/Admin/UpdateDelivery",
                json={"Id": dv["Id"], "DeliveryCode": "999", "DeliveryName": "Giao Test Sua", "Cost": "35000", "IsActive": True},
                timeout=5,
            )
            assert r_upd.status_code == 200 and r_upd.json()["status"] == "Success", r_upd.text
            dv2 = mysql_query("SELECT Cost FROM Deliveries WHERE Id = %s", (dv["Id"],), fetch="one")
            assert dv2["Cost"] == 35000
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteDelivery", params={"id": dv["Id"]}, timeout=5)
            assert r_del.status_code == 200 and r_del.json()["status"] == "Success", r_del.text
            assert mysql_query("SELECT Id FROM Deliveries WHERE Id = %s", (dv["Id"],), fetch="one") is None
            return f"Delivery Id={dv['Id']}: INSERT -> UPDATE -> DELETE OK"

        def tc16():
            mysql_query("DELETE FROM Books WHERE BookId = 'TESTBK999'", commit=True)
            r_form = admin_session.get(f"{BASE_URL}/Admin/BookDetail", timeout=5)
            assert r_form.status_code == 200
            token = extract_antiforgery(r_form.text)
            form_add = {
                "Id": "0",
                "BookId": "TESTBK999",
                "BookName": "Sach Kiem Thu Tu Dong",
                "Author": "Auto QA",
                "Publisher": "NXB CTU",
                "CategoryId": "1",
                "CategoryName": "Cong nghe",
                "Price": "150000",
                "PriceDiscount": "120000",
                "Quantity": "10",
                "BookImage": "1797144920_book1.jpg",
                "InfoImage": "1797144920_book1.jpg",
                "Description": "Mo ta sach test",
                "IsActive": "true",
            }
            if token:
                form_add["__RequestVerificationToken"] = token
            r_add = admin_session.post(f"{BASE_URL}/Admin/BookDetail", data=form_add, allow_redirects=True, timeout=5)
            assert r_add.status_code == 200
            bk = mysql_query("SELECT Id, Price FROM Books WHERE BookId = 'TESTBK999'", fetch="one")
            assert bk is not None and bk["Price"] == 150000
            # Update Book
            r_edit_form = admin_session.get(f"{BASE_URL}/Admin/BookDetail", params={"id": bk["Id"]}, timeout=5)
            token2 = extract_antiforgery(r_edit_form.text)
            form_upd = dict(form_add)
            form_upd["Id"] = str(bk["Id"])
            form_upd["BookName"] = "Sach Kiem Thu Da Sua"
            form_upd["Price"] = "180000"
            if token2:
                form_upd["__RequestVerificationToken"] = token2
            r_upd = admin_session.post(f"{BASE_URL}/Admin/BookDetail", data=form_upd, allow_redirects=True, timeout=5)
            assert r_upd.status_code == 200
            bk2 = mysql_query("SELECT BookName, Price FROM Books WHERE Id = %s", (bk["Id"],), fetch="one")
            assert bk2["Price"] == 180000 and bk2["BookName"] == "Sach Kiem Thu Da Sua"
            # Delete Book
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteBook", params={"id": bk["Id"]}, timeout=5)
            assert r_del.status_code == 200
            assert mysql_query("SELECT Id FROM Books WHERE Id = %s", (bk["Id"],), fetch="one") is None
            return f"Book Id={bk['Id']}: INSERT -> UPDATE -> DELETE OK"

        def tc17():
            r_list = admin_session.get(f"{BASE_URL}/Admin/UserManagement", timeout=5)
            assert r_list.status_code == 200
            u_before = mysql_query("SELECT IsActive FROM Users WHERE Id = 2", fetch="one")["IsActive"]
            r_l1 = admin_session.get(f"{BASE_URL}/Admin/LockUser", params={"userId": 2}, timeout=5)
            assert r_l1.status_code == 200
            u_mid = mysql_query("SELECT IsActive FROM Users WHERE Id = 2", fetch="one")["IsActive"]
            assert u_mid != u_before
            r_l2 = admin_session.get(f"{BASE_URL}/Admin/LockUser", params={"userId": 2}, timeout=5)
            assert r_l2.status_code == 200
            u_after = mysql_query("SELECT IsActive FROM Users WHERE Id = 2", fetch="one")["IsActive"]
            assert u_after == u_before
            return "UserManagement=200 + Lock/Unlock toggle verified & restored"

        def tc18():
            pages = [
                "/Admin/Dashboard",
                "/Admin/ClusterMonitor",
                "/Admin/WaitingDelivery",
                "/Admin/Delivering",
                "/Admin/OrderComplete",
                "/Admin/OrderCancel",
                "/Admin/BookManagement",
                "/Admin/CategoryManagement",
                "/Admin/VoucherManagement",
                "/Admin/DeliveryManagement",
                "/Admin/UserManagement",
                "/Admin/NewsManagement",
                "/Admin/ContactManagement",
            ]
            for p in pages:
                r = admin_session.get(f"{BASE_URL}{p}", timeout=5)
                assert r.status_code == 200, f"{p} returned {r.status_code}"
            return f"All {len(pages)}/13 Admin tabs returned HTTP 200"

        def tc19():
            marker = f"AUTO_CONTACT_{int(time.time())}"
            r_get = requests.get(f"{BASE_URL}/Home/Contact", timeout=5)
            assert r_get.status_code == 200
            r_post = requests.post(
                f"{BASE_URL}/Home/Contact",
                data={"Name": "Khach Kiem Thu", "Email": "qa@ctu.edu.vn", "DienThoai": "0909000111", "Comment": marker},
                allow_redirects=True,
                timeout=5,
            )
            assert r_post.status_code == 200
            doc = mongo_db["contacts"].find_one({"Comment": marker})
            assert doc is not None, "Khong luu duoc Contact vao MongoDB"
            r_adm = admin_session.get(f"{BASE_URL}/Admin/ContactManagement", timeout=5)
            assert r_adm.status_code == 200 and marker in r_adm.text
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteContact", params={"id": doc["_id"]}, timeout=5)
            assert r_del.status_code == 200 and r_del.json()["status"] == "Success"
            assert mongo_db["contacts"].find_one({"_id": doc["_id"]}) is None
            return f"Contact _id={doc['_id']}: Storefront POST -> Admin View -> Admin DELETE OK (MongoDB)"

        def tc20():
            marker = f"Tin Tuc Kiem Thu {int(time.time())}"
            r_add = admin_session.post(
                f"{BASE_URL}/Admin/SaveNews",
                data={"Id": "0", "Title": marker, "Summary": "Tom tat auto", "Content": "Noi dung chi tiet auto", "NewsImage": "1797144920_book1.jpg"},
                allow_redirects=True,
                timeout=5,
            )
            assert r_add.status_code == 200
            doc = mongo_db["news"].find_one({"Title": marker})
            assert doc is not None, "Khong luu duoc News vao MongoDB"
            # Verify Storefront list & detail
            r_pub = requests.get(f"{BASE_URL}/Home/News", timeout=5)
            r_det = requests.get(f"{BASE_URL}/Home/NewsDetail/{doc['_id']}", timeout=5)
            assert r_pub.status_code == 200 and marker in r_pub.text
            assert r_det.status_code == 200 and "Noi dung chi tiet auto" in r_det.text
            # Update News
            r_upd = admin_session.post(
                f"{BASE_URL}/Admin/SaveNews",
                data={"Id": str(doc["_id"]), "Title": marker + " (Sua)", "Summary": "Tom tat sua", "Content": "Noi dung sua", "NewsImage": "1797144920_book1.jpg"},
                allow_redirects=True,
                timeout=5,
            )
            assert r_upd.status_code == 200
            doc2 = mongo_db["news"].find_one({"_id": doc["_id"]})
            assert doc2["Title"] == marker + " (Sua)"
            # Delete News
            r_del = admin_session.delete(f"{BASE_URL}/Admin/DeleteNews", params={"id": doc["_id"]}, timeout=5)
            assert r_del.status_code == 200 and r_del.json()["status"] == "Success"
            assert mongo_db["news"].find_one({"_id": doc["_id"]}) is None
            return f"News _id={doc['_id']}: Admin INSERT -> Public View -> Admin UPDATE -> DELETE OK (MongoDB)"

        runner.run("TC-13", "Admin_CRUD", "Danh muc: Them (mo ta rong) -> Sua -> Xoa", tc13)
        runner.run("TC-14", "Admin_CRUD", "Khuyen mai (Voucher): Them -> Sua -> Xoa", tc14)
        runner.run("TC-15", "Admin_CRUD", "Van chuyen (Delivery): Them -> Sua -> Xoa", tc15)
        runner.run("TC-16", "Admin_CRUD", "Sach (Books): Them -> Sua -> Xoa", tc16)
        runner.run("TC-17", "Admin_CRUD", "Nguoi dung (Users): Xem danh sach + Khoa/Mo khoa", tc17)
        runner.run("TC-18", "Admin_UI", "Kiem tra HTTP 200 toan bo 13 trang quan tri Admin", tc18)
        runner.run("TC-19", "Mongo_Contact", "Lien he (Contact): Khach gui -> Admin xem -> Xoa (MongoDB)", tc19)
        runner.run("TC-20", "Mongo_News", "Tin tuc (News): Admin them -> Khach doc -> Sua -> Xoa (MongoDB)", tc20)

    finally:
        mongo_client.close()
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()

    runner.save_csv()
    total = runner.passed + runner.failed
    print("\n" + "=" * 88)
    print(f"TONG KET KIEM THU: {runner.passed}/{total} PASS | {runner.failed} FAIL")
    print(f"Ket qua CSV: {RESULTS_CSV}")
    print("=" * 88)
    sys.exit(0 if runner.failed == 0 else 1)


if __name__ == "__main__":
    main()
