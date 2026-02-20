import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import BuildingModel, BuildingType, RiskIndicator
from app.repositories.building_repository import BuildingRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.geography_repository import GeographyRepository
from app.services.errors import ValidationError, NotFoundError

logger = logging.getLogger(__name__)


class BuildingService:
    def __init__(
        self,
        session: Session,
        repo: BuildingRepository | None = None,
        client_repo: ClientRepository | None = None,
        geo_repo: GeographyRepository | None = None,
    ):
        self.session = session
        self.repo = repo or BuildingRepository(session)
        self.client_repo = client_repo or ClientRepository(session)
        self.geo_repo = geo_repo or GeographyRepository(session)

    def list_client_buildings(
        self, *, client_id: int, page: int = 1, page_size: int = 20
    ):
        limit, offset = self._to_limit_offset(page, page_size)

        if not self.client_repo.get_by_id(client_id):
            logger.info("Client not found client_id=%s", client_id)
            raise NotFoundError("Client", client_id)

        return self.repo.list_for_client_paginated(client_id, limit, offset)

    def get_building_by_id(self, building_id: int):
        building = self.repo.get_by_id(building_id)
        if not building:
            logger.info("Building not found building_id=%s", building_id)
            raise NotFoundError("Building", building_id)
        return building

    def create_building_for_client(
        self, client_id: int, data: dict
    ) -> BuildingModel:
        if not self.client_repo.get_by_id(client_id):
            logger.info("Client not found client_id=%s", client_id)
            raise NotFoundError("Client", client_id)

        city_id = data["city_id"]
        if not self.geo_repo.city_exists(city_id):
            logger.info("City not found city_id=%s", city_id)
            raise NotFoundError("City", city_id)

        insured_value = data.get("insured_value")

        building_type = BuildingType(data["building_type"])

        risk_indicator_raw = data.get("risk_indicator")
        risk_indicator = (
            RiskIndicator(risk_indicator_raw)
            if risk_indicator_raw is not None
            else None
        )

        street = data.get("street")
        number = data.get("number")

        building = BuildingModel(
            owner_id=client_id,
            city_id=city_id,
            street=street,
            number=number,
            construction_year=data.get("construction_year"),
            floors=data.get("floors"),
            surface_area=data.get("surface_area"),
            insured_value=insured_value,
            building_type=building_type,
            risk_indicator=risk_indicator,
        )

        self.repo.add(building)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            logger.exception(
                "IntegrityError while creating building "
                "client_id=%s city_id=%s",
                client_id,
                city_id,
            )
            raise ValidationError(
                "Building could not be created. "
                "Please verify the provided data."
            ) from exc

        logger.info(
            "Created building id=%s client_id=%s "
            "city_id=%s insured_value=%s building_type=%s",
            building.id,
            building.owner_id,
            building.city_id,
            building.insured_value,
            building.building_type.value,
        )
        return building

    def update_building(self, building_id: int, data: dict) -> BuildingModel:
        building = self.repo.get_by_id(building_id)
        if not building:
            logger.info("Building not found building_id=%s", building_id)
            raise NotFoundError("Building", building_id)

        self._ensure_owner_unchanged(building_id, data)
        self._apply_update_fields(building, data)
        self._commit_building_update(building.id)

        logger.info(
            "Updated building id=%s fields=%s",
            building.id,
            list(data.keys()),
        )
        return building

    def _ensure_owner_unchanged(self, building_id: int, data: dict) -> None:
        if "owner_id" not in data:
            return

        logger.info(
            "Attempt to change building owner building_id=%s",
            building_id,
        )
        raise ValidationError("Building owner cannot be changed.")

    def _apply_update_fields(
        self, building: BuildingModel, data: dict
    ) -> None:
        if "city_id" in data:
            city_id = data["city_id"]
            if not self.geo_repo.city_exists(city_id):
                logger.info("City not found city_id=%s", city_id)
                raise NotFoundError("City", city_id)
            building.city_id = city_id

        if "building_type" in data:
            building.building_type = BuildingType(data["building_type"])

        if "risk_indicator" in data:
            risk_indicator_raw = data.get("risk_indicator")
            building.risk_indicator = (
                RiskIndicator(risk_indicator_raw)
                if risk_indicator_raw is not None
                else None
            )

        if "street" in data:
            building.street = data.get("street")

        if "number" in data:
            building.number = data.get("number")

        if "construction_year" in data:
            building.construction_year = data.get("construction_year")

        if "floors" in data:
            building.floors = data.get("floors")

        if "surface_area" in data:
            building.surface_area = data.get("surface_area")

        if "insured_value" in data:
            building.insured_value = data.get("insured_value")

    def _commit_building_update(self, building_id: int) -> None:
        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while updating building id=%s",
                building_id,
            )
            self.session.rollback()
            raise ValidationError(
                "Building could not be updated due to invalid or "
                "conflicting data."
            ) from exc

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
