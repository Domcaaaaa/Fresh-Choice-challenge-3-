"""Shared error format: {"error": "message"} plus a proper HTTP status code."""
from flask import jsonify


def error(message, status=400):
    return jsonify({"error": message}), status


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(_e):
        return error("Not found", 404)

    @app.errorhandler(405)
    def method_not_allowed(_e):
        return error("Method not allowed", 405)

    @app.errorhandler(500)
    def server_error(_e):
        return error("Internal server error", 500)
