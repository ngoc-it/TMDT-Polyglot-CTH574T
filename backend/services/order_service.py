from typing import List, Dict, Any
from backend.repositories.mysql.order_repository import OrderRepository

class OrderService:
    """Nghiep vu giao dich don hang"""

    @staticmethod
    def place_order(user_id: int, items: List[Dict[str, Any]], payment_method: str = "MOCK_BANKING") -> Dict[str, Any]:
        if not items:
            raise ValueError("Gio hang khong co san pham nao")

        for it in items:
            if not isinstance(it.get("product_id"), int) or it["product_id"] <= 0:
                raise ValueError("product_id khong hop le")
            if not isinstance(it.get("quantity"), int) or it["quantity"] <= 0:
                raise ValueError(f"So luong cho san pham #{it.get('product_id')} phai >= 1")

        return OrderRepository.execute_order_transaction(
            user_id=user_id,
            items=items,
            payment_method=payment_method
        )

    @staticmethod
    def list_user_orders(user_id: int = 1, limit: int = 20) -> List[Dict[str, Any]]:
        return OrderRepository.get_user_orders(user_id=user_id, limit=limit)
