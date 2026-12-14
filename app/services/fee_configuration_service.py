import logging
from datetime import date
from sqlalchemy.orm import Session

from app.models import FeeConfigurationModel, FeeType
from app.repositories.fee_configuration_repository import (
    FeeConfigurationRepository,
)
from app.services.base import commit_or_raise, set_state, to_limit_offset
from app.services.errors import NotFoundError, ConflictError

logger = logging.getLogger(__name__)
ENTITY = "Fee configuration"
UPDATABLE_FIELDS = ("name", "percentage", "effective_from", "effective_to")


class FeeConfigurationService:
    def __init__(
        self, session: Session, repo: FeeConfigurationRepository | None = None
    ):
        self.session = session
        self.repo = repo or FeeConfigurationRepository(session)

    def create_fee_configuration(self, data: dict) -> FeeConfigurationModel:
        cfg = FeeConfigurationModel(
            name=data["name"],
            fee_type=FeeType(data["fee_type"]),
            percentage=data.get("percentage"),
            effective_from=data.get("effective_from"),
            effective_to=data.get("effective_to"),
            is_active=data.get("is_active"),
        )
        if cfg.is_active:
            self._ensure_no_active_overlap(
                cfg,
                exclude_id=None,
                message="overlaps with an existing active fee configuration "
                "of the same type.",
            )

        self.repo.add(cfg)
        commit_or_raise(self.session, ENTITY, "created")

        logger.info(
            "Created fee configuration id=%s type=%s", cfg.id, cfg.fee_type
        )
        return cfg

    def update_fee_configuration(
        self, cfg_id: int, data: dict
    ) -> FeeConfigurationModel:
        cfg = self.get_fee_configuration_by_id(cfg_id)

        for field in UPDATABLE_FIELDS:
            if field in data:
                setattr(cfg, field, data[field])
        if "fee_type" in data:
            cfg.fee_type = FeeType(data["fee_type"])
        if "is_active" in data:
            cfg.is_active = data["is_active"]

        if cfg.is_active:
            self._ensure_no_active_overlap(
                cfg,
                exclude_id=cfg.id,
                message="overlaps with an existing active fee configuration "
                "of the same type.",
            )

        commit_or_raise(self.session, ENTITY, "updated")

        logger.info("Updated fee configuration id=%s", cfg.id)
        return cfg

    def get_fee_configuration_by_id(
        self, cfg_id: int
    ) -> FeeConfigurationModel:
        cfg = self.repo.get_by_id(cfg_id)
        if not cfg:
            logger.info("FeeConfiguration not found cfg_id=%s", cfg_id)
            raise NotFoundError("FeeConfiguration", cfg_id)
        return cfg

    def list_fee_configurations(
        self, *, page: int = 1, page_size: int = 20
    ) -> tuple[list[FeeConfigurationModel], int]:
        limit, offset = to_limit_offset(page, page_size)
        return self.repo.list_paginated(limit=limit, offset=offset)

    def list_active_fee_configurations(
        self, *, at_date: date | None = None
    ) -> list[FeeConfigurationModel]:
        return self.repo.list_active(at_date=at_date)

    def activate_fee_configuration(self, cfg_id: int) -> FeeConfigurationModel:
        cfg = self.get_fee_configuration_by_id(cfg_id)
        if not cfg.is_active:
            self._ensure_no_active_overlap(
                cfg,
                exclude_id=cfg.id,
                message="activating this configuration would overlap with "
                "an existing active fee.",
            )
        return self._set_active(cfg, True)

    def deactivate_fee_configuration(
        self, cfg_id: int
    ) -> FeeConfigurationModel:
        return self._set_active(self.get_fee_configuration_by_id(cfg_id), False)

    def _set_active(
        self, cfg: FeeConfigurationModel, active: bool
    ) -> FeeConfigurationModel:
        return set_state(
            self.session,
            cfg,
            attr="is_active",
            value=active,
            entity=ENTITY,
            action="activated" if active else "deactivated",
        )

    def _ensure_no_active_overlap(
        self, cfg: FeeConfigurationModel, *, exclude_id: int | None, message: str
    ) -> None:
        if self.repo._has_active_overlap(
            fee_type=cfg.fee_type,
            effective_from=cfg.effective_from,
            effective_to=cfg.effective_to,
            exclude_id=exclude_id,
        ):
            logger.info(
                "Fee configuration overlap fee_type=%s effective_from=%s "
                "effective_to=%s exclude_id=%s",
                cfg.fee_type,
                cfg.effective_from,
                cfg.effective_to,
                exclude_id,
            )
            raise ConflictError("fee_configuration", message)
