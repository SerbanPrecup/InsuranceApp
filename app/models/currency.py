from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.policy import PolicyModel

from decimal import Decimal
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Numeric, Boolean

from app.extensions import db


class CurrencyModel(db.Model):
    __tablename__ = "currencies"
    id: Mapped[int] = mapped_column(primary_key=True)

    code: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    exchange_rate_to_base: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    policies: Mapped[List["PolicyModel"]] = relationship(
        "PolicyModel", back_populates="currency"
    )
