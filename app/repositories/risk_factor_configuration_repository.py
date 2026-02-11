import logging
from typing import List, Tuple

from sqlalchemy import select, and_, func
from sqlalchemy.orm import Session

from app.models import (
    RiskFactorConfigurationModel,
    RiskFactorLevel,
)

logger = logging.getLogger(__name__)


class RiskFactorConfigurationRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(
        self, cfg: RiskFactorConfigurationModel
    ) -> RiskFactorConfigurationModel:
        logger.debug(
            "Repo: add risk factor level=%s ref=%s",
            cfg.level,
            cfg.reference_id,
        )
        self.session.add(cfg)
        return cfg

    def get_by_id(self, cfg_id: int) -> RiskFactorConfigurationModel | None:
        return self.session.get(RiskFactorConfigurationModel, cfg_id)

    def list_active(self) -> List[RiskFactorConfigurationModel]:
        stmt = select(RiskFactorConfigurationModel).where(
            RiskFactorConfigurationModel.is_active.is_(True)
        )
        return self.session.execute(stmt).scalars().all()

    def find_by_level_and_reference(
        self, level: RiskFactorLevel, reference_id: str
    ) -> List[RiskFactorConfigurationModel]:
        stmt = select(RiskFactorConfigurationModel).where(
            and_(
                RiskFactorConfigurationModel.level == level,
                RiskFactorConfigurationModel.reference_id == reference_id,
                RiskFactorConfigurationModel.is_active.is_(True),
            )
        )
        return self.session.execute(stmt).scalars().all()

    def list_paginated(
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
