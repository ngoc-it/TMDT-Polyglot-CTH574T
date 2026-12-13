import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    # Service Environment
    ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("APP_DEBUG", "True").lower() == "true"
    HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("APP_PORT", 5000))

    # MySQL Configuration (Primary or MySQL Router)
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", 3306))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "Abc@123456")
    MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "ecommerce_db")
    MYSQL_POOL_NAME: str = "ecommerce_mysql_pool"
    MYSQL_POOL_SIZE: int = int(os.getenv("MYSQL_POOL_SIZE", 10))

    # MongoDB Replica Set Configuration
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DATABASE: str = os.getenv("MONGO_DATABASE", "ecommerce_nosql")
    MONGO_MAX_POOL_SIZE: int = int(os.getenv("MONGO_MAX_POOL_SIZE", 50))
    MONGO_MIN_POOL_SIZE: int = int(os.getenv("MONGO_MIN_POOL_SIZE", 5))
    MONGO_SERVER_SELECTION_TIMEOUT_MS: int = 3000

    # Transactional Outbox Configuration
    OUTBOX_POLL_INTERVAL: float = float(os.getenv("OUTBOX_POLL_INTERVAL", 1.5))
    OUTBOX_BATCH_SIZE: int = int(os.getenv("OUTBOX_BATCH_SIZE", 25))
    OUTBOX_MAX_RETRIES: int = int(os.getenv("OUTBOX_MAX_RETRIES", 5))

settings = Settings()
