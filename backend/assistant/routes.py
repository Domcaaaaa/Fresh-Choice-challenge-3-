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

from models import db
from errors import error
from models import (
    Location,
    Product,
    Stock,
    Purchase,
    Customer,
    Preference,
    split_tags
)


@bp.get("/recommendations")
def recommendations():
    customer_id = request.args.get("customer", type=int)
    location_id = request.args.get("location", type=int)
    limit = request.args.get("limit", default=5, type=int)

    if customer_id is None or location_id is None:
        return error("customer and location are required", 400)

    if limit < 1:
        return error("minimum of 1 required", 400)

    customer = Customer.query.get(customer_id)
    if not customer:
        return error("customer not found", 404)

    pref = Preference.query.filter_by(customer_id=customer_id).first()

    dietary_tags = [
        tag.lower().strip()
        for tag in split_tags(pref.dietary_tags)
    ] if pref else []

    allergies = [
        allergy.lower().strip()
        for allergy in split_tags(pref.allergies)
    ] if pref else []

    purchases = Purchase.query.filter_by(
        customer_id=customer_id
    ).all()

    preferred_categories = set()

    for purchase in purchases:
        if purchase.product:
            preferred_categories.add(
                purchase.product.category.lower()
            )

    stocks = Stock.query.filter_by(
        location_id=location_id
    ).filter(
        Stock.on_hand > 0
    ).all()

    in_stock_ids = {
        stock.product_id for stock in stocks
    }

    products = Product.query.all()

    recommended = []

    for product in products:

        if product.id not in in_stock_ids:
            continue

        product_allergens = [
            tag.lower().strip()
            for tag in split_tags(product.allergens)
        ]

        product_dietary_tags = [
            tag.lower().strip()
            for tag in split_tags(product.dietary_tags)
        ]

        if any(allergy in product_allergens for allergy in allergies):
            continue

        if dietary_tags and not all(
            tag in product_dietary_tags for tag in dietary_tags
        ):
            continue

        recommended.append(product)

    recommended.sort(
        key=lambda product: (
            product.category.lower() not in preferred_categories
        )
    )

    return jsonify([
        product.to_dict()
        for product in recommended[:limit]
    ])


@bp.get("/products/<int:product_id>/location")
def product_location(product_id):
    location_id = request.args.get("location", type=int)

    if location_id is None:
        return error("location is required", 400)

    product = Product.query.get(product_id)

    if not product:
        return error("product not found", 404)

    stock = Stock.query.filter_by(
        product_id=product_id,
        location_id=location_id
    ).first()

    in_stock = stock is not None and stock.on_hand > 0

    return jsonify({
        "product_id": product.id,
        "name": product.name,
        "aisle": product.aisle,
        "shelf": product.shelf,
        "in_stock": in_stock
    })


@bp.get("/customers/<int:customer_id>/preferences")
def get_preferences(customer_id):
    pref = Preference.query.filter_by(
        customer_id=customer_id
    ).first()

    if pref:
        return jsonify(pref.to_dict())

    return jsonify({
        "customer_id": customer_id,
        "dietary_tags": [],
        "allergies": []
    })


@bp.put("/customers/<int:customer_id>/preferences")
def set_preferences(customer_id):
    customer = Customer.query.get(customer_id)

    if not customer:
        return error("customer not found", 404)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Request body must be a JSON object", 400)

    dietary_tags = data.get("dietary_tags")
    allergies = data.get("allergies")

    if not isinstance(dietary_tags, list) or not isinstance(allergies, list):
        return error("dietary_tags and allergies must be lists", 400)

    if not all(isinstance(tag, str) for tag in dietary_tags):
        return error("Every dietary tag must be text", 400)

    if not all(isinstance(allergy, str) for allergy in allergies):
        return error("Every allergy must be text", 400)

    pref = Preference.query.filter_by(
        customer_id=customer_id
    ).first()

    if not pref:
        pref = Preference(customer_id=customer_id)

    pref.dietary_tags = ",".join(dietary_tags)
    pref.allergies = ",".join(allergies)

    db.session.add(pref)
    db.session.commit()

    return jsonify(pref.to_dict())

#meal plannner bits

@bp.get("/meal-plan")
def meal_plan():
    customer_id = request.args.get("customer", type=int)
    location_id = request.args.get("location", type=int)
    days = request.args.get("days", default=3, type=int)

    if customer_id is None or location_id is None or not 1 <= days <= 7:
        return error("Invalid or missing parameters", 400)

    customer = Customer.query.get(customer_id)
    if not customer:
        return error("customer not found", 404)

    pref = Preference.query.filter_by(
        customer_id=customer_id
    ).first()

    allergies = {
        t.lower().strip()
        for t in split_tags(pref.allergies)
    } if pref else set()

    dietary = {
        t.lower().strip()
        for t in split_tags(pref.dietary_tags)
    } if pref else set()

    categories = {
        p.product.category.lower().strip()
        for p in Purchase.query.filter_by(
            customer_id=customer_id
        ).all()
        if p.product
    }

    stock_ids = {
        s.product_id
        for s in Stock.query.filter_by(
            location_id=location_id
        ).filter(Stock.on_hand > 0).all()
    }
    products = (
        Product.query.filter(Product.id.in_(stock_ids)).all()
        if stock_ids else []
    )

    products = [
        p for p in products
        if not allergies.intersection(
            t.lower().strip()
            for t in split_tags(p.allergens)
        )
        and dietary.issubset(
            t.lower().strip()
            for t in split_tags(p.dietary_tags)
        )
    ]

    # Each meal is built from roles, one product per role, so a meal is
    # e.g. bread + cheese + salad instead of three random products.
    # The first role is the main part: without it the meal is skipped.
    meal_roles = {
        "Breakfast": [
            {"bakery", "bread", "cereal"},
            {"dairy", "dairy alternatives", "yogurt", "cheese"},
            {"fruit"},
        ],
        "Lunch": [
            {"bakery", "bread"},
            {"cheese", "cold cuts"},
            {"salad"},
        ],
        "Dinner": [
            {"pasta", "rice"},
            {"meat", "fish", "meat substitutes"},
            {"vegetables"},
        ],
    }

    # products from categories the customer bought before come first
    products.sort(
        key=lambda p: p.category.lower().strip() not in categories
    )

    def in_categories(allowed):
        return [
            p for p in products
            if p.category.lower().strip() in allowed
        ]

    sauces = in_categories({"sauces", "sauce"})

    meals = []
    unavailable = []

    for day in range(1, days + 1):
        for meal_index, (meal, roles) in enumerate(meal_roles.items()):
            selected = []

            for role_index, allowed in enumerate(roles):
                options = [
                    p for p in in_categories(allowed)
                    if p not in selected
                ]
                if not options:
                    continue
                # rotate per day so the days differ
                pick = (day - 1 + meal_index + role_index) % len(options)
                selected.append(options[pick])

                # pasta gets a sauce when there is one
                if (role_index == 0
                        and options[pick].category.lower().strip() == "pasta"
                        and sauces):
                    selected.append(sauces[(day - 1) % len(sauces)])

            main_found = any(
                p.category.lower().strip() in roles[0] for p in selected
            )
            if not main_found:
                if meal not in unavailable:
                    unavailable.append(meal)
                continue

            meals.append({
                "day": day,
                "meal": meal,
                "products": [
                    {
                        "id": p.id,
                        "name": p.name,
                        "category": p.category
                    }
                    for p in selected
                ]
            })

    return jsonify({
        "customer_id": customer_id,
        "location_id": location_id,
        "days": days,
        "meals": meals,
        "notes": (
            ["No suitable in-stock products for: "
             + ", ".join(unavailable)]
            if unavailable else []
        )
    })
