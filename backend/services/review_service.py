from typing import Dict, Any, List
from backend.repositories.mongo.review_repository import ReviewRepository

class ReviewService:
    """Nghiep vu danh gia san pham tren NoSQL"""

    @staticmethod
    def create_review(product_id: int, user_id: int, user_name: str, rating: int, title: str, comment: str, images: List[str] = None) -> Dict[str, Any]:
        if rating < 1 or rating > 5:
            raise ValueError("Diem rating phai nam trong khoang tu 1 den 5")
        if not comment or len(comment.strip()) < 3:
            raise ValueError("Noi dung danh gia phai co it nhat 3 ky tu")

        return ReviewRepository.insert_review(
            product_id=product_id,
            user_id=user_id,
            user_name=user_name.strip(),
            rating=rating,
            title=title.strip() if title else "",
            comment=comment.strip(),
            images=images or []
        )
