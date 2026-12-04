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
from models import error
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
        return error("customer and location are required"), 
    if limit <1:
        return error ("minimum of 1 required"), 
    customer = Customer.query.get(customer_id)
    if not customer:
        return error("customer not found"),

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

        #tags and allergy + remove tagged products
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
        return error("location is required"), 

    product = Product.query.get(product_id)

    if not product:
        return error("product not found"), 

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
 
#checking the customer selections
@bp.get("/customers/<int:customer_id>/preferences")
def get_preferences(customer_id):
    pref = Preference.query.filter_by(customer_id=customer_id).first()
    if pref:
        return jsonify(pref.to_dict())

    return jsonify({
        "customer_id" : customer_id,
        "dietary_tags": [],
        "allergies" : []  

    })

     
@bp.put("/customers/<int:customer_id>/preferences")
def set_preferences(customer_id):
    data = request.get_json(silent=True)

    
    if not isinstance(data, dict):
        return error("Request body must be a JSON object"), 

    dietary_tags = data.get("dietary_tags")
    allergies = data.get("allergies")
    if not isinstance(dietary_tags, list) or not isinstance(allergies, list):
        return error("dietary_tags and allergies must be lists"), 

    
    pref = Preference.query.filter_by(customer_id=customer_id).first()
    if not pref:
        pref = Preference(customer_id=customer_id)

    
    pref.dietary_tags = ",".join(dietary_tags)
    pref.allergies = ",".join(allergies)

    
    db.session.add(pref)
    db.session.commit()
    return jsonify(pref.to_dict())

    
    
