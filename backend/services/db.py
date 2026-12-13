"""
Shim tuong thich nguoc (Backward Compatibility)
Dinh tuyen tat ca loi goi ket noi ve Core Database Connection Pool
"""
from backend.core.database import get_mysql_connection, get_mysql_cursor, get_mongo_db

__all__ = ["get_mysql_connection", "get_mysql_cursor", "get_mongo_db"]
