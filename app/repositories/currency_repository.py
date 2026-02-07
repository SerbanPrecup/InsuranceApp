import logging
from typing import List, Tuple

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import CurrencyModel

logger = logging.getLogger(__name__)


class CurrencyRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, currency: CurrencyModel) -> CurrencyModel:
        logger.debug("Repo: add currency code=%s", currency.code)
        self.session.add(currency)
        return currency

    def get_by_id(self, currency_id: int) -> CurrencyModel | None:
        return self.session.get(CurrencyModel, currency_id)

    def get_by_code(self, code: str) -> CurrencyModel | None:
        stmt = select(CurrencyModel).where(CurrencyModel.code == code)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_active(self) -> List[CurrencyModel]:
        stmt = select(CurrencyModel).where(CurrencyModel.is_active.is_(True))
        return self.session.execute(stmt).scalars().all()

    def list_paginated(
        self, limit: int, offset: int
    ) -> Tuple[List[CurrencyModel], int]:
        total = int(
            self.session.execute(
                select(func.count()).select_from(CurrencyModel)
            ).scalar_one()
        )
        items = (
            self.session.execute(
                select(CurrencyModel)
                .order_by(CurrencyModel.id.asc())
                .limit(limit)
                .offset(offset)
            )
            .scalars()
            .all()
        )
        return list(items), total
