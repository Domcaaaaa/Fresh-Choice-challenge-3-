"""
CUSTOMER SERVICE CHATBOT — owner: customer service developer.

Login, FAQ and ticket routes use the database. Chat and chat history still
return example data. Tables you own: Customer, Faq, ChatMessage, SupportTicket (models.py).

Idea for the bot: work out what the customer asks (opening hours, stock,
allergens, FAQ), answer from the shared database, and create a SupportTicket
when it can't help. Start simple, then add AI (a language model) later.
Keep any API keys in a .env file, never in Git.
"""
from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash

from extensions import db
from errors import error
from models import Customer, Faq, SupportTicket

bp = Blueprint("chatbot", __name__)


@bp.post("/chat")
def chat():
    # TODO: read {"message", "customer_id" (optional), "location_id" (optional)},
    #       work out the reply, save both messages as ChatMessage rows
    data = request.get_json(silent=True) or {}
    return jsonify({"reply": "This is an example reply. The chatbot isn't built yet.",
                    "intent": "example", "ticket_id": None})


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return error("Expected a JSON object", 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip():
        return error("Email is required", 400)
    if not isinstance(password, str) or not password:
        return error("Password is required", 400)

    # Look up the customer, then compare the password with the stored hash.
    normalized_email = email.strip().lower()
    customer = Customer.query.filter(db.func.lower(Customer.email) == normalized_email).first()
    if customer is None or not check_password_hash(customer.password_hash, password):
        return error("Invalid email or password", 401)

    # to_dict() includes the role but leaves out the password hash.
    return jsonify(customer.to_dict())


@bp.get("/chat/history")
def chat_history():
    # TODO: return ChatMessage rows for ?customer= (400 if missing)
    return jsonify([
        {"id": 1, "customer_id": 2, "sender": "customer", "text": "When do you open?",
         "intent": "opening_hours", "created_at": "2026-11-06T10:00:00"},
        {"id": 2, "customer_id": 2, "sender": "bot", "text": "We open at 08:00.",
         "intent": "opening_hours", "created_at": "2026-11-06T10:00:01"},
    ])


@bp.get("/faq")
def list_faq():
    faqs = Faq.query.all()
    return jsonify([faq.to_dict() for faq in faqs])


@bp.get("/tickets")
def list_tickets():
    status = request.args.get("status")
    query = SupportTicket.query

    if status:
        query = query.filter_by(status=status)

    tickets = query.order_by(SupportTicket.created_at.desc(), SupportTicket.id.desc()).all()
    return jsonify([ticket.to_dict() for ticket in tickets])


@bp.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return error("Expected a JSON object", 400)
    status = data.get("status")
    if status not in ("open", "in_progress", "closed"):
        return error("Invalid status", 400)
    ticket = db.session.get(SupportTicket, ticket_id)
    if ticket is None:
        return error("Ticket not found", 404)
    ticket.status = status
    db.session.commit()
    return jsonify(ticket.to_dict())
