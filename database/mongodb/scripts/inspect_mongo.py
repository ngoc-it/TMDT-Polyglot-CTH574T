r"""
Script kiem tra nhanh toan bo du lieu trong MongoDB (ecommerce_nosql)
Huong dan chay:
    .\.venv\Scripts\python.exe database\mongodb\scripts\inspect_mongo.py
"""
import sys
import os
import json
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))
from backend.core.database import get_mongo_db

def json_serial(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

def inspect_database():
    db = get_mongo_db()
    print("=" * 60)
    print(f"CSDL MONGODB: {db.name}")
    print("=" * 60)

    collections = db.list_collection_names()
    print(f"Danh sach Collections ({len(collections)}): {collections}\n")

    for col_name in sorted(collections):
        col = db[col_name]
        count = col.count_documents({})
        print(f"--- [Collection: {col_name}] | Tong so documents: {count} ---")
        
        # In ra toi da 3 documents moi nhat lam mau
        sample_docs = list(col.find().sort("_id", -1).limit(3))
        for idx, doc in enumerate(sample_docs, 1):
            formatted_json = json.dumps(doc, default=json_serial, indent=2, ensure_ascii=False)
            print(f"  Document #{idx}:")
            for line in formatted_json.split("\n"):
                print(f"    {line}")
        print()

    print("=" * 60)
    print("Kiem tra du lieu MongoDB hoan tat.")
    print("=" * 60)

if __name__ == "__main__":
    inspect_database()
