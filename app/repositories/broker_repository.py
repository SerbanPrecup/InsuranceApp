import logging
from typing import List, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BrokerModel
from app.repositories.base import paginate

logger = logging.getLogger(__name__)


class BrokerRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, broker: BrokerModel) -> BrokerModel:
        logger.debug(
            "Repo: add broker code=%s name=%s", broker.broker_code, broker.name
        )
        self.session.add(broker)
        return broker

    def get_by_id(self, broker_id: int) -> BrokerModel | None:
        return self.session.get(BrokerModel, broker_id)

    def get_by_code(self, broker_code: str) -> BrokerModel | None:
        stmt = select(BrokerModel).where(
            BrokerModel.broker_code == broker_code
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_email(self, broker_email: str) -> BrokerModel | None:
        stmt = select(BrokerModel).where(BrokerModel.email == broker_email)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_phone(self, broker_phone: str) -> BrokerModel | None:
        stmt = select(BrokerModel).where(BrokerModel.phone == broker_phone)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_paginated(
        self, limit: int, offset: int
    ) -> Tuple[List[BrokerModel], int]:
        return paginate(
            self.session,
            select(BrokerModel).order_by(BrokerModel.id.asc()),
            limit=limit,
            offset=offset,
        )
