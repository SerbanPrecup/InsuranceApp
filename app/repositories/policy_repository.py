import logging
from datetime import date
from typing import List, Optional, Tuple

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session

from app.models import PolicyModel, PolicyStatus

logger = logging.getLogger(__name__)


class PolicyRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, policy: PolicyModel) -> PolicyModel:
        logger.debug("Repo: add policy policy_number=%s", policy.policy_number)
        self.session.add(policy)
        return policy

    def get_by_id(self, policy_id: int) -> PolicyModel | None:
        return self.session.get(PolicyModel, policy_id)

    def get_by_policy_number(self, policy_number: str) -> PolicyModel | None:
        stmt = select(PolicyModel).where(PolicyModel.policy_number == policy_number)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_paginated(self, limit: int, offset: int) -> Tuple[List[PolicyModel], int]:
        total = int(
            self.session.execute(
                select(func.count()).select_from(PolicyModel)
            ).scalar_one()
        )
        items = (
            self.session.execute(select(PolicyModel).limit(limit).offset(offset))
            .scalars()
            .all()
        )
        return list(items), total

    def list_by_client(
        self, client_id: int, limit: int, offset: int
    ) -> Tuple[List[PolicyModel], int]:
        stmt = select(PolicyModel).where(PolicyModel.client_id == client_id)
        total = int(
            self.session.execute(
                select(func.count()).select_from(stmt.subquery())
            ).scalar_one()
        )
        items = self.session.execute(stmt.limit(limit).offset(offset)).scalars().all()
        return list(items), total

    def list_by_broker(
        self, broker_id: int, limit: int, offset: int
    ) -> Tuple[List[PolicyModel], int]:
        stmt = select(PolicyModel).where(PolicyModel.broker_id == broker_id)
        total = int(
            self.session.execute(
                select(func.count()).select_from(stmt.subquery())
            ).scalar_one()
        )
        items = self.session.execute(stmt.limit(limit).offset(offset)).scalars().all()
        return list(items), total

    def list_by_filters(
        self,
        status: Optional[PolicyStatus] = None,
        start_from: Optional[date] = None,
        start_to: Optional[date] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[PolicyModel], int]:
        conditions = []
        if status is not None:
            conditions.append(PolicyModel.status == status)
        if start_from is not None:
            conditions.append(PolicyModel.start_date >= start_from)
        if start_to is not None:
            conditions.append(PolicyModel.start_date <= start_to)

        stmt = select(PolicyModel)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        total = int(
            self.session.execute(
                select(func.count()).select_from(stmt.subquery())
            ).scalar_one()
        )

        items = self.session.execute(stmt.limit(limit).offset(offset)).scalars().all()
        return list(items), total
