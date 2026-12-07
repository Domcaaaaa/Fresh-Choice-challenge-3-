"""
INVENTORY — owner: inventory developer.

These are STUBS: every endpoint exists and returns example JSON (matching
docs/API.md) so the front end can already use it. Replace each example with
real database logic. Tables you own: Location, Product, Stock, Purchase (models.py).
"""
from flask import Blueprint, jsonify, request
from models import (
    Stock, Location, Product, StockBatch,
    Purchase, Customer, WasteRecord, Reservation, ReservationItem, ReservationAllocation
)
from sqlalchemy import text
from extensions import db
from datetime import date, timedelta, datetime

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
    locations = Location.query.order_by(Location.id).all()

    return jsonify([location.to_dict() for location in locations])


@bp.get("/products")
def list_products():
    category = request.args.get("category")

    query = Product.query

    if category:
        query = query.filter_by(category=category)

    products = query.order_by(Product.id).all()

    return jsonify([product.to_dict() for product in products])


@bp.get("/products/<int:product_id>")
def get_product(product_id):
    product = db.session.get(Product, product_id)

    if product is None:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(product.to_dict())


@bp.get("/stock")
def list_stock():
    location_id = request.args.get("location", type=int)

    if location_id is None or location_id < 1:
        return jsonify({"error": "A valid location is required"}), 400

    if db.session.get(Location, location_id) is None:
        return jsonify({"error": "Location not found"}), 404

    stock_rows = Stock.query.filter_by(
        location_id=location_id
    ).order_by(Stock.product_id).all()

    response_rows = []
    today = date.today()

    for stock in stock_rows:
        batches = StockBatch.query.filter_by(
            location_id=location_id,
            product_id=stock.product_id
        ).all()

        reserved_total = 0
        available_total = 0

        for batch in batches:
            held = db.session.query(
                db.func.coalesce(
                    db.func.sum(ReservationAllocation.quantity), 0
                )
            ).join(
                ReservationItem,
                ReservationAllocation.reservation_item_id
                == ReservationItem.id
            ).join(
                Reservation,
                ReservationItem.reservation_id == Reservation.id
            ).filter(
                ReservationAllocation.batch_id == batch.id,
                Reservation.status == "active"
            ).scalar()

            reserved_total += held

            if (
                batch.expiry_date is None
                or batch.expiry_date >= today
            ):
                available_total += max(
                    0, batch.remaining_quantity - held
                )

        row = stock.to_dict()
        row["reserved"] = reserved_total
        row["available"] = available_total
        response_rows.append(row)

    return jsonify(response_rows)


@bp.post("/stock/delivery")
def register_delivery():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    location_id = data.get("location_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity")

    for name, value in [
        ("location_id", location_id),
        ("product_id", product_id),
        ("quantity", quantity)
    ]:
        if type(value) is not int or value <= 0:
            return jsonify({
                "error": f"{name} must be a positive whole number"
            }), 400

    if db.session.get(Location, location_id) is None:
        return jsonify({"error": "Location not found"}), 404

    if db.session.get(Product, product_id) is None:
        return jsonify({"error": "Product not found"}), 404

    expiry_date = None
    expiry_text = data.get("expiry_date")

    if expiry_text is not None:
        try:
            expiry_date = date.fromisoformat(expiry_text)
        except (TypeError, ValueError):
            return jsonify({
                "error": "expiry_date must use YYYY-MM-DD"
            }), 400

    try:
        stock = Stock.query.filter_by(
            location_id=location_id,
            product_id=product_id
        ).first()

        if stock is None:
            stock = Stock(
                location_id=location_id,
                product_id=product_id,
                on_hand=quantity
            )
            db.session.add(stock)
        else:
            stock.on_hand = Stock.on_hand + quantity

        batch = StockBatch(
            location_id=location_id,
            product_id=product_id,
            remaining_quantity=quantity,
            expiry_date=expiry_date
        )
        db.session.add(batch)
        db.session.flush()

        # Keep the nearest batch expiry in the existing stock response.
        stock.expiry_date = db.session.query(
            db.func.min(StockBatch.expiry_date)
        ).filter(
            StockBatch.location_id == location_id,
            StockBatch.product_id == product_id,
            StockBatch.remaining_quantity > 0
        ).scalar()

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return jsonify(stock.to_dict()), 201


@bp.post("/stock/sale")
def register_sale():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    location_id = data.get("location_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity")
    customer_id = data.get("customer_id")

    for name, value in [
        ("location_id", location_id),
        ("product_id", product_id),
        ("quantity", quantity)
    ]:
        if type(value) is not int or value <= 0:
            return jsonify({
                "error": f"{name} must be a positive whole number"
            }), 400

    if customer_id is not None:
        if type(customer_id) is not int or customer_id <= 0:
            return jsonify({
                "error": "customer_id must be a positive whole number"
            }), 400

    def reject(message, status):
        db.session.rollback()
        return jsonify({"error": message}), status

    try:
        # SQLite: prevent another writer changing stock during this sale.
        db.session.execute(text("BEGIN IMMEDIATE"))

        if db.session.get(Location, location_id) is None:
            return reject("Location not found", 404)

        if db.session.get(Product, product_id) is None:
            return reject("Product not found", 404)

        if customer_id is not None:
            if db.session.get(Customer, customer_id) is None:
                return reject("Customer not found", 404)

        stock = Stock.query.filter_by(
            location_id=location_id,
            product_id=product_id
        ).first()

        batches = StockBatch.query.filter(
            StockBatch.location_id == location_id,
            StockBatch.product_id == product_id,
            StockBatch.remaining_quantity > 0
        ).order_by(
            StockBatch.expiry_date.is_(None),
            StockBatch.expiry_date,
            StockBatch.id
        ).all()

        batch_total = sum(b.remaining_quantity for b in batches)

        if stock is None:
            return reject("Stock not found", 404)

        if stock.on_hand != batch_total:
            return reject("Stock and batch quantities do not match", 409)

        sellable_batches = [
            b for b in batches
            if b.expiry_date is None or b.expiry_date >= date.today()
        ]

        available_batches = []

        for batch in sellable_batches:
            held = db.session.query(
                db.func.coalesce(
                    db.func.sum(ReservationAllocation.quantity), 0
                )
            ).join(
                ReservationItem,
                ReservationAllocation.reservation_item_id
                == ReservationItem.id
            ).join(
                Reservation,
                ReservationItem.reservation_id == Reservation.id
            ).filter(
                ReservationAllocation.batch_id == batch.id,
                Reservation.status == "active"
            ).scalar()

            if held > batch.remaining_quantity:
                return reject("Reserved quantities exceed batch stock", 409)

            available_batches.append(
                (batch, batch.remaining_quantity - held)
            )

        available = sum(amount for _, amount in available_batches)

        if quantity > available:
            return reject("Not enough available stock", 409)

        remaining = quantity

        for batch, available_quantity in available_batches:
            taken = min(available_quantity, remaining)
            batch.remaining_quantity -= taken
            remaining -= taken

            if remaining == 0:
                break

        stock.on_hand -= quantity

        dates = [
            b.expiry_date for b in batches
            if b.remaining_quantity > 0 and b.expiry_date is not None
        ]
        stock.expiry_date = min(dates) if dates else None

        purchase = Purchase(
            location_id=location_id,
            product_id=product_id,
            customer_id=customer_id,
            quantity=quantity
        )
        db.session.add(purchase)

        db.session.commit()

        return jsonify(stock.to_dict()), 201

    except Exception:
        db.session.rollback()
        raise


@bp.get("/stock/alerts")
def stock_alerts():
    stock_query = Stock.query
    batch_query = StockBatch.query.filter(
        StockBatch.remaining_quantity > 0
    )

    if "location" in request.args:
        location_id = request.args.get("location", type=int)

        if location_id is None or location_id < 1:
            return jsonify({
                "error": "A valid location is required"
            }), 400

        if db.session.get(Location, location_id) is None:
            return jsonify({"error": "Location not found"}), 404

        stock_query = stock_query.filter_by(
            location_id=location_id
        )
        batch_query = batch_query.filter_by(
            location_id=location_id
        )

    today = date.today()
    cutoff = today + timedelta(days=2)

    low_stock = stock_query.filter(
        Stock.on_hand <= Stock.min_level
    ).order_by(Stock.location_id, Stock.product_id).all()

    expiring_soon = batch_query.filter(
        StockBatch.expiry_date >= today,
        StockBatch.expiry_date <= cutoff
    ).order_by(
        StockBatch.expiry_date,
        StockBatch.id
    ).all()

    expired = batch_query.filter(
        StockBatch.expiry_date < today
    ).order_by(
        StockBatch.expiry_date,
        StockBatch.id
    ).all()

    def batch_to_dict(batch):
        product = db.session.get(Product, batch.product_id)

        return {
            "batch_id": batch.id,
            "product_id": batch.product_id,
            "product_name": product.name,
            "location_id": batch.location_id,
            "remaining_quantity": batch.remaining_quantity,
            "expiry_date": batch.expiry_date.isoformat()
        }

    return jsonify({
        "low_stock": [stock.to_dict() for stock in low_stock],
        "expiring_soon": [
            batch_to_dict(batch) for batch in expiring_soon
        ],
        "expired": [
            batch_to_dict(batch) for batch in expired
        ]
    })


@bp.post("/stock/waste")
def register_waste():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    batch_id = data.get("batch_id")
    quantity = data.get("quantity")
    reason = data.get("reason")

    for name, value in [
        ("batch_id", batch_id),
        ("quantity", quantity)
    ]:
        if type(value) is not int or value <= 0:
            return jsonify({
                "error": f"{name} must be a positive whole number"
            }), 400

    if not isinstance(reason, str):
        return jsonify({"error": "A reason is required"}), 400

    reason = reason.strip()

    if not reason or len(reason) > 300:
        return jsonify({
            "error": "Reason must contain 1 to 300 characters"
        }), 400

    def reject(message, status):
        db.session.rollback()
        return jsonify({"error": message}), status

    try:
        db.session.execute(text("BEGIN IMMEDIATE"))

        batch = db.session.get(StockBatch, batch_id)

        if batch is None:
            return reject("Batch not found", 404)

        stock = Stock.query.filter_by(
            location_id=batch.location_id,
            product_id=batch.product_id
        ).first()

        if stock is None:
            return reject("Stock not found", 404)

        batches = StockBatch.query.filter_by(
            location_id=batch.location_id,
            product_id=batch.product_id
        ).all()

        batch_total = sum(b.remaining_quantity for b in batches)

        if stock.on_hand != batch_total:
            return reject("Stock and batch quantities do not match", 409)

        if quantity > batch.remaining_quantity:
            return reject("Not enough stock in this batch", 409)

        held = db.session.query(
            db.func.coalesce(
                db.func.sum(ReservationAllocation.quantity), 0
            )
        ).join(
            ReservationItem,
            ReservationAllocation.reservation_item_id
            == ReservationItem.id
        ).join(
            Reservation,
            ReservationItem.reservation_id == Reservation.id
        ).filter(
            ReservationAllocation.batch_id == batch.id,
            Reservation.status == "active"
        ).scalar()

        if held > batch.remaining_quantity:
            return reject("Reserved quantities exceed batch stock", 409)

        if quantity > batch.remaining_quantity - held:
            return reject("Cannot remove stock held by reservations", 409)
        batch.remaining_quantity -= quantity
        stock.on_hand -= quantity

        dates = [
            b.expiry_date for b in batches
            if b.remaining_quantity > 0 and b.expiry_date is not None
        ]
        stock.expiry_date = min(dates) if dates else None

        waste = WasteRecord(
            batch_id=batch_id,
            quantity=quantity,
            reason=reason
        )
        db.session.add(waste)

        db.session.commit()

        return jsonify(stock.to_dict()), 201

    except Exception:
        db.session.rollback()
        raise


@bp.get("/stock/batches")
def list_stock_batches():
    location_id = request.args.get("location", type=int)
    product_id = request.args.get("product", type=int)

    if location_id is None or location_id < 1:
        return jsonify({
            "error": "A valid location is required"
        }), 400

    if product_id is None or product_id < 1:
        return jsonify({
            "error": "A valid product is required"
        }), 400

    if db.session.get(Location, location_id) is None:
        return jsonify({"error": "Location not found"}), 404

    if db.session.get(Product, product_id) is None:
        return jsonify({"error": "Product not found"}), 404

    batches = StockBatch.query.filter(
        StockBatch.location_id == location_id,
        StockBatch.product_id == product_id,
        StockBatch.remaining_quantity > 0
    ).order_by(
        StockBatch.expiry_date.is_(None),
        StockBatch.expiry_date,
        StockBatch.id
    ).all()

    return jsonify([
        {
            "id": batch.id,
            "product_id": batch.product_id,
            "location_id": batch.location_id,
            "remaining_quantity": batch.remaining_quantity,
            "expiry_date": (
                batch.expiry_date.isoformat()
                if batch.expiry_date else None
            )
        }
        for batch in batches
    ])

@bp.post("/reservations")
def create_reservation():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    location_id = data.get("location_id")
    customer_id = data.get("customer_id")
    items = data.get("items")

    if type(location_id) is not int or location_id <= 0:
        return jsonify({"error": "A valid location is required"}), 400

    if customer_id is not None:
        if type(customer_id) is not int or customer_id <= 0:
            return jsonify({"error": "A valid customer is required"}), 400

    if not isinstance(items, list) or not items:
        return jsonify({"error": "At least one item is required"}), 400

    seen_products = set()

    for item in items:
        if not isinstance(item, dict):
            return jsonify({"error": "Each item must be an object"}), 400

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        if type(product_id) is not int or product_id <= 0:
            return jsonify({"error": "Invalid product_id"}), 400

        if type(quantity) is not int or quantity <= 0:
            return jsonify({"error": "Invalid quantity"}), 400

        if product_id in seen_products:
            return jsonify({"error": "Duplicate product"}), 400

        seen_products.add(product_id)

    def reject(message, status):
        db.session.rollback()
        return jsonify({"error": message}), status

    try:
        # Keep availability checks and allocations in one transaction.
        db.session.execute(text("BEGIN IMMEDIATE"))

        if db.session.get(Location, location_id) is None:
            return reject("Location not found", 404)

        if customer_id is not None:
            if db.session.get(Customer, customer_id) is None:
                return reject("Customer not found", 404)

        reservation = Reservation(
            location_id=location_id,
            customer_id=customer_id,
            status="active"
        )
        db.session.add(reservation)
        db.session.flush()

        response_items = []

        for requested in items:
            product_id = requested["product_id"]
            quantity = requested["quantity"]

            if db.session.get(Product, product_id) is None:
                return reject("Product not found", 404)

            stock = Stock.query.filter_by(
                location_id=location_id,
                product_id=product_id
            ).first()

            batches = StockBatch.query.filter(
                StockBatch.location_id == location_id,
                StockBatch.product_id == product_id,
                StockBatch.remaining_quantity > 0
            ).order_by(
                StockBatch.expiry_date.is_(None),
                StockBatch.expiry_date,
                StockBatch.id
            ).all()

            batch_total = sum(b.remaining_quantity for b in batches)

            if stock is None:
                return reject("Stock not found", 409)

            if stock.on_hand != batch_total:
                return reject("Stock and batch quantities do not match", 409)

            available_batches = []

            for batch in batches:
                if (
                    batch.expiry_date is not None
                    and batch.expiry_date < date.today()
                ):
                    continue

                held = db.session.query(
                    db.func.coalesce(
                        db.func.sum(ReservationAllocation.quantity), 0
                    )
                ).join(
                    ReservationItem,
                    ReservationAllocation.reservation_item_id
                    == ReservationItem.id
                ).join(
                    Reservation,
                    ReservationItem.reservation_id == Reservation.id
                ).filter(
                    ReservationAllocation.batch_id == batch.id,
                    Reservation.status == "active"
                ).scalar()

                if held > batch.remaining_quantity:
                    return reject("Reserved quantities exceed batch stock", 409)

                available_batches.append(
                    (batch, batch.remaining_quantity - held)
                )

            available = sum(amount for _, amount in available_batches)

            if quantity > available:
                return reject("Not enough available stock", 409)

            reservation_item = ReservationItem(
                reservation_id=reservation.id,
                product_id=product_id,
                quantity=quantity
            )
            db.session.add(reservation_item)
            db.session.flush()

            remaining = quantity
            allocations = []

            for batch, available_quantity in available_batches:
                taken = min(available_quantity, remaining)

                if taken == 0:
                    continue

                db.session.add(ReservationAllocation(
                    reservation_item_id=reservation_item.id,
                    batch_id=batch.id,
                    quantity=taken
                ))
                allocations.append({
                    "batch_id": batch.id,
                    "quantity": taken
                })
                remaining -= taken

                if remaining == 0:
                    break

            response_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "allocations": allocations
            })

        reservation_id = reservation.id
        db.session.commit()

        return jsonify({
            "id": reservation_id,
            "location_id": location_id,
            "customer_id": customer_id,
            "status": "active",
            "items": response_items
        }), 201

    except Exception:
        db.session.rollback()
        raise

@bp.post("/reservations/<int:reservation_id>/cancel")
def cancel_reservation(reservation_id):
    try:
        db.session.execute(text("BEGIN IMMEDIATE"))

        reservation = db.session.get(Reservation, reservation_id)

        if reservation is None:
            db.session.rollback()
            return jsonify({"error": "Reservation not found"}), 404

        if reservation.status == "collected":
            db.session.rollback()
            return jsonify({
                "error": "A collected reservation cannot be cancelled"
            }), 409

        if reservation.status == "active":
            reservation.status = "cancelled"
            reservation.completed_at = datetime.utcnow()

        db.session.commit()

        return jsonify({
            "id": reservation_id,
            "status": "cancelled"
        }), 200

    except Exception:
        db.session.rollback()
        raise

@bp.post("/reservations/<int:reservation_id>/collect")
def collect_reservation(reservation_id):
    def reject(message, status):
        db.session.rollback()
        return jsonify({"error": message}), status

    try:
        db.session.execute(text("BEGIN IMMEDIATE"))

        reservation = db.session.get(Reservation, reservation_id)

        if reservation is None:
            return reject("Reservation not found", 404)

        if reservation.status == "cancelled":
            return reject("A cancelled reservation cannot be collected", 409)

        if reservation.status == "collected":
            db.session.rollback()
            return jsonify({
                "id": reservation_id,
                "status": "collected"
            }), 200

        if reservation.status != "active":
            return reject("Invalid reservation status", 409)

        items = ReservationItem.query.filter_by(
            reservation_id=reservation_id
        ).all()

        if not items:
            return reject("Reservation has no items", 409)

        for item in items:
            stock = Stock.query.filter_by(
                location_id=reservation.location_id,
                product_id=item.product_id
            ).first()

            if stock is None:
                return reject("Stock not found", 409)

            batches = StockBatch.query.filter_by(
                location_id=reservation.location_id,
                product_id=item.product_id
            ).all()

            batch_total = sum(b.remaining_quantity for b in batches)

            if stock.on_hand != batch_total:
                return reject("Stock and batch quantities do not match", 409)

            allocations = ReservationAllocation.query.filter_by(
                reservation_item_id=item.id
            ).all()

            allocated_quantity = sum(a.quantity for a in allocations)

            if allocated_quantity != item.quantity:
                return reject("Reservation allocations do not match", 409)

            for allocation in allocations:
                batch = db.session.get(
                    StockBatch, allocation.batch_id
                )

                if batch is None:
                    return reject("Allocated batch not found", 409)

                if (
                    batch.location_id != reservation.location_id
                    or batch.product_id != item.product_id
                ):
                    return reject("Allocated batch does not match item", 409)

                if (
                    batch.expiry_date is not None
                    and batch.expiry_date < date.today()
                ):
                    return reject("An allocated batch has expired", 409)

                held = db.session.query(
                    db.func.coalesce(
                        db.func.sum(ReservationAllocation.quantity), 0
                    )
                ).join(
                    ReservationItem,
                    ReservationAllocation.reservation_item_id
                    == ReservationItem.id
                ).join(
                    Reservation,
                    ReservationItem.reservation_id == Reservation.id
                ).filter(
                    ReservationAllocation.batch_id == batch.id,
                    Reservation.status == "active"
                ).scalar()

                if held > batch.remaining_quantity:
                    return reject(
                        "Reserved quantities exceed batch stock", 409
                    )

            # All allocations for this item passed their checks.
            for allocation in allocations:
                batch = db.session.get(
                    StockBatch, allocation.batch_id
                )
                batch.remaining_quantity -= allocation.quantity

            stock.on_hand -= item.quantity

            dates = [
                b.expiry_date for b in batches
                if b.remaining_quantity > 0 and b.expiry_date is not None
            ]
            stock.expiry_date = min(dates) if dates else None

            db.session.add(Purchase(
                location_id=reservation.location_id,
                product_id=item.product_id,
                customer_id=reservation.customer_id,
                quantity=item.quantity
            ))

        reservation.status = "collected"
        reservation.completed_at = datetime.utcnow()

        db.session.commit()

        return jsonify({
            "id": reservation_id,
            "status": "collected"
        }), 200

    except Exception:
        db.session.rollback()
        raise

@bp.get("/reservations/<int:reservation_id>")
def get_reservation(reservation_id):
    reservation = db.session.get(Reservation, reservation_id)

    if reservation is None:
        return jsonify({"error": "Reservation not found"}), 404

    items = ReservationItem.query.filter_by(
        reservation_id=reservation_id
    ).order_by(ReservationItem.id).all()

    response_items = []

    for item in items:
        product = db.session.get(Product, item.product_id)

        allocations = ReservationAllocation.query.filter_by(
            reservation_item_id=item.id
        ).order_by(ReservationAllocation.id).all()

        response_allocations = []

        for allocation in allocations:
            batch = db.session.get(
                StockBatch, allocation.batch_id
            )

            response_allocations.append({
                "batch_id": allocation.batch_id,
                "quantity": allocation.quantity,
                "expiry_date": (
                    batch.expiry_date.isoformat()
                    if batch is not None
                    and batch.expiry_date is not None
                    else None
                )
            })

        response_items.append({
            "product_id": item.product_id,
            "product_name": product.name if product else None,
            "quantity": item.quantity,
            "allocations": response_allocations
        })

    return jsonify({
        "id": reservation.id,
        "location_id": reservation.location_id,
        "customer_id": reservation.customer_id,
        "status": reservation.status,
        "created_at": reservation.created_at.isoformat(),
        "completed_at": (
            reservation.completed_at.isoformat()
            if reservation.completed_at else None
        ),
        "items": response_items
    })