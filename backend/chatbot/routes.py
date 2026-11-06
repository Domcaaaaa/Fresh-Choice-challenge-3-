"""
CUSTOMER SERVICE CHATBOT — owner: customer service developer.

These are STUBS: every endpoint exists and returns example JSON (matching
docs/API.md) so the front end can already use it. Replace each example with
real logic. Tables you own: Customer, Faq, ChatMessage, SupportTicket (models.py).

Idea for the bot: work out what the customer asks (opening hours, stock,
allergens, FAQ), answer from the shared database, and create a SupportTicket
when it can't help. Start simple, then add AI (a language model) later.
Keep any API keys in a .env file, never in Git.
"""
from flask import Blueprint, jsonify, request

bp = Blueprint("chatbot", __name__)


@bp.post("/chat")
def chat():
    # TODO: read {"message", "customer_id" (optional), "location_id" (optional)},
    #       work out the reply, save both messages as ChatMessage rows
    data = request.get_json(silent=True) or {}
    return jsonify({"reply": "This is an example reply. The chatbot isn't built yet.",
                    "intent": "example", "ticket_id": None})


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
    # TODO: return all Faq rows
    return jsonify([{"id": 1, "keywords": ["refund", "return"],
                     "question": "Can I return a product?",
                     "answer": "Yes, within 14 days with your receipt."}])


@bp.get("/tickets")
def list_tickets():
    # TODO: return SupportTicket rows, filtered by ?status= if given
    return jsonify([{"id": 1, "customer_id": 2, "message": "I want to talk to an employee",
                     "status": "open", "created_at": "2026-11-06T10:05:00"}])


@bp.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    # TODO: read {"status": "open" | "in_progress" | "closed"}, update the ticket
    data = request.get_json(silent=True) or {}
    return jsonify({"id": ticket_id, "customer_id": 2, "message": "I want to talk to an employee",
                    "status": data.get("status", "closed"), "created_at": "2026-11-06T10:05:00"})


# TODO: POST /login — check email + password (use check_password_hash), return customer with role
