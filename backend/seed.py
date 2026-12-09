"""
Fills the database with the same demo data for everyone.
Run:  python seed.py   (deletes and recreates all tables!)
"""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import (
    Customer, Faq, Location, Preference,
    Product, Purchase, Stock, StockBatch
)

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    locations = [
        Location(name="FreshChoice Flagship", town="Veldhoven",
                 opening_hours="Mon-Sat 08:00-21:00, Sun 12:00-18:00"),
        Location(name="FreshChoice Buurtwinkel", town="Best",
                 opening_hours="Mon-Sat 08:00-20:00, Sun closed"),
        Location(name="FreshChoice Buurtwinkel", town="Geldrop",
                 opening_hours="Mon-Sat 08:00-20:00, Sun 12:00-17:00"),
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
        Product(name="Tomato sauce 500g", category="Sauces", price=1.99, dietary_tags="vegan,vegetarian,gluten-free", aisle="7", shelf="C"),
    ]
    # Extra products so the meal planner has enough to choose from.
    # Listed in rounds (breakfast, lunch, dinner items mixed) so that
    # consecutive suggestions make sense together.
    extra_products = [
        # breakfast
        Product(name="Wholegrain bread", category="Bakery", price=2.89, allergens="gluten", dietary_tags="vegan,vegetarian", aisle="1", shelf="B"),
        Product(name="Greek yogurt 500g", category="Yogurt", price=2.49, allergens="milk", dietary_tags="vegetarian,gluten-free", aisle="4", shelf="D"),
        Product(name="Apples 1kg", category="Fruit", price=2.59, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="C"),
        Product(name="Rolled oats 500g", category="Cereal", price=1.79, allergens="gluten", dietary_tags="vegan,vegetarian", aisle="3", shelf="A"),
        Product(name="Soy yogurt 500g", category="Yogurt", price=2.69, allergens="soy", dietary_tags="vegan,vegetarian,gluten-free", aisle="4", shelf="D"),
        Product(name="Blueberries 125g", category="Fruit", price=2.29, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="B"),
        Product(name="Gluten-free bread", category="Bakery", price=3.79, dietary_tags="vegan,vegetarian,gluten-free", aisle="1", shelf="C"),
        Product(name="Corn flakes 375g", category="Cereal", price=2.49, dietary_tags="vegan,vegetarian,gluten-free", aisle="3", shelf="A"),
        Product(name="Young Gouda slices 200g", category="Cheese", price=2.99, allergens="milk", dietary_tags="vegetarian,gluten-free", aisle="5", shelf="A"),
        # lunch
        Product(name="Mixed salad 200g", category="Salad", price=1.99, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="D"),
        Product(name="Cherry tomatoes 250g", category="Salad", price=1.69, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="D"),
        Product(name="Smoked ham slices 150g", category="Cold cuts", price=2.39, aisle="6", shelf="B"),
        Product(name="Cucumber", category="Salad", price=0.89, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="D"),
        Product(name="Rocket salad 100g", category="Salad", price=1.49, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="D"),
        Product(name="Greek salad bowl", category="Salad", price=3.99, allergens="milk", dietary_tags="vegetarian,gluten-free", aisle="2", shelf="E"),
        # dinner
        Product(name="Spaghetti 500g", category="Pasta", price=1.49, allergens="gluten", dietary_tags="vegan,vegetarian", aisle="7", shelf="A"),
        Product(name="Salmon fillet 250g", category="Fish", price=5.99, allergens="fish", dietary_tags="gluten-free", aisle="6", shelf="C"),
        Product(name="Tofu 400g", category="Meat substitutes", price=2.49, allergens="soy", dietary_tags="vegan,vegetarian,gluten-free", aisle="6", shelf="D"),
        Product(name="Broccoli 500g", category="Vegetables", price=1.99, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="E"),
        Product(name="Basmati rice 1kg", category="Rice", price=2.99, dietary_tags="vegan,vegetarian,gluten-free", aisle="7", shelf="D"),
        Product(name="Minced beef 500g", category="Meat", price=5.49, dietary_tags="gluten-free", aisle="6", shelf="A"),
        Product(name="Bell peppers (3 pack)", category="Vegetables", price=2.19, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="E"),
        Product(name="Vegetarian burgers (2 pack)", category="Meat substitutes", price=3.49, allergens="soy,gluten", dietary_tags="vegan,vegetarian", aisle="6", shelf="D"),
        Product(name="Brown rice 1kg", category="Rice", price=2.79, dietary_tags="vegan,vegetarian,gluten-free", aisle="7", shelf="D"),
        Product(name="Cod fillet 400g", category="Fish", price=6.99, allergens="fish", dietary_tags="gluten-free", aisle="6", shelf="C"),
        Product(name="Spinach 400g", category="Vegetables", price=1.89, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="E"),
        Product(name="Carrots 1kg", category="Vegetables", price=1.29, dietary_tags="vegan,vegetarian,gluten-free", aisle="2", shelf="E"),
    ]
    db.session.add_all(products + extra_products)
    db.session.flush()  # gives products and locations their ids

    today = date.today()
    perishable = {
        "Bakery": 2,
        "Dairy": 7,
        "Fruit": 4,
        "Meat": 3,
        "Cheese": 30,
        "Yogurt": 14,
        "Salad": 3,
        "Cold cuts": 7,
        "Meat substitutes": 10,
        "Vegetables": 6,
        "Fish": 2
    }

    for loc_index, loc in enumerate(locations):
        for i, product in enumerate(products + extra_products):
            if i < len(products):
                quantity = max(0, 40 - loc_index * 15 - i * 3)
            else:
                quantity = 30 - loc_index * 8

            days = perishable.get(product.category)
            expiry_date = (
                today + timedelta(days=days)
                if days is not None else None
            )

            db.session.add(Stock(
                product_id=product.id,
                location_id=loc.id,
                on_hand=quantity,
                min_level=5,
                expiry_date=expiry_date
            ))

            db.session.add(StockBatch(
                product_id=product.id,
                location_id=loc.id,
                remaining_quantity=quantity,
                expiry_date=expiry_date
            ))
    staff = Customer(name="Staff Demo", email="staff@freshchoice.test",
                     password_hash=generate_password_hash("staff123", method="pbkdf2:sha256"), role="staff")
    anna = Customer(name="Anna de Vries", email="anna@example.test",
                    password_hash=generate_password_hash("anna123", method="pbkdf2:sha256"))
    db.session.add_all([staff, anna])
    db.session.flush()

    db.session.add(Preference(customer_id=anna.id, dietary_tags="vegetarian", allergies="nuts"))

    # Loyalty purchase history for Anna, used by the assistant.
    for product_index, qty, days_ago in [(0, 1, 10), (3, 1, 10), (5, 2, 3), (4, 1, 3)]:
        db.session.add(Purchase(product_id=products[product_index].id, location_id=locations[0].id,
                                customer_id=anna.id, quantity=qty,
                                purchased_at=datetime.now() - timedelta(days=days_ago)))

    db.session.add_all([
        Faq(keywords="refund,return,money back,receipt",
            question="Can I return a product?",
            answer="Yes. Bring the product and your receipt to any FreshChoice store within 14 days."),
        Faq(keywords="loyalty,points,card,member",
            question="How does the loyalty program work?",
            answer="Scan your FreshChoice card at checkout to collect points and get personal offers in the app."),
        Faq(keywords="parking,car,bike",
            question="Is there parking?",
            answer="All stores have free bicycle parking. The Veldhoven store also has a free car park."),
        Faq(keywords="pay,payment,card,cash,pin",
            question="How can I pay?",
            answer="You can pay by debit card (PIN), contactless, or cash at the staffed checkouts."),
        Faq(keywords="local,farm,local products,regional",
            question="Do you sell local products?",
            answer="Yes, look for the 'From the region' label, for example cheese from local dairy farmers."),
    ])

    db.session.commit()
    print("Database seeded: 3 locations, %d products, 2 users, purchase history and FAQ." % len(products + extra_products))
