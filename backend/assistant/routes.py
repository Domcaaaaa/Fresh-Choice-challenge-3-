"""
VIRTUAL SHOPPING ASSISTANT — owner: assistant developer.
Endpoints are documented in docs/API.md.

Recommendations start rule-based (no machine learning):
  1. never recommend products containing the customer's allergens
  2. prefer products matching their dietary tags
  3. prefer categories they bought before
  4. only recommend products in stock at the chosen location
"""
from collections import Counter

from flask import Blueprint, jsonify, request

from errors import error
from extensions import db
from models import Customer, Order, Preference, Product, Stock

bp = Blueprint("assistant", __name__)


@bp.get("/customers/<int:customer_id>/preferences")
def get_preferences(customer_id):
    pref = db.session.get(Preference, customer_id)
    if pref is None:
        return jsonify({"customer_id": customer_id, "dietary_tags": [], "allergies": []})
    return jsonify(pref.to_dict())


@bp.put("/customers/<int:customer_id>/preferences")
def set_preferences(customer_id):
    """Body: {"dietary_tags": ["vegetarian"], "allergies": ["nuts"]}"""
    if db.session.get(Customer, customer_id) is None:
        return error("Customer not found", 404)
    data = request.get_json(silent=True) or {}
    pref = db.session.get(Preference, customer_id) or Preference(customer_id=customer_id)
    pref.dietary_tags = ",".join(data.get("dietary_tags", []))
    pref.allergies = ",".join(data.get("allergies", []))
    db.session.add(pref)
    db.session.commit()
    return jsonify(pref.to_dict())


@bp.get("/products/<int:product_id>/location")
def product_location(product_id):
    """Where is this product in the store, and is it in stock? ?location=1"""
    product = db.session.get(Product, product_id)
    if product is None:
        return error("Product not found", 404)
    location_id = request.args.get("location", type=int)
    stock = None
    if location_id is not None:
        stock = Stock.query.filter_by(product_id=product_id, location_id=location_id).first()
    return jsonify({
        "product_id": product.id,
        "name": product.name,
        "aisle": product.aisle,
        "shelf": product.shelf,
        "in_stock": bool(stock and stock.available > 0),
    })


@bp.get("/recommendations")
def recommendations():
    """?customer=2&location=1&limit=5"""
    customer_id = request.args.get("customer", type=int)
    location_id = request.args.get("location", type=int)
    limit = request.args.get("limit", default=5, type=int)
    if customer_id is None or location_id is None:
        return error("Query parameters 'customer' and 'location' are required")

    pref = db.session.get(Preference, customer_id)
    allergies = set(pref.to_dict()["allergies"]) if pref else set()
    diet = set(pref.to_dict()["dietary_tags"]) if pref else set()

    bought = Counter()
    for order in Order.query.filter_by(customer_id=customer_id).all():
        for line in order.lines:
            bought[line.product.category] += line.quantity

    scored = []
    for stock in Stock.query.filter_by(location_id=location_id).all():
        p = stock.product
        info = p.to_dict()
        if stock.available <= 0 or allergies & set(info["allergens"]):
            continue
        if diet and not diet <= set(info["dietary_tags"]):
            continue
        score = bought[p.category]
        # TODO (assistant): improve scoring, e.g. "customers who bought X also bought Y"
        scored.append((score, info))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return jsonify([info for _score, info in scored[:limit]])
