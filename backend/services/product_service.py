from typing import List, Dict, Any, Optional
from backend.repositories.mysql.product_repository import ProductRepository
from backend.repositories.mongo.review_repository import ReviewRepository
from backend.core.exceptions import ResourceNotFoundException

class ProductService:
    """
    Polyglot Orchestration Service
    - Hop nhat du lieu tu ca 2 he quan tri (MySQL + MongoDB)
    - Co che Fallback giup he thong van phuc vu duoc thong tin san pham (MySQL)
      ngay ca khi cum MongoDB dang bau chon Primary (Failover)
    """

    @staticmethod
    def list_categories() -> List[Dict[str, Any]]:
        return ProductRepository.get_all_categories()

    @staticmethod
    def list_products(last_id: int = 0, limit: int = 20, category_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return ProductRepository.get_products_keyset(last_id=last_id, limit=limit, category_id=category_id)

    @staticmethod
    def get_product_details_polyglot(product_id: int) -> Dict[str, Any]:
        # 1. Truy van MySQL lay thong tin cot loi (Single Row Index Scan)
        product = ProductRepository.get_product_by_id(product_id)
        if not product:
            raise ResourceNotFoundException(f"Khong tim thay san pham #{product_id}")

        # 2. Truy van MongoDB lay thong so danh gia & review gan nhat
        try:
            metrics = ReviewRepository.get_review_metrics(product_id)
            latest_reviews = ReviewRepository.get_latest_reviews(product_id, limit=5)
        except Exception as mongo_err:
            # Fallback: neu Mongo dang partition/failover, he thong khong bi chet toan bo
            metrics = {"average_rating": 0.0, "total_reviews": 0, "status": "MONGODB_TEMPORARY_UNAVAILABLE"}
            latest_reviews = []

        # 3. Tong hop tra ve client
        product["metrics"] = metrics
        product["reviews"] = latest_reviews
        return product

    @staticmethod
    def create_product(
        category_id: int,
        sku: str,
        name: str,
        base_price: float,
        initial_stock: int,
        description: str = "",
        image_url: str = ""
    ) -> Dict[str, Any]:
        if category_id <= 0:
            raise ValueError("Danh muc san pham khong hop le")
        if not sku or len(sku.strip()) < 2:
            raise ValueError("Ma SKU phai co it nhat 2 ky tu")
        if not name or len(name.strip()) < 3:
            raise ValueError("Ten san pham phai co it nhat 3 ky tu")
        if base_price <= 0:
            raise ValueError("Gia ban phai lon hon 0")
        if initial_stock < 0:
            raise ValueError("So luong ton kho ban dau khong duoc am")

        default_img = "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=800"
        return ProductRepository.create_product_with_outbox(
            category_id=category_id,
            sku=sku.strip().upper(),
            name=name.strip(),
            description=(description or "").strip(),
            image_url=(image_url or "").strip() or default_img,
            base_price=float(base_price),
            initial_stock=int(initial_stock)
        )
