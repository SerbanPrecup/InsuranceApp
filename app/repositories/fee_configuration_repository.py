import logging
from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session

from app.models.fee_configuration import FeeConfigurationModel, FeeType

logger = logging.getLogger(__name__)


class FeeConfigurationRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, cfg: FeeConfigurationModel) -> FeeConfigurationModel:
        logger.debug(
            "Repo: add fee configuration name=%s type=%s", cfg.name, cfg.fee_type
        )
        self.session.add(cfg)
        return cfg

    def get_by_id(self, cfg_id: int) -> FeeConfigurationModel | None:
        return self.session.get(FeeConfigurationModel, cfg_id)

    def list_active(
        self, at_date: Optional[date] = None
    ) -> List[FeeConfigurationModel]:
        conditions = [FeeConfigurationModel.is_active.is_(True)]
        if at_date:
            conditions.append(
                and_(
                    (FeeConfigurationModel.effective_from.is_(None))
                    | (FeeConfigurationModel.effective_from <= at_date),
                    (FeeConfigurationModel.effective_to.is_(None))
                    | (FeeConfigurationModel.effective_to >= at_date),
                )
            )
        stmt = select(FeeConfigurationModel).where(and_(*conditions))
        return self.session.execute(stmt).scalars().all()

    def list_active_by_type(
        self, fee_type: FeeType, at_date: Optional[date] = None
    ) -> List[FeeConfigurationModel]:
        conditions = [
            FeeConfigurationModel.fee_type == fee_type,
            FeeConfigurationModel.is_active.is_(True),
        ]
        if at_date:
            conditions.append(
                and_(
                    (FeeConfigurationModel.effective_from.is_(None))
                    | (FeeConfigurationModel.effective_from <= at_date),
                    (FeeConfigurationModel.effective_to.is_(None))
                    | (FeeConfigurationModel.effective_to >= at_date),
                )
            )
        stmt = select(FeeConfigurationModel).where(and_(*conditions))
        return self.session.execute(stmt).scalars().all()

    def list_paginated(
        self, limit: int, offset: int
    ) -> Tuple[List[FeeConfigurationModel], int]:
        total = int(
            self.session.execute(
                select(func.count()).select_from(FeeConfigurationModel)
            ).scalar_one()
        )
        items = (
            self.session.execute(
                select(FeeConfigurationModel).limit(limit).offset(offset)
            )
            .scalars()
            .all()
        )
        return list(items), total
