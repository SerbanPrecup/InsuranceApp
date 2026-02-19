import logging
from typing import List, Tuple
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.errors import NotFoundError, ValidationError, ConflictError
from app.models import (
    RiskFactorConfigurationModel,
    RiskFactorLevel,
    BuildingType,
)
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)
from app.repositories.geography_repository import GeographyRepository

logger = logging.getLogger(__name__)
RISK_FACTOR_NOT_FOUND_LOG = "RiskFactorConfiguration not found cfg_id=%s"
RISK_FACTOR_DUPLICATE_ACTIVE_LOG = (
    "Risk factor active duplicate level=%s reference_id=%s exclude_id=%s"
)


class RiskFactorConfigurationService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = RiskFactorConfigurationRepository(session)
        self.geo_repo = GeographyRepository(session)

    def list_risk_factors(
        self, limit: int, offset: int
    ) -> Tuple[List[RiskFactorConfigurationModel], int]:
        return self.repo.list_paginated(limit, offset)

    def get_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel | None:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info(RISK_FACTOR_NOT_FOUND_LOG, cfg_id)
            raise NotFoundError("RiskFactorConfiguration", cfg_id)
        return cfg

    def create_risk_factor(self, data: dict) -> RiskFactorConfigurationModel:
        level = RiskFactorLevel(data["level"])

        reference_id = data.get("reference_id")
        self._validate_reference_exists(level=level, reference_id=reference_id)

        adjustment_percentage = data.get("adjustment_percentage")
        is_active = bool(data.get("is_active"))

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
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating risk factor "
                "(level=%s, reference_id=%s)",
                level.value,
                reference_id,
            )

            raise ValidationError(
                "Risk factor could not be created due to invalid or "
                "conflicting data."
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

        level = cfg.level
        reference_id = cfg.reference_id

        if "level" in data:
            level = RiskFactorLevel(data["level"])
            cfg.level = level

        if "reference_id" in data:
            reference_id = data["reference_id"]
            cfg.reference_id = reference_id

        if "adjustment_percentage" in data:
            adjustment_percentage = data["adjustment_percentage"]
            cfg.adjustment_percentage = adjustment_percentage

        if "is_active" in data:
            is_active = bool(data.get("is_active"))
            cfg.is_active = is_active

        self._validate_reference_exists(level=level, reference_id=reference_id)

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
            self.session.rollback()

            logger.exception(
                "IntegrityError while updating risk factor id=%s",
                cfg_id,
            )

            raise ValidationError(
                "Risk factor could not be updated due to invalid or "
                "conflicting data."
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
            self.session.rollback()

            logger.exception(
                "IntegrityError while deactivating risk factor id=%s",
                cfg_id,
            )

            raise ValidationError(
                "Risk factor could not be deactivated due to invalid or "
                "conflicting data."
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
        self._validate_reference_exists(
            level=cfg.level, reference_id=cfg.reference_id
        )

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while activating risk factor id=%s",
                cfg_id,
            )

            raise ValidationError(
                "Risk factor could not be activated due to invalid or "
                "conflicting data."
            ) from exc

        logger.info("Activated risk factor configuration id=%s", cfg.id)
        return cfg

    def _validate_reference_exists(
        self, *, level: RiskFactorLevel, reference_id: str
    ) -> None:
        if level == RiskFactorLevel.country:
            if not self.geo_repo.country_exists(reference_id):
                raise NotFoundError("Country", reference_id)

        elif level == RiskFactorLevel.county:
            if not self.geo_repo.county_exists(reference_id):
                raise NotFoundError("County", reference_id)

        elif level == RiskFactorLevel.city:
            if not self.geo_repo.city_exists(reference_id):
                raise NotFoundError("City", reference_id)

        elif level == RiskFactorLevel.building_type:
            try:
                BuildingType(reference_id)
            except ValueError:
                raise ValidationError("Invalid building_type reference.")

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
