"""
Integration Test Script cho Hệ thống Polyglot (CTH574T)
Kiem thu toan bo luong kien truc Enterprise:
1. ProductService.list_products() (Keyset Pagination & Covering Index)
2. ProductService.get_product_details_polyglot() (Polyglot Orchestration)
3. OrderService.place_order() (ACID Row-Locking Transaction)
4. OutboxWorkerService.process_pending_batch() (SKIP LOCKED Polling & Mongo Sync)
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.services.product_service import ProductService
from backend.services.order_service import OrderService
from backend.workers.outbox_worker import OutboxWorkerService
from backend.core.database import get_mongo_db

def run_tests():
    print("=== [TEST 1]: KIỂM TRA KEYSET PAGINATION & COVERING INDEX (MYSQL) ===")
    products = ProductService.list_products(last_id=0, limit=10)
    print(f"-> Lấy thành công {len(products)} sản phẩm từ MySQL Connection Pool.")
    assert len(products) > 0, "Danh sách sản phẩm trống!"

    print("\n=== [TEST 2]: KIỂM TRA TRUY VẤN POLYGLOT ORCHESTRATION (MYSQL + MONGODB) ===")
    p101 = ProductService.get_product_details_polyglot(101)
    print(f"-> Sản phẩm: {p101['name']}")
    print(f"-> Giá (MySQL): {p101['base_price']} đ | Tồn kho: {p101['quantity_available']}")
    print(f"-> Đánh giá (MongoDB): {p101['metrics']['total_reviews']} reviews, điểm TB: {p101['metrics']['average_rating']} / 5.0")
    assert p101["base_price"] > 0
    assert "metrics" in p101

    print("\n=== [TEST 3]: KIỂM TRA GIAO DỊCH ĐẶT HÀNG ACID (ROW LOCKING FOR UPDATE) ===")
    old_stock = p101["quantity_available"]
    order_res = OrderService.place_order(
        user_id=1,
        items=[{"product_id": 101, "quantity": 1}],
        payment_method="MOCK_BANKING"
    )
    print(f"-> Đặt hàng thành công! Mã đơn: #{order_res['order_id']}")
    print(f"-> Tổng tiền: {order_res['total_amount']} đ | Mã GD: {order_res['transaction_code']}")
    print(f"-> Mã sự kiện Outbox: {order_res['outbox_event_id']}")

    # Kiểm tra tồn kho đã giảm đúng 1 chưa
    p101_after = ProductService.get_product_details_polyglot(101)
    new_stock = p101_after["quantity_available"]
    print(f"-> Tồn kho trước: {old_stock} -> Tồn kho sau: {new_stock} (Đã trừ: {old_stock - new_stock} cái)")
    assert new_stock == old_stock - 1, "Lỗi trừ tồn kho!"

    print("\n=== [TEST 4]: KIỂM TRA TRANSACTIONAL OUTBOX SYNC (SKIP LOCKED & MONGO SYNC) ===")
    processed = OutboxWorkerService.process_pending_batch()
    print(f"-> Outbox Worker đã đồng bộ thành công: {processed} sự kiện sang MongoDB!")
    assert processed > 0, "Không có sự kiện nào được đồng bộ!"

    # Kiểm tra catalog view trong MongoDB
    mongo = get_mongo_db()
    catalog_doc = mongo.product_catalog_view.find_one({"_id": 101})
    print(f"-> Dữ liệu catalog view trong MongoDB sau đồng bộ: {catalog_doc}")
    assert catalog_doc is not None, "MongoDB catalog view chưa nhận được dữ liệu!"

    print("\nALL INTEGRATION TESTS PASSED (EXIT CODE 0).")

if __name__ == "__main__":
    run_tests()
