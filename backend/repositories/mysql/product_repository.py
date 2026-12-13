import json
import uuid
from typing import List, Dict, Any, Optional
from backend.core.database import get_mysql_cursor, get_mysql_connection

class ProductRepository:
    """
    Data Access Layer cho San pham (MySQL)
    - Tuyet doi KHONG dung SELECT *
    - Chi chieu (projection) cac cot thuc su can thiet de toi uu I/O va bang thong mang
    - Su dung Keyset Pagination (O(1)) thay cho OFFSET (O(N)) de san sang scale hang trieu ban ghi
    """

    @staticmethod
    def get_all_categories() -> List[Dict[str, Any]]:
        """Lay danh sach danh muc thuc te tu bang categories trong MySQL"""
        with get_mysql_cursor() as (cursor, conn):
            cursor.execute("SELECT category_id, name FROM categories ORDER BY category_id ASC;")
            return cursor.fetchall()

    @staticmethod
    def get_products_keyset(last_id: int = 0, limit: int = 20, category_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Keyset Pagination:
        - WHERE product_id > last_id su dung truc tiep chi muc Primary Key B+Tree
        - Khong phai scan bo qua N dong nhu Menh de OFFSET
        """
        with get_mysql_cursor() as (cursor, conn):
            params = []
            conditions = ["p.status = 'ACTIVE'", "p.product_id > %s"]
            params.append(last_id)

            if category_id:
                conditions.append("p.category_id = %s")
                params.append(category_id)

            params.append(limit)
            where_clause = " AND ".join(conditions)

            # Explicit column projection + su dung index idx_products_status_cat_id
            sql = f"""
                SELECT p.product_id, p.category_id, p.sku, p.name, p.base_price, p.image_url,
                       c.name AS category_name, i.quantity_available
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
                JOIN inventory i ON p.product_id = i.product_id
                WHERE {where_clause}
                ORDER BY p.product_id ASC
                LIMIT %s;
            """
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()

            for row in rows:
                row["base_price"] = float(row["base_price"])
            return rows

    @staticmethod
    def get_product_by_id(product_id: int) -> Optional[Dict[str, Any]]:
        """Lay chi tiet san pham theo ID voi chi dinh cot ro rang"""
        with get_mysql_cursor() as (cursor, conn):
            sql = """
                SELECT p.product_id, p.category_id, p.sku, p.name, p.description, p.image_url,
                       p.base_price, p.status, c.name AS category_name,
                       i.quantity_available, i.last_updated AS inventory_updated_at
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
                JOIN inventory i ON p.product_id = i.product_id
                WHERE p.product_id = %s AND p.status = 'ACTIVE';
            """
            cursor.execute(sql, (product_id,))
            row = cursor.fetchone()
            if row:
                row["base_price"] = float(row["base_price"])
                if row.get("inventory_updated_at"):
                    row["inventory_updated_at"] = row["inventory_updated_at"].isoformat()
            return row

    @staticmethod
    def create_product_with_outbox(
        category_id: int,
        sku: str,
        name: str,
        description: str,
        image_url: str,
        base_price: float,
        initial_stock: int
    ) -> Dict[str, Any]:
        """
        Them san pham moi, khoi tao ton kho va ghi su kien PRODUCT_CREATED vao outbox_events
        trong cung mot giao dich ACID duy nhat.
        """
        event_id = str(uuid.uuid4())
        with get_mysql_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                conn.start_transaction()

                cursor.execute(
                    """
                    INSERT INTO products (category_id, sku, name, description, image_url, base_price, status)
                    VALUES (%s, %s, %s, %s, %s, %s, 'ACTIVE');
                    """,
                    (category_id, sku, name, description, image_url, base_price)
                )
                product_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO inventory (product_id, quantity_available, quantity_reserved)
                    VALUES (%s, %s, 0);
                    """,
                    (product_id, initial_stock)
                )

                payload = json.dumps({
                    "product_id": product_id,
                    "sku": sku,
                    "name": name,
                    "base_price": float(base_price),
                    "category_id": category_id,
                    "initial_stock": initial_stock
                })
                cursor.execute(
                    """
                    INSERT INTO outbox_events (event_id, aggregate_type, aggregate_id, event_type, payload, status)
                    VALUES (%s, 'PRODUCT', %s, 'PRODUCT_CREATED', %s, 'PENDING');
                    """,
                    (event_id, str(product_id), payload)
                )

                conn.commit()
                return {
                    "product_id": product_id,
                    "category_id": category_id,
                    "sku": sku,
                    "name": name,
                    "description": description,
                    "image_url": image_url,
                    "base_price": float(base_price),
                    "quantity_available": initial_stock,
                    "outbox_event_id": event_id
                }
            except Exception:
                conn.rollback()
                raise
            finally:
                cursor.close()

    @staticmethod
    def get_mysql_dashboard_metrics() -> Dict[str, Any]:
        """Thong ke tong hop tu MySQL (khong dung SELECT *)"""
        with get_mysql_cursor() as (cursor, conn):
            cursor.execute("""
                SELECT
                    (SELECT COUNT(product_id) FROM products WHERE status = 'ACTIVE') AS total_products,
                    (SELECT COALESCE(SUM(quantity_available), 0) FROM inventory) AS total_inventory_units,
                    (SELECT COUNT(order_id) FROM orders) AS total_orders,
                    (SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE order_status IN ('PAID', 'COMPLETED')) AS total_revenue,
                    (SELECT COUNT(event_id) FROM outbox_events WHERE status = 'PENDING') AS pending_outbox;
            """)
            row = cursor.fetchone() or {}
            return {
                "total_products": int(row.get("total_products") or 0),
                "total_inventory_units": int(row.get("total_inventory_units") or 0),
                "total_orders": int(row.get("total_orders") or 0),
                "total_revenue": float(row.get("total_revenue") or 0.0),
                "pending_outbox": int(row.get("pending_outbox") or 0),
            }
