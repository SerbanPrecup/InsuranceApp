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

IDENTIFIER_EXISTS_ERROR = "Identifier already exists"
EMAIL_EXISTS_ERROR = "Email already exists"
PHONE_EXISTS_ERROR = "Phone already exists"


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
        self._validate_pagination(page, page_size)

        logger.debug(
            "Searching clients",
            extra={
                "name": (name or "").strip() or None,
                "identifier_suffix": (identifier[-4:] if identifier else None),
                "page": page,
                "page_size": page_size,
            },
        )

        stmt, count_stmt = self._build_search_statements(name, identifier)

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

    def _validate_pagination(self, page: int, page_size: int) -> None:
        if page < 1:
            raise ValidationError("page must be >= 1")
        if page_size < 1 or page_size > 100:
            raise ValidationError("page_size must be between 1 and 100")

    def _build_search_statements(
        self, name: Optional[str], identifier: Optional[str]
    ) -> Tuple[Any, Any]:
        stmt = select(ClientModel)
        count_stmt = select(func.count()).select_from(ClientModel)

        stmt, count_stmt = self._apply_identifier_filter(stmt, count_stmt, identifier)
        stmt, count_stmt = self._apply_name_filter(stmt, count_stmt, name)

        return stmt, count_stmt

    def _apply_identifier_filter(
        self, stmt: Any, count_stmt: Any, identifier: Optional[str]
    ) -> Tuple[Any, Any]:
        if identifier and identifier.strip():
            ident = identifier.strip()
            stmt = stmt.where(ClientModel.identifier == ident)
            count_stmt = count_stmt.where(ClientModel.identifier == ident)
        return stmt, count_stmt

    def _apply_name_filter(
        self, stmt: Any, count_stmt: Any, name: Optional[str]
    ) -> Tuple[Any, Any]:
        if name and name.strip():
            cleaned_name = name.strip()
            stmt = stmt.where(ClientModel.name.ilike(f"%{cleaned_name}%"))
            count_stmt = count_stmt.where(ClientModel.name.ilike(f"%{cleaned_name}%"))
        return stmt, count_stmt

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

        errors = self._validate_create_data(data)
        self._validate_unique_fields_on_create(data)

        if errors:
            raise ValidationError(errors)

        client = self._build_client(data)
        self.session.add(client)

        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            self._handle_create_integrity_error(e, raw_identifier)
        self.session.refresh(client)
        logger.info("Client created", extra={"client_id": client.id})
        return client

    def update_client(self, client_id: int, data: Dict[str, Any]) -> ClientModel:
        logger.info("Updating client", extra={"client_id": client_id})
        client = self._get_client_for_update_or_raise(client_id)

        errors = self._validate_update_data(client_id, data)
        if errors:
            raise ValidationError(errors)

        self._apply_update_data(client, data)

        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            self._handle_update_integrity_error(e, client_id)

        self.session.refresh(client)
        logger.info("Client updated", extra={"client_id": client.id})
        return client

    def _get_client_for_update_or_raise(self, client_id: int) -> ClientModel:
        stmt = select(ClientModel).where(ClientModel.id == client_id)
        client = self.session.execute(stmt).scalar_one_or_none()
        if not client:
            logger.warning(
                "Client not found for update", extra={"client_id": client_id}
            )
            raise NotFoundError("client", client_id)
        return client

    def _validate_create_data(self, data: Dict[str, Any]) -> Dict[str, str]:
        errors: Dict[str, str] = {}
        if not data.get("client_type"):
            errors["client_type"] = "Client type is required"
        if not data.get("name") or not data["name"].strip():
            errors["name"] = "Name is required"
        if not data.get("identifier") or not data["identifier"].strip():
            errors["identifier"] = "Identifier is required"
        return errors

    def _validate_unique_fields_on_create(self, data: Dict[str, Any]) -> None:
        if data.get("identifier"):
            ident = data["identifier"].strip()
            existing = self.session.execute(
                select(ClientModel).where(ClientModel.identifier == ident)
            ).scalar_one_or_none()
            if existing:
                raise ConflictError("identifier", IDENTIFIER_EXISTS_ERROR)
        if data.get("email"):
            email = data["email"].strip()
            if email:
                existing = self.session.execute(
                    select(ClientModel).where(ClientModel.email == email)
                ).scalar_one_or_none()
                if existing:
                    raise ConflictError("email", EMAIL_EXISTS_ERROR)
        if data.get("phone"):
            phone = data["phone"].strip()
            if phone:
                existing = self.session.execute(
                    select(ClientModel).where(ClientModel.phone == phone)
                ).scalar_one_or_none()
                if existing:
                    raise ConflictError("phone", PHONE_EXISTS_ERROR)

    def _validate_update_data(
        self, client_id: int, data: Dict[str, Any]
    ) -> Dict[str, str]:
        errors: Dict[str, str] = {}
        if "identifier" in data:
            errors["identifier"] = "Identifier cannot be updated"
        if "client_type" in data:
            errors["client_type"] = "Client type cannot be updated"
        if "name" in data and data["name"] is not None:
            name = data["name"].strip()
            if not name:
                errors["name"] = "Name cannot be empty"
        self._validate_unique_contact_on_update(client_id, data, errors)
        return errors

    def _validate_unique_contact_on_update(
        self,
        client_id: int,
        data: Dict[str, Any],
        errors: Dict[str, str],
    ) -> None:
        contact_fields = (
            ("email", EMAIL_EXISTS_ERROR),
            ("phone", PHONE_EXISTS_ERROR),
        )
        for field_name, error_message in contact_fields:
            self._check_unique_contact_field(
                client_id=client_id,
                data=data,
                field_name=field_name,
                error_message=error_message,
                errors=errors,
            )

    def _apply_update_data(self, client: ClientModel, data: Dict[str, Any]) -> None:
        if "name" in data and data["name"] is not None:
            client.name = data["name"].strip()
        if "email" in data:
            client.email = (data.get("email") or "").strip() or None
        if "phone" in data:
            client.phone = (data.get("phone") or "").strip() or None
        if "address" in data:
            client.address = (data.get("address") or "").strip() or None

    def _build_client(self, data: Dict[str, Any]) -> ClientModel:
        client = ClientModel()
        client.client_type = ClientType(data["client_type"])
        client.name = data["name"].strip()
        client.identifier = data["identifier"].strip()
        client.email = (data.get("email") or "").strip() or None
        client.phone = (data.get("phone") or "").strip() or None
        client.address = (data.get("address") or "").strip() or None
        return client

    def _handle_create_integrity_error(
        self, error: IntegrityError, raw_identifier: str
    ) -> None:
        msg = str(error.orig).lower() if error.orig else str(error).lower()

        logger.warning(
            "Client creation conflict",
            extra={
                "identifier_suffix": raw_identifier[-4:] if raw_identifier else None,
                "error_message": msg,
            },
        )

        self._raise_conflict_from_message(msg, error, as_validation=False)

    def _handle_update_integrity_error(
        self, error: IntegrityError, client_id: int
    ) -> None:
        msg = str(error.orig).lower() if error.orig else str(error).lower()

        logger.warning(
            "Client update conflict",
            extra={"client_id": client_id, "error_message": msg},
        )

        self._raise_conflict_from_message(msg, error, as_validation=True)

    def _raise_conflict_from_message(
        self, msg: str, error: IntegrityError, as_validation: bool
    ) -> None:
        conflict_errors = self._extract_conflict_errors(msg)

        if conflict_errors and as_validation:
            raise ValidationError(conflict_errors) from error

        for field_name, error_message in conflict_errors.items():
            raise ConflictError(field_name, error_message) from error

        raise ConflictError("client", "unique constraint violated") from error

    def _check_unique_contact_field(
        self,
        client_id: int,
        data: Dict[str, Any],
        field_name: str,
        error_message: str,
        errors: Dict[str, str],
    ) -> None:
        if field_name not in data:
            return
        value = (data.get(field_name) or "").strip() or None
        if not value:
            return
        stmt = select(ClientModel).where(
            getattr(ClientModel, field_name) == value, ClientModel.id != client_id
        )
        existing = self.session.execute(stmt).scalar_one_or_none()
        if existing:
            errors[field_name] = error_message

    def _extract_conflict_errors(self, msg: str) -> Dict[str, str]:
        conflict_map = {
            "identifier": IDENTIFIER_EXISTS_ERROR,
            "email": EMAIL_EXISTS_ERROR,
            "phone": PHONE_EXISTS_ERROR,
        }
        return {key: value for key, value in conflict_map.items() if key in msg}
