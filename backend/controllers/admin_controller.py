import time
from flask import Blueprint, jsonify
from backend.repositories.mysql.outbox_repository import OutboxRepository
from backend.repositories.mysql.product_repository import ProductRepository
from backend.repositories.mongo.review_repository import ReviewRepository
from backend.workers.outbox_worker import OutboxWorkerService

admin_bp = Blueprint("admin_bp", __name__, url_prefix="/api/admin")

@admin_bp.route("/dashboard", methods=["GET"])
def get_polyglot_dashboard():
    """Thong ke tong hop da mo hinh: Doanh thu/Don hang (MySQL) + Danh gia/Catalog (MongoDB)"""
    t0 = time.perf_counter()
    try:
        mysql_stats = ProductRepository.get_mysql_dashboard_metrics()
    except Exception as e:
        return jsonify({"success": False, "error": f"MySQL Dashboard Error: {str(e)}"}), 500

    try:
        mongo_stats = ReviewRepository.get_global_review_metrics()
    except Exception as e:
        mongo_stats = {
            "total_reviews": 0,
            "average_rating": 0.0,
            "catalog_synced_count": 0,
            "status": f"DEGRADED: {str(e)}"
        }

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    return jsonify({
        "success": True,
        "data": {
            "mysql": mysql_stats,
            "mongodb": mongo_stats,
            "query_time_ms": elapsed_ms
        }
    }), 200

@admin_bp.route("/outbox", methods=["GET"])
def get_outbox_events():
    """Xem danh sach cac su kien Outbox dang cho hoac da xu ly"""
    try:
        events = OutboxRepository.get_recent_outbox_events(limit=50)
        return jsonify({"success": True, "count": len(events), "data": events}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@admin_bp.route("/outbox/sync-now", methods=["POST"])
def trigger_outbox_sync():
    """Kich hoat dong bo ngay lap tuc thu cong"""
    try:
        count = OutboxWorkerService.process_pending_batch()
        return jsonify({"success": True, "processed_count": count}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
