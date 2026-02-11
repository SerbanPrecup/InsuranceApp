import enum
from decimal import Decimal
from typing import Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.client import ClientModel
    from app.models.geography import CityModel
    from app.models.policy import PolicyModel


from sqlalchemy import Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class BuildingType(enum.Enum):
    residential = "residential"
    office = "office"
    industrial = "industrial"


class RiskIndicator(enum.Enum):
    flood_zone = "flood_zone"
    earthquake = "earthquake"


class BuildingModel(db.Model):
    __tablename__ = "buildings"

    id: Mapped[int] = mapped_column(primary_key=True)

    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clients.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    city_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    building_type: Mapped[BuildingType] = mapped_column(
        Enum(BuildingType, name="building_type"), nullable=False
    )

    street: Mapped[str] = mapped_column(String(100), nullable=False)
    number: Mapped[str] = mapped_column(String(10), nullable=False)

    construction_year: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    floors: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    surface_area: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    insured_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    risk_indicator: Mapped[Optional[RiskIndicator]] = mapped_column(
        Enum(RiskIndicator, name="risk_indicator"), nullable=True
    )

    owner: Mapped["ClientModel"] = relationship(
        "ClientModel", back_populates="buildings"
    )

    city: Mapped["CityModel"] = relationship(
        "CityModel", back_populates="buildings"
    )

    policies: Mapped[List["PolicyModel"]] = relationship(
        "PolicyModel", back_populates="building"
    )
