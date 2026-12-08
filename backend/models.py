"""
Shared database models.

RULE: only the owner of a table changes its structure, and announces the
change to the group first. Owners are listed per section below.
"""
from datetime import datetime

from extensions import db


def split_tags(text):
    return [t for t in (text or "").split(",") if t]


# ---------------------------------------------------------------------------
# INVENTORY (owner: inventory developer)
# ---------------------------------------------------------------------------

class Location(db.Model):
    __tablename__ = "locations"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    town = db.Column(db.String(100), nullable=False)
    opening_hours = db.Column(db.String(200), default="")  # e.g. "Mon-Sat 08:00-21:00, Sun 12:00-18:00"

    def to_dict(self):
        return {"id": self.id, "name": self.name, "town": self.town,
                "opening_hours": self.opening_hours}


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
            "allergens": split_tags(self.allergens),
            "dietary_tags": split_tags(self.dietary_tags),
            "aisle": self.aisle,
            "shelf": self.shelf,
        }


class StockBatch(db.Model):
    __tablename__ = "stock_batches"

    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id"),
        nullable=False
    )
    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id"),
        nullable=False
    )

    remaining_quantity = db.Column(
        db.Integer,
        nullable=False
    )
    expiry_date = db.Column(db.Date)
    received_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    __table_args__ = (
        db.CheckConstraint(
            "remaining_quantity >= 0",
            name="ck_stock_batch_quantity_nonnegative"
        ),
    )


class WasteRecord(db.Model):
    __tablename__ = "waste_records"

    id = db.Column(db.Integer, primary_key=True)

    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("stock_batches.id"),
        nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(300), nullable=False)

    recorded_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    __table_args__ = (
        db.CheckConstraint(
            "quantity > 0",
            name="ck_waste_quantity_positive"
        ),
    )
    

class Stock(db.Model):
    __tablename__ = "stock"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"), nullable=False)
    on_hand = db.Column(db.Integer, nullable=False, default=0)
    min_level = db.Column(db.Integer, nullable=False, default=5)   # low-stock threshold
    expiry_date = db.Column(db.Date)

    product = db.relationship("Product")
    location = db.relationship("Location")

    __table_args__ = (db.UniqueConstraint("product_id", "location_id"),)

    def to_dict(self):
        return {
            "product_id": self.product_id,
            "product_name": self.product.name,
            "location_id": self.location_id,
            "on_hand": self.on_hand,
            "min_level": self.min_level,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
        }

class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True)

    location_id = db.Column(
        db.Integer,
        db.ForeignKey("locations.id"),
        nullable=False
    )
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )
    completed_at = db.Column(db.DateTime)

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('active', 'cancelled', 'collected')",
            name="ck_reservation_status"
        ),
    )


class ReservationItem(db.Model):
    __tablename__ = "reservation_items"

    id = db.Column(db.Integer, primary_key=True)

    reservation_id = db.Column(
        db.Integer,
        db.ForeignKey("reservations.id"),
        nullable=False
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id"),
        nullable=False
    )
    quantity = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "quantity > 0",
            name="ck_reservation_item_quantity_positive"
        ),
        db.UniqueConstraint(
            "reservation_id",
            "product_id",
            name="uq_reservation_product"
        ),
    )


class ReservationAllocation(db.Model):
    __tablename__ = "reservation_allocations"

    id = db.Column(db.Integer, primary_key=True)

    reservation_item_id = db.Column(
        db.Integer,
        db.ForeignKey("reservation_items.id"),
        nullable=False
    )
    batch_id = db.Column(
        db.Integer,
        db.ForeignKey("stock_batches.id"),
        nullable=False
    )
    quantity = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.CheckConstraint(
            "quantity > 0",
            name="ck_reservation_allocation_quantity_positive"
        ),
        db.UniqueConstraint(
            "reservation_item_id",
            "batch_id",
            name="uq_reservation_item_batch"
        ),
    )

class Purchase(db.Model):
    """Sales register. A sale with a customer_id is loyalty-program purchase
    history, which the assistant uses for recommendations."""
    __tablename__ = "purchases"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    location_id = db.Column(db.Integer, db.ForeignKey("locations.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))  # empty = no loyalty card
    quantity = db.Column(db.Integer, nullable=False)
    purchased_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship("Product")

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product.name,
            "location_id": self.location_id,
            "customer_id": self.customer_id,
            "quantity": self.quantity,
            "purchased_at": self.purchased_at.isoformat(),
        }


# ---------------------------------------------------------------------------
# CUSTOMER SERVICE CHATBOT (owner: customer service developer)
# ---------------------------------------------------------------------------

class Customer(db.Model):
    """Loyalty-program members and staff accounts."""
    __tablename__ = "customers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")  # "customer" or "staff"

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email, "role": self.role}


class Faq(db.Model):
    __tablename__ = "faq"
    id = db.Column(db.Integer, primary_key=True)
    keywords = db.Column(db.String(300), nullable=False)  # comma-separated, e.g. "refund,return,money back"
    question = db.Column(db.String(300), nullable=False)
    answer = db.Column(db.Text, nullable=False)

    def to_dict(self):
        return {"id": self.id, "keywords": split_tags(self.keywords),
                "question": self.question, "answer": self.answer}


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    sender = db.Column(db.String(10), nullable=False)   # "customer" or "bot"
    text = db.Column(db.Text, nullable=False)
    intent = db.Column(db.String(30))                   # what the bot thought the question was
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "customer_id": self.customer_id, "sender": self.sender,
                "text": self.text, "intent": self.intent,
                "created_at": self.created_at.isoformat()}


class SupportTicket(db.Model):
    """Created when the bot can't help or the customer asks for a person."""
    __tablename__ = "support_tickets"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open")  # open -> in_progress -> closed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "customer_id": self.customer_id, "message": self.message,
                "status": self.status, "created_at": self.created_at.isoformat()}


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
            "dietary_tags": split_tags(self.dietary_tags),
            "allergies": split_tags(self.allergies),
        }
