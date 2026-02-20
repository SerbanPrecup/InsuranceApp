from __future__ import annotations

import logging
from datetime import date

from sqlalchemy.orm import Session

from app.repositories.app_state_repository import AppStateRepository
from app.services.policy_service import PolicyService

logger = logging.getLogger(__name__)

LAST_EXPIRE_RUN_DATE_KEY = "last_expire_run_date"


class PolicyExpirationSyncService:
    def __init__(
        self,
        session: Session,
        state_repo: AppStateRepository | None = None,
        policy_service: PolicyService | None = None,
    ):
        self.session = session
        self.state_repo = state_repo or AppStateRepository(session)
        self.policy_service = policy_service or PolicyService(session)

    def ensure_daily_expiration(self, *, as_of: date | None = None) -> int:
        run_date = as_of or date.today()
        run_date_str = run_date.isoformat()

        state = self.state_repo.get(LAST_EXPIRE_RUN_DATE_KEY)
        if state and state.value == run_date_str:
            return 0

        expired_count = self.policy_service.expire_policies(as_of=run_date)

        self.state_repo.set(LAST_EXPIRE_RUN_DATE_KEY, run_date_str)
        self.session.commit()

        logger.info(
            "Policy expiration sync completed as_of=%s expired_count=%s",
            run_date_str,
            expired_count,
        )
        return expired_count
