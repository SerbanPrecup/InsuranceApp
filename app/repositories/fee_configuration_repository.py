import logging
from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import Session

from app.models import FeeConfigurationModel, FeeType

logger = logging.getLogger(__name__)


class FeeConfigurationRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, cfg: FeeConfigurationModel) -> FeeConfigurationModel:
        logger.debug(
            "Repo: add fee configuration name=%s type=%s",
            cfg.name,
            cfg.fee_type,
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
                select(FeeConfigurationModel)
                .order_by(FeeConfigurationModel.id.asc())
                .limit(limit)
                .offset(offset)
            )
            .scalars()
            .all()
        )
        return list(items), total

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
