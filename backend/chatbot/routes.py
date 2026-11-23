"""
CUSTOMER SERVICE CHATBOT — owner: customer service developer.

Login, chat, FAQ and ticket routes use the database. Chat history returns
example data. Tables you own: Customer, Faq, ChatMessage, SupportTicket (models.py).

Idea for the bot: work out what the customer asks (opening hours, stock,
allergens, FAQ), answer from the shared database, and create a SupportTicket
when it can't help. Start simple, then add AI (a language model) later.
Keep any API keys in a .env file, never in Git.
"""
from flask import Blueprint, jsonify, request, session
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import check_password_hash

from extensions import db
from errors import error
from models import ChatMessage, Customer, Faq, SupportTicket
from chatbot.handover import find_answer, init_ticket_limit, reserve_ticket_slot

bp = Blueprint("chatbot", __name__)
bp.record_once(init_ticket_limit)


@bp.post("/chat")
def chat():
    request.max_content_length = 32 * 1024
    try:
        data = request.get_json(silent=True)
    except RequestEntityTooLarge:
        return error("Chat request is too large", 413)
    message = data.get("message") if isinstance(data, dict) else None
    if not isinstance(message, str) or not message.strip():
        return error("Message is required", 400)
    if len(message) > 2000:
        return error("Message exceeds 2000 characters", 400)
    message = message.strip()

    customer_id = session.get("customer_id")
    supplied = data.get("customer_id")
    if supplied is not None:
        if type(supplied) is not int or supplied < 1:
            return error("Invalid customer ID", 400)
        if customer_id is None:
            return error("Please log in to use a customer ID", 401)
        if supplied != customer_id:
            return error("Customer ID does not match login", 403)

    reply = find_answer(message)
    intent = "faq"
    ticket_id = None
    if reply is None:
        owner = ("customer", customer_id) if customer_id else ("guest", request.remote_addr)
        if not reserve_ticket_slot(owner):
            return error("Ticket limit reached. Try again in a minute.", 429)
        ticket = SupportTicket(customer_id=customer_id, message=message, status="open")
        db.session.add(ticket)
        db.session.flush()
        ticket_id = ticket.id
        reply = f"I opened ticket #{ticket_id} for staff."
        intent = "handover"

    db.session.add_all([
        ChatMessage(customer_id=customer_id, sender="customer", text=message),
        ChatMessage(customer_id=customer_id, sender="bot", text=reply, intent=intent),
    ])
    db.session.commit()
    return jsonify({"reply": reply, "intent": intent, "ticket_id": ticket_id})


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
    customer = Customer.query.filter(db.func.lower(
        Customer.email) == normalized_email).first()
    if customer is None or not check_password_hash(customer.password_hash, password):
        return error("Invalid email or password", 401)

    session.clear()
    session["customer_id"] = customer.id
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


def require_staff():
    customer_id = session.get("customer_id")
    staff = db.session.get(Customer, customer_id) if customer_id else None
    if staff is None:
        return error("Please log in", 401)
    if staff.role != "staff":
        return error("Staff access required", 403)


@bp.get("/tickets")
def list_tickets():
    denied = require_staff()
    if denied is not None:
        return denied
    status = request.args.get("status")
    query = SupportTicket.query

    if status:
        query = query.filter_by(status=status)

    tickets = query.order_by(
        SupportTicket.created_at.desc(), SupportTicket.id.desc()).all()
    return jsonify([ticket.to_dict() for ticket in tickets])


@bp.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    denied = require_staff()
    if denied is not None:
        return denied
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
