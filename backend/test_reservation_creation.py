from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from config import Config
from app import create_app
from extensions import db
from models import (
    Location, Product, Stock, StockBatch,
    Reservation, ReservationItem, ReservationAllocation,
    Purchase
)


original_uri = Config.SQLALCHEMY_DATABASE_URI

try:
    with TemporaryDirectory(prefix="freshchoice_reserve_") as folder:
        path = Path(folder, "test.db").as_posix()
        Config.SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"

        app = create_app()
        client = app.test_client()

        with app.app_context():
            try:
                location = Location(
                    name="Test store",
                    town="Test town"
                )
                bread = Product(
                    name="Test bread",
                    category="Bakery",
                    price=2.50
                )
                milk = Product(
                    name="Test milk",
                    category="Dairy",
                    price=1.50
                )
                db.session.add_all([location, bread, milk])
                db.session.flush()

                location_id = location.id
                bread_id = bread.id
                milk_id = milk.id

                db.session.add_all([
                    Stock(
                        location_id=location_id,
                        product_id=bread_id,
                        on_hand=10
                    ),
                    Stock(
                        location_id=location_id,
                        product_id=milk_id,
                        on_hand=1
                    )
                ])

                early = StockBatch(
                    location_id=location_id,
                    product_id=bread_id,
                    remaining_quantity=3,
                    expiry_date=date.today() + timedelta(days=1)
                )
                later = StockBatch(
                    location_id=location_id,
                    product_id=bread_id,
                    remaining_quantity=7,
                    expiry_date=date.today() + timedelta(days=5)
                )
                db.session.add_all([
                    early,
                    later,
                    StockBatch(
                        location_id=location_id,
                        product_id=milk_id,
                        remaining_quantity=1
                    )
                ])
                db.session.commit()

                early_id = early.id
                later_id = later.id

                # Reserve five breads: three early and two later.
                response = client.post("/api/reservations", json={
                    "location_id": location_id,
                    "items": [
                        {"product_id": bread_id, "quantity": 5}
                    ]
                })

                assert response.status_code == 201, response.get_json()
                result = response.get_json()
                reservation_id = result["id"]

                assert result["status"] == "active"
                assert result["items"][0]["allocations"] == [
                    {"batch_id": early_id, "quantity": 3},
                    {"batch_id": later_id, "quantity": 2}
                ]
                print("PASS: reservation uses earliest expiry first")

                db.session.expire_all()

                bread_stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()

                assert bread_stock.on_hand == 10
                assert sum(
                    b.remaining_quantity
                    for b in StockBatch.query.filter_by(
                        location_id=location_id,
                        product_id=bread_id
                    )
                ) == 10

                print("PASS: physical stock remains unchanged")

                # End the read transaction before the next request.
                db.session.remove()

                # Only five breads remain available, not ten.
                response = client.post("/api/reservations", json={
                    "location_id": location_id,
                    "items": [
                        {"product_id": bread_id, "quantity": 6}
                    ]
                })

                assert response.status_code == 409, response.get_json()
                assert Reservation.query.count() == 1
                print("PASS: already reserved stock cannot be reserved again")

                db.session.remove()

                # Bread could be reserved, but milk is insufficient.
                # Neither item should be saved.
                response = client.post("/api/reservations", json={
                    "location_id": location_id,
                    "items": [
                        {"product_id": bread_id, "quantity": 1},
                        {"product_id": milk_id, "quantity": 2}
                    ]
                })

                assert response.status_code == 409, response.get_json()
                assert Reservation.query.count() == 1
                assert ReservationItem.query.count() == 1
                assert ReservationAllocation.query.count() == 2

                print("PASS: failed multi-product request is fully rolled back")
                db.session.remove()

                # Ten breads exist, but five are reserved.
                response = client.post("/api/stock/sale", json={
                    "location_id": location_id,
                    "product_id": bread_id,
                    "quantity": 6
                })

                assert response.status_code == 409, response.get_json()

                bread_stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()

                assert bread_stock.on_hand == 10
                print("PASS: direct sale cannot take reserved stock")

                db.session.remove()

                # Selling the five unreserved breads should work.
                response = client.post("/api/stock/sale", json={
                    "location_id": location_id,
                    "product_id": bread_id,
                    "quantity": 5
                })

                assert response.status_code == 201, response.get_json()
                assert response.get_json()["on_hand"] == 5

                db.session.expire_all()

                early_batch = db.session.get(StockBatch, early_id)
                later_batch = db.session.get(StockBatch, later_id)

                assert early_batch.remaining_quantity == 3
                assert later_batch.remaining_quantity == 2

                held = db.session.query(
                    db.func.sum(ReservationAllocation.quantity)
                ).scalar()

                assert held == 5
                print("PASS: unreserved stock can be sold")
                print("PASS: reserved batch quantities remain available")
                
                db.session.remove()

                # The earlier batch contains three reserved breads.
                response = client.post("/api/stock/waste", json={
                    "batch_id": early_id,
                    "quantity": 1,
                    "reason": "Reservation protection test"
                })

                assert response.status_code == 409, response.get_json()

                db.session.expire_all()
                assert db.session.get(
                    StockBatch, early_id
                ).remaining_quantity == 3

                stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()
                assert stock.on_hand == 5

                print("PASS: waste cannot remove reserved stock")
                db.session.remove()

                # Add two extra, unreserved breads to the later batch.
                later_batch = db.session.get(StockBatch, later_id)
                stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()

                later_batch.remaining_quantity += 2
                stock.on_hand += 2
                db.session.commit()
                db.session.remove()

                response = client.post("/api/stock/waste", json={
                    "batch_id": later_id,
                    "quantity": 2,
                    "reason": "Damaged unreserved bread"
                })

                assert response.status_code == 201, response.get_json()
                assert response.get_json()["on_hand"] == 5

                db.session.expire_all()
                assert db.session.get(
                    StockBatch, later_id
                ).remaining_quantity == 2

                print("PASS: waste can remove only the unreserved quantity")

                db.session.remove()

                response = client.post(
                    f"/api/reservations/{reservation_id}/cancel"
                )

                assert response.status_code == 200, response.get_json()
                assert response.get_json()["status"] == "cancelled"

                reservation = db.session.get(
                    Reservation, reservation_id
                )
                assert reservation.status == "cancelled"
                assert reservation.completed_at is not None

                stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()
                assert stock.on_hand == 5

                print("PASS: cancellation leaves physical stock unchanged")
                db.session.remove()

                response = client.post(
                    f"/api/reservations/{reservation_id}/cancel"
                )

                assert response.status_code == 200, response.get_json()
                print("PASS: repeated cancellation is safe")
                db.session.remove()

                # All five remaining breads should now be available again.
                response = client.post("/api/reservations", json={
                    "location_id": location_id,
                    "items": [
                        {"product_id": bread_id, "quantity": 5}
                    ]
                })

                assert response.status_code == 201, response.get_json()

                allocated = sum(
                    allocation["quantity"]
                    for allocation in response.get_json()["items"][0][
                        "allocations"
                    ]
                )
                assert allocated == 5

                print("PASS: cancelled stock can be reserved again")

                # The last response created a new reservation
                # holding all five remaining breads.
                collection_id = response.get_json()["id"]

                purchases_before = Purchase.query.count()
                db.session.remove()

                response = client.post(
                    f"/api/reservations/{collection_id}/collect"
                )

                assert response.status_code == 200, response.get_json()
                assert response.get_json()["status"] == "collected"

                db.session.expire_all()

                stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()

                assert stock.on_hand == 0
                assert db.session.get(
                    StockBatch, early_id
                ).remaining_quantity == 0
                assert db.session.get(
                    StockBatch, later_id
                ).remaining_quantity == 0

                assert Purchase.query.count() == purchases_before + 1

                purchase = Purchase.query.order_by(
                    Purchase.id.desc()
                ).first()
                assert purchase.product_id == bread_id
                assert purchase.location_id == location_id
                assert purchase.quantity == 5

                reservation = db.session.get(
                    Reservation, collection_id
                )
                assert reservation.status == "collected"
                assert reservation.completed_at is not None

                print("PASS: collection deducts stock and records the sale")
                db.session.remove()

                # Repeating collection must not sell the items again.
                response = client.post(
                    f"/api/reservations/{collection_id}/collect"
                )

                assert response.status_code == 200, response.get_json()

                stock = Stock.query.filter_by(
                    location_id=location_id,
                    product_id=bread_id
                ).one()

                assert stock.on_hand == 0
                assert db.session.get(
                    StockBatch, early_id
                ).remaining_quantity == 0
                assert db.session.get(
                    StockBatch, later_id
                ).remaining_quantity == 0
                assert Purchase.query.count() == purchases_before + 1

                print("PASS: repeated collection changes nothing")
                db.session.remove()

                # The original reservation was cancelled earlier.
                response = client.post(
                    f"/api/reservations/{reservation_id}/collect"
                )

                assert response.status_code == 409, response.get_json()
                assert Purchase.query.count() == purchases_before + 1

                print("PASS: a cancelled reservation cannot be collected")
                db.session.remove()

                response = client.post(
                    f"/api/reservations/{collection_id}/cancel"
                )

                assert response.status_code == 409, response.get_json()
                assert db.session.get(
                    Reservation, collection_id
                ).status == "collected"

                print("PASS: a collected reservation cannot be cancelled")

                db.session.remove()

                # Create two products with valid batches.
                test_products = [
                    Product(
                        name="Rollback product A",
                        category="Test",
                        price=1.00
                    ),
                    Product(
                        name="Rollback product B",
                        category="Test",
                        price=1.00
                    )
                ]
                db.session.add_all(test_products)
                db.session.flush()

                product_ids = [p.id for p in test_products]
                test_batches = []

                for product_id in product_ids:
                    db.session.add(Stock(
                        location_id=location_id,
                        product_id=product_id,
                        on_hand=5
                    ))

                    batch = StockBatch(
                        location_id=location_id,
                        product_id=product_id,
                        remaining_quantity=5,
                        expiry_date=date.today() + timedelta(days=1)
                    )
                    db.session.add(batch)
                    test_batches.append(batch)

                db.session.commit()

                batch_ids = [b.id for b in test_batches]
                db.session.remove()

                # Reserve both products before either batch expires.
                response = client.post("/api/reservations", json={
                    "location_id": location_id,
                    "items": [
                        {"product_id": product_id, "quantity": 2}
                        for product_id in product_ids
                    ]
                })

                assert response.status_code == 201, response.get_json()
                expired_reservation_id = response.get_json()["id"]

                # Simulate the second batch expiring before collection.
                second_batch = db.session.get(
                    StockBatch, batch_ids[1]
                )
                second_batch.expiry_date = (
                    date.today() - timedelta(days=1)
                )
                db.session.commit()

                purchases_before = Purchase.query.count()
                db.session.remove()

                response = client.post(
                    f"/api/reservations/{expired_reservation_id}/collect"
                )

                assert response.status_code == 409, response.get_json()
                assert response.get_json()["error"] == (
                    "An allocated batch has expired"
                )

                print("PASS: collection rejects an expired batch")

                db.session.expire_all()

                for product_id, batch_id in zip(
                    product_ids, batch_ids
                ):
                    stock = Stock.query.filter_by(
                        location_id=location_id,
                        product_id=product_id
                    ).one()

                    assert stock.on_hand == 5
                    assert db.session.get(
                        StockBatch, batch_id
                    ).remaining_quantity == 5

                assert Purchase.query.count() == purchases_before

                reservation = db.session.get(
                    Reservation, expired_reservation_id
                )
                assert reservation.status == "active"
                assert reservation.completed_at is None

                print("PASS: failed collection leaves all stock unchanged")
                print("PASS: failed collection creates no purchases")
                print("PASS: failed collection leaves reservation active")

                db.session.remove()

                # Look up the active reservation from the previous test.
                response = client.get(
                    f"/api/reservations/{expired_reservation_id}"
                )

                assert response.status_code == 200, response.get_json()
                result = response.get_json()

                assert result["id"] == expired_reservation_id
                assert result["location_id"] == location_id
                assert result["customer_id"] is None
                assert result["status"] == "active"
                assert result["created_at"] is not None
                assert result["completed_at"] is None
                assert len(result["items"]) == 2

                returned_items = {
                    item["product_id"]: item
                    for item in result["items"]
                }

                for product_id, batch_id in zip(
                    product_ids, batch_ids
                ):
                    item = returned_items[product_id]

                    assert item["product_name"] is not None
                    assert item["quantity"] == 2
                    assert item["allocations"] == [{
                        "batch_id": batch_id,
                        "quantity": 2,
                        "expiry_date": db.session.get(
                            StockBatch, batch_id
                        ).expiry_date.isoformat()
                    }]

                print("PASS: lookup returns reservation items and batches")
                db.session.remove()

                # A collected reservation keeps its allocation history.
                response = client.get(
                    f"/api/reservations/{collection_id}"
                )

                assert response.status_code == 200, response.get_json()
                result = response.get_json()

                assert result["status"] == "collected"
                assert result["completed_at"] is not None
                assert result["items"][0]["quantity"] == 5
                assert sum(
                    a["quantity"]
                    for a in result["items"][0]["allocations"]
                ) == 5

                print("PASS: lookup preserves collected reservation history")
                db.session.remove()

                unknown_id = db.session.query(
                    db.func.max(Reservation.id)
                ).scalar() + 1
                db.session.remove()

                response = client.get(
                    f"/api/reservations/{unknown_id}"
                )

                assert response.status_code == 404
                assert response.get_json() == {
                    "error": "Reservation not found"
                }

                print("PASS: unknown reservation returns 404")

                for product_id, batch_id in zip(
                    product_ids, batch_ids
                ):
                    stock = Stock.query.filter_by(
                        location_id=location_id,
                        product_id=product_id
                    ).one()

                    assert stock.on_hand == 5
                    assert db.session.get(
                        StockBatch, batch_id
                    ).remaining_quantity == 5

                print("PASS: lookup leaves stock unchanged")

            finally:
                db.session.remove()
                db.engine.dispose()

finally:
    Config.SQLALCHEMY_DATABASE_URI = original_uri