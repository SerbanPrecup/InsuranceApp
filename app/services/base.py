"""Helpers shared by the services: pagination, commit, activate / deactivate."""

from __future__ import annotations

import logging
from typing import Callable, TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.errors import ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T")


def to_limit_offset(
    page: int,
    page_size: int,
    *,
    max_page_size: int = 200,
    page_size_field: str = "page_size",
) -> tuple[int, int]:
    """Validate page / page_size and convert them to (limit, offset)."""
    if page < 1:
        raise ValidationError({"page": "must be >= 1"})
    if page_size < 1 or page_size > max_page_size:
        raise ValidationError(
            {page_size_field: f"must be between 1 and {max_page_size}"}
        )
    return page_size, (page - 1) * page_size


def commit_or_raise(
    session: Session,
    entity: str,
    action: str,
    *,
    message: str | None = None,
    on_integrity_error: Callable[[IntegrityError], None] | None = None,
) -> None:
    """Commit the session; on IntegrityError roll back and raise.

    `on_integrity_error` may raise a more specific error (e.g. a
    ConflictError for a unique column); otherwise a ValidationError
    "<entity> could not be <action> ..." is raised.
    """
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        logger.exception("IntegrityError: %s could not be %s", entity, action)
        if on_integrity_error:
            on_integrity_error(exc)
        raise ValidationError(
            message
            or f"{entity} could not be {action} due to invalid or "
            "conflicting data."
        ) from exc


def set_state(
    session: Session,
    obj: T,
    *,
    attr: str,
    value,
    entity: str,
    action: str,
) -> T:
    """Set `obj.<attr>` to `value` and commit; no-op if already set."""
    if getattr(obj, attr) == value:
        return obj
    setattr(obj, attr, value)
    commit_or_raise(session, entity, action)
    logger.info("%s %s id=%s", action.capitalize(), entity, obj.id)
    return obj
