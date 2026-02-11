import enum
from datetime import date
from typing import Optional
from decimal import Decimal
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Enum, String, Numeric, Date, Boolean

from app.extensions import db


class FeeType(enum.Enum):
    broker_commission = "broker_commission"
    risk_adjustment = "risk_adjustment"
    admin_fee = "admin_fee"


class FeeConfigurationModel(db.Model):
    __tablename__ = "fee_configurations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)

    fee_type: Mapped[FeeType] = mapped_column(
        Enum(FeeType, name="fee_type"),
        nullable=False,
    )

    percentage: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)

    effective_from: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True, index=True
    )
    effective_to: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True, index=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
