import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ClientModel, ClientType
from app.repositories.client_repository import ClientRepository
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)
EMAIL_ALREADY_EXISTS = "email already exists."
PHONE_ALREADY_EXISTS = "phone already exists."


class ClientService:
    def __init__(self, session: Session, repo: ClientRepository | None = None):
        self.session = session
        self.repo = repo or ClientRepository(session)

    def create_client(self, data: dict) -> ClientModel:
        client_type = data["client_type"]

        identifier = data["identifier"]

        if self.repo.get_by_identifier(identifier):
            logger.info(
                "Create client conflict: identifier already exists "
                "identifier=%s",
                identifier,
            )
            raise ConflictError("identifier", "identifier already exists.")

        email = data.get("email")
        if email is not None and self.repo.get_by_email(email):
            logger.info(
                "Create client conflict: email already exists email=%s",
                email,
            )
            raise ConflictError("email", EMAIL_ALREADY_EXISTS)

        phone = data.get("phone")
        if phone is not None and self.repo.get_by_phone(phone):
            logger.info(
                "Create client conflict: phone already exists phone=%s",
                phone,
            )
            raise ConflictError("phone", PHONE_ALREADY_EXISTS)
        name = data["name"]
        address = data.get("address")

        client = ClientModel(
            client_type=ClientType(client_type),
            name=name,
            identifier=identifier,
            email=email,
            phone=phone,
            address=address,
        )

        self.repo.add(client)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while creating client identifier=%s",
                identifier,
            )

            error_message = str(exc.orig).lower()

            if "identifier" in error_message:
                raise ConflictError(
                    "identifier", "identifier already exists."
                ) from exc

            if "email" in error_message:
                raise ConflictError("email", EMAIL_ALREADY_EXISTS) from exc

            if "phone" in error_message:
                raise ConflictError("phone", PHONE_ALREADY_EXISTS) from exc

            raise ValidationError(
                "Client could not be created due to invalid or "
                "conflicting data."
            ) from exc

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

        self._ensure_identifier_not_updated(client_id, data)
        self._apply_update_fields(client, client_id, data)
        self._commit_update_client(client_id)

        logger.info(
            "Updated client id=%s fields=%s", client.id, list(data.keys())
        )
        return client

    def _ensure_identifier_not_updated(
        self, client_id: int, data: dict
    ) -> None:
        if "identifier" not in data:
            return

        logger.info(
            "Attempt to change client identifier client_id=%s",
            client_id,
        )
        raise ValidationError("Client identifier cannot be changed.")

    def _apply_update_fields(
        self, client: ClientModel, client_id: int, data: dict
    ) -> None:
        if "name" in data:
            client.name = data["name"]

        if "email" in data:
            email = data.get("email")
            self._validate_unique_email_for_update(client_id, email)
            client.email = email

        if "phone" in data:
            phone = data.get("phone")
            self._validate_unique_phone_for_update(client_id, phone)
            client.phone = phone

        if "address" in data:
            client.address = data.get("address")

    def _validate_unique_email_for_update(
        self, client_id: int, email: str | None
    ) -> None:
        if email is None:
            return

        existing = self.repo.get_by_email(email)
        if not existing or existing.id == client_id:
            return

        logger.info(
            "Update client conflict: email already exists email=%s",
            email,
        )
        raise ConflictError("email", EMAIL_ALREADY_EXISTS)

    def _validate_unique_phone_for_update(
        self, client_id: int, phone: str | None
    ) -> None:
        if phone is None:
            return

        existing = self.repo.get_by_phone(phone)
        if not existing or existing.id == client_id:
            return

        logger.info(
            "Update client conflict: phone already exists phone=%s",
            phone,
        )
        raise ConflictError("phone", PHONE_ALREADY_EXISTS)

    def _commit_update_client(self, client_id: int) -> None:
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()

            logger.exception(
                "IntegrityError while updating client id=%s", client_id
            )

            error_message = str(exc.orig).lower()

            if "email" in error_message:
                raise ConflictError("email", EMAIL_ALREADY_EXISTS) from exc

            if "phone" in error_message:
                raise ConflictError("phone", PHONE_ALREADY_EXISTS) from exc

            raise ValidationError(
                "Client could not be updated due to invalid or "
                "conflicting data."
            ) from exc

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
        limit, offset = self._to_limit_offset(page, page_size)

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

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
