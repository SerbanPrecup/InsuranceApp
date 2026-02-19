import logging
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import ClientModel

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
        total = self.session.execute(
            select(func.count()).select_from(ClientModel)
        ).scalar_one()
        items = (
            self.session.execute(
                select(ClientModel).limit(limit).offset(offset)
            )
            .scalars()
            .all()
        )
        return list(items), int(total)

    def search_by_name_paginated(
        self, name: str, limit: int, offset: int
    ) -> tuple[list[ClientModel], int]:
        stmt = select(ClientModel).where(ClientModel.name.ilike(f"%{name}%"))
        total = self.session.execute(
            select(func.count()).select_from(stmt.subquery())
        ).scalar_one()
        items = (
            self.session.execute(stmt.limit(limit).offset(offset))
            .scalars()
            .all()
        )
        return list(items), int(total)
