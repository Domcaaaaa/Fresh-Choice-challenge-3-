"""
Shared database models.

RULE: only the owner of a table changes its structure, and announces the
change to the group first. Owners are listed per section below.
"""
from datetime import datetime

from extensions import db


# ---------------------------------------------------------------------------
# INVENTORY (owner: inventory developer)
# ---------------------------------------------------------------------------

class Location(db.Model):
    __tablename__ = "locations"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    town = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "town": self.town}


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    allergens = db.Column(db.String(200), default="")      # comma-separated, e.g. "gluten,milk"
    dietary_tags = db.Column(db.String(200), default="")   # e.g. "vegan,vegetarian"
    aisle = db.Column(db.String(10))
    shelf = db.Column(db.String(10))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "allergens": [a for a in (self.allergens or "").split(",") if a],
            "dietary_tags": [t for t in (self.dietary_tags or "").split(",") if t],
            "aisle": self.aisle,
            "shelf": self.shelf,
        }


class Stock(db.Model):
    __tablename__ = "stock"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"), nullable=False)
    on_hand = db.Column(db.Integer, nullable=False, default=0)
    reserved = db.Column(db.Integer, nullable=False, default=0)
    min_level = db.Column(db.Integer, nullable=False, default=5)   # low-stock threshold
    expiry_date = db.Column(db.Date)

    product = db.relationship("Product")
    location = db.relationship("Location")

    __table_args__ = (db.UniqueConstraint("product_id", "location_id"),)

    @property
    def available(self):
        return self.on_hand - self.reserved

    def to_dict(self):
        return {
            "product_id": self.product_id,
            "product_name": self.product.name,
            "location_id": self.location_id,
            "on_hand": self.on_hand,
            "reserved": self.reserved,
            "available": self.available,
            "min_level": self.min_level,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
        }


# ---------------------------------------------------------------------------
# ORDERS / CUSTOMER SERVICE (owner: click & collect developer)
# ---------------------------------------------------------------------------

class Customer(db.Model):
    __tablename__ = "customers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # "customer" or "staff"

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "role": self.role}


class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"), nullable=False)
    pickup_time = db.Column(db.DateTime, nullable=False)
    # status flow: placed -> ready -> collected   (or placed/ready -> cancelled)
    status = db.Column(db.String(20), nullable=False, default="placed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    lines = db.relationship("OrderLine", backref="order", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "location_id": self.location_id,
            "pickup_time": self.pickup_time.isoformat(),
            "status": self.status,
            "lines": [line.to_dict() for line in self.lines],
            "total": round(sum(l.quantity * l.product.price for l in self.lines), 2),
        }


class OrderLine(db.Model):
    __tablename__ = "order_lines"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    product = db.relationship("Product")

    def to_dict(self):
        return {
            "product_id": self.product_id,
            "product_name": self.product.name,
            "quantity": self.quantity,
            "price": self.product.price,
        }


# ---------------------------------------------------------------------------
# ASSISTANT (owner: shopping assistant developer)
# ---------------------------------------------------------------------------

class Preference(db.Model):
    __tablename__ = "preferences"
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), primary_key=True)
    dietary_tags = db.Column(db.String(200), default="")   # e.g. "vegan"
    allergies = db.Column(db.String(200), default="")      # e.g. "nuts,gluten"

    def to_dict(self):
        return {
            "customer_id": self.customer_id,
            "dietary_tags": [t for t in (self.dietary_tags or "").split(",") if t],
            "allergies": [a for a in (self.allergies or "").split(",") if a],
        }
