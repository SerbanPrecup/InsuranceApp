from datetime import date

from flask import current_app, request

from app.extensions import db
from app.services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)

# app.extensions key holding the last day synced by this worker
LAST_SYNC_DAY = "policy_expiration_last_sync_day"


def register_expiration_sync(app) -> None:
    """Expire overdue policies before the first API request of each day.

    Safety net for the `flask expire-policies` command (meant to run
    daily from a scheduler). The last synced day is kept in memory, so
    only the first request of a day per worker touches the database; the
    guard stored in app_state keeps workers from expiring twice.
    """
    @app.before_request
    def ensure_daily_expiration():
        if request.method == "OPTIONS" or not request.path.startswith("/api/"):
            return
        today = date.today()
        if current_app.extensions.get(LAST_SYNC_DAY) == today:
            return
        try:
            PolicyExpirationSyncService(db.session).ensure_daily_expiration(
                as_of=today
            )
            current_app.extensions[LAST_SYNC_DAY] = today
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Daily policy expiration sync failed.")
