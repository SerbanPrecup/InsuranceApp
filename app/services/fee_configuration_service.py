import logging
from datetime import date
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import FeeConfigurationModel, FeeType
from app.repositories.fee_configuration_repository import (
    FeeConfigurationRepository,
)
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)
FEE_CFG_NOT_FOUND_LOG = "FeeConfiguration not found cfg_id=%s"
FEE_CFG_OVERLAP_LOG = (
    "Fee configuration overlap fee_type=%s "
    "effective_from=%s effective_to=%s exclude_id=%s"
)


class FeeConfigurationService:
    def __init__(
        self, session: Session, repo: FeeConfigurationRepository | None = None
    ):
        self.session = session
        self.repo = repo or FeeConfigurationRepository(session)

    def create_fee_configuration(self, data: dict) -> FeeConfigurationModel:
        name = data["name"]

        fee_type = FeeType(data["fee_type"])

        percentage = data.get("percentage")

        effective_from = data.get("effective_from")
        effective_to = data.get("effective_to")

        is_active = data.get("is_active")

        if is_active and self.repo._has_active_overlap(
            fee_type=fee_type,
            effective_from=effective_from,
            effective_to=effective_to,
            exclude_id=None,
        ):
            logger.info(
                FEE_CFG_OVERLAP_LOG,
                fee_type,
                effective_from,
                effective_to,
                None,
            )
            raise ConflictError(
                "fee_configuration",
                "overlaps with an existing active fee configuration "
                "of the same type.",
            )

        cfg = FeeConfigurationModel(
            name=name,
            fee_type=fee_type,
            percentage=percentage,
            effective_from=effective_from,
            effective_to=effective_to,
            is_active=is_active,
        )

        self.repo.add(cfg)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating fee configuration "
                "type=%s name=%s",
                fee_type,
                name,
            )

            msg = str(exc.orig).lower()

            if "duplicate key value violates unique constraint" in msg:
                raise ConflictError(
                    "fee_configuration",
                    "A fee configuration with "
                    "these parameters already exists.",
                ) from exc

            raise ValidationError(
                "Fee configuration could not be created due to invalid or "
                "conflicting data."
            ) from exc

        logger.info(
            "Created fee configuration id=%s type=%s", cfg.id, cfg.fee_type
        )
        return cfg

    def update_fee_configuration(
        self, cfg_id: int, data: dict
    ) -> FeeConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(FEE_CFG_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("FeeConfiguration", cfg_id)

        if "name" in data:
            name = data["name"]
            cfg.name = name

        if "fee_type" in data:
            fee_type = FeeType(data["fee_type"])
            cfg.fee_type = fee_type

        if "percentage" in data:
            percentage = data.get("percentage")
            cfg.percentage = percentage

        if "effective_from" in data:
            effective_from = data.get("effective_from")
            cfg.effective_from = effective_from

        if "effective_to" in data:
            effective_to = data.get("effective_to")
            cfg.effective_to = effective_to

        if "is_active" in data:
            is_active = data.get("is_active")
            cfg.is_active = is_active

        if cfg.is_active and self.repo._has_active_overlap(
            fee_type=cfg.fee_type,
            effective_from=cfg.effective_from,
            effective_to=cfg.effective_to,
            exclude_id=cfg.id,
        ):
            logger.info(
                FEE_CFG_OVERLAP_LOG,
                cfg.fee_type,
                cfg.effective_from,
                cfg.effective_to,
                cfg.id,
            )
            raise ConflictError(
                "fee_configuration",
                "overlaps with an existing active fee configuration "
                "of the same type.",
            )

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while updating fee configuration id=%s",
                cfg_id,
            )

            raise ValidationError(
                "Fee configuration could not be updated due to invalid or "
                "conflicting data."
            ) from exc

        logger.info("Updated fee configuration id=%s", cfg.id)
        return cfg

    def get_fee_configuration_by_id(
        self, cfg_id: int
    ) -> FeeConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(FEE_CFG_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("FeeConfiguration", cfg_id)
        return cfg

    def list_fee_configurations(
        self, *, page: int = 1, page_size: int = 20
    ) -> tuple[list[FeeConfigurationModel], int]:
        limit, offset = self._to_limit_offset(page, page_size)
        return self.repo.list_paginated(limit=limit, offset=offset)

    def list_active_fee_configurations(
        self, *, at_date: date | None = None
    ) -> list[FeeConfigurationModel]:
        return self.repo.list_active(at_date=at_date)

    def activate_fee_configuration(self, cfg_id: int) -> FeeConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(FEE_CFG_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("FeeConfiguration", cfg_id)

        if cfg.is_active:
            return cfg

        if self.repo._has_active_overlap(
            fee_type=cfg.fee_type,
            effective_from=cfg.effective_from,
            effective_to=cfg.effective_to,
            exclude_id=cfg.id,
        ):
            logger.info(
                FEE_CFG_OVERLAP_LOG,
                cfg.fee_type,
                cfg.effective_from,
                cfg.effective_to,
                cfg.id,
            )
            raise ConflictError(
                "fee_configuration",
                "activating this configuration would overlap with an "
                "existing active fee.",
            )

        cfg.is_active = True
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while activating fee configuration id=%s",
                cfg.id,
            )
            raise ValidationError(
                "Fee configuration could not be activated due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()
            logger.exception(
                "Unexpected error while activating fee configuration id=%s",
                cfg.id,
            )
            raise
        else:
            logger.info("Activated fee configuration id=%s", cfg.id)
            return cfg

    def deactivate_fee_configuration(
        self, cfg_id: int
    ) -> FeeConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(FEE_CFG_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("FeeConfiguration", cfg_id)

        if not cfg.is_active:
            return cfg

        cfg.is_active = False
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while deactivating fee configuration id=%s",
                cfg.id,
            )
            raise ValidationError(
                "Fee configuration could not be deactivated due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()
            logger.exception(
                "Unexpected error while deactivating fee configuration id=%s",
                cfg.id,
            )
            raise
        else:
            logger.info("Deactivated fee configuration id=%s", cfg.id)
            return cfg

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
