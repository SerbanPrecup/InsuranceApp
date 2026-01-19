from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Tuple, Union

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.scoping import scoped_session

from app.models import ClientModel, ClientType
from app.services.errors import ConflictError, NotFoundError, ValidationError


class ClientService:
    def __init__(self, session: Union[Session, scoped_session]):
        self.session = session

    def search_clients(
        self,
        name: Optional[str] = None,
        identifier: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[Sequence[ClientModel], int]:
        if page < 1:
            raise ValidationError("page must be >= 1")
        if page_size < 1 or page_size > 100:
            raise ValidationError("page_size must be between 1 and 100")

        stmt = select(ClientModel)
        count_stmt = select(func.count()).select_from(ClientModel)

        if identifier and identifier.strip():
            ident = identifier.strip()
            stmt = stmt.where(ClientModel.identifier == ident)
            count_stmt = count_stmt.where(ClientModel.identifier == ident)

        if name and name.strip():
            name = name.strip()
            stmt = stmt.where(ClientModel.name.ilike(f"%{name}%"))
            count_stmt = count_stmt.where(ClientModel.name.ilike(f"%{name}%"))

        total = self.session.execute(count_stmt).scalar_one()

        stmt = (
            stmt.order_by(ClientModel.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        items = self.session.execute(stmt).scalars().all()
        return items, total

    def get_client_by_id(self, client_id: int) -> ClientModel:
        stmt = (
            select(ClientModel)
            .where(ClientModel.id == client_id)
            .options(selectinload(ClientModel.buildings))
        )
        client = self.session.execute(stmt).scalar_one_or_none()
        if not client:
            raise NotFoundError("client", client_id)
        return client

    def create_client(self, data: Dict[str, Any]) -> ClientModel:
        client = ClientModel()
        client.client_type = ClientType(data["client_type"])
        client.name = data["name"].strip()
        client.identifier = data["identifier"].strip()
        client.email = (data.get("email") or "").strip() or None
        client.phone = (data.get("phone") or "").strip() or None
        client.address = (data.get("address") or "").strip() or None
        self.session.add(client)

        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            msg = str(e.orig).lower() if e.orig else str(e).lower()
            if "identifier" in msg:
                raise ConflictError("identifier", "identifier already exists") from e
            elif "email" in msg:
                raise ConflictError("email", "email already exists") from e
            elif "phone" in msg:
                raise ConflictError("phone", "phone already exists") from e
            raise ConflictError("client", "unique constraint violated") from e
        self.session.refresh(client)
        return client

    def update_client(self, client_id: int, data: Dict[str, Any]) -> ClientModel:
        stmt = select(ClientModel).where(ClientModel.id == client_id)
        client = self.session.execute(stmt).scalar_one_or_none()
        if not client:
            raise NotFoundError("client", client_id)

        if "identifier" in data:
            raise ValidationError("identifier cannot be updated")

        if "client_type" in data:
            raise ValidationError("client_type cannot be updated")

        if "name" in data and data["name"] is not None:
            name = data["name"].strip()
            if not name:
                raise ValidationError("name cannot be empty")
            client.name = name

        if "email" in data:
            client.email = (data.get("email") or "").strip() or None

        if "phone" in data:
            client.phone = (data.get("phone") or "").strip() or None

        if "address" in data:
            client.address = (data.get("address") or "").strip() or None

        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            msg = str(e.orig).lower() if e.orig else str(e).lower()
            if "identifier" in msg:
                raise ConflictError("identifier", "identifier already exists") from e
            raise ConflictError("client", "unique constraint violated") from e

        self.session.refresh(client)
        return client
