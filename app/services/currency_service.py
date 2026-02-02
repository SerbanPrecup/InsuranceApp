from __future__ import annotations

import logging
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from app.models.currency import CurrencyModel
from app.repositories.currency_repository import CurrencyRepository
from app.services.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class CurrencyService:
    def __init__(self, session: Session):
        self.session = session
        self.currency_repo = CurrencyRepository(session)

    def create(
        self,
        *,
        code: str,
        name: str,
        exchange_rate_to_base: Decimal,
        is_active: bool = True,
    ) -> CurrencyModel:
        if not code or not code.strip():
            raise ValidationError({"code": "is required"})
        if not name or not name.strip():
            raise ValidationError({"name": "is required"})
        if exchange_rate_to_base is None or exchange_rate_to_base <= 0:
            raise ValidationError({"exchange_rate_to_base": "must be > 0"})

        code = code.strip().upper()

        existing = self.currency_repo.get_by_code(code)
        if existing:
            raise ValidationError({"code": "already exists"})

        currency = CurrencyModel(
            code=code,
            name=name.strip(),
            exchange_rate_to_base=exchange_rate_to_base,
            is_active=is_active,
        )

        self.currency_repo.add(currency)
        self.session.commit()

        logger.info("Created currency id=%s code=%s", currency.id, currency.code)
        return currency

    def update(
        self,
        currency_id: int,
        *,
        name: Optional[str] = None,
        exchange_rate_to_base: Optional[Decimal] = None,
        is_active: Optional[bool] = None,
    ) -> CurrencyModel:
        currency = self.currency_repo.get_by_id(currency_id)
        if not currency:
            raise NotFoundError("Currency", currency_id)

        if name is not None:
            if not name.strip():
                raise ValidationError({"name": "cannot be empty"})
            currency.name = name.strip()

        if exchange_rate_to_base is not None:
            if exchange_rate_to_base <= 0:
                raise ValidationError({"exchange_rate_to_base": "must be > 0"})
            currency.exchange_rate_to_base = exchange_rate_to_base

        if is_active is not None:
            currency.is_active = is_active

        self.session.commit()
        logger.info("Updated currency id=%s code=%s", currency.id, currency.code)
        return currency

    def activate(self, currency_id: int) -> CurrencyModel:
        currency = self.currency_repo.get_by_id(currency_id)
        if not currency:
            raise NotFoundError("Currency", currency_id)

        if currency.is_active:
            return currency

        currency.is_active = True
        self.session.commit()

        logger.info("Activated currency id=%s code=%s", currency.id, currency.code)
        return currency

    def deactivate(self, currency_id: int) -> CurrencyModel:
        currency = self.currency_repo.get_by_id(currency_id)
        if not currency:
            raise NotFoundError("Currency", currency_id)

        if not currency.is_active:
            return currency

        currency.is_active = False
        self.session.commit()

        logger.info("Deactivated currency id=%s code=%s", currency.id, currency.code)
        return currency
