import logging
from typing import List, Tuple
from sqlalchemy.orm import Session

from app.services.base import commit_or_raise, set_state, to_limit_offset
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
ENTITY = "Risk factor"


class RiskFactorConfigurationService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = RiskFactorConfigurationRepository(session)
        self.geo_repo = GeographyRepository(session)

    def list_risk_factors(
        self, *, page: int = 1, page_size: int = 20
    ) -> Tuple[List[RiskFactorConfigurationModel], int]:
        limit, offset = to_limit_offset(page, page_size)
        return self.repo.list_paginated(limit, offset)

    def get_risk_factor(self, cfg_id: int) -> RiskFactorConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info("RiskFactorConfiguration not found cfg_id=%s", cfg_id)
            raise NotFoundError("RiskFactorConfiguration", cfg_id)
        return cfg

    def create_risk_factor(self, data: dict) -> RiskFactorConfigurationModel:
        level = RiskFactorLevel(data["level"])
        reference_id = data.get("reference_id")
        self._validate_reference_exists(level=level, reference_id=reference_id)

        cfg = RiskFactorConfigurationModel(
            level=level,
            reference_id=reference_id,
            adjustment_percentage=data.get("adjustment_percentage"),
            is_active=bool(data.get("is_active")),
        )
        if cfg.is_active:
            self._ensure_no_active_duplicate(
                cfg,
                exclude_id=None,
                message="an active risk factor already exists for this "
                "level and reference_id.",
            )

        self.repo.add(cfg)
        commit_or_raise(self.session, ENTITY, "created")

        logger.info("Created risk factor configuration id=%s", cfg.id)
        return cfg

    def update_risk_factor(
        self, cfg_id: int, data: dict
    ) -> RiskFactorConfigurationModel:
        cfg = self.get_risk_factor(cfg_id)

        if "level" in data:
            cfg.level = RiskFactorLevel(data["level"])
        if "reference_id" in data:
            cfg.reference_id = data["reference_id"]
        if "adjustment_percentage" in data:
            cfg.adjustment_percentage = data["adjustment_percentage"]
        if "is_active" in data:
            cfg.is_active = bool(data["is_active"])

        self._validate_reference_exists(
            level=cfg.level, reference_id=cfg.reference_id
        )
        if cfg.is_active:
            self._ensure_no_active_duplicate(
                cfg,
                exclude_id=cfg.id,
                message="an active risk factor already exists for this "
                "level and reference_id.",
            )

        commit_or_raise(self.session, ENTITY, "updated")

        logger.info("Updated risk factor configuration id=%s", cfg.id)
        return cfg

    def deactivate_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel:
        return self._set_active(self.get_risk_factor(cfg_id), False)

    def activate_risk_factor(
        self, cfg_id: int
    ) -> RiskFactorConfigurationModel:
        cfg = self.get_risk_factor(cfg_id)
        if not cfg.is_active:
            self._ensure_no_active_duplicate(
                cfg,
                exclude_id=cfg.id,
                message="another active risk factor exists for the same "
                "level and reference_id.",
            )
            self._validate_reference_exists(
                level=cfg.level, reference_id=cfg.reference_id
            )
        return self._set_active(cfg, True)

    def _set_active(
        self, cfg: RiskFactorConfigurationModel, active: bool
    ) -> RiskFactorConfigurationModel:
        return set_state(
            self.session,
            cfg,
            attr="is_active",
            value=active,
            entity=ENTITY,
            action="activated" if active else "deactivated",
        )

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

    def _ensure_no_active_duplicate(
        self,
        cfg: RiskFactorConfigurationModel,
        *,
        exclude_id: int | None,
        message: str,
    ) -> None:
        matches = self.repo.find_by_level_and_reference(
            level=cfg.level, reference_id=cfg.reference_id
        )
        if any(m.id != exclude_id for m in matches):
            logger.info(
                "Risk factor active duplicate level=%s reference_id=%s "
                "exclude_id=%s",
                cfg.level.value,
                cfg.reference_id,
                exclude_id,
            )
            raise ConflictError("risk_factor_configuration", message)
