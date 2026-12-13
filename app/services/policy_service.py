from __future__ import annotations
from typing import Optional, Tuple, List
import logging
from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models import PolicyModel, PolicyStatus, BrokerStatus

from app.repositories.policy_repository import PolicyRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.building_repository import BuildingRepository
from app.repositories.broker_repository import BrokerRepository
from app.repositories.currency_repository import CurrencyRepository
from app.repositories.fee_configuration_repository import (
    FeeConfigurationRepository,
)
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)

from app.services.policy_calculation_service import (
    PolicyCalculationService,
    PremiumCalculationResult,
)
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

    def get_policy_by_id(self, policy_id: int) -> PolicyModel:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError("Policy", policy_id)
        return policy

    def preview(self, data: dict) -> PremiumCalculationResult:
        """Calculate the premium for a would-be policy without saving it."""
        building, broker, _ = self._resolve_policy_refs(data)
        return self.calc_service.calculate(
            base_premium=data["base_premium"],
            building=building,
            at_date=date.today(),
            broker_commission_percentage=broker.commission_percentage,
        )

    def create_draft(self, data: dict) -> PolicyModel:
        base_premium = data["base_premium"]

        start_date = data["start_date"]
        end_date = data["end_date"]

        client_id = data["client_id"]
        building_id = data["building_id"]
        broker_id = data["broker_id"]
        currency_id = data["currency_id"]

        building, broker, _ = self._resolve_policy_refs(data)

        calc = self.calc_service.calculate(
            base_premium=base_premium,
            building=building,
            at_date=date.today(),
            broker_commission_percentage=broker.commission_percentage,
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
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating draft policy policy_number=%s "
                "client_id=%s building_id=%s broker_id=%s currency_id=%s",
                policy.policy_number,
                client_id,
                building_id,
                broker_id,
                currency_id,
            )

            raise ValidationError(
                "Policy could not be created due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()

            logger.exception(
                "Unexpected error while creating "
                "draft policy policy_number=%s "
                "client_id=%s building_id=%s broker_id=%s currency_id=%s",
                policy.policy_number,
                client_id,
                building_id,
                broker_id,
                currency_id,
            )
            raise

        logger.info(
            "Created draft policy policy_number=%s client_id=%s "
            "building_id=%s broker_id=%s",
            policy.policy_number,
            client_id,
            building_id,
            broker_id,
        )
        return policy

    def activate(self, policy_id: int) -> PolicyModel:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            logger.info("Policy not found policy_id=%s", policy_id)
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
            logger.info(
                "Broker not found broker_id=%s policy_id=%s",
                policy.broker_id,
                policy_id,
            )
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
            base_premium=policy.base_premium,
            building=building,
            at_date=today,
            broker_commission_percentage=broker.commission_percentage,
        )

        policy.final_premium = calc.final_premium
        policy.status = PolicyStatus.active
        policy.activated_at = datetime.now(timezone.utc)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while activating "
                "policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )

            raise ValidationError(
                "Policy could not be activated due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()

            logger.exception(
                "Unexpected error while activating "
                "policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )
            raise
        else:
            logger.info(
                "Activated policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )
            return policy

    def cancel(self, policy_id: int, *, reason: str) -> PolicyModel:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            logger.info("Policy not found policy_id=%s", policy_id)
            raise NotFoundError("Policy", policy_id)

        if policy.status != PolicyStatus.active:
            raise ValidationError("Only Active policies can be cancelled")

        policy.status = PolicyStatus.cancelled
        policy.cancelled_at = datetime.now(timezone.utc)
        policy.cancellation_reason = reason

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while cancelling "
                "policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )

            raise ValidationError(
                "Policy could not be cancelled due to invalid or "
                "conflicting data."
            ) from exc
        except Exception:
            self.session.rollback()

            logger.exception(
                "Unexpected error while cancelling "
                "policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )
            raise
        else:
            logger.info(
                "Cancelled policy id=%s policy_number=%s",
                policy.id,
                policy.policy_number,
            )
            return policy

    def expire_policies(self, *, as_of: date) -> int:
        policies = (
            self.session.query(PolicyModel)
            .filter(PolicyModel.status == PolicyStatus.active)
            .filter(PolicyModel.end_date < as_of)
            .all()
        )

        if not policies:
            return 0

        for policy in policies:
            policy.status = PolicyStatus.expired

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while expiring policies as_of=%s count=%s",
                as_of,
                len(policies),
            )
            raise ValidationError(
                "Policies could not be expired due to invalid or "
                "conflicting data."
            ) from exc

        logger.info(
            "Expired policies as_of=%s count=%s",
            as_of,
            len(policies),
        )
        return len(policies)

    def _resolve_policy_refs(self, data: dict):
        client_id = data["client_id"]
        client = self.client_repo.get_by_id(client_id)
        if not client:
            raise NotFoundError("Client", client_id)

        building_id = data["building_id"]
        building = self.building_repo.get_by_id(building_id)
        if not building:
            raise NotFoundError("Building", building_id)
        if building.owner_id != client_id:
            raise ValidationError(
                "Building does not belong to the provided client"
            )

        broker_id = data["broker_id"]
        broker = self.broker_repo.get_by_id(broker_id)
        if not broker:
            raise NotFoundError("Broker", broker_id)
        if broker.status != BrokerStatus.active:
            raise ValidationError(
                "Broker is inactive and cannot create policies"
            )

        currency_id = data["currency_id"]
        currency = self.currency_repo.get_by_id(currency_id)
        if not currency:
            raise NotFoundError("Currency", currency_id)
        if not currency.is_active:
            raise ValidationError("Currency is inactive and cannot be used")

        return building, broker, currency

    def _generate_policy_number(self) -> str:
        return f"POL-{uuid4().hex[:12].upper()}"

    def list_policies(
        self,
        *,
        client_id: Optional[int] = None,
        broker_id: Optional[int] = None,
        status: Optional[str] = None,
        start_date: str | None = None,
        end_date: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[PolicyModel], int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 100:
            raise ValidationError({"pageSize": "must be between 1 and 100"})

        start_dt = self._parse_iso_date("startDate", start_date)
        end_dt = self._parse_iso_date("endDate", end_date)

        if start_dt and end_dt and end_dt < start_dt:
            raise ValidationError({"endDate": "must be >= startDate"})
        status_enum = None
        if status:
            try:
                status_enum = PolicyStatus(status)
            except ValueError:
                raise ValidationError(
                    {
                        "status": (
                            f"must be one of: "
                            f"{[s.value for s in PolicyStatus]}"
                        )
                    }
                )

        limit = page_size
        offset = (page - 1) * page_size

        return self.policy_repo.list_by_filters(
            client_id=client_id,
            broker_id=broker_id,
            status=status_enum,
            start_date=start_dt,
            end_date=end_dt,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _parse_iso_date(field: str, raw: str | None) -> date | None:
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            raise ValidationError({field: "must be YYYY-MM-DD"})
