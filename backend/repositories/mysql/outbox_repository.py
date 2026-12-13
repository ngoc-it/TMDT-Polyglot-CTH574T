import json
from typing import List, Dict, Any
from backend.core.database import get_mysql_connection

class OutboxRepository:
    """
    Data Access Layer cho Transactional Outbox Pattern
    - Su dung MySQL 8.0 `FOR UPDATE SKIP LOCKED` de ho tro nhieu worker chay song song
      ma khong bi deadlock hay tranh chap khoa
    """

    @staticmethod
    def fetch_pending_events(batch_size: int = 25, max_retries: int = 5) -> List[Dict[str, Any]]:
        with get_mysql_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                # Su dung chi muc idx_outbox_poll_status_retry kem theo SKIP LOCKED
                cursor.execute("""
                    SELECT event_id, aggregate_type, aggregate_id, event_type, payload, retry_count
                    FROM outbox_events
                    WHERE status = 'PENDING' AND retry_count < %s
                    ORDER BY created_at ASC
                    LIMIT %s
                    FOR UPDATE SKIP LOCKED;
                """, (max_retries, batch_size))
                
                rows = cursor.fetchall()
                for r in rows:
                    if isinstance(r["payload"], str):
                        r["payload"] = json.loads(r["payload"])
                return rows
            finally:
                cursor.close()

    @staticmethod
    def mark_event_processed(event_id: str):
        with get_mysql_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    UPDATE outbox_events
                    SET status = 'PROCESSED', processed_at = CURRENT_TIMESTAMP
                    WHERE event_id = %s;
                """, (event_id,))
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise e
            finally:
                cursor.close()

    @staticmethod
    def increment_event_retry(event_id: str):
        with get_mysql_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    UPDATE outbox_events
                    SET retry_count = retry_count + 1
                    WHERE event_id = %s;
                """, (event_id,))
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise e
            finally:
                cursor.close()

    @staticmethod
    def get_recent_outbox_events(limit: int = 50) -> List[Dict[str, Any]]:
        """Lay lich su su kien Outbox de giam sat tren Dashboard"""
        with get_mysql_connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute("""
                    SELECT event_id, aggregate_type, aggregate_id, event_type,
                           status, retry_count, created_at, processed_at
                    FROM outbox_events
                    ORDER BY created_at DESC
                    LIMIT %s;
                """, (limit,))
                rows = cursor.fetchall()
                for r in rows:
                    if r.get("created_at"):
                        r["created_at"] = r["created_at"].isoformat()
                    if r.get("processed_at"):
                        r["processed_at"] = r["processed_at"].isoformat()
                return rows
            finally:
                cursor.close()
