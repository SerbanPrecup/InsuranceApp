import logging
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import BuildingModel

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

    def list_for_client_paginated(
        self, client_id: int, limit: int, offset: int
    ) -> tuple[list[BuildingModel], int]:
        base = select(BuildingModel).where(BuildingModel.owner_id == client_id)

        total = self.session.execute(
            select(func.count())
            .select_from(BuildingModel)
            .where(BuildingModel.owner_id == client_id)
        ).scalar_one()

        items = (
            self.session.execute(base.limit(limit).offset(offset))
            .scalars()
            .all()
        )
        return list(items), int(total)
