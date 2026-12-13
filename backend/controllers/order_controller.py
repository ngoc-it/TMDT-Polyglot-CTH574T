from flask import Blueprint, request, jsonify
from backend.services.order_service import OrderService
from backend.core.exceptions import InsufficientInventoryException, ResourceNotFoundException

order_bp = Blueprint("order_bp", __name__, url_prefix="/api/orders")

@order_bp.route("", methods=["GET"])
def get_orders():
    """Lay lich su don hang"""
    try:
        user_id = int(request.args.get("user_id", 1))
        orders = OrderService.list_user_orders(user_id=user_id)
        return jsonify({"success": True, "count": len(orders), "data": orders}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@order_bp.route("", methods=["POST"])
def place_order():
    """Giao dich dat hang ACID tren MySQL Group Replication"""
    try:
        body = request.get_json() or {}
        user_id = int(body.get("user_id", 1))
        items = body.get("items", [])
        payment_method = body.get("payment_method", "MOCK_BANKING")

        order_res = OrderService.place_order(user_id=user_id, items=items, payment_method=payment_method)
        return jsonify({
            "success": True,
            "message": "Giao dich dat hang thanh cong (Transaction Committed)",
            "data": order_res
        }), 201
    except (InsufficientInventoryException, ResourceNotFoundException, ValueError) as client_err:
        return jsonify({"success": False, "error": str(client_err)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": f"Loi he thong giao dich: {str(e)}"}), 500
