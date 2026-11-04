"""
INVENTORY — owner: inventory developer.
Endpoints are documented in docs/API.md. Starting versions work; extend them.
"""
from datetime import date, timedelta

from flask import Blueprint, jsonify, request

from errors import error
from extensions import db
from models import Product, Stock

bp = Blueprint("inventory", __name__)


@bp.get("/products")
def list_products():
    query = Product.query
    category = request.args.get("category")
    if category:
        query = query.filter_by(category=category)
    return jsonify([p.to_dict() for p in query.order_by(Product.name).all()])


@bp.get("/products/<int:product_id>")
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("Product not found", 404)
    return jsonify(product.to_dict())


@bp.get("/stock")
def list_stock():
    location_id = request.args.get("location", type=int)
    if location_id is None:
        return error("Query parameter 'location' is required")
    rows = Stock.query.filter_by(location_id=location_id).all()
    return jsonify([s.to_dict() for s in rows])


@bp.post("/stock/delivery")
def register_delivery():
    """Body: {"location_id": 1, "product_id": 3, "quantity": 20, "expiry_date": "2026-11-20"}"""
    data = request.get_json(silent=True) or {}
    try:
        location_id = int(data["location_id"])
        product_id = int(data["product_id"])
        quantity = int(data["quantity"])
    except (KeyError, TypeError, ValueError):
        return error("location_id, product_id and quantity are required numbers")
    if quantity <= 0:
        return error("quantity must be positive")

    stock = Stock.query.filter_by(location_id=location_id, product_id=product_id).first()
    if stock is None:
        if db.session.get(Product, product_id) is None:
            return error("Product not found", 404)
        stock = Stock(location_id=location_id, product_id=product_id, on_hand=0, reserved=0)
        db.session.add(stock)

    stock.on_hand += quantity
    if data.get("expiry_date"):
        stock.expiry_date = date.fromisoformat(data["expiry_date"])
    db.session.commit()
    return jsonify(stock.to_dict()), 201


# TODO (inventory): POST /stock/waste  — register thrown-away products


@bp.get("/stock/alerts")
def stock_alerts():
    """Low stock and products that expire within 2 days, optionally per location."""
    query = Stock.query
    location_id = request.args.get("location", type=int)
    if location_id is not None:
        query = query.filter_by(location_id=location_id)

    soon = date.today() + timedelta(days=2)
    low, expiring = [], []
    for s in query.all():
        if s.available <= s.min_level:
            low.append(s.to_dict())
        if s.expiry_date and s.expiry_date <= soon and s.on_hand > 0:
            expiring.append(s.to_dict())
    return jsonify({"low_stock": low, "expiring_soon": expiring})
