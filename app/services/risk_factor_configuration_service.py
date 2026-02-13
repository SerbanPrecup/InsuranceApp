import logging
from typing import List, Tuple
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.errors import NotFoundError, ValidationError, ConflictError
from app.models import RiskFactorConfigurationModel, RiskFactorLevel
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)

logger = logging.getLogger(__name__)
RISK_FACTOR_NOT_FOUND_LOG = "RiskFactorConfiguration not found cfg_id=%s"
RISK_FACTOR_DUPLICATE_ACTIVE_LOG = (
    "Risk factor active duplicate level=%s reference_id=%s exclude_id=%s"
)


class RiskFactorConfigurationService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = RiskFactorConfigurationRepository(session)

    def list_risk_factors(
        self, limit: int, offset: int
    ) -> Tuple[List[RiskFactorConfigurationModel], int]:
        total = int(
            self.session.execute(
                select(func.count()).select_from(RiskFactorConfigurationModel)
            ).scalar_one()
        )

        items = (
            self.session.execute(
                select(RiskFactorConfigurationModel)
                .order_by(RiskFactorConfigurationModel.id.asc())
                .limit(limit)
                .offset(offset)
            )
            .scalars()
            .all()
        )

        return list(items), total

    def get_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel | None:
        return self.session.get(RiskFactorConfigurationModel, cfg_id)

    def create_risk_factor(self, data: dict) -> RiskFactorConfigurationModel:
        try:
            level = RiskFactorLevel(data["level"])
        except Exception as exc:
            raise ValidationError("Invalid level.") from exc

        reference_id = data.get("reference_id")
        adjustment_percentage = data.get("adjustment_percentage")
        is_active = bool(data.get("is_active", True))

        if level is None:
            raise ValidationError("level is required.")
        if reference_id is None or not str(reference_id).strip():
            raise ValidationError("reference_id is required.")
        if adjustment_percentage is None:
            raise ValidationError("adjustment_percentage is required.")

        reference_id = str(reference_id).strip()

        if is_active and self._has_active_duplicate(
            level=level, reference_id=reference_id
        ):
            logger.info(
                RISK_FACTOR_DUPLICATE_ACTIVE_LOG,
                level.value,
                reference_id,
                None,
            )
            raise ConflictError(
                "risk_factor_configuration",
                "an active risk factor already exists for this level "
                "and reference_id.",
            )

        cfg = RiskFactorConfigurationModel(
            level=level,
            reference_id=reference_id,
            adjustment_percentage=adjustment_percentage,
            is_active=is_active,
        )

        self.repo.add(cfg)

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "Risk factor creation failed (level=%s, reference_id=%s)",
                level.value,
                reference_id,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while creating risk factor."
            ) from exc

        logger.info("Created risk factor configuration id=%s", cfg.id)
        return cfg

    def update_risk_factor(
        self, cfg_id: int, data: dict
    ) -> RiskFactorConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(RISK_FACTOR_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("RiskFactorConfiguration", cfg_id)

        allowed_fields = (
            "level",
            "reference_id",
            "adjustment_percentage",
            "is_active",
        )

        patches = [
            (field, data[field])
            for field in allowed_fields
            if field in data and data[field] is not None
        ]

        for field, value in patches:
            if field == "reference_id":
                value = str(value).strip()
                if not value:
                    raise ValidationError("reference_id cannot be empty.")
            elif field == "is_active":
                value = bool(value)

            setattr(cfg, field, value)

        if cfg.is_active and self._has_active_duplicate(
            level=cfg.level,
            reference_id=cfg.reference_id,
            exclude_id=cfg.id,
        ):
            logger.info(
                RISK_FACTOR_DUPLICATE_ACTIVE_LOG,
                cfg.level.value,
                cfg.reference_id,
                cfg.id,
            )
            raise ConflictError(
                "risk_factor_configuration",
                "an active risk factor already exists for this level "
                "and reference_id.",
            )

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while updating risk factor id=%s", cfg_id
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while updating risk factor."
            ) from exc

        logger.info("Updated risk factor configuration id=%s", cfg.id)
        return cfg

    def deactivate_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(RISK_FACTOR_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("RiskFactorConfiguration", cfg_id)

        if not cfg.is_active:
            return cfg

        cfg.is_active = False

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while deactivating risk factor id=%s",
                cfg_id,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while deactivating risk factor."
            ) from exc

        logger.info("Deactivated risk factor configuration id=%s", cfg.id)
        return cfg

    def activate_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(RISK_FACTOR_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("RiskFactorConfiguration", cfg_id)

        if cfg.is_active:
            return cfg

        if self._has_active_duplicate(
            level=cfg.level,
            reference_id=cfg.reference_id,
            exclude_id=cfg.id,
        ):
            logger.info(
                RISK_FACTOR_DUPLICATE_ACTIVE_LOG,
                cfg.level.value,
                cfg.reference_id,
                cfg.id,
            )
            raise ConflictError(
                "risk_factor_configuration",
                "another active risk factor exists for the same level "
                "and reference_id.",
            )

        cfg.is_active = True

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while activating risk factor id=%s",
                cfg_id,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error while activating risk factor."
            ) from exc

        logger.info("Activated risk factor configuration id=%s", cfg.id)
        return cfg

    def _has_active_duplicate(
        self,
        level: RiskFactorLevel,
        reference_id: str,
        exclude_id: int | None = None,
    ) -> bool:
        matches = self.repo.find_by_level_and_reference(
            level=level, reference_id=reference_id
        )
        if exclude_id is None:
            return len(matches) > 0
        return any(m.id != exclude_id for m in matches)
