import logging
from datetime import date
from sqlalchemy import select, and_, or_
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
        name = data["name"].strip()
        if not name:
            raise ValidationError("name is required.")

        try:
            fee_type = FeeType(data["fee_type"])
        except Exception as exc:
            raise ValidationError("Invalid fee_type.") from exc

        percentage = data.get("percentage")
        if percentage is None:
            raise ValidationError("percentage is required.")

        effective_from = data.get("effective_from")
        effective_to = data.get("effective_to")

        if effective_from and effective_to and effective_from > effective_to:
            raise ValidationError(
                "effective_from must be before or equal to effective_to."
            )

        is_active = data.get("is_active", True)

        if is_active and self._has_active_overlap(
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
            logger.exception(
                "IntegrityError while creating fee configuration "
                "type=%s name=%s",
                fee_type,
                name,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while creating fee configuration."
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

        allowed_fields = (
            "name",
            "fee_type",
            "percentage",
            "effective_from",
            "effective_to",
            "is_active",
        )

        for field in allowed_fields:
            if field in data and data[field] is not None:
                setattr(cfg, field, data[field])

        if (
            cfg.effective_from
            and cfg.effective_to
            and cfg.effective_from > cfg.effective_to
        ):
            raise ValidationError(
                "effective_from must be before or equal to effective_to."
            )

        if cfg.is_active and self._has_active_overlap(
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
            logger.exception(
                "IntegrityError while updating fee configuration id=%s",
                cfg_id,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while updating fee configuration."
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

        if self._has_active_overlap(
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
        except Exception:
            logger.exception(
                "Error while activating fee configuration id=%s", cfg.id
            )
            self.session.rollback()
            raise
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
        except Exception:
            logger.exception(
                "Error while deactivating fee configuration id=%s", cfg.id
            )
            self.session.rollback()
            raise
        logger.info("Deactivated fee configuration id=%s", cfg.id)
        return cfg

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size

    def _has_active_overlap(
        self,
        *,
        fee_type: FeeType,
        effective_from: date | None,
        effective_to: date | None,
        exclude_id: int | None,
    ) -> bool:
        q = select(FeeConfigurationModel.id).where(
            FeeConfigurationModel.fee_type == fee_type,
            FeeConfigurationModel.is_active.is_(True),
        )

        if exclude_id is not None:
            q = q.where(FeeConfigurationModel.id != exclude_id)

        other_from = FeeConfigurationModel.effective_from
        other_to = FeeConfigurationModel.effective_to

        cond_other_ends_before_new_starts = and_(
            other_to.is_not(None),
            effective_from is not None,
            other_to < effective_from,
        )

        cond_other_starts_after_new_ends = and_(
            other_from.is_not(None),
            effective_to is not None,
            other_from > effective_to,
        )

        overlap_cond = ~or_(
            cond_other_ends_before_new_starts,
            cond_other_starts_after_new_ends,
        )

        q = q.where(overlap_cond).limit(1)

        found = self.session.execute(q).scalar_one_or_none()
        return found is not None
