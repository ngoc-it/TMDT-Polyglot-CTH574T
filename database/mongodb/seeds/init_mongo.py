"""
Script khoi tao Collection & Du lieu mau cho MongoDB Replica Set / Local MongoDB
Mon hoc: Co so du lieu nang cao (CTH574T)
Thanh vien: TV2 (MongoDB Lead)
"""
from pymongo import MongoClient
import os
from datetime import datetime

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = "ecommerce_nosql"

def init_mongo():
    print(f"Connecting to MongoDB at: {MONGO_URI}...")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]
    
    # 1. Tao Indexes
    print("Creating indexes...")
    db.product_reviews.create_index([("product_id", 1), ("created_at", -1)])
    db.product_reviews.create_index([("user_id", 1)])
    db.product_reviews.create_index([("rating", 1)])
    
    db.product_catalog_view.create_index([("category", 1)])
    db.product_catalog_view.create_index([("price", 1)])
    
    # 2. Xoa du lieu cu neu can de nap du lieu chuan
    db.product_reviews.delete_many({})
    
    # 3. Nap danh gia mau (product_reviews)
    sample_reviews = [
        {
            "_id": "REV_001",
            "product_id": 101,  # Sony WH-1000XM5
            "user_id": 1,
            "user_name": "Nguyen Van A",
            "rating": 5,
            "title": "Chong on dinh cao",
            "comment": "Am thanh hay, deo lau khong dau tai. Rat xung dang voi gia tien.",
            "images": ["https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500"],
            "helpful_votes": 15,
            "created_at": datetime.utcnow()
        },
        {
            "_id": "REV_002",
            "product_id": 101,
            "user_id": 2,
            "user_name": "Tran Thi B",
            "rating": 4,
            "title": "Rat tot nhung hoi am",
            "comment": "Chong on tot, nhung deo mua he hoi nong tai mot chut.",
            "images": [],
            "helpful_votes": 3,
            "created_at": datetime.utcnow()
        },
        {
            "_id": "REV_003",
            "product_id": 102,  # AirPods Pro 2
            "user_id": 2,
            "user_name": "Tran Thi B",
            "rating": 5,
            "title": "Ket noi he sinh thai Apple qua muot",
            "comment": "Chuyen doi giua iPhone va Mac tuc thi, mic dam thoai rat ro.",
            "images": ["https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?w=500"],
            "helpful_votes": 8,
            "created_at": datetime.utcnow()
        },
        {
            "_id": "REV_004",
            "product_id": 103,  # iPhone 16 Pro Max
            "user_id": 3,
            "user_name": "Le Van C",
            "rating": 5,
            "title": "Pin trau camera dep",
            "comment": "Vien titan nhe hon doi cu nhieu, man hinh 120Hz muot ma.",
            "images": [],
            "helpful_votes": 20,
            "created_at": datetime.utcnow()
        }
    ]
    
    result = db.product_reviews.insert_many(sample_reviews)
    print(f"Successfully inserted {len(result.inserted_ids)} sample reviews into MongoDB!")

    # 4. Kiem tra tong so document
    total_reviews = db.product_reviews.count_documents({})
    print(f"Total reviews in database: {total_reviews}")

if __name__ == "__main__":
    try:
        init_mongo()
    except Exception as e:
        print(f"Error initializing MongoDB: {e}")
