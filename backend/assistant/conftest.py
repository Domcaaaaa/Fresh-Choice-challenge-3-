
import pytest

from app import create_app
from config import Config
from extensions import db

from models import (
    Customer,
    Location,
    Product,
    Stock,
    Purchase,
    Preference,
)


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(
        Config,
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///:memory:"
    )

    test_app = create_app()

    test_app.config["TESTING"] = True
    test_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with test_app.app_context():
        db.create_all()

        yield test_app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def customer(app):
    customer = Customer(
        name="Test Customer",
        email="test@example.com",
        password_hash="test-password"
    )

    db.session.add(customer)
    db.session.commit()

    return customer


@pytest.fixture
def location(app):
    location = Location(
        name="Test Store",
        town="Eindhoven"
    )

    db.session.add(location)
    db.session.commit()

    return location


@pytest.fixture
def product(app):
    product = Product(
        name="Test Bread",
        category="bread",
        price=2.49,
        allergens="gluten",
        dietary_tags="vegetarian",
        aisle="A1",
        shelf="S1"
    )

    db.session.add(product)
    db.session.commit()

    return product


@pytest.fixture
def stock(app, product, location):
    stock = Stock(
        product_id=product.id,
        location_id=location.id,
        on_hand=10,
        min_level=2
    )

    db.session.add(stock)
    db.session.commit()

    return stock


@pytest.fixture
def purchase(app, customer, product, location):
    purchase = Purchase(
        product_id=product.id,
        location_id=location.id,
        customer_id=customer.id,
        quantity=1
    )

    db.session.add(purchase)
    db.session.commit()

    return purchase


@pytest.fixture
def preference(app, customer):
    preference = Preference(
        customer_id=customer.id,
        dietary_tags="vegetarian",
        allergies=""
    )

    db.session.add(preference)
    db.session.commit()

    return preference

@pytest.fixture
def meal_products(app):
    products = [
        Product(
            name="Bread",
            category="bread",
            price=2.49,
            allergens="",
            dietary_tags=""
        ),
        Product(
            name="Apple",
            category="fruit",
            price=1.00,
            allergens="",
            dietary_tags=""
        ),
        Product(
            name="Pasta",
            category="pasta",
            price=2.99,
            allergens="",
            dietary_tags=""
        ),
    ]

    db.session.add_all(products)
    db.session.commit()

    return products
