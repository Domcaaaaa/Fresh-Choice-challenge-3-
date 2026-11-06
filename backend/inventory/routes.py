"""
INVENTORY — owner: inventory developer.

These are STUBS: every endpoint exists and returns example JSON (matching
docs/API.md) so the front end can already use it. Replace each example with
real database logic. Tables you own: Location, Product, Stock, Purchase (models.py).
"""
from flask import Blueprint, jsonify, request

bp = Blueprint("inventory", __name__)

EXAMPLE_PRODUCT = {
    "id": 1, "name": "Sourdough bread", "category": "Bakery", "price": 3.49,
    "allergens": ["gluten"], "dietary_tags": ["vegan", "vegetarian"], "aisle": "1", "shelf": "A",
}
EXAMPLE_STOCK = {
    "product_id": 1, "product_name": "Sourdough bread", "location_id": 1,
    "on_hand": 40, "min_level": 5, "expiry_date": "2026-11-06",
}


@bp.get("/locations")
def list_locations():
    # TODO: return all locations from the database
    return jsonify([{"id": 1, "name": "FreshChoice Flagship", "town": "Veldhoven",
                     "opening_hours": "Mon-Sat 08:00-21:00, Sun 12:00-18:00"}])


@bp.get("/products")
def list_products():
    # TODO: return all products, filtered by ?category= if given
    return jsonify([EXAMPLE_PRODUCT])


@bp.get("/products/<int:product_id>")
def get_product(product_id):
    # TODO: return one product, or 404 {"error": "Product not found"}
    return jsonify(EXAMPLE_PRODUCT)


@bp.get("/stock")
def list_stock():
    # TODO: return stock rows for ?location= (400 if missing)
    return jsonify([EXAMPLE_STOCK])


@bp.post("/stock/delivery")
def register_delivery():
    # TODO: read {"location_id", "product_id", "quantity", "expiry_date"},
    #       increase on_hand, return the updated stock row
    data = request.get_json(silent=True) or {}
    return jsonify(EXAMPLE_STOCK), 201


@bp.post("/stock/sale")
def register_sale():
    # TODO: read {"location_id", "product_id", "quantity", "customer_id" (optional)},
    #       decrease on_hand (409 if not enough), save a Purchase row,
    #       return the updated stock row
    data = request.get_json(silent=True) or {}
    return jsonify(EXAMPLE_STOCK), 201


@bp.get("/stock/alerts")
def stock_alerts():
    # TODO: low stock (on_hand <= min_level) and products expiring within 2 days,
    #       optionally for ?location=
    return jsonify({"low_stock": [EXAMPLE_STOCK], "expiring_soon": [EXAMPLE_STOCK]})


# TODO: POST /stock/waste — register thrown-away products
