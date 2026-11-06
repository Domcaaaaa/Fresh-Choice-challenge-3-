"""
VIRTUAL SHOPPING ASSISTANT — owner: assistant developer.

These are STUBS: every endpoint exists and returns example JSON (matching
docs/API.md) so the front end can already use it. Replace each example with
real logic. Table you own: Preference. You read Product, Stock and Purchase
(loyalty purchase history) from models.py.

Idea for recommendations: skip products with the customer's allergens, match
their dietary tags, prefer categories they bought before, only show products
in stock at their store. Start rule-based, add smarter scoring later.
"""
from flask import Blueprint, jsonify, request

bp = Blueprint("assistant", __name__)


@bp.get("/recommendations")
def recommendations():
    # TODO: use ?customer=, ?location= and ?limit= (default 5) to pick products
    return jsonify([{"id": 5, "name": "Bananas (bunch)", "category": "Fruit", "price": 1.89,
                     "allergens": [], "dietary_tags": ["vegan", "vegetarian"],
                     "aisle": "2", "shelf": "A"}])


@bp.get("/products/<int:product_id>/location")
def product_location(product_id):
    # TODO: return aisle, shelf and whether it's in stock at ?location=
    return jsonify({"product_id": product_id, "name": "Bananas (bunch)",
                    "aisle": "2", "shelf": "A", "in_stock": True})


@bp.get("/customers/<int:customer_id>/preferences")
def get_preferences(customer_id):
    # TODO: return the customer's Preference row (empty lists if none)
    return jsonify({"customer_id": customer_id, "dietary_tags": ["vegetarian"], "allergies": ["nuts"]})


@bp.put("/customers/<int:customer_id>/preferences")
def set_preferences(customer_id):
    # TODO: save {"dietary_tags": [...], "allergies": [...]} for this customer
    data = request.get_json(silent=True) or {}
    return jsonify({"customer_id": customer_id,
                    "dietary_tags": data.get("dietary_tags", []),
                    "allergies": data.get("allergies", [])})
