import sys
import os
import threading

# Tu dong inject project root vao sys.path de khong bi loi import khi chay truc tiep
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, send_from_directory, jsonify
from flask_cors import CORS
from backend.core.config import settings
from backend.controllers.product_controller import product_bp
from backend.controllers.order_controller import order_bp
from backend.controllers.admin_controller import admin_bp
from backend.controllers.health_controller import health_bp
from backend.workers.outbox_worker import OutboxWorkerService

def create_app() -> Flask:
    """Application Factory Pattern chuan enterprise"""
    static_folder_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/public"))
    app = Flask(__name__, static_folder=static_folder_path, static_url_path="")
    CORS(app)

    # Dang ky cac Blueprints
    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(health_bp)

    # Route phuc vu Frontend
    src_folder_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend/src"))
    @app.route("/src/<path:filename>")
    def serve_src(filename):
        return send_from_directory(src_folder_path, filename)

    @app.route("/")
    def serve_index():
        index_file = os.path.join(app.static_folder, "index.html")
        if os.path.exists(index_file):
            return send_from_directory(app.static_folder, "index.html")
        return jsonify({
            "project": "He thong TMDT Phan tan Polyglot (CTH574T)",
            "status": "Running",
            "api_docs": ["/api/health", "/api/products", "/api/admin/outbox"]
        })

    # Global Error Handlers
    @app.errorhandler(404)
    def not_found_handler(e):
        return jsonify({"success": False, "error": "Endpoint khong ton tai"}), 404

    @app.errorhandler(500)
    def internal_error_handler(e):
        return jsonify({"success": False, "error": "Loi he thong noi bo"}), 500

    return app

def start_background_daemon():
    """Khoi chay Transactional Outbox Worker trong luong chay rieng"""
    worker_thread = threading.Thread(
        target=OutboxWorkerService.run_loop,
        args=(settings.OUTBOX_POLL_INTERVAL,),
        daemon=True
    )
    worker_thread.start()

app = create_app()

if __name__ == "__main__":
    start_background_daemon()
    print("=" * 70)
    print(f"INFO: Polyglot E-Commerce Backend Engine started.")
    print(f"INFO: API Gateway: http://127.0.0.1:{settings.PORT}")
    print(f"INFO: Environment: {settings.ENV} | MySQL Pool: Active | Mongo Client: Active")
    print("=" * 70)
    app.run(host=settings.HOST, port=settings.PORT, debug=False)
