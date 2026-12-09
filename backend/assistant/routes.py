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

# Amount of a product for one person in one meal, so the plan says
# "75 g" of rice instead of the whole 1 kg bag.
PORTIONS_BY_NAME = {
    "apple": "1 apple",
    "banana": "1 banana",
    "cucumber": "1/2 cucumber",
    "bell pepper": "1 pepper",
    "burger": "1 burger",
    "cherry tomatoes": "100 g",
    "salad bowl": "1 bowl",
    "fillet": "1 fillet (125 g)",
}
PORTIONS_BY_CATEGORY = {
    "bakery": "2 slices",
    "bread": "2 slices",
    "cereal": "40 g",
    "dairy": "200 ml",
    "dairy alternatives": "200 ml",
    "yogurt": "150 g",
    "cheese": "30 g",
    "cold cuts": "3 slices",
    "fruit": "100 g",
    "salad": "75 g",
    "vegetables": "150 g",
    "meat": "125 g",
    "fish": "125 g",
    "meat substitutes": "150 g",
    "pasta": "100 g",
    "rice": "75 g",
    "sauces": "125 g",
    "sauce": "125 g",
    "snacks": "30 g",
}


def portion_for(product):
    name = product.name.lower()
    for keyword, portion in PORTIONS_BY_NAME.items():
        if keyword in name:
            return portion
    return PORTIONS_BY_CATEGORY.get(product.category.lower().strip(), "1 portion")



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

    # Each meal is built from roles, one product per role. A meal can have
    # several options (e.g. a cereal bowl or bread for breakfast); the first
    # role of an option is its main part and must be available.
    meal_options = {
        "Breakfast": [
            [{"cereal"}, {"dairy", "dairy alternatives", "yogurt"}, {"fruit"}],
            [{"bakery", "bread"}, {"cheese", "cold cuts"}, {"fruit"}],
        ],
        "Lunch": [
            # salad bowl: salad + protein + a second salad item
            [{"salad"}, {"fish", "cold cuts", "meat substitutes", "cheese"}, {"salad"}],
            # sandwich, only when there is no salad in stock
            [{"bakery", "bread"}, {"cheese", "cold cuts"}, {"salad"}],
        ],
        "Dinner": [
            [{"pasta", "rice"}, {"meat", "fish", "meat substitutes"}, {"vegetables"}],
        ],
    }
    # breakfast alternates between its options, lunch always prefers a salad
    rotate_options = {"Breakfast"}

    # extra rules for the salad bowl: leaves as the base, tomatoes or
    # cucumber on top, and no burgers in a salad
    salad_bowl = meal_options["Lunch"][0]

    def role_filter(roles, role_index, product):
        if roles is not salad_bowl:
            return True
        name = product.name.lower()
        if role_index == 0:
            return "salad" in name
        if role_index == 1:
            return "burger" not in name
        return "salad" not in name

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
        for meal_index, (meal, options) in enumerate(meal_options.items()):
            possible = [
                o for o in options
                if any(role_filter(o, 0, p) for p in in_categories(o[0]))
            ]
            if not possible:
                if meal not in unavailable:
                    unavailable.append(meal)
                continue
            if meal in rotate_options:
                roles = possible[(day - 1) % len(possible)]
            else:
                roles = possible[0]

            selected = []
            for role_index, allowed in enumerate(roles):
                choices = [
                    p for p in in_categories(allowed)
                    if p not in selected
                    and role_filter(roles, role_index, p)
                ]
                if not choices:
                    continue
                # rotate per day so the days differ
                pick = (day - 1 + meal_index + role_index) % len(choices)
                selected.append(choices[pick])

                # pasta gets a sauce when there is one
                if (role_index == 0
                        and choices[pick].category.lower().strip() == "pasta"
                        and sauces):
                    selected.append(sauces[(day - 1) % len(sauces)])

            meals.append({
                "day": day,
                "meal": meal,
                "products": [
                    {
                        "id": p.id,
                        "name": p.name,
                        "category": p.category,
                        "portion": portion_for(p)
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
