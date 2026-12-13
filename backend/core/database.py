import mysql.connector
from mysql.connector import pooling
from pymongo import MongoClient
from contextlib import contextmanager
from backend.core.config import settings
from backend.core.exceptions import DatabaseException, ClusterUnavailableException

# 1. Khoi tao MySQL Connection Pool (Quan ly ket noi tap trung cho hang nghin request)
try:
    mysql_pool = pooling.MySQLConnectionPool(
        pool_name=settings.MYSQL_POOL_NAME,
        pool_size=settings.MYSQL_POOL_SIZE,
        pool_reset_session=True,
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        database=settings.MYSQL_DATABASE,
        autocommit=False
    )
except Exception as e:
    mysql_pool = None
    print(f"[Core DB Warning] Failed to initialize MySQL Pool: {e}")

# 2. Khoi tao MongoDB Client Pool
try:
    mongo_client = MongoClient(
        settings.MONGO_URI,
        maxPoolSize=settings.MONGO_MAX_POOL_SIZE,
        minPoolSize=settings.MONGO_MIN_POOL_SIZE,
        serverSelectionTimeoutMS=settings.MONGO_SERVER_SELECTION_TIMEOUT_MS
    )
except Exception as e:
    mongo_client = None
    print(f"[Core DB Warning] Failed to initialize Mongo Client: {e}")

@contextmanager
def get_mysql_connection():
    """Context Manager muon va tra connection ve Pool an toan"""
    if not mysql_pool:
        raise ClusterUnavailableException("MySQL Connection Pool chua san sang")
    conn = None
    try:
        conn = mysql_pool.get_connection()
        yield conn
    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        raise DatabaseException(f"MySQL Error: {err}")
    finally:
        if conn and conn.is_connected():
            conn.close()  # Tra ve pool, khong phai dong socket

@contextmanager
def get_mysql_cursor(dictionary=True):
    """Context Manager mo cursor va quan ly commit / rollback tu dong"""
    with get_mysql_connection() as conn:
        cursor = conn.cursor(dictionary=dictionary)
        try:
            yield cursor, conn
        finally:
            cursor.close()

def get_mongo_db():
    """Lay database instance cua MongoDB"""
    if not mongo_client:
        raise ClusterUnavailableException("MongoDB Client chua san sang")
    return mongo_client[settings.MONGO_DATABASE]
