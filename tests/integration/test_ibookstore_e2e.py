r"""
KIEM THU TOAN BO CHUC NANG WEBSITE IBOOKSTORE & 2 CSDL (MYSQL + MONGODB)
Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33

Chay khi IBookStore dang bat tai http://127.0.0.1:5000:
  .\.venv\Scripts\python.exe tests/integration/test_ibookstore_e2e.py
"""
import io
import os
import re
import sys
import time
import uuid
import requests
import mysql.connector
from pymongo import MongoClient

BASE_URL = os.getenv("IBOOKSTORE_URL", "http://127.0.0.1:5000")
MYSQL_CFG = dict(host="127.0.0.1", port=3306, user="root", password="Abc@123456", database="ecommerce_db")
MONGO_URI = "mongodb://127.0.0.1:27017/"
MONGO_DB = "ecommerce_nosql"


def get_csrf_token(html: str) -> str:
    m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html)
    return m.group(1) if m else ""


def login_session(username: str, password: str) -> requests.Session:
    s = requests.Session()
    r_get = s.get(f"{BASE_URL}/Account/Login", timeout=10)
    assert r_get.status_code == 200, f"GET /Account/Login failed: {r_get.status_code}"
    token = get_csrf_token(r_get.text)
    r_post = s.post(
        f"{BASE_URL}/Account/Login",
        data={
            "__RequestVerificationToken": token,
            "UserName": username,
            "Password": password,
        },
        allow_redirects=False,
        timeout=10,
    )
    assert r_post.status_code in (302, 200), f"Login failed: {r_post.status_code}"
    assert ".AspNetCore.Cookies" in s.cookies or any("AspNetCore" in c for c in s.cookies.keys()), (
        f"Auth cookie missing after login for {username}. Cookies: {dict(s.cookies)}"
    )
    return s


def run_all_tests():
    results = []
    cleanup_order_code = None
    cleanup_review_id = None
    cleanup_review_img = None

    def record(name: str, ok: bool, detail: str):
        results.append((name, ok, detail))
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {name}: {detail}")

    # 1. Health & Cluster API
    try:
        r = requests.get(f"{BASE_URL}/api/health", timeout=5)
        j = r.json()
        ok = (
            r.status_code == 200
            and j.get("success") is True
            and "UP" in j["status"]["mysql"]
            and "UP" in j["status"]["mongodb"]
        )
        record("TC01_Cluster_Health_API", ok, f"MySQL={j['status']['mysql']} | Mongo={j['status']['mongodb']}")
    except Exception as e:
        record("TC01_Cluster_Health_API", False, str(e))

    # 2. Public Pages: Home, Search, Detail (Polyglot), News
    try:
        r_home = requests.get(f"{BASE_URL}/", timeout=10)
        r_search = requests.get(f"{BASE_URL}/Home/Search?keyword=MySQL", timeout=10)
        r_detail1 = requests.get(f"{BASE_URL}/Home/Detail?id=1", timeout=10)
        r_detail4 = requests.get(f"{BASE_URL}/Home/Detail?id=4", timeout=10)
        ok = (
            r_home.status_code == 200
            and "Designing Data-Intensive Applications" in r_home.text
            and r_search.status_code == 200
            and "High Performance MySQL" in r_search.text
            and r_detail1.status_code == 200
            and "Nguyen Van A" in r_detail1.text
            and r_detail4.status_code == 200
        )
        record("TC02_Public_Storefront_Polyglot", ok, "Home, Search, Detail(#1 & #4) deu HTTP 200 & co du lieu 2 CSDL")
    except Exception as e:
        record("TC02_Public_Storefront_Polyglot", False, str(e))

    # 3. User Login + Admin Login
    user_session = None
    try:
        user_session = login_session("nguyenvana", "123")
        admin_session = login_session("admin", "123")
        r_adm = admin_session.get(f"{BASE_URL}/Admin/BookManagement", timeout=10)
        ok = r_adm.status_code == 200
        record("TC03_Auth_User_And_Admin", ok, f"Login user & admin OK | Admin/BookManagement HTTP {r_adm.status_code}")
    except Exception as e:
        record("TC03_Auth_User_And_Admin", False, str(e))

    # 4. ACID Order Flow: AddToCart -> ConfirmOrder -> MySQL (Orders, OrderDetails, Payments, Books FOR UPDATE, OutboxEvents) -> MongoDB Sync
    try:
        assert user_session is not None, "Chua dang nhap duoc user"
        conn = mysql.connector.connect(**MYSQL_CFG)
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT Id, BookName, Quantity, SoldQuantity, Price, PriceDiscount FROM Books WHERE Id = 1;")
        book_before = cur.fetchone()
        qty_before = book_before["Quantity"]
        sold_before = book_before["SoldQuantity"]
        cur.close()
        conn.close()

        mc = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        mdb = mc[MONGO_DB]
        cat_before = mdb["book_catalog_view"].find_one({"_id": 1}) or {"total_sold": 0}
        mongo_sold_before = int(cat_before.get("total_sold", 0))

        # Add book #1 to cart
        r_add = user_session.get(f"{BASE_URL}/Cart/AddToCart?bookId=1", allow_redirects=True, timeout=10)
        assert r_add.status_code == 200, f"AddToCart HTTP {r_add.status_code}"

        # Confirm order
        cleanup_order_code = f"E2E_{uuid.uuid4().hex[:8].upper()}"
        r_confirm = user_session.post(
            f"{BASE_URL}/Cart/ConfirmOrder",
            data={
                "OrderCode": cleanup_order_code,
                "DeliveryId": 1,
                "PaymentType": 1,
                "CustomerName": "Nguyen Van A (E2E)",
                "PhoneNumber": "0901234567",
                "CustomerAddress": "Can Tho",
                "OrderNote": "Automated E2E test",
                "Discount": 0,
                "ShipCost": 25000,
                "TotalMoney": 615000,
            },
            allow_redirects=False,
            timeout=10,
        )
        assert r_confirm.status_code == 302, f"ConfirmOrder expected 302, got {r_confirm.status_code}"

        # Verify MySQL ACID state
        conn = mysql.connector.connect(**MYSQL_CFG)
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT Id, TotalMoney FROM Orders WHERE OrderCode = %s;", (cleanup_order_code,))
        ord_row = cur.fetchone()
        assert ord_row is not None, "Order khong duoc tao trong MySQL!"
        order_id = ord_row["Id"]

        cur.execute("SELECT Quantity FROM OrderDetails WHERE OrderId = %s AND BookId = 1;", (order_id,))
        od_row = cur.fetchone()
        assert od_row is not None and od_row["Quantity"] >= 1, "OrderDetails thieu!"

        cur.execute("SELECT TransactionCode, PaymentStatus, Amount FROM Payments WHERE OrderId = %s;", (order_id,))
        pay_row = cur.fetchone()
        assert pay_row is not None and pay_row["PaymentStatus"] == "SUCCESS", "Payments khong duoc ghi!"

        cur.execute("SELECT Quantity, SoldQuantity FROM Books WHERE Id = 1;")
        book_after = cur.fetchone()
        assert book_after["Quantity"] == qty_before - od_row["Quantity"], "Ton kho khong tru dung!"
        assert book_after["SoldQuantity"] == sold_before + od_row["Quantity"], "SoldQuantity khong tang dung!"
        cur.close()
        conn.close()

        # Trigger outbox sync & verify with a fresh MySQL snapshot (tranh REPEATABLE READ snapshot cu)
        r_sync = requests.post(f"{BASE_URL}/api/admin/outbox/sync-now", timeout=10)
        time.sleep(0.5)
        conn_check = mysql.connector.connect(**MYSQL_CFG)
        cur_check = conn_check.cursor(dictionary=True)
        cur_check.execute("SELECT Status FROM OutboxEvents WHERE AggregateId = %s;", (str(order_id),))
        ev_row = cur_check.fetchone()
        cur_check.close()
        conn_check.close()

        cat_after = mdb["book_catalog_view"].find_one({"_id": 1}) or {"total_sold": 0}
        mongo_sold_after = int(cat_after.get("total_sold", 0))

        ok = (
            ev_row is not None
            and ev_row["Status"] == "PROCESSED"
            and mongo_sold_after >= mongo_sold_before + od_row["Quantity"]
        )
        record(
            "TC04_ACID_Order_Payment_Outbox_MongoSync",
            ok,
            f"Order #{order_id} | Txn={pay_row['TransactionCode']} | Stock {qty_before}->{book_after['Quantity']} | Outbox={ev_row['Status']} | Mongo total_sold {mongo_sold_before}->{mongo_sold_after}",
        )
    except Exception as e:
        record("TC04_ACID_Order_Payment_Outbox_MongoSync", False, str(e))

    # 5. Review + Real Image File Upload -> MongoDB book_reviews + wwwroot/uploads/reviews/
    try:
        assert user_session is not None
        # Tao 1 file PNG 1x1 hop le trong bo nho
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
            b"\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        marker = f"E2E_REVIEW_{uuid.uuid4().hex[:6].upper()}"
        r_rev = user_session.post(
            f"{BASE_URL}/Home/AddReview",
            data={"bookId": 1, "rating": 5, "userName": "E2E Tester", "comment": marker},
            files=[("imageFiles", ("test_photo.png", io.BytesIO(tiny_png), "image/png"))],
            allow_redirects=False,
            timeout=10,
        )
        assert r_rev.status_code == 302, f"AddReview expected 302, got {r_rev.status_code}"

        mc = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        mdb = mc[MONGO_DB]
        doc = mdb["book_reviews"].find_one({"Comment": marker})
        assert doc is not None, "Review khong thay trong MongoDB book_reviews!"
        cleanup_review_id = doc["_id"]
        imgs = doc.get("Images", [])
        assert len(imgs) == 1 and imgs[0].startswith("/uploads/reviews/"), f"Mang Images sai: {imgs}"
        cleanup_review_img = os.path.join(
            os.path.dirname(__file__), "..", "..", "IBookStore", "BookStore", "wwwroot", imgs[0].lstrip("/").replace("/", os.sep)
        )
        file_exists = os.path.exists(cleanup_review_img)
        record(
            "TC05_Review_Upload_Image_To_MongoDB",
            file_exists,
            f"Mongo _id={doc['_id']} | Image={imgs[0]} | DiskExists={file_exists}",
        )
    except Exception as e:
        record("TC05_Review_Upload_Image_To_MongoDB", False, str(e))

    # 6. Polyglot Dashboard API
    try:
        r_dash = requests.get(f"{BASE_URL}/api/admin/dashboard", timeout=10)
        dj = r_dash.json()
        ok = (
            r_dash.status_code == 200
            and dj.get("success") is True
            and dj["data"]["mysql"]["total_books"] >= 5
            and dj["data"]["mongodb"]["status"] == "ONLINE"
            and dj["data"]["mongodb"]["total_reviews"] >= 2
        )
        record(
            "TC06_Polyglot_Dashboard_API",
            ok,
            f"Query={dj['data']['query_time_ms']}ms | MySQL orders={dj['data']['mysql']['total_orders']} | Mongo reviews={dj['data']['mongodb']['total_reviews']}",
        )
    except Exception as e:
        record("TC06_Polyglot_Dashboard_API", False, str(e))

    # Cleanup temporary E2E test records so database stays clean
    try:
        if cleanup_order_code:
            conn = mysql.connector.connect(**MYSQL_CFG)
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT Id FROM Orders WHERE OrderCode = %s;", (cleanup_order_code,))
            row = cur.fetchone()
            if row:
                oid = row["Id"]
                cur.execute("SELECT BookId, Quantity FROM OrderDetails WHERE OrderId = %s;", (oid,))
                for it in cur.fetchall():
                    cur.execute(
                        "UPDATE Books SET Quantity = Quantity + %s, SoldQuantity = SoldQuantity - %s WHERE Id = %s;",
                        (it["Quantity"], it["Quantity"], it["BookId"]),
                    )
                cur.execute("DELETE FROM OutboxEvents WHERE AggregateId = %s;", (str(oid),))
                cur.execute("DELETE FROM Payments WHERE OrderId = %s;", (oid,))
                cur.execute("DELETE FROM OrderDetails WHERE OrderId = %s;", (oid,))
                cur.execute("DELETE FROM Orders WHERE Id = %s;", (oid,))
                conn.commit()
            cur.close()
            conn.close()

            mc = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
            mc[MONGO_DB]["book_catalog_view"].update_one({"_id": 1}, {"$inc": {"total_sold": -1}})

        if cleanup_review_id is not None:
            mc = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
            mc[MONGO_DB]["book_reviews"].delete_one({"_id": cleanup_review_id})
        if cleanup_review_img and os.path.exists(cleanup_review_img):
            os.remove(cleanup_review_img)
    except Exception as ce:
        print(f"[WARN] Cleanup warning: {ce}")

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print("\n" + "=" * 75)
    print(f"TONG KET KIEM THU E2E: {passed}/{total} CA DAT")
    print("=" * 75)
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    run_all_tests()
