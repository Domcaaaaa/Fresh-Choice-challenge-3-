
from models import db, Product, Stock, Preference


def test_preferences(client, customer):
    r = client.get(f"/customers/{customer.id}/preferences")
    assert r.status_code == 200

    r = client.put(f"/customers/{customer.id}/preferences", json={
        "dietary_tags": ["vegetarian"], "allergies": ["peanuts"]
    })
    assert r.status_code == 200


def test_recommendations(client, customer, location):
    r = client.get(f"/recommendations?customer={customer.id}&location={location.id}")
    assert r.status_code == 200
    assert isinstance(r.json, list)


def test_product_location(client, product, location):
    r = client.get(f"/products/{product.id}/location?location={location.id}")
    assert r.status_code == 200
    assert "in_stock" in r.json


def test_meal_plan(client, customer, location):
    r = client.get(f"/meal-plan?customer={customer.id}&location={location.id}&days=3")
    assert r.status_code == 200
    assert len(r.json["meals"]) == 9


def test_no_allergens_in_meal_plan(client, app, customer, location):
    with app.app_context():
        bad = Product(name="Peanuts", category="Food", allergens="peanuts", dietary_tags="")
        good = Product(name="Apple", category="Fruit", allergens="", dietary_tags="")
        db.session.add_all([bad, good])
        db.session.commit()

        db.session.add_all([
            Stock(product_id=bad.id, location_id=location.id, on_hand=5),
            Stock(product_id=good.id, location_id=location.id, on_hand=5),
            Preference(customer_id=customer.id, allergies="peanuts", dietary_tags="")
        ])
        db.session.commit()
        bad_id = bad.id

    r = client.get(f"/meal-plan?customer={customer.id}&location={location.id}&days=3")
    assert r.status_code == 200

    ids = [p["id"] for m in r.json["meals"] for p in m["products"]]
    assert bad_id not in ids
