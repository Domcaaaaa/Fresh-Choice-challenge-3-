"""
CUSTOMER SERVICE CHATBOT — owner: customer service developer.
Endpoints are documented in docs/API.md.

How the bot works (starting version, rule-based):
  1. detect_intent() guesses what the customer wants from keywords
  2. each intent has a handler that builds the reply, using live data
     (opening hours, stock, allergens) from the shared database
  3. if nothing matches, or the customer asks for a person, a support
     ticket is created for staff

AI upgrade (later weeks): replace detect_intent() and/or the fallback with a
call to a language model (see TODO at the bottom). The rest stays the same.
"""
import re

from flask import Blueprint, jsonify, request

from errors import error
from extensions import db
from models import ChatMessage, Faq, Location, Product, Stock, SupportTicket

bp = Blueprint("chatbot", __name__)

INTENT_KEYWORDS = {
    "human": ["employee", "human", "person", "staff", "complaint", "complain", "medewerker"],
    "opening_hours": ["open", "opening", "hours", "close", "closing", "time"],
    "allergens": ["allergen", "allergy", "allergic", "contain", "gluten", "nuts", "lactose", "milk"],
    "stock": ["in stock", "available", "have", "sold out", "do you sell"],
    "greeting": ["hello", "hi", "hey", "good morning", "hallo"],
}


def words(text):
    return re.findall(r"[a-zà-ÿ]+", text.lower())


def detect_intent(message):
    text = message.lower()
    for intent, keywords in INTENT_KEYWORDS.items():   # order matters: "human" wins
        if any(re.search(r"\b" + re.escape(k) + r"\b", text) for k in keywords):
            return intent
    return "faq"


def find_product(message):
    """Product whose name shares the most (longer) words with the message."""
    msg_words = set(words(message))
    best, best_score = None, 0
    for product in Product.query.all():
        score = len({w for w in words(product.name) if len(w) > 3} & msg_words)
        if score > best_score:
            best, best_score = product, score
    return best


def find_faq(message):
    text = message.lower()
    best, best_score = None, 0
    for faq in Faq.query.all():
        score = sum(1 for k in faq.to_dict()["keywords"]
                    if re.search(r"\b" + re.escape(k) + r"\b", text))
        if score > best_score:
            best, best_score = faq, score
    return best


def reply_for(intent, message, location_id, customer_id):
    """Returns (reply_text, intent, ticket_or_None)."""
    if intent == "greeting":
        return "Hi! I'm the FreshChoice assistant. Ask me about opening hours, products, stock or allergens.", intent, None

    if intent == "opening_hours":
        lines = [f"{l.town}: {l.opening_hours}" for l in Location.query.all()]
        return "Our opening hours:\n" + "\n".join(lines), intent, None

    if intent in ("stock", "allergens"):
        product = find_product(message)
        if product is None:
            return "Which product do you mean? Try its name, e.g. 'Is oat drink in stock?'", intent, None
        if intent == "allergens":
            allergens = product.to_dict()["allergens"]
            text = (f"{product.name} contains: {', '.join(allergens)}." if allergens
                    else f"{product.name} contains no registered allergens.")
            return text + " Always check the label in store to be sure.", intent, None
        rows = Stock.query.filter_by(product_id=product.id)
        if location_id:
            rows = rows.filter_by(location_id=location_id)
        parts = [f"{s.location.town}: {'in stock' if s.on_hand > 0 else 'sold out'}" for s in rows.all()]
        return f"{product.name} (aisle {product.aisle}, shelf {product.shelf}) — " + "; ".join(parts), intent, None

    if intent == "faq":
        faq = find_faq(message)
        if faq:
            return faq.answer, intent, None

    # "human", or nothing matched: hand over to staff
    ticket = SupportTicket(customer_id=customer_id, message=message)
    db.session.add(ticket)
    return ("I'll pass this on to a colleague. A staff member will get back to you soon.",
            "handover", ticket)


@bp.post("/chat")
def chat():
    """Body: {"message": "Is oat drink in stock?", "customer_id": 2, "location_id": 1}
    customer_id and location_id are optional."""
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return error("message is required")
    customer_id = data.get("customer_id")
    location_id = data.get("location_id")

    intent = detect_intent(message)
    reply, intent, ticket = reply_for(intent, message, location_id, customer_id)

    db.session.add(ChatMessage(customer_id=customer_id, sender="customer", text=message, intent=intent))
    db.session.add(ChatMessage(customer_id=customer_id, sender="bot", text=reply, intent=intent))
    db.session.commit()
    return jsonify({"reply": reply, "intent": intent,
                    "ticket_id": ticket.id if ticket else None})


@bp.get("/chat/history")
def chat_history():
    """?customer=2"""
    customer_id = request.args.get("customer", type=int)
    if customer_id is None:
        return error("Query parameter 'customer' is required")
    rows = ChatMessage.query.filter_by(customer_id=customer_id).order_by(ChatMessage.id).all()
    return jsonify([m.to_dict() for m in rows])


@bp.get("/faq")
def list_faq():
    return jsonify([f.to_dict() for f in Faq.query.all()])


@bp.get("/tickets")
def list_tickets():
    """Staff view. ?status=open"""
    query = SupportTicket.query
    status = request.args.get("status")
    if status:
        query = query.filter_by(status=status)
    return jsonify([t.to_dict() for t in query.order_by(SupportTicket.created_at.desc()).all()])


@bp.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    """Body: {"status": "in_progress" | "closed"}"""
    ticket = db.session.get(SupportTicket, ticket_id)
    if ticket is None:
        return error("Ticket not found", 404)
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("open", "in_progress", "closed"):
        return error("status must be open, in_progress or closed")
    ticket.status = status
    db.session.commit()
    return jsonify(ticket.to_dict())


# TODO (chatbot): POST /login — check email + password, return customer with role
# TODO (chatbot, AI upgrade): in the fallback, send the question plus FAQ and
#   product data to a language model API and return its answer. Keep the
#   ticket handover for questions the model can't answer. Keep API keys in a
#   .env file, never in Git.
