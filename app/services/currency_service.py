import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import CurrencyModel
from app.repositories.currency_repository import CurrencyRepository
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)
CURRENCY_NOT_FOUND_LOG = "Currency not found currency_id=%s"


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

        name = data["name"]
        if not name:
            raise ValidationError("name is required.")

        exchange_rate = data["exchange_rate_to_base"]
        is_active = data["is_active"]

        currency = CurrencyModel(
            code=code,
            name=name,
            exchange_rate_to_base=exchange_rate,
            is_active=is_active,
        )

        self.repo.add(currency)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating currency code=%s", code
            )

            raise ValidationError(
                "Currency could not be created due to invalid or "
                "conflicting data."
            ) from exc

        logger.info("Created currency code=%s", code)
        return currency

    def update_currency(self, currency_id: int, data: dict) -> CurrencyModel:
        currency = self.repo.get_by_id(currency_id)
        if not currency:
            logger.info(CURRENCY_NOT_FOUND_LOG, currency_id)
            raise NotFoundError("Currency", currency_id)

        if "code" in data:
            raise ValidationError("Currency code cannot be changed.")

        currency.name = data["name"]

        currency.exchange_rate_to_base = data["exchange_rate_to_base"]

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while updating currency id=%s",
                currency_id,
            )

            raise ValidationError(
                "Currency could not be updated due to invalid or "
                "conflicting data."
            ) from exc

        logger.info(
            "Updated currency id=%s code=%s", currency.id, currency.code
        )
        return currency

    def get_currency_by_id(self, currency_id: int) -> CurrencyModel:
        currency = self.repo.get_by_id(currency_id)
        if not currency:
            logger.info(CURRENCY_NOT_FOUND_LOG, currency_id)
            raise NotFoundError("Currency", currency_id)
        return currency

    def list_currencies(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[CurrencyModel], int]:
        limit, offset = self._to_limit_offset(page, page_size)
        return self.repo.list_paginated(limit=limit, offset=offset)

    def list_active_currencies(self) -> list[CurrencyModel]:
        return self.repo.list_active()

    def activate_currency(self, currency_id: int) -> CurrencyModel:
        currency = self.repo.get_by_id(currency_id)
        if not currency:
            logger.info(CURRENCY_NOT_FOUND_LOG, currency_id)
            raise NotFoundError("Currency", currency_id)

        if currency.is_active:
            return currency

        currency.is_active = True

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while activating currency id=%s", currency.id
            )
            raise ValidationError(
                "Currency could not be activated due to invalid or "
                "conflicting data."
            ) from exc
        logger.info(
            "Activated currency id=%s code=%s", currency.id, currency.code
        )
        return currency

    def deactivate_currency(self, currency_id: int) -> CurrencyModel:
        currency = self.repo.get_by_id(currency_id)
        if not currency:
            logger.info(CURRENCY_NOT_FOUND_LOG, currency_id)
            raise NotFoundError("Currency", currency_id)

        if not currency.is_active:
            return currency

        currency.is_active = False

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while activating currency id=%s", currency.id
            )
            raise ValidationError(
                "Currency could not be deactivated due to invalid or "
                "conflicting data."
            ) from exc
        logger.info(
            "Deactivated currency id=%s code=%s", currency.id, currency.code
        )
        return currency

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
