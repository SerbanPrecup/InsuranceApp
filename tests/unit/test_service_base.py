from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.services.base import commit_or_raise, set_state, to_limit_offset
from app.services.errors import ConflictError, ValidationError


def test_to_limit_offset_ok():
    assert to_limit_offset(3, 25) == (25, 50)


@pytest.mark.parametrize("page, page_size", [(0, 20), (1, 0), (1, 201)])
def test_to_limit_offset_invalid(page, page_size):
    with pytest.raises(ValidationError):
        to_limit_offset(page, page_size)


def test_to_limit_offset_custom_limit_and_field():
    with pytest.raises(ValidationError) as exc:
        to_limit_offset(1, 101, max_page_size=100, page_size_field="pageSize")
    assert "pageSize" in exc.value.errors


def test_commit_or_raise_rolls_back_and_raises_validation():
    session = Mock()
    session.commit.side_effect = IntegrityError("x", "y", Exception("z"))

    with pytest.raises(ValidationError, match="Thing could not be created"):
        commit_or_raise(session, "Thing", "created")

    session.rollback.assert_called_once()


def test_commit_or_raise_uses_specific_error_from_callback():
    session = Mock()
    session.commit.side_effect = IntegrityError("x", "y", Exception("z"))

    def to_conflict(exc):
        raise ConflictError("email")

    with pytest.raises(ConflictError):
        commit_or_raise(session, "Thing", "created", on_integrity_error=to_conflict)


def test_set_state_skips_commit_when_unchanged():
    session = Mock()
    obj = Mock(id=1, is_active=True)

    assert set_state(
        session, obj, attr="is_active", value=True,
        entity="Thing", action="activated",
    ) is obj
    session.commit.assert_not_called()


def test_set_state_sets_value_and_commits():
    session = Mock()
    obj = Mock(id=1, is_active=False)

    set_state(
        session, obj, attr="is_active", value=True,
        entity="Thing", action="activated",
    )

    assert obj.is_active is True
    session.commit.assert_called_once()
