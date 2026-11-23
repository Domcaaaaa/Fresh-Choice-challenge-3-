import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from app import create_app
from config import Config
from extensions import db
from models import ChatMessage, Customer, Faq, SupportTicket


class HandoverTests(unittest.TestCase):
    def setUp(self):
        with patch.object(Config, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:"):
            self.app = create_app()
        self.client = self.app.test_client()
        with self.app.app_context():
            password_hash = generate_password_hash("test-pass")
            for role in ("customer", "staff"):
                db.session.add(Customer(name=role, role=role, email=role + "@test.local",
                                        password_hash=password_hash))
            db.session.add(Faq(question="Is there parking?", keywords="parking", answer="Yes."))
            db.session.commit()

    def login(self, role):
        result = self.client.post("/api/login", json={"email": role + "@test.local",
                                                      "password": "test-pass"})
        self.assertEqual(result.status_code, 200)
        return result.json["id"]

    def chat(self, message, **extra):
        return self.client.post("/api/chat", json={"message": message, **extra})

    def test_identity_and_staff_access(self):
        def ticket_access(expected, ticket_id=1):
            self.assertEqual(self.client.get("/api/tickets").status_code, expected)
            result = self.client.patch(f"/api/tickets/{ticket_id}", json={"status": "closed"})
            self.assertEqual(result.status_code, expected)

        ticket_access(401)
        self.assertEqual(self.chat("Help", customer_id=1).status_code, 401)
        customer_id = self.login("customer")
        ticket_access(403)
        self.assertEqual(self.chat("Help", customer_id=customer_id + 1).status_code, 403)
        result = self.chat("Please ask an employee about parking", customer_id=customer_id)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["intent"], "handover")
        self.login("staff")
        ticket_access(200, result.json["ticket_id"])
        ticket = self.client.get("/api/tickets").json[0]
        self.assertEqual((ticket["customer_id"], ticket["status"]), (customer_id, "closed"))
        with self.app.app_context():
            messages = ChatMessage.query.order_by(ChatMessage.id).all()
            self.assertEqual([(m.sender, m.customer_id) for m in messages],
                             [("customer", customer_id), ("bot", customer_id)])
            self.assertEqual(messages[1].text, result.json["reply"])

    def test_staff_requests_take_priority_over_parking_faq(self):
        for verb in ("talk", "speak"):
            message = f"Can I {verb} to someone about parking?"
            result = self.chat(message)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json["intent"], "handover")
            with self.app.app_context():
                ticket = db.session.get(SupportTicket, result.json["ticket_id"])
                self.assertEqual((ticket.message, ticket.status), (message, "open"))

        result = self.chat("Is there parking?")
        self.assertEqual(result.json, {"intent": "faq", "reply": "Yes.", "ticket_id": None})
        with self.app.app_context():
            self.assertEqual(SupportTicket.query.count(), 2)

    def test_limits_and_faq(self):
        self.assertEqual(self.chat(" ").status_code, 400)
        self.assertEqual(self.chat("a" * 2001).status_code, 400)
        self.assertEqual(self.chat("a" * 40000).status_code, 413)
        with patch("chatbot.handover.monotonic", return_value=10):
            for _ in range(5):
                self.assertEqual(self.chat("Unanswered question").json["intent"], "handover")
            self.assertEqual(self.chat("Unanswered question").status_code, 429)
            self.assertEqual(self.chat("Where is parking?").json,
                             {"intent": "faq", "reply": "Yes.", "ticket_id": None})
        with self.app.app_context():
            self.assertEqual(SupportTicket.query.count(), 5)
            self.assertEqual(ChatMessage.query.count(), 12)
        with patch("chatbot.handover.monotonic", return_value=70):
            self.assertEqual(self.chat("Unanswered question").status_code, 200)
