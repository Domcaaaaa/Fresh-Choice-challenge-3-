"""
ORDERS / CLICK & COLLECT — owner: customer service developer.
Endpoints are documented in docs/API.md.

Stock reservation:
  place order   -> reserved += qty
  collected     -> on_hand -= qty, reserved -= qty
  cancelled     -> reserved -= qty
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

from errors import error
from extensions import db
from models import Customer, Location, Order, OrderLine, Stock

bp = Blueprint("orders", __name__)

ALLOWED_TRANSITIONS = {
    "placed": {"ready", "cancelled"},
    "ready": {"collected", "cancelled"},
}


@bp.get("/locations")
def list_locations():
    return jsonify([l.to_dict() for l in Location.query.all()])


@bp.post("/orders")
def place_order():
    """Body: {"customer_id": 2, "location_id": 1, "pickup_time": "2026-11-10T17:00",
              "lines": [{"product_id": 1, "quantity": 2}]}"""
    data = request.get_json(silent=True) or {}
    try:
        customer_id = int(data["customer_id"])
        location_id = int(data["location_id"])
        pickup_time = datetime.fromisoformat(data["pickup_time"])
        lines = data["lines"]
    except (KeyError, TypeError, ValueError):
        return error("customer_id, location_id, pickup_time and lines are required")
    if not lines:
        return error("An order needs at least one product")
    if db.session.get(Customer, customer_id) is None:
        return error("Customer not found", 404)

    order = Order(customer_id=customer_id, location_id=location_id, pickup_time=pickup_time)

    # Everything below happens in one transaction: either every line is
    # reserved, or nothing is (rollback), so two orders can't take the last item.
    for line in lines:
        product_id, quantity = int(line["product_id"]), int(line["quantity"])
        stock = Stock.query.filter_by(location_id=location_id, product_id=product_id).first()
        if stock is None or stock.available < quantity:
            db.session.rollback()
            return error(f"Not enough stock for product {product_id}", 409)
        stock.reserved += quantity
        order.lines.append(OrderLine(product_id=product_id, quantity=quantity))

    db.session.add(order)
    db.session.commit()
    return jsonify(order.to_dict()), 201


@bp.get("/orders/<int:order_id>")
def get_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return error("Order not found", 404)
    return jsonify(order.to_dict())


@bp.get("/orders")
def list_orders():
    """?location=1&status=placed  (staff pick list)  or  ?customer=2  (my orders)"""
    query = Order.query
    for arg, column in (("location", "location_id"), ("customer", "customer_id")):
        value = request.args.get(arg, type=int)
        if value is not None:
            query = query.filter_by(**{column: value})
    status = request.args.get("status")
    if status:
        query = query.filter_by(status=status)
    return jsonify([o.to_dict() for o in query.order_by(Order.pickup_time).all()])


@bp.patch("/orders/<int:order_id>/status")
def update_status(order_id):
    """Body: {"status": "ready" | "collected" | "cancelled"}"""
    order = db.session.get(Order, order_id)
    if order is None:
        return error("Order not found", 404)
    new_status = (request.get_json(silent=True) or {}).get("status")
    if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        return error(f"Cannot change status from '{order.status}' to '{new_status}'")

    if new_status in ("collected", "cancelled"):
        for line in order.lines:
            stock = Stock.query.filter_by(location_id=order.location_id,
                                          product_id=line.product_id).first()
            stock.reserved -= line.quantity
            if new_status == "collected":
                stock.on_hand -= line.quantity

    order.status = new_status
    db.session.commit()
    return jsonify(order.to_dict())


# TODO (orders): POST /login — check email + password, return customer with role
