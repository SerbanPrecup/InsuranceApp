from __future__ import annotations

import logging

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import BrokerModel, BrokerStatus
from app.repositories.broker_repository import BrokerRepository
from app.services.errors import NotFoundError, ValidationError, ConflictError

logger = logging.getLogger(__name__)
BROKER_NOT_FOUND_LOG = "Broker not found broker_id=%s"


class BrokerService:
    def __init__(self, session: Session):
        self.session = session
        self.broker_repo = BrokerRepository(session)

    def create_broker(self, data: dict) -> BrokerModel:
        broker_code = data.get("broker_code")
        if not isinstance(broker_code, str) or not broker_code.strip():
            raise ValidationError("broker_code is required.")

        broker_code = broker_code.strip()

        if self.broker_repo.get_by_code(broker_code):
            logger.info(
                "Create broker conflict: broker_code already exists "
                "broker_code=%s",
                broker_code,
            )
            raise ConflictError("broker_code", "broker_code already exists.")

        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("name is required.")

        email = data.get("email")
        email = (
            email.strip() if isinstance(email, str) and email.strip() else None
        )

        phone = data.get("phone")
        phone = (
            phone.strip() if isinstance(phone, str) and phone.strip() else None
        )

        status = data.get("status", BrokerStatus.active)
        if isinstance(status, str):
            try:
                status = BrokerStatus(status)
            except ValueError:
                raise ValidationError("Invalid broker status.")

        commission_percentage = data.get("commission_percentage")

        broker = BrokerModel(
            broker_code=broker_code,
            name=name.strip(),
            email=email,
            phone=phone,
            status=status,
            commission_percentage=commission_percentage,
        )

        self.broker_repo.add(broker)
        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while creating broker broker_code=%s",
                broker_code,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error (duplicate broker_code or invalid data)."
            ) from exc

        logger.info(
            "Created broker id=%s broker_code=%s",
            broker.id,
            broker.broker_code,
        )

        return broker

    def update_broker(self, broker_id: int, data: dict) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            logger.info(BROKER_NOT_FOUND_LOG, broker_id)
            raise NotFoundError("Broker", broker_id)

        if "broker_code" in data:
            logger.info(
                "Attempt to change broker_code broker_id=%s",
                broker_id,
            )
            raise ValidationError("Broker code cannot be changed.")

        if "name" in data and data["name"] is not None:
            name = data["name"]
            if not isinstance(name, str) or not name.strip():
                raise ValidationError("name cannot be empty.")
            broker.name = name.strip()

        for field in ("email", "phone"):
            if field in data and data[field] is not None:
                value = data[field]
                setattr(
                    broker,
                    field,
                    (
                        value.strip()
                        if isinstance(value, str) and value.strip()
                        else None
                    ),
                )

        if (
            "commission_percentage" in data
            and data["commission_percentage"] is not None
        ):
            broker.commission_percentage = data["commission_percentage"]

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while updating broker id=%s",
                broker_id,
            )
            self.session.rollback()
            raise ValidationError("Integrity error.") from exc

        logger.info("Updated broker id=%s", broker.id)
        return broker

    def get_broker_by_id(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            logger.info(BROKER_NOT_FOUND_LOG, broker_id)
            raise NotFoundError("broker", broker_id)
        return broker

    def activate(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            logger.info(BROKER_NOT_FOUND_LOG, broker_id)
            raise NotFoundError("Broker", broker_id)

        if broker.status == BrokerStatus.active:
            return broker

        broker.status = BrokerStatus.active
        try:
            self.session.commit()
        except Exception:
            logger.exception("Error while activating broker id=%s", broker.id)
            self.session.rollback()
            raise

        logger.info(
            "Activated broker id=%s broker_code=%s",
            broker.id,
            broker.broker_code,
        )
        return broker

    def deactivate(self, broker_id: int) -> BrokerModel:
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            logger.info(BROKER_NOT_FOUND_LOG, broker_id)
            raise NotFoundError("Broker", broker_id)

        if broker.status == BrokerStatus.inactive:
            return broker

        broker.status = BrokerStatus.inactive
        try:
            self.session.commit()
        except Exception:
            logger.exception(
                "Error while deactivating broker id=%s", broker.id
            )
            self.session.rollback()
            raise

        logger.info(
            "Deactivated broker id=%s broker_code=%s",
            broker.id,
            broker.broker_code,
        )
        return broker

    def list_brokers(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[BrokerModel], int]:
        limit, offset = self._to_limit_offset(page, page_size)

        return self.broker_repo.list_paginated(
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
