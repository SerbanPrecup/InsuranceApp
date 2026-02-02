from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models.broker import BrokerModel, BrokerStatus
from app.repositories.broker_repository import BrokerRepository
from app.services.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class BrokerService:
    def __init__(self, session: Session):
        self.session = session
        self.broker_repo = BrokerRepository(session)

    def create(
        self,
        *,
        broker_code: str,
        name: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        status: BrokerStatus = BrokerStatus.active,
        commission_percentage=None,
    ) -> BrokerModel:
        if not broker_code or not broker_code.strip():
            raise ValidationError({"broker_code": "is required"})
        if not name or not name.strip():
            raise ValidationError({"name": "is required"})

        existing = self.broker_repo.get_by_code(broker_code.strip())
        if existing:
            raise ValidationError({"broker_code": "already exists"})

        broker = BrokerModel(
            broker_code=broker_code.strip(),
            name=name.strip(),
            email=email.strip() if email else None,
            phone=phone.strip() if phone else None,
            status=status,
            commission_percentage=commission_percentage,
        )

        self.broker_repo.add(broker)
        self.session.commit()

        logger.info(
            "Created broker id=%s broker_code=%s", broker.id, broker.broker_code
        )
        return broker

    def update(
        self,
        broker_id: int,
        *,
        name: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        commission_percentage=None,
    ) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            raise NotFoundError("Broker", broker_id)

        if name is not None:
            if not name.strip():
                raise ValidationError({"name": "cannot be empty"})
            broker.name = name.strip()

        if email is not None:
            broker.email = email.strip() if email else None

        if phone is not None:
            broker.phone = phone.strip() if phone else None

        if commission_percentage is not None:
            broker.commission_percentage = commission_percentage

        self.session.commit()

        logger.info("Updated broker id=%s", broker.id)
        return broker

    def activate(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            raise NotFoundError("Broker", broker_id)

        if broker.status == BrokerStatus.active:
            return broker

        broker.status = BrokerStatus.active
        self.session.commit()

        logger.info(
            "Activated broker id=%s broker_code=%s", broker.id, broker.broker_code
        )
        return broker

    def deactivate(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            raise NotFoundError("Broker", broker_id)

        if broker.status == BrokerStatus.inactive:
            return broker

        broker.status = BrokerStatus.inactive
        self.session.commit()

        logger.info(
            "Deactivated broker id=%s broker_code=%s", broker.id, broker.broker_code
        )
        return broker
