import enum

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db


class AdministratorRole(enum.Enum):
    admin = "admin"
    manager = "manager"


class AdministratorModel(db.Model):
    __tablename__ = "administrators"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(200), nullable=False)

    email: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True
    )

    role: Mapped[AdministratorRole] = mapped_column(
        Enum(AdministratorRole, name="administrator_role"),
        nullable=False,
        default=AdministratorRole.admin,
    )
