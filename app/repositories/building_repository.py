import logging
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import BuildingModel, PolicyModel
from app.repositories.base import paginate

logger = logging.getLogger(__name__)


class BuildingRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, building: BuildingModel) -> BuildingModel:
        logger.debug(
            "Repo: add building owner_id=%s city_id=%s",
            building.owner_id,
            building.city_id,
        )
        self.session.add(building)
        return building

    def get_by_id(self, building_id: int) -> BuildingModel | None:
        return self.session.get(BuildingModel, building_id)

    def has_policies(self, building_id: int) -> bool:
        stmt = select(exists().where(PolicyModel.building_id == building_id))
        return bool(self.session.execute(stmt).scalar())

    def delete(self, building: BuildingModel) -> None:
        logger.debug("Repo: delete building id=%s", building.id)
        self.session.delete(building)

    def list_for_client_paginated(
        self, client_id: int, limit: int, offset: int
    ) -> tuple[list[BuildingModel], int]:
        return paginate(
            self.session,
            select(BuildingModel)
            .where(BuildingModel.owner_id == client_id)
            .order_by(BuildingModel.id.asc()),
            limit=limit,
            offset=offset,
        )
