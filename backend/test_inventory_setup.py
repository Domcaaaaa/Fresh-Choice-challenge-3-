from pathlib import Path
from tempfile import TemporaryDirectory
import runpy

from config import Config
from app import create_app
from extensions import db
from models import Stock, StockBatch


def seed_database():
    result = runpy.run_path(
        str(Path(__file__).with_name("seed.py"))
    )

    with result["app"].app_context():
        db.engine.dispose()


def check_matching_quantities():
    for stock in Stock.query.all():
        batches = StockBatch.query.filter_by(
            product_id=stock.product_id,
            location_id=stock.location_id
        ).all()

        total = sum(batch.remaining_quantity for batch in batches)

        assert stock.on_hand == total, (
            f"Mismatch for product {stock.product_id}, "
            f"store {stock.location_id}"
        )


original_uri = Config.SQLALCHEMY_DATABASE_URI

try:
    with TemporaryDirectory(prefix="freshchoice_test_") as folder:
        path = Path(folder, "test.db").as_posix()
        Config.SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"

        # Scenario 1: fresh seed, then sale.
        seed_database()
        app = create_app()
        client = app.test_client()

        with app.app_context():
            check_matching_quantities()

        sale = client.post("/api/stock/sale", json={
            "location_id": 1,
            "product_id": 1,
            "quantity": 1
        })

        assert sale.status_code == 201, sale.get_json()
        assert sale.get_json()["on_hand"] == 39
        print("PASS: fresh seed -> sale")

        with app.app_context():
            check_matching_quantities()
            db.session.remove()
            db.engine.dispose()

        # Scenario 2: fresh seed, then delivery and sale.
        seed_database()

        delivery = client.post("/api/stock/delivery", json={
            "location_id": 1,
            "product_id": 1,
            "quantity": 2,
            "expiry_date": None
        })

        assert delivery.status_code == 201, delivery.get_json()
        assert delivery.get_json()["on_hand"] == 42

        sale = client.post("/api/stock/sale", json={
            "location_id": 1,
            "product_id": 1,
            "quantity": 1
        })

        assert sale.status_code == 201, sale.get_json()
        assert sale.get_json()["on_hand"] == 41

        with app.app_context():
            check_matching_quantities()
            db.session.remove()
            db.engine.dispose()

        print("PASS: fresh seed -> delivery -> sale")
        print("PASS: stock totals match their batches")

finally:
    Config.SQLALCHEMY_DATABASE_URI = original_uri