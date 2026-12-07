"""
CUSTOMER SERVICE CHATBOT — owner: customer service developer.

Login, chat, chat history, FAQ and ticket routes use the database. Tables you own: Customer, Faq, ChatMessage, SupportTicket (models.py).

Chat uses recent messages, store hours and policy information to answer or ask
a follow-up. Flask creates a support ticket when the customer requests staff.
Keep any API keys in a .env file, never in Git.
"""
import json
import os
import re
from collections import deque
from threading import Lock
from time import monotonic

from flask import Blueprint, current_app, jsonify, request, session
import httpx
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import check_password_hash

from extensions import db
from errors import error
from models import ChatMessage, Customer, Faq, Location, SupportTicket

bp = Blueprint("chatbot", __name__)


@bp.record_once
def init_ticket_limit(state):
    # Create one queue per Flask app so later requests see earlier ticket reservations.
    state.app.extensions["chat_ticket_limit"] = Lock(), deque()


CONTEXT_SIZE = 8

# Unambiguous requests can go straight to staff even if the AI is offline.
STAFF_REQUEST = re.compile(
    r"(?:(?:please |can i |could i |i (?:want|need) to )?(?:talk|speak) (?:to|with) "
    r"(?:an? |the )?(?:employee|staff(?: member)?|human|agent|real person|someone)"
    r"|(?:please )?ask an employee)(?: about .+)?[.!?]*"
)


def conversation_reply(message, customer_id):
    if STAFF_REQUEST.fullmatch(message.casefold()):
        return "handover", ""
    if re.fullmatch(r"(?:(?:ok|okay)[\s,]+)?(?:ty|thx|thanks|thank you)[.! ]*", message.casefold()):
        return "answer", "You're welcome!"

    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key and api_key.strip():
        history = ChatMessage.query.filter_by(customer_id=customer_id)
        if customer_id is None:
            # Each guest's signed cookie contains only their own recent message IDs.
            history = history.filter(ChatMessage.id.in_(
                session.get("guest_chat_ids", [])))
        rows = history.order_by(ChatMessage.id.desc()
                                ).limit(CONTEXT_SIZE).all()
        turns = [
            {"role": "user" if row.sender == "customer" else "model",
             "parts": [{"text": row.text}]}
            for row in reversed(rows)
        ]
        turns.append({"role": "user", "parts": [{"text": message}]})

        policies = db.session.query(
            Faq.question, Faq.answer).order_by(Faq.id).limit(30)
        stores = db.session.query(
            Location.town, Location.opening_hours).order_by(Location.id).limit(30)
        facts = {"policies": dict(policies.all()),
                 "store_hours": dict(stores.all())}
        instructions = (
            "You are the FreshChoice customer service assistant. Respond naturally to the "
            "latest message in context. Answer directly if possible. If one detail would "
            "help, ask one specific follow-up, and use the customer's next answer. "
            "For a greeting alone, reply exactly 'How can I help you today?' "
            "If the customer repeats a greeting, give one example of a question you can answer. "
            "If a greeting includes a question, go straight to the question. "
            "Avoid repeating questions. Use only the supplied reference for store facts. "
            "If facts are missing or the customer is dissatisfied, offer staff help. "
            "Choose handover only when the customer asks for a person or accepts an offer "
            "of staff help. The server creates the ticket. Reference: " +
            json.dumps(facts)
        )
        schema = {
            "type": "object",
            "properties": {
                "intent": {"type": "string", "enum": ["answer", "follow_up", "handover"]},
                "reply": {"type": "string"},
            },
            "required": ["intent", "reply"],
        }
        try:
            result = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                "gemini-3.5-flash-lite:generateContent",
                headers={"x-goog-api-key": api_key},
                json={
                    "systemInstruction": {"parts": [{"text": instructions}]},
                    "contents": turns,
                    "generationConfig": {
                        "responseMimeType": "application/json",
                        "responseJsonSchema": schema,
                        "maxOutputTokens": 1200,
                    },
                },
                timeout=15,
            )
            result.raise_for_status()
            candidate = result.json()["candidates"][0]
            if candidate.get("finishReason") == "STOP":
                response = json.loads("".join(
                    part.get("text", "") for part in candidate["content"]["parts"]
                    if not part.get("thought")
                ))
                intent, reply = response["intent"], response["reply"].strip()
                if intent == "handover" or (intent in ("answer", "follow_up") and reply):
                    return intent, reply
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            current_app.logger.warning("Gemini reply unavailable (%s)", type(exc).__name__)
    if message.casefold().strip(" .!?") in ("help", "help me", "please help"):
        return "unavailable", (
            "The AI assistant is offline. You can read our FAQs at /api/faq "
            "or type ‘talk to staff’ and I’ll open a support ticket."
        )
    return "unavailable", "I can’t answer right now. Try again or type ‘talk to staff’ for help."


def reserve_ticket_slot(key):
    lock, recent = current_app.extensions["chat_ticket_limit"]
    # Check and reserve together so two simultaneous requests can't both take the last slot.
    with lock:
        now = monotonic()
        # Each entry is (time, owner). The oldest is at the front of the queue.
        while recent and recent[0][0] <= now - 60:
            recent.popleft()
        if sum(owner == key for _, owner in recent) >= 5:
            return False
        recent.append((now, key))
        return True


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

    intent, reply = conversation_reply(message, customer_id)
    ticket_id = None
    if intent == "handover":
        owner = ("customer", customer_id) if customer_id else (
            "guest", request.remote_addr)
        if not reserve_ticket_slot(owner):
            return error("Ticket limit reached. Try again in a minute.", 429)
        ticket = SupportTicket(customer_id=customer_id,
                               message=message, status="open")
        db.session.add(ticket)
        # Get the ticket number now so we can include it in the reply before committing.
        db.session.flush()
        ticket_id = ticket.id
        reply = f"I opened ticket #{ticket_id} for staff."

    # Store one history row per speaker so the conversation can be read back in order.
    exchange = [
        ChatMessage(customer_id=customer_id, sender="customer", text=message),
        ChatMessage(customer_id=customer_id, sender="bot",
                    text=reply, intent=intent),
    ]
    db.session.add_all(exchange)
    db.session.flush()
    if customer_id is None:
        recent_ids = session.get("guest_chat_ids", []) + \
            [row.id for row in exchange]
    db.session.commit()
    if customer_id is None:
        session["guest_chat_ids"] = recent_ids[-CONTEXT_SIZE:]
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
    customer_id = request.args.get("customer", type=int)
    if customer_id is None or customer_id < 1:
        return error("A valid customer ID is required", 400)

    # The URL selects a customer. The login session tells us who is asking.
    signed_in_id = session.get("customer_id")
    if signed_in_id is None:
        return error("Please log in", 401)
    if signed_in_id != customer_id:
        return error("You can only view your own chat history", 403)

    messages = ChatMessage.query.filter_by(customer_id=customer_id).order_by(
        ChatMessage.created_at.asc(), ChatMessage.id.asc()
    ).all()
    return jsonify([message.to_dict() for message in messages])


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
