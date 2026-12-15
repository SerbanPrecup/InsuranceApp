import logging
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import ClientModel, PolicyModel
from app.repositories.base import paginate

logger = logging.getLogger(__name__)


class ClientRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, client: ClientModel) -> ClientModel:
        logger.debug(
            "Repo: add client identifier=%s name=%s",
            client.identifier,
            client.name,
        )
        self.session.add(client)
        return client

    def get_by_id(self, client_id: int) -> ClientModel | None:
        return self.session.get(ClientModel, client_id)

    def has_policies(self, client_id: int) -> bool:
        stmt = select(exists().where(PolicyModel.client_id == client_id))
        return bool(self.session.execute(stmt).scalar())

    def delete(self, client: ClientModel) -> None:
        """Delete the client together with its buildings."""
        logger.debug("Repo: delete client id=%s", client.id)
        for building in client.buildings:
            self.session.delete(building)
        self.session.delete(client)

    def get_by_identifier(self, identifier: str) -> ClientModel | None:
        stmt = select(ClientModel).where(ClientModel.identifier == identifier)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_email(self, client_email: str) -> ClientModel | None:
        stmt = select(ClientModel).where(ClientModel.email == client_email)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_phone(self, client_phone: str) -> ClientModel | None:
        stmt = select(ClientModel).where(ClientModel.phone == client_phone)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_paginated(
        self, limit: int, offset: int
    ) -> tuple[list[ClientModel], int]:
        return paginate(
            self.session,
            select(ClientModel).order_by(ClientModel.id.asc()),
            limit=limit,
            offset=offset,
        )

    def search_by_name_paginated(
        self, name: str, limit: int, offset: int
    ) -> tuple[list[ClientModel], int]:
        return paginate(
            self.session,
            select(ClientModel)
            .where(ClientModel.name.ilike(f"%{name}%"))
            .order_by(ClientModel.id.asc()),
            limit=limit,
            offset=offset,
        )
