from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from config import Config
from app import create_app
from extensions import db
from models import (
    Location, Product, StockBatch,
    Reservation, ReservationItem, ReservationAllocation
)


original_uri = Config.SQLALCHEMY_DATABASE_URI

try:
    with TemporaryDirectory(prefix="freshchoice_reservations_") as folder:
        path = Path(folder, "test.db").as_posix()
        Config.SQLALCHEMY_DATABASE_URI = f"sqlite:///{path}"

        app = create_app()

        with app.app_context():
            try:
                tables = inspect(db.engine).get_table_names()

                for name in [
                    "reservations",
                    "reservation_items",
                    "reservation_allocations"
                ]:
                    assert name in tables

                print("PASS: all three reservation tables exist")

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

                batch = StockBatch(
                    product_id=product.id,
                    location_id=location.id,
                    remaining_quantity=10
                )
                reservation = Reservation(
                    location_id=location.id
                )
                db.session.add_all([batch, reservation])
                db.session.flush()

                item = ReservationItem(
                    reservation_id=reservation.id,
                    product_id=product.id,
                    quantity=3
                )
                db.session.add(item)
                db.session.flush()

                allocation = ReservationAllocation(
                    reservation_item_id=item.id,
                    batch_id=batch.id,
                    quantity=3
                )
                db.session.add(allocation)
                db.session.commit()

                assert reservation.status == "active"
                assert item.reservation_id == reservation.id
                assert allocation.reservation_item_id == item.id
                assert allocation.batch_id == batch.id
                assert batch.remaining_quantity == 10

                print("PASS: reservation, item and batch link correctly")
                print("PASS: allocating items does not reduce physical stock")

                reservation_id = reservation.id
                product_id = product.id

                invalid_item = ReservationItem(
                    reservation_id=reservation_id,
                    product_id=product_id,
                    quantity=0
                )
                db.session.add(invalid_item)

                try:
                    db.session.flush()
                except IntegrityError:
                    db.session.rollback()
                    print("PASS: invalid item is rejected")
                else:
                    raise AssertionError("Invalid item was accepted")

            finally:
                db.session.remove()
                db.engine.dispose()

finally:
    Config.SQLALCHEMY_DATABASE_URI = original_uri