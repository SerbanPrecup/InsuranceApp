import enum
from datetime import date, datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.currency import CurrencyModel
    from app.models.building import BuildingModel
from decimal import Decimal
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum, String, Numeric, ForeignKey, DateTime, func, Date

from app.extensions import db


class PolicyStatus(enum.Enum):
    draft = "draft"
    active = "active"
    expired = "expired"
    cancelled = "cancelled"


class PolicyModel(db.Model):
    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(primary_key=True)

    policy_number: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True
    )

    status: Mapped[PolicyStatus] = mapped_column(
        Enum(PolicyStatus, name="policy_status"),
        nullable=False,
        default=PolicyStatus.draft,
    )

    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id"), nullable=False, index=True
    )
    building_id: Mapped[int] = mapped_column(
        ForeignKey("buildings.id"), nullable=False, index=True
    )
    broker_id: Mapped[int] = mapped_column(
        ForeignKey("brokers.id"), nullable=False, index=True
    )
    currency_id: Mapped[int] = mapped_column(
        ForeignKey("currencies.id"), nullable=False, index=True
    )

    client = relationship("ClientModel", back_populates="policies")
    building: Mapped["BuildingModel"] = relationship(
        "BuildingModel", back_populates="policies"
    )
    broker = relationship("BrokerModel", back_populates="policies")
    currency: Mapped["CurrencyModel"] = relationship(
        "CurrencyModel", back_populates="policies"
    )

    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    base_premium: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )
    final_premium: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    activated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
