"""
FreshChoice back end. Shared file: changes here are discussed with the group.

Run:  python app.py   ->  http://localhost:5001
  API:            http://localhost:5001/api/...
  Staff web app:  http://localhost:5001/staff/
  Customer app:   http://localhost:5001/app/
"""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from config import Config
from errors import register_error_handlers
from extensions import db

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    # Each part of the system is its own Blueprint, owned by one developer.
    from inventory.routes import bp as inventory_bp
    from chatbot.routes import bp as chatbot_bp
    from assistant.routes import bp as assistant_bp

    app.register_blueprint(inventory_bp, url_prefix="/api")
    app.register_blueprint(chatbot_bp, url_prefix="/api")
    app.register_blueprint(assistant_bp, url_prefix="/api")

    register_error_handlers(app)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    # Serve both front ends from Flask so everything runs on one address
    # during the demo (no CORS setup needed).
    @app.get("/staff/")
    @app.get("/staff/<path:filename>")
    def staff_web(filename="index.html"):
        return send_from_directory(os.path.join(FRONTEND_DIR, "staff-web"), filename)

    @app.get("/app/")
    @app.get("/app/<path:filename>")
    def customer_app(filename="index.html"):
        return send_from_directory(os.path.join(FRONTEND_DIR, "customer-app"), filename)

    with app.app_context():
        import models  # noqa: F401  (registers the tables)
        db.create_all()

    return app


if __name__ == "__main__":
    create_app().run(debug=True, host="127.0.0.1", port=5001)
