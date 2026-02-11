import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ClientModel, ClientType
from app.repositories.client_repository import ClientRepository
from app.services.errors import ValidationError, NotFoundError, ConflictError

logger = logging.getLogger(__name__)


class ClientService:
    def __init__(self, session: Session, repo: ClientRepository | None = None):
        self.session = session
        self.repo = repo or ClientRepository(session)

    def create_client(self, data: dict) -> ClientModel:
        client_type = data["client_type"].strip().lower()
        if client_type not in {"individual", "company"}:
            raise ValidationError(
                "client_type must be 'individual' or 'company'."
            )

        identifier = data["identifier"].strip()
        if not identifier:
            raise ValidationError("identifier is required.")

        if self.repo.get_by_identifier(identifier):
            logger.info(
                "Create client conflict: identifier already exists "
                "identifier=%s",
                identifier,
            )
            raise ConflictError("identifier", "identifier already exists.")

        email = data.get("email")
        email = (
            email.strip() if isinstance(email, str) and email.strip() else None
        )

        phone = data.get("phone")
        phone = (
            phone.strip() if isinstance(phone, str) and phone.strip() else None
        )

        address = data.get("address")
        address = (
            address.strip()
            if isinstance(address, str) and address.strip()
            else None
        )

        client = ClientModel(
            client_type=ClientType(client_type),
            name=data["name"].strip(),
            identifier=identifier,
            email=email,
            phone=phone,
            address=address,
        )

        self.repo.add(client)

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while creating client identifier=%s",
                identifier,
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error (duplicate identifier or invalid data)."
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

        if "identifier" in data:
            logger.info(
                "Attempt to change client identifier client_id=%s",
                client_id,
            )
            raise ValidationError("Client identifier cannot be changed.")

        for field in ("name", "email", "phone", "address"):
            if field in data and data[field] is not None:
                setattr(
                    client,
                    field,
                    (
                        data[field].strip()
                        if isinstance(data[field], str)
                        else data[field]
                    ),
                )

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while updating client id=%s",
                client_id,
            )
            self.session.rollback()
            raise ValidationError("Integrity error.") from exc

        logger.info(
            "Updated client id=%s fields=%s",
            client.id,
            list(data.keys()),
        )
        return client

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
