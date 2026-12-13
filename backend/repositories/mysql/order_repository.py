import uuid
import json
from decimal import Decimal
from typing import List, Dict, Any
from backend.core.database import get_mysql_connection
from backend.core.exceptions import InsufficientInventoryException, ResourceNotFoundException

class OrderRepository:
    """
    Repository xu ly giao dich Don hang (MySQL ACID Transaction)
    - Kiem soat dong thoi (Concurrency Control) bang khoa dong SELECT ... FOR UPDATE
    - Ghi Transactional Outbox trong cung mot Atomic Transaction
    """

    @staticmethod
    def execute_order_transaction(user_id: int, items: List[Dict[str, Any]], payment_method: str = "MOCK_BANKING") -> Dict[str, Any]:
        with get_mysql_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                total_amount = Decimal("0.00")
                items_to_persist = []

                # 1. Kiem tra va khoa dong ton kho (Row-level Locking)
                for item in items:
                    p_id = item["product_id"]
                    qty = item["quantity"]

                    # Explicit Projection + FOR UPDATE de ngan Overselling / Race Condition
                    cursor.execute("""
                        SELECT p.product_id, p.name, p.base_price, i.quantity_available
                        FROM products p
                        JOIN inventory i ON p.product_id = i.product_id
                        WHERE p.product_id = %s AND p.status = 'ACTIVE'
                        FOR UPDATE;
                    """, (p_id,))
                    
                    prod = cursor.fetchone()
                    if not prod:
                        raise ResourceNotFoundException(f"San pham ID #{p_id} khong ton tai hoac da ngung ban")

                    available = prod["quantity_available"]
                    if available < qty:
                        raise InsufficientInventoryException(
                            f"San pham '{prod['name']}' chi con {available} san pham trong kho (yeu cau: {qty})"
                        )

                    unit_price = prod["base_price"]
                    subtotal = unit_price * qty
                    total_amount += subtotal

                    items_to_persist.append({
                        "product_id": p_id,
                        "quantity": qty,
                        "unit_price": unit_price,
                        "name": prod["name"]
                    })

                # 2. Tao ban ghi don hang (orders)
                cursor.execute("""
                    INSERT INTO orders (user_id, total_amount, order_status)
                    VALUES (%s, %s, 'PAID');
                """, (user_id, total_amount))
                order_id = cursor.lastrowid

                # 3. Tao order_items & cap nhat kho
                for it in items_to_persist:
                    cursor.execute("""
                        INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s);
                    """, (order_id, it["product_id"], it["quantity"], it["unit_price"]))

                    cursor.execute("""
                        UPDATE inventory
                        SET quantity_available = quantity_available - %s
                        WHERE product_id = %s;
                    """, (it["quantity"], it["product_id"]))

                # 4. Tao thanh toan mo phong (payments)
                txn_code = f"TXN_{uuid.uuid4().hex[:12].upper()}"
                cursor.execute("""
                    INSERT INTO payments (order_id, amount, payment_method, payment_status, transaction_code)
                    VALUES (%s, %s, %s, 'SUCCESS', %s);
                """, (order_id, total_amount, payment_method, txn_code))

                # 5. Ghi Transactional Outbox Event
                event_id = str(uuid.uuid4())
                outbox_payload = {
                    "order_id": order_id,
                    "user_id": user_id,
                    "total_amount": float(total_amount),
                    "items": [
                        {
                            "product_id": it["product_id"],
                            "quantity": it["quantity"],
                            "unit_price": float(it["unit_price"])
                        } for it in items_to_persist
                    ]
                }

                cursor.execute("""
                    INSERT INTO outbox_events (event_id, aggregate_type, aggregate_id, event_type, payload, status)
                    VALUES (%s, 'ORDER', %s, 'ORDER_COMPLETED', %s, 'PENDING');
                """, (event_id, str(order_id), json.dumps(outbox_payload)))

                # 6. Commit Explicit Transaction
                conn.commit()

                return {
                    "order_id": order_id,
                    "total_amount": float(total_amount),
                    "status": "PAID",
                    "transaction_code": txn_code,
                    "items_count": len(items_to_persist),
                    "outbox_event_id": event_id
                }
            except Exception as e:
                conn.rollback()
                raise e
            finally:
                cursor.close()

    @staticmethod
    def get_user_orders(user_id: int = 1, limit: int = 20) -> List[Dict[str, Any]]:
        """Lay lich su don hang cua nguoi dung"""
        with get_mysql_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                # Dung chi muc idx_orders_user_created
                cursor.execute("""
                    SELECT o.order_id, o.user_id, o.total_amount, o.order_status, o.created_at,
                           p.payment_method, p.payment_status, p.transaction_code,
                           COUNT(oi.order_item_id) AS total_items
                    FROM orders o
                    LEFT JOIN payments p ON o.order_id = p.order_id
                    LEFT JOIN order_items oi ON o.order_id = oi.order_id
                    WHERE o.user_id = %s
                    GROUP BY o.order_id, o.user_id, o.total_amount, o.order_status, o.created_at,
                             p.payment_method, p.payment_status, p.transaction_code
                    ORDER BY o.created_at DESC
                    LIMIT %s;
                """, (user_id, limit))
                rows = cursor.fetchall()
                for r in rows:
                    r["total_amount"] = float(r["total_amount"])
                    if r.get("created_at"):
                        r["created_at"] = r["created_at"].isoformat()
                return rows
            finally:
                cursor.close()
