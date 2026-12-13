from flask import Blueprint, request, jsonify
from backend.services.product_service import ProductService
from backend.services.review_service import ReviewService
from backend.core.exceptions import ResourceNotFoundException

product_bp = Blueprint("product_bp", __name__, url_prefix="/api/products")

@product_bp.route("/categories", methods=["GET"])
def get_categories():
    """Lay danh sach danh muc thuc te tu MySQL"""
    try:
        categories = ProductService.list_categories()
        return jsonify({"success": True, "data": categories}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@product_bp.route("", methods=["GET"])
def list_products():
    """
    Lay danh sach san pham theo co che Keyset Pagination
    Query params: last_id (int), limit (int), category_id (int)
    """
    try:
        last_id = int(request.args.get("last_id", 0))
        limit = min(int(request.args.get("limit", 20)), 100)
        cat_id = request.args.get("category_id")
        cat_id = int(cat_id) if cat_id else None

        products = ProductService.list_products(last_id=last_id, limit=limit, category_id=cat_id)
        next_cursor = products[-1]["product_id"] if len(products) == limit else None

        return jsonify({
            "success": True,
            "data": products,
            "pagination": {
                "last_id": last_id,
                "limit": limit,
                "next_cursor": next_cursor,
                "has_more": next_cursor is not None
            }
        }), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@product_bp.route("", methods=["POST"])
def create_product():
    """Them san pham moi vao MySQL (ACID + Outbox PRODUCT_CREATED)"""
    try:
        body = request.get_json() or {}
        created = ProductService.create_product(
            category_id=int(body.get("category_id", 1)),
            sku=body.get("sku", ""),
            name=body.get("name", ""),
            base_price=float(body.get("base_price", 0)),
            initial_stock=int(body.get("initial_stock", 10)),
            description=body.get("description", ""),
            image_url=body.get("image_url", "")
        )
        return jsonify({
            "success": True,
            "message": "Them san pham vao MySQL va ghi su kien Outbox thanh cong",
            "data": created
        }), 201
    except ValueError as ve:
        return jsonify({"success": False, "error": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@product_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    """Chi tiet san pham hop nhat Da mo hinh (Polyglot)"""
    try:
        detail = ProductService.get_product_details_polyglot(product_id)
        return jsonify({"success": True, "data": detail}), 200
    except ResourceNotFoundException as rne:
        return jsonify({"success": False, "error": str(rne)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@product_bp.route("/<int:product_id>/reviews", methods=["POST"])
def add_review(product_id: int):
    """Them danh gia san pham vao MongoDB Replica Set"""
    try:
        body = request.get_json() or {}
        user_id = int(body.get("user_id", 1))
        user_name = body.get("user_name", "Anonymous")
        rating = int(body.get("rating", 5))
        title = body.get("title", "")
        comment = body.get("comment", "")
        images = body.get("images", [])

        review = ReviewService.create_review(
            product_id=product_id,
            user_id=user_id,
            user_name=user_name,
            rating=rating,
            title=title,
            comment=comment,
            images=images
        )
        return jsonify({"success": True, "message": "Them review vao MongoDB thanh cong", "data": review}), 201
    except ValueError as ve:
        return jsonify({"success": False, "error": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
