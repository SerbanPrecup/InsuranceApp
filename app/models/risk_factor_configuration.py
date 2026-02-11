import enum
from decimal import Decimal
from sqlalchemy import Boolean, Enum, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class RiskFactorLevel(enum.Enum):
    country = "country"
    county = "county"
    city = "city"
    building_type = "building_type"


class RiskFactorConfigurationModel(db.Model):
    __tablename__ = "risk_factor_configurations"

    id: Mapped[int] = mapped_column(primary_key=True)

    level: Mapped[RiskFactorLevel] = mapped_column(
        Enum(RiskFactorLevel, name="risk_factor_level"),
        nullable=False,
    )

    reference_id: Mapped[str] = mapped_column(String(100), nullable=False)

    adjustment_percentage: Mapped[Decimal] = mapped_column(
        Numeric(7, 4), nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
