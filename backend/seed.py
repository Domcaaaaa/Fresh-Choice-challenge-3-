"""
Fills the database with the same demo data for everyone.
Run:  python seed.py   (deletes and recreates all tables!)
"""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import Customer, Location, Order, OrderLine, Preference, Product, Stock

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    locations = [
        Location(name="FreshChoice Flagship", town="Veldhoven"),
        Location(name="FreshChoice Buurtwinkel", town="Best"),
        Location(name="FreshChoice Buurtwinkel", town="Geldrop"),
    ]
    db.session.add_all(locations)

    products = [
        Product(name="Sourdough bread", category="Bakery", price=3.49, allergens="gluten", dietary_tags="vegan,vegetarian", aisle="1", shelf="A"),
        Product(name="Whole milk 1L", category="Dairy", price=1.29, allergens="milk", dietary_tags="vegetarian", aisle="4", shelf="B"),
        Product(name="Oat drink 1L", category="Dairy alternatives", price=2.19, allergens="gluten", dietary_tags="vegan,vegetarian", aisle="4", shelf="C"),
        Product(name="Aged Gouda 250g", category="Cheese", price=4.99, allergens="milk", dietary_tags="vegetarian", aisle="5", shelf="A"),
        Product(name="Bananas (bunch)", category="Fruit", price=1.89, dietary_tags="vegan,vegetarian", aisle="2", shelf="A"),
        Product(name="Strawberries 400g", category="Fruit", price=3.29, dietary_tags="vegan,vegetarian", aisle="2", shelf="B"),
        Product(name="Chicken breast 500g", category="Meat", price=6.49, aisle="6", shelf="A"),
        Product(name="Mixed nuts 200g", category="Snacks", price=3.99, allergens="nuts", dietary_tags="vegan,vegetarian", aisle="8", shelf="D"),
        Product(name="Gluten-free pasta 500g", category="Pasta", price=2.79, dietary_tags="vegan,vegetarian,gluten-free", aisle="7", shelf="B"),
        Product(name="Tomato sauce 500g", category="Pasta", price=1.99, dietary_tags="vegan,vegetarian,gluten-free", aisle="7", shelf="C"),
    ]
    db.session.add_all(products)
    db.session.flush()  # gives products and locations their ids

    today = date.today()
    perishable = {"Bakery": 2, "Dairy": 7, "Fruit": 4, "Meat": 3, "Cheese": 30}
    for loc_index, loc in enumerate(locations):
        for i, p in enumerate(products):
            days = perishable.get(p.category)
            db.session.add(Stock(
                product_id=p.id,
                location_id=loc.id,
                on_hand=max(0, 40 - loc_index * 15 - i * 3),  # smaller stores have less; some go low
                reserved=0,
                min_level=5,
                expiry_date=today + timedelta(days=days) if days else None,
            ))

    staff = Customer(name="Staff Demo", email="staff@freshchoice.test",
                     password_hash=generate_password_hash("staff123"), role="staff")
    anna = Customer(name="Anna de Vries", email="anna@example.test",
                    password_hash=generate_password_hash("anna123"))
    db.session.add_all([staff, anna])
    db.session.flush()

    db.session.add(Preference(customer_id=anna.id, dietary_tags="vegetarian", allergies="nuts"))

    # One example order, so the orders and assistant parts have history to work with.
    order = Order(customer_id=anna.id, location_id=locations[0].id,
                  pickup_time=datetime.now() + timedelta(days=1), status="collected")
    order.lines = [OrderLine(product_id=products[0].id, quantity=1),
                   OrderLine(product_id=products[3].id, quantity=1)]
    db.session.add(order)

    db.session.commit()
    print("Database seeded: 3 locations, %d products, 2 users, 1 order." % len(products))
