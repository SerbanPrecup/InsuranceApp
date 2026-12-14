from flask import current_app, request

from app.extensions import db
from app.services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)


def register_expiration_sync(app) -> None:
    """Expire overdue policies before the first API request of each day.

    Safety net for the `flask expire-policies` command (meant to run
    daily from a scheduler): the guard stored in app_state makes this one
    cheap lookup on every other request of the same day.
    """

    @app.before_request
    def ensure_daily_expiration():
        if request.method == "OPTIONS" or not request.path.startswith("/api/"):
            return
        try:
            PolicyExpirationSyncService(db.session).ensure_daily_expiration()
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Daily policy expiration sync failed.")
