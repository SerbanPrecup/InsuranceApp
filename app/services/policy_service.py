from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models import PolicyModel, PolicyStatus
from app.models import BrokerStatus

from app.repositories.policy_repository import PolicyRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.building_repository import BuildingRepository
from app.repositories.broker_repository import BrokerRepository
from app.repositories.currency_repository import CurrencyRepository
from app.repositories.fee_configuration_repository import FeeConfigurationRepository
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)

from app.services.policy_calculation_service import PolicyCalculationService
from app.services.errors import (
    ValidationError,
    NotFoundError,
)

logger = logging.getLogger(__name__)


class PolicyService:
    def __init__(self, session: Session):
        self.session = session

        self.policy_repo = PolicyRepository(session)
        self.client_repo = ClientRepository(session)
        self.building_repo = BuildingRepository(session)
        self.broker_repo = BrokerRepository(session)
        self.currency_repo = CurrencyRepository(session)
        self.fee_repo = FeeConfigurationRepository(session)
        self.risk_repo = RiskFactorConfigurationRepository(session)

        self.calc_service = PolicyCalculationService(
            fee_repo=self.fee_repo,
            risk_repo=self.risk_repo,
        )

    def create_draft(
        self,
        *,
        client_id: int,
        building_id: int,
        broker_id: int,
        currency_id: int,
        base_premium: Decimal,
        start_date: date,
        end_date: date,
    ) -> PolicyModel:
        if base_premium is None or base_premium <= 0:
            raise ValidationError("base_premium must be > 0")

        if start_date is None or end_date is None:
            raise ValidationError("start_date and end_date are required")

        if end_date <= start_date:
            raise ValidationError("end_date must be after start_date")

        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise NotFoundError("Client", client_id)

        building = self.building_repo.get_by_id(building_id)
        if not building:
            raise NotFoundError("Building", building_id)

        if building.owner_id != client_id:
            raise ValidationError("Building does not belong to the provided client")

        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            raise NotFoundError("Broker", broker_id)

        if broker.status != BrokerStatus.active:
            raise ValidationError("Broker is inactive and cannot create policies")

        currency = self.currency_repo.get_by_id(currency_id)
        if not currency:
            raise NotFoundError("Currency", currency_id)

        if not currency.is_active:
            raise ValidationError("Currency is inactive and cannot be used")

        calc = self.calc_service.calculate(
            base_premium=base_premium,
            building=building,
            at_date=date.today(),
        )

        policy = PolicyModel(
            policy_number=self._generate_policy_number(),
            status=PolicyStatus.draft,
            client_id=client_id,
            building_id=building_id,
            broker_id=broker_id,
            currency_id=currency_id,
            start_date=start_date,
            end_date=end_date,
            base_premium=base_premium,
            final_premium=calc.final_premium,
        )

        self.policy_repo.add(policy)
        self.session.commit()

        logger.info(
            "Created draft policy policy_number=%s client_id=%s building_id=%s broker_id=%s",
            policy.policy_number,
            client_id,
            building_id,
            broker_id,
        )
        return policy

    def activate(self, policy_id: int) -> PolicyModel:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError("Policy", policy_id)

        if policy.status != PolicyStatus.draft:
            raise ValidationError("Only Draft policies can be activated")

        today = date.today()
        if policy.start_date < today:
            raise ValidationError(
                "Cannot activate a policy with start_date in the past"
            )

        broker = self.broker_repo.get_by_id(policy.broker_id)
        if not broker:
            raise NotFoundError("Broker", policy.broker_id)

        if broker.status != BrokerStatus.active:
            raise ValidationError("Inactive broker cannot activate policies")

        currency = self.currency_repo.get_by_id(policy.currency_id)
        if not currency:
            raise NotFoundError("Currency", policy.currency_id)

        if not currency.is_active:
            raise ValidationError(
                "Inactive currency cannot be used to activate a policy"
            )

        building = self.building_repo.get_by_id(policy.building_id)

        if not building:
            raise NotFoundError("Building", policy.building_id)

        calc = self.calc_service.calculate(
            base_premium=policy.base_premium, building=building, at_date=today
        )

        policy.final_premium = calc.final_premium
        policy.status = PolicyStatus.active
        policy.activated_at = datetime.now(timezone.utc)

        self.session.commit()
        logger.info(
            "Activated policy id=%s policy_number=%s", policy.id, policy.policy_number
        )
        return policy

    def cancel(self, policy_id: int, *, reason: str) -> PolicyModel:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError("Policy", policy_id)

        if policy.status != PolicyStatus.active:
            raise ValidationError("Only Active policies can be cancelled")

        if not reason or not reason.strip():
            raise ValidationError("Cancellation reason is required")

        policy.status = PolicyStatus.cancelled
        policy.cancelled_at = datetime.now(timezone.utc)
        policy.cancellation_reason = reason.strip()

        self.session.commit()
        logger.info(
            "Cancelled policy id=%s policy_number=%s", policy.id, policy.policy_number
        )
        return policy

    def _generate_policy_number(self) -> str:
        return f"POL-{uuid4().hex[:12].upper()}"
