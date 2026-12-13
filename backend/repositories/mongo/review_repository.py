import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List
from backend.core.database import get_mongo_db

class ReviewRepository:
    """
    Data Access Layer cho MongoDB NoSQL
    - Aggregation Pipeline toi uu: Match dau tien tren index covering -> Project cat bo truong thua -> Group
    - Tranh de Aggregation xu ly tren toan bo document nang (nhu mang anh, noi dung comment dai)
    """

    @staticmethod
    def get_review_metrics(product_id: int) -> Dict[str, Any]:
        db = get_mongo_db()
        col = db["product_reviews"]

        # Optimized Aggregation Pipeline: Early Filter + Projection
        pipeline = [
            {"$match": {"product_id": product_id}},
            {"$project": {"rating": 1}},  # Chi giu lai truong rating tren RAM
            {
                "$group": {
                    "_id": None,
                    "average_rating": {"$avg": "$rating"},
                    "total_reviews": {"$sum": 1}
                }
            }
        ]

        result = list(col.aggregate(pipeline))
        if result:
            return {
                "average_rating": round(float(result[0]["average_rating"]), 1),
                "total_reviews": int(result[0]["total_reviews"])
            }
        return {"average_rating": 0.0, "total_reviews": 0}

    @staticmethod
    def get_latest_reviews(product_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        db = get_mongo_db()
        col = db["product_reviews"]

        # Projection ro rang, su dung index sorting
        cursor = col.find(
            {"product_id": product_id},
            {
                "_id": 1,
                "user_name": 1,
                "rating": 1,
                "title": 1,
                "comment": 1,
                "images": 1,
                "created_at": 1
            }
        ).sort("created_at", -1).limit(limit)

        reviews = []
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            if isinstance(doc.get("created_at"), datetime):
                doc["created_at"] = doc["created_at"].isoformat()
            reviews.append(doc)
        return reviews

    @staticmethod
    def insert_review(product_id: int, user_id: int, user_name: str, rating: int, title: str, comment: str, images: list = None) -> Dict[str, Any]:
        db = get_mongo_db()
        doc = {
            "_id": f"REV_{uuid.uuid4().hex[:12].upper()}",
            "product_id": product_id,
            "user_id": user_id,
            "user_name": user_name,
            "rating": rating,
            "title": title,
            "comment": comment,
            "images": images or [],
            "created_at": datetime.now(timezone.utc)
        }
        db.product_reviews.insert_one(doc)
        doc["created_at"] = doc["created_at"].isoformat()
        return doc

    @staticmethod
    def get_global_review_metrics() -> Dict[str, Any]:
        """Thong ke tong hop danh gia va catalog read-model tu MongoDB"""
        db = get_mongo_db()
        pipeline = [
            {"$project": {"rating": 1}},
            {
                "$group": {
                    "_id": None,
                    "average_rating": {"$avg": "$rating"},
                    "total_reviews": {"$sum": 1}
                }
            }
        ]
        res = list(db["product_reviews"].aggregate(pipeline))
        catalog_count = db["product_catalog_view"].count_documents({})
        if res:
            return {
                "total_reviews": int(res[0]["total_reviews"]),
                "average_rating": round(float(res[0]["average_rating"]), 2),
                "catalog_synced_count": int(catalog_count),
                "status": "ONLINE"
            }
        return {
            "total_reviews": 0,
            "average_rating": 0.0,
            "catalog_synced_count": int(catalog_count),
            "status": "ONLINE"
        }
