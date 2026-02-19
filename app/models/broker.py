from app.extensions import db
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Enum, String, Numeric
from typing import List, Optional, TYPE_CHECKING
import enum
from decimal import Decimal

if TYPE_CHECKING:
    from app.models.policy import PolicyModel


class BrokerStatus(enum.Enum):
    active = "active"
    inactive = "inactive"


class BrokerModel(db.Model):
    __tablename__ = "brokers"

    id: Mapped[int] = mapped_column(primary_key=True)

    broker_code: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, unique=True
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, unique=True
    )
    status: Mapped[BrokerStatus] = mapped_column(
        Enum(BrokerStatus, name="broker_status"),
        nullable=False,
        default=BrokerStatus.active,
    )
    commission_percentage: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    policies: Mapped[List["PolicyModel"]] = relationship(
        "PolicyModel", back_populates="broker"
    )
