import logging
from datetime import date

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
        stmt = select(PolicyModel).where(
            PolicyModel.policy_number == policy_number
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def list_by_filters(
        self,
        *,
        client_id: int | None = None,
        broker_id: int | None = None,
        status: PolicyStatus | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[PolicyModel], int]:
        conditions = []
        if client_id is not None:
            conditions.append(PolicyModel.client_id == client_id)

        if broker_id is not None:
            conditions.append(PolicyModel.broker_id == broker_id)

        if status is not None:
            conditions.append(PolicyModel.status == status)

        if start_date is not None:
            conditions.append(PolicyModel.end_date >= start_date)

        if end_date is not None:
            conditions.append(PolicyModel.start_date <= end_date)

        stmt = select(PolicyModel)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        stmt = stmt.order_by(
            PolicyModel.start_date.desc(),
            PolicyModel.id.desc(),
        )

        total = int(
            self.session.execute(
                select(func.count()).select_from(stmt.subquery())
            ).scalar_one()
        )

        items = (
            self.session.execute(stmt.limit(limit).offset(offset))
            .scalars()
            .all()
        )
        return list(items), total
