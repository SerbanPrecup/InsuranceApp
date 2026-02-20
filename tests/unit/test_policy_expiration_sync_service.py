from datetime import date
from unittest.mock import Mock

from app.services.policy_expiration_sync_service import (
    LAST_EXPIRE_RUN_DATE_KEY,
    PolicyExpirationSyncService,
)


def test_ensure_daily_expiration_skips_when_already_run_today():
    session = Mock()
    state_repo = Mock()
    policy_service = Mock()

    state = Mock()
    state.value = date.today().isoformat()
    state_repo.get.return_value = state

    svc = PolicyExpirationSyncService(
        session=session,
        state_repo=state_repo,
        policy_service=policy_service,
    )

    result = svc.ensure_daily_expiration()

    assert result == 0
    policy_service.expire_policies.assert_not_called()
    state_repo.set.assert_not_called()
    session.commit.assert_not_called()


def test_ensure_daily_expiration_runs_and_persists_last_run_date():
    session = Mock()
    state_repo = Mock()
    policy_service = Mock()
    policy_service.expire_policies.return_value = 3
    state_repo.get.return_value = None

    svc = PolicyExpirationSyncService(
        session=session,
        state_repo=state_repo,
        policy_service=policy_service,
    )

    as_of = date(2026, 2, 20)
    result = svc.ensure_daily_expiration(as_of=as_of)

    assert result == 3
    policy_service.expire_policies.assert_called_once_with(as_of=as_of)
    state_repo.set.assert_called_once_with(
        LAST_EXPIRE_RUN_DATE_KEY,
        "2026-02-20",
    )
    session.commit.assert_called_once()
