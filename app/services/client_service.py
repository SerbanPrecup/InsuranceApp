from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Sequence, Tuple, Union

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.scoping import scoped_session

from app.models import ClientModel, ClientType
from app.services.errors import ConflictError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)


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

        logger.debug(
            "Searching clients",
            extra={
                "name": (name or "").strip() or None,
                "identifier_suffix": (identifier[-4:] if identifier else None),
                "page": page,
                "page_size": page_size,
            },
        )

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

        logger.info(
            "Search clients completed",
            extra={"result_count": len(items), "total": total, "page": page},
        )

        return items, total

    def get_client_by_id(self, client_id: int) -> ClientModel:
        stmt = (
            select(ClientModel)
            .where(ClientModel.id == client_id)
            .options(selectinload(ClientModel.buildings))
        )
        client = self.session.execute(stmt).scalar_one_or_none()
        if not client:
            logger.warning("Client not found", extra={"client_id": client_id})
            raise NotFoundError("client", client_id)

        logger.debug("Loaded client by id", extra={"client_id": client_id})
        return client

    def create_client(self, data: Dict[str, Any]) -> ClientModel:
        raw_identifier = data.get("identifier") or ""
        logger.info(
            "Creating client",
            extra={
                "identifier_suffix": raw_identifier[-4:] if raw_identifier else None
            },
        )

        errors = {}
        if not data.get("client_type"):
            errors["client_type"] = "Client type is required"
        if not data.get("name") or not data["name"].strip():
            errors["name"] = "Name is required"
        if not data.get("identifier") or not data["identifier"].strip():
            errors["identifier"] = "Identifier is required"

        if data.get("identifier"):
            ident = data["identifier"].strip()
            existing = self.session.execute(
                select(ClientModel).where(ClientModel.identifier == ident)
            ).scalar_one_or_none()
            if existing:
                raise ConflictError("identifier", "Identifier already exists")
        if data.get("email"):
            email = data["email"].strip()
            if email:
                existing = self.session.execute(
                    select(ClientModel).where(ClientModel.email == email)
                ).scalar_one_or_none()
                if existing:
                    raise ConflictError("email", "Email already exists")
        if data.get("phone"):
            phone = data["phone"].strip()
            if phone:
                existing = self.session.execute(
                    select(ClientModel).where(ClientModel.phone == phone)
                ).scalar_one_or_none()
                if existing:
                    raise ConflictError("phone", "Phone already exists")

        if errors:
            raise ValidationError(errors)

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

            logger.warning(
                "Client creation conflict",
                extra={
                    "identifier_suffix": (
                        raw_identifier[-4:] if raw_identifier else None
                    ),
                    "error_message": msg,
                },
            )

            if "identifier" in msg:
                raise ConflictError("identifier", "Identifier already exists") from e
            if "email" in msg:
                raise ConflictError("email", "Email already exists") from e
            if "phone" in msg:
                raise ConflictError("phone", "Phone already exists") from e
            raise ConflictError("client", "unique constraint violated") from e
        self.session.refresh(client)
        logger.info("Client created", extra={"client_id": client.id})
        return client

    def update_client(self, client_id: int, data: Dict[str, Any]) -> ClientModel:
        logger.info("Updating client", extra={"client_id": client_id})
        stmt = select(ClientModel).where(ClientModel.id == client_id)
        client = self.session.execute(stmt).scalar_one_or_none()
        if not client:
            logger.warning(
                "Client not found for update", extra={"client_id": client_id}
            )
            raise NotFoundError("client", client_id)

        errors = {}
        if "identifier" in data:
            errors["identifier"] = "Identifier cannot be updated"
        if "client_type" in data:
            errors["client_type"] = "Client type cannot be updated"
        if "name" in data and data["name"] is not None:
            name = data["name"].strip()
            if not name:
                errors["name"] = "Name cannot be empty"
        if "email" in data:
            new_email = (data.get("email") or "").strip() or None
            if new_email:
                stmt_email = select(ClientModel).where(
                    ClientModel.email == new_email, ClientModel.id != client_id
                )
                existing = self.session.execute(stmt_email).scalar_one_or_none()
                if existing:
                    errors["email"] = "Email already exists"
        if "phone" in data:
            new_phone = (data.get("phone") or "").strip() or None
            if new_phone:
                stmt_phone = select(ClientModel).where(
                    ClientModel.phone == new_phone, ClientModel.id != client_id
                )
                existing = self.session.execute(stmt_phone).scalar_one_or_none()
                if existing:
                    errors["phone"] = "Phone already exists"
        if errors:
            raise ValidationError(errors)

        if "name" in data and data["name"] is not None:
            client.name = data["name"].strip()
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

            logger.warning(
                "Client update conflict",
                extra={"client_id": client_id, "error_message": msg},
            )

            conflict_errors = {}
            if "identifier" in msg:
                conflict_errors["identifier"] = "Identifier already exists"
            if "email" in msg:
                conflict_errors["email"] = "Email already exists"
            if "phone" in msg:
                conflict_errors["phone"] = "Phone already exists"
            if conflict_errors:
                raise ValidationError(conflict_errors) from e
            raise ConflictError("client", "unique constraint violated") from e

        self.session.refresh(client)
        logger.info("Client updated", extra={"client_id": client.id})
        return client
