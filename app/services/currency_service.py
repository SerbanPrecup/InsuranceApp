import logging
from sqlalchemy.orm import Session

from app.models import CurrencyModel
from app.repositories.currency_repository import CurrencyRepository
from app.services.base import commit_or_raise, set_state, to_limit_offset
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)


class CurrencyService:
    def __init__(
        self, session: Session, repo: CurrencyRepository | None = None
    ):
        self.session = session
        self.repo = repo or CurrencyRepository(session)

    def create_currency(self, data: dict) -> CurrencyModel:
        code = data["code"]
        if not code:
            raise ValidationError("code is required.")

        if self.repo.get_by_code(code):
            raise ConflictError("code", "currency code already exists.")

        if not data["name"]:
            raise ValidationError("name is required.")

        currency = CurrencyModel(
            code=code,
            name=data["name"],
            exchange_rate_to_base=data["exchange_rate_to_base"],
            is_active=data["is_active"],
        )
        self.repo.add(currency)
        commit_or_raise(self.session, "Currency", "created")

        logger.info("Created currency code=%s", code)
        return currency

    def update_currency(self, currency_id: int, data: dict) -> CurrencyModel:
        currency = self.get_currency_by_id(currency_id)

        if "code" in data:
            raise ValidationError("Currency code cannot be changed.")

        currency.name = data["name"]
        currency.exchange_rate_to_base = data["exchange_rate_to_base"]
        commit_or_raise(self.session, "Currency", "updated")

        logger.info(
            "Updated currency id=%s code=%s", currency.id, currency.code
        )
        return currency

    def get_currency_by_id(self, currency_id: int) -> CurrencyModel:
        currency = self.repo.get_by_id(currency_id)
        if not currency:
            logger.info("Currency not found currency_id=%s", currency_id)
            raise NotFoundError("Currency", currency_id)
        return currency

    def list_currencies(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[CurrencyModel], int]:
        limit, offset = to_limit_offset(page, page_size)
        return self.repo.list_paginated(limit=limit, offset=offset)

    def list_active_currencies(self) -> list[CurrencyModel]:
        return self.repo.list_active()

    def activate_currency(self, currency_id: int) -> CurrencyModel:
        return self._set_active(currency_id, True)

    def deactivate_currency(self, currency_id: int) -> CurrencyModel:
        return self._set_active(currency_id, False)

    def _set_active(self, currency_id: int, active: bool) -> CurrencyModel:
        return set_state(
            self.session,
            self.get_currency_by_id(currency_id),
            attr="is_active",
            value=active,
            entity="Currency",
            action="activated" if active else "deactivated",
        )
