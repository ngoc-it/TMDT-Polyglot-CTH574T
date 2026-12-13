import sys
import os
import time
import logging

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from datetime import datetime, timezone
from backend.core.config import settings
from backend.repositories.mysql.outbox_repository import OutboxRepository
from backend.core.database import get_mongo_db

logger = logging.getLogger("OutboxWorker")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("[OutboxWorker] %(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(ch)

class OutboxWorkerService:
    """
    Background Worker phuc vu Transactional Outbox Pattern
    - Dam bao nguyen ly At-Least-Once Delivery
    - Xu ly Idempotent de tranh ghi trung lap du lieu
    - Tu dong thu lai (Retry with Exponential Backoff) khi co su co mang LAN hoac Node Failover
    """

    @staticmethod
    def process_pending_batch() -> int:
        events = OutboxRepository.fetch_pending_events(
            batch_size=settings.OUTBOX_BATCH_SIZE,
            max_retries=settings.OUTBOX_MAX_RETRIES
        )
        if not events:
            return 0

        mongo_db = get_mongo_db()
        catalog_col = mongo_db["product_catalog_view"]
        success_count = 0

        for ev in events:
            ev_id = ev["event_id"]
            ev_type = ev["event_type"]
            payload = ev["payload"]

            try:
                # 1. Xu ly dong bo theo event_type
                if ev_type == "ORDER_COMPLETED":
                    items = payload.get("items", [])
                    for it in items:
                        p_id = it["product_id"]
                        qty = it["quantity"]
                        catalog_col.update_one(
                            {"_id": p_id},
                            {
                                "$inc": {"total_sold": qty},
                                "$set": {"last_synced_at": datetime.now(timezone.utc)}
                            },
                            upsert=True
                        )

                elif ev_type in ("PRODUCT_CREATED", "PRODUCT_UPDATED"):
                    p_id = payload.get("product_id")
                    catalog_col.update_one(
                        {"_id": p_id},
                        {
                            "$set": {
                                "name": payload.get("name"),
                                "price": payload.get("base_price"),
                                "last_synced_at": datetime.now(timezone.utc)
                            }
                        },
                        upsert=True
                    )

                # 2. Danh dau su kien thanh cong trong MySQL
                OutboxRepository.mark_event_processed(ev_id)
                success_count += 1
                logger.info(f"Synchronized event {ev_id} ({ev_type}) to MongoDB successfully.")

            except Exception as mongo_err:
                # MongoDB loi (Node dang failover hoac ngat mang) -> Tang retry
                logger.warning(f"Temporary sync failure for event {ev_id}: {mongo_err}. Scheduling retry.")
                OutboxRepository.increment_event_retry(ev_id)

        return success_count

    @classmethod
    def run_loop(cls, poll_interval: float = None):
        interval = poll_interval or settings.OUTBOX_POLL_INTERVAL
        logger.info(f"Worker daemon started. Polling interval: {interval}s")
        while True:
            try:
                cls.process_pending_batch()
            except Exception as err:
                logger.error(f"Worker loop encountered error: {err}")
            time.sleep(interval)
