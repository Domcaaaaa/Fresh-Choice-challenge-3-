from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from config import Config
from app import create_app
from extensions import db
from models import Location, Product, Stock, StockBatch


original_uri = Config.SQLALCHEMY_DATABASE_URI

try:
    with TemporaryDirectory(prefix="freshchoice_alerts_") as folder:
        path = Path(folder, "test.db").as_posix()
        Config.SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"

        app = create_app()
        client = app.test_client()
        today = date.today()

        with app.app_context():
            location = Location(name="Test store", town="Test town")
            product = Product(
                name="Test bread",
                category="Bakery",
                price=2.50
            )
            db.session.add_all([location, product])
            db.session.flush()

            location_id = location.id
            product_id = product.id

            db.session.add(Stock(
                location_id=location_id,
                product_id=product_id,
                on_hand=20,
                min_level=25
            ))

            for quantity, days in [
                (3, -1),
                (4, 0),
                (5, 2),
                (6, 3),
                (2, None),
                (0, -1)
            ]:
                db.session.add(StockBatch(
                    location_id=location_id,
                    product_id=product_id,
                    remaining_quantity=quantity,
                    expiry_date=(
                        today + timedelta(days=days)
                        if days is not None else None
                    )
                ))

            db.session.commit()

        response = client.get(
            f"/api/stock/alerts?location={location_id}"
        )
        assert response.status_code == 200
        data = response.get_json()

        assert len(data["expired"]) == 1
        assert data["expired"][0]["remaining_quantity"] == 3
        print("PASS: yesterday's batch is expired")

        quantities = sorted(
            batch["remaining_quantity"]
            for batch in data["expiring_soon"]
        )
        assert quantities == [4, 5]
        print("PASS: today and two days ahead are expiring soon")
        print("PASS: later, undated and empty batches are excluded")

        assert len(data["low_stock"]) == 1
        assert data["low_stock"][0]["on_hand"] == 20
        print("PASS: low-stock warning still works")

        assert client.get(
            "/api/stock/alerts?location=abc"
        ).status_code == 400

        assert client.get(
            "/api/stock/alerts?location=9999"
        ).status_code == 404
        print("PASS: invalid and nonexistent locations are rejected")

        with app.app_context():
            db.session.remove()
            db.engine.dispose()

finally:
    Config.SQLALCHEMY_DATABASE_URI = original_uri