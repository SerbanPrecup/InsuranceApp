from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.models import BrokerModel, BrokerStatus
from app.repositories.broker_repository import BrokerRepository
from app.services.base import commit_or_raise, set_state, to_limit_offset
from app.services.errors import NotFoundError, ValidationError, ConflictError

logger = logging.getLogger(__name__)


class BrokerService:
    def __init__(self, session: Session):
        self.session = session
        self.broker_repo = BrokerRepository(session)

    def create_broker(self, data: dict) -> BrokerModel:
        broker_code = data.get("broker_code")

        if self.broker_repo.get_by_code(broker_code):
            logger.info(
                "Create broker conflict: broker_code already exists "
                "broker_code=%s",
                broker_code,
            )
            raise ConflictError("broker_code", "broker_code already exists.")

        email = data.get("email")
        phone = data.get("phone")
        self._validate_unique_email(None, email)
        self._validate_unique_phone(None, phone)

        broker = BrokerModel(
            broker_code=broker_code,
            name=data.get("name").strip(),
            email=email,
            phone=phone,
            status=BrokerStatus(data.get("status")),
            commission_percentage=data.get("commission_percentage"),
        )
        self.broker_repo.add(broker)
        commit_or_raise(self.session, "Broker", "created")

        logger.info(
            "Created broker id=%s broker_code=%s",
            broker.id,
            broker.broker_code,
        )
        return broker

    def update_broker(self, broker_id: int, data: dict) -> BrokerModel:
        broker = self.get_broker_by_id(broker_id)

        if "broker_code" in data:
            logger.info(
                "Attempt to change broker_code broker_id=%s", broker_id
            )
            raise ValidationError("Broker code cannot be changed.")

        if "name" in data:
            broker.name = data["name"]
        if "email" in data:
            self._validate_unique_email(broker_id, data["email"])
            broker.email = data["email"]
        if "phone" in data:
            self._validate_unique_phone(broker_id, data["phone"])
            broker.phone = data["phone"]
        if "commission_percentage" in data:
            broker.commission_percentage = data["commission_percentage"]

        commit_or_raise(self.session, "Broker", "updated")

        logger.info("Updated broker id=%s", broker.id)
        return broker

    def _validate_unique_email(
        self, broker_id: int | None, email: str | None
    ) -> None:
        if email is None:
            return
        existing = self.broker_repo.get_by_email(email)
        if existing and existing.id != broker_id:
            logger.info("Broker conflict: email already exists email=%s", email)
            raise ConflictError("email", "email already exists.")

    def _validate_unique_phone(
        self, broker_id: int | None, phone: str | None
    ) -> None:
        if phone is None:
            return
        existing = self.broker_repo.get_by_phone(phone)
        if existing and existing.id != broker_id:
            logger.info("Broker conflict: phone already exists phone=%s", phone)
            raise ConflictError("phone", "phone already exists.")

    def get_broker_by_id(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            logger.info("Broker not found broker_id=%s", broker_id)
            raise NotFoundError("Broker", broker_id)
        return broker

    def activate(self, broker_id: int) -> BrokerModel:
        return self._set_status(broker_id, BrokerStatus.active)

    def deactivate(self, broker_id: int) -> BrokerModel:
        return self._set_status(broker_id, BrokerStatus.inactive)

    def _set_status(self, broker_id: int, status: BrokerStatus) -> BrokerModel:
        return set_state(
            self.session,
            self.get_broker_by_id(broker_id),
            attr="status",
            value=status,
            entity="Broker",
            action="activated"
            if status == BrokerStatus.active
            else "deactivated",
        )

    def list_brokers(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[BrokerModel], int]:
        limit, offset = to_limit_offset(page, page_size)
        return self.broker_repo.list_paginated(limit=limit, offset=offset)
