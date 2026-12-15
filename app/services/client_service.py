import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ClientModel, ClientType
from app.repositories.client_repository import ClientRepository
from app.services.base import commit_or_raise, to_limit_offset
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)
EMAIL_ALREADY_EXISTS = "email already exists."
PHONE_ALREADY_EXISTS = "phone already exists."
CLIENT_HAS_POLICIES = "Client has policies and cannot be deleted."


def _raise_unique_conflict(
    exc: IntegrityError, fields: tuple[str, ...]
) -> None:
    """Map a unique-constraint violation on one of `fields` to a 409."""
    error_message = str(exc.orig).lower()
    for field in fields:
        if field in error_message:
            raise ConflictError(field, f"{field} already exists.") from exc


class ClientService:
    def __init__(self, session: Session, repo: ClientRepository | None = None):
        self.session = session
        self.repo = repo or ClientRepository(session)

    def create_client(self, data: dict) -> ClientModel:
        identifier = data["identifier"]

        if self.repo.get_by_identifier(identifier):
            logger.info(
                "Create client conflict: identifier already exists "
                "identifier=%s",
                identifier,
            )
            raise ConflictError("identifier", "identifier already exists.")

        email = data.get("email")
        phone = data.get("phone")
        self._validate_unique_email(None, email)
        self._validate_unique_phone(None, phone)

        client = ClientModel(
            client_type=ClientType(data["client_type"]),
            name=data["name"],
            identifier=identifier,
            email=email,
            phone=phone,
            address=data.get("address"),
        )
        self.repo.add(client)
        commit_or_raise(
            self.session,
            "Client",
            "created",
            on_integrity_error=lambda exc: _raise_unique_conflict(
                exc, ("identifier", "email", "phone")
            ),
        )

        logger.info(
            "Created client id=%s identifier=%s client_type=%s",
            client.id,
            client.identifier,
            client.client_type.value,
        )
        return client

    def update_client(self, client_id: int, data: dict) -> ClientModel:
        client = self.repo.get_by_id(client_id)
        if not client:
            logger.info("Client not found client_id=%s", client_id)
            raise NotFoundError("Client", client_id)

        if "identifier" in data:
            logger.info(
                "Attempt to change client identifier client_id=%s",
                client_id,
            )
            raise ValidationError("Client identifier cannot be changed.")

        if "name" in data:
            client.name = data["name"]
        if "email" in data:
            self._validate_unique_email(client_id, data["email"])
            client.email = data["email"]
        if "phone" in data:
            self._validate_unique_phone(client_id, data["phone"])
            client.phone = data["phone"]
        if "address" in data:
            client.address = data["address"]

        commit_or_raise(
            self.session,
            "Client",
            "updated",
            on_integrity_error=lambda exc: _raise_unique_conflict(
                exc, ("email", "phone")
            ),
        )

        logger.info(
            "Updated client id=%s fields=%s", client.id, list(data.keys())
        )
        return client

    def delete_client(self, client_id: int) -> None:
        """Delete a client and its buildings; refused once it has policies."""
        client = self.get_client_by_id(client_id)
        if self.repo.has_policies(client_id):
            logger.info(
                "Delete client refused: client has policies client_id=%s",
                client_id,
            )
            raise ConflictError("policies", CLIENT_HAS_POLICIES)

        self.repo.delete(client)
        commit_or_raise(self.session, "Client", "deleted")
        logger.info("Deleted client id=%s", client_id)

    def _validate_unique_email(
        self, client_id: int | None, email: str | None
    ) -> None:
        if email is None:
            return
        existing = self.repo.get_by_email(email)
        if existing and existing.id != client_id:
            logger.info("Client conflict: email already exists email=%s", email)
            raise ConflictError("email", EMAIL_ALREADY_EXISTS)

    def _validate_unique_phone(
        self, client_id: int | None, phone: str | None
    ) -> None:
        if phone is None:
            return
        existing = self.repo.get_by_phone(phone)
        if existing and existing.id != client_id:
            logger.info("Client conflict: phone already exists phone=%s", phone)
            raise ConflictError("phone", PHONE_ALREADY_EXISTS)

    def get_client_by_id(self, client_id: int) -> ClientModel:
        client = self.repo.get_by_id(client_id)
        if not client:
            raise NotFoundError("Client", client_id)
        return client

    def search_clients(
        self,
        *,
        name: str | None,
        identifier: str | None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ClientModel], int]:
        limit, offset = to_limit_offset(page, page_size)

        identifier_clean = identifier.strip() if identifier else ""

        if identifier_clean:
            client = self.repo.get_by_identifier(identifier_clean)
            if client:
                return [client], 1
            return [], 0

        if name:
            return self.repo.search_by_name_paginated(
                name=name.strip(),
                limit=limit,
                offset=offset,
            )

        return self.repo.list_paginated(limit=limit, offset=offset)
