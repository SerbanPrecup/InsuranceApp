from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.building import BuildingModel

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class CountryModel(db.Model):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)

    counties: Mapped[List["CountyModel"]] = relationship(
        "CountyModel",
        back_populates="country",
        cascade="all, delete-orphan",
    )


class CountyModel(db.Model):
    __tablename__ = "counties"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False)

    country_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
    )

    country: Mapped["CountryModel"] = relationship(
        "CountryModel", back_populates="counties"
    )
    cities: Mapped[List["CityModel"]] = relationship(
        "CityModel",
        back_populates="county",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("country_id", "name", name="uq_county_country_name"),
    )


class CityModel(db.Model):
    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False)

    county_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("counties.id", ondelete="CASCADE"),
        nullable=False,
    )

    county: Mapped["CountyModel"] = relationship(
        "CountyModel", back_populates="cities"
    )
    buildings: Mapped[List["BuildingModel"]] = relationship(
        "BuildingModel", back_populates="city"
    )

    __table_args__ = (
        UniqueConstraint("county_id", "name", name="uq_city_county_name"),
    )
