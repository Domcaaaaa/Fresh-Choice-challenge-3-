from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from config import Config
from app import create_app
from extensions import db
from models import Location, Product, Stock, StockBatch


original_uri = Config.SQLALCHEMY_DATABASE_URI

try:
    with TemporaryDirectory(prefix="freshchoice_available_") as folder:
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
                product = Product(
                    name="Test bread",
                    category="Bakery",
                    price=2.50
                )
                db.session.add_all([location, product])
                db.session.flush()

                location_id = location.id
                product_id = product.id

                # Twelve physical items: two expired, ten sellable.
                db.session.add(Stock(
                    location_id=location_id,
                    product_id=product_id,
                    on_hand=12,
                    min_level=5
                ))

                db.session.add_all([
                    StockBatch(
                        location_id=location_id,
                        product_id=product_id,
                        remaining_quantity=2,
                        expiry_date=date.today() - timedelta(days=1)
                    ),
                    StockBatch(
                        location_id=location_id,
                        product_id=product_id,
                        remaining_quantity=6,
                        expiry_date=date.today() + timedelta(days=2)
                    ),
                    StockBatch(
                        location_id=location_id,
                        product_id=product_id,
                        remaining_quantity=4,
                        expiry_date=None
                    )
                ])
                db.session.commit()
            finally:
                db.session.remove()

        def read_stock():
            response = client.get(
                f"/api/stock?location={location_id}"
            )
            assert response.status_code == 200, response.get_json()
            return response.get_json()[0]

        try:
            row = read_stock()
            assert row["on_hand"] == 12
            assert row["reserved"] == 0
            assert row["available"] == 10
            print("PASS: expired stock excluded and undated stock included")

            response = client.post("/api/reservations", json={
                "location_id": location_id,
                "items": [
                    {"product_id": product_id, "quantity": 3}
                ]
            })
            assert response.status_code == 201, response.get_json()
            reservation_id = response.get_json()["id"]

            row = read_stock()
            assert row["on_hand"] == 12
            assert row["reserved"] == 3
            assert row["available"] == 7
            print("PASS: reservation reduces available but not physical stock")

            response = client.post(
                f"/api/reservations/{reservation_id}/cancel"
            )
            assert response.status_code == 200, response.get_json()

            row = read_stock()
            assert row["on_hand"] == 12
            assert row["reserved"] == 0
            assert row["available"] == 10
            print("PASS: cancellation restores availability")

            response = client.post("/api/reservations", json={
                "location_id": location_id,
                "items": [
                    {"product_id": product_id, "quantity": 3}
                ]
            })
            assert response.status_code == 201, response.get_json()
            reservation_id = response.get_json()["id"]

            # Simulate the reserved batch expiring before collection.
            with app.app_context():
                batch = StockBatch.query.filter(
                    StockBatch.product_id == product_id,
                    StockBatch.remaining_quantity == 6
                ).one()
                batch.expiry_date = (
                    date.today() - timedelta(days=1)
                )
                db.session.commit()
                db.session.remove()

            row = read_stock()
            assert row["on_hand"] == 12
            assert row["reserved"] == 3
            assert row["available"] == 4
            print("PASS: expired reserved batch contributes no availability")

        finally:
            with app.app_context():
                db.session.remove()
                db.engine.dispose()

finally:
    Config.SQLALCHEMY_DATABASE_URI = original_uri