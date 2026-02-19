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

        if self.broker_repo.get_by_code(broker_code):
            logger.info(
                "Create broker conflict: broker_code already exists "
                "broker_code=%s",
                broker_code,
            )
            raise ConflictError("broker_code", "broker_code already exists.")

        name = data.get("name")
        email = data.get("email")
        if email is not None and self.broker_repo.get_by_email(email):
            logger.info(
                "Create broker conflict: email already exists email=%s",
                email,
            )
            raise ConflictError("email", "email already exists.")
        phone = data.get("phone")
        if phone is not None and self.broker_repo.get_by_phone(phone):
            logger.info(
                "Create broker conflict: phone already exists phone=%s",
                phone,
            )
            raise ConflictError("phone", "phone already exists.")

        status = BrokerStatus(data.get("status"))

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
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating broker broker_code=%s",
                broker_code,
            )

            raise ValidationError(
                "Broker could not be created due to invalid or "
                "conflicting data."
            ) from exc

        logger.info(
            "Created broker id=%s broker_code=%s",
            broker.id,
            broker.broker_code,
        )

        return broker

    def update_broker(self, broker_id: int, data: dict) -> BrokerModel:
        broker = self.get_broker_by_id(broker_id)
        self._validate_broker_code_unchanged(broker_id, data)
        self._apply_update_fields(broker, broker_id, data)
        self._commit_update(broker_id)

        logger.info("Updated broker id=%s", broker.id)
        return broker

    def _validate_broker_code_unchanged(
        self, broker_id: int, data: dict
    ) -> None:
        if "broker_code" not in data:
            return

        logger.info("Attempt to change broker_code broker_id=%s", broker_id)
        raise ValidationError("Broker code cannot be changed.")

    def _apply_update_fields(
        self,
        broker: BrokerModel,
        broker_id: int,
        data: dict,
    ) -> None:
        if "name" in data:
            broker.name = data["name"]

        if "email" in data:
            email = data.get("email")
            self._validate_unique_email(broker_id, email)
            broker.email = email

        if "phone" in data:
            phone = data.get("phone")
            self._validate_unique_phone(broker_id, phone)
            broker.phone = phone

        if "commission_percentage" in data:
            broker.commission_percentage = data.get("commission_percentage")

    def _validate_unique_email(
        self, broker_id: int, email: str | None
    ) -> None:
        if email is None:
            return

        existing = self.broker_repo.get_by_email(email)
        if not existing or existing.id == broker_id:
            return

        logger.info(
            "Update broker conflict: email already exists email=%s",
            email,
        )
        raise ConflictError("email", "email already exists.")

    def _validate_unique_phone(
        self, broker_id: int, phone: str | None
    ) -> None:
        if phone is None:
            return

        existing = self.broker_repo.get_by_phone(phone)
        if not existing or existing.id == broker_id:
            return

        logger.info(
            "Update broker conflict: phone already exists phone=%s",
            phone,
        )
        raise ConflictError("phone", "phone already exists.")

    def _commit_update(self, broker_id: int) -> None:
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while updating broker id=%s",
                broker_id,
            )

            raise ValidationError(
                "Broker could not be updated due to invalid or "
                "conflicting data."
            ) from exc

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
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while activating broker id=%s",
                broker.id,
            )

            raise ValidationError(
                "Broker could not be activated due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()

            logger.exception(
                "Unexpected error while activating broker id=%s",
                broker.id,
            )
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
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while dectivating broker id=%s",
                broker.id,
            )

            raise ValidationError(
                "Broker could not be deactivated due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()

            logger.exception(
                "Unexpected error while deactivating broker id=%s",
                broker.id,
            )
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
