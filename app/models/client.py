import enum
from typing import List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.building import BuildingModel
    from app.models.policy import PolicyModel

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class ClientType(enum.Enum):
    individual = "individual"
    company = "company"


class ClientModel(db.Model):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)

    client_type: Mapped[ClientType] = mapped_column(
        Enum(ClientType, name="client_type"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    identifier: Mapped[str] = mapped_column(
        String(30), nullable=False, unique=True
    )

    email: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, unique=True
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, unique=True
    )
    address: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    buildings: Mapped[List["BuildingModel"]] = relationship(
        "BuildingModel", back_populates="owner"
    )

    policies: Mapped[List["PolicyModel"]] = relationship(
        "PolicyModel", back_populates="client"
    )
