from flask import jsonify

from app.services.errors import ConflictError, NotFoundError, ValidationError


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        if hasattr(e, "errors") and e.errors:
            payload = {"errors": e.errors}
        else:
            payload = {"message": str(e)}
        return jsonify(payload), 400

    @app.errorhandler(NotFoundError)
    def handle_not_found_error(e):
        payload = {"message": str(e)}
        return jsonify(payload), 404

    @app.errorhandler(ConflictError)
    def handle_conflict_error(e):
        payload = {"message": getattr(e, "message", str(e))}
        if hasattr(e, "field"):
            payload["field"] = e.field
        return jsonify(payload), 409

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "NOT_FOUND"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "INTERNAL_SERVER_ERROR"}), 500
