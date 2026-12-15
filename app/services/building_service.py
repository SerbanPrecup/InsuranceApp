import logging
from sqlalchemy.orm import Session

from app.models import BuildingModel, BuildingType, RiskIndicator
from app.repositories.building_repository import BuildingRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.geography_repository import GeographyRepository
from app.services.base import commit_or_raise, to_limit_offset
from app.services.errors import ConflictError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)
BUILDING_HAS_POLICIES = "Building has policies and cannot be deleted."
PLAIN_UPDATE_FIELDS = (
    "street",
    "number",
    "construction_year",
    "floors",
    "surface_area",
    "insured_value",
)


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
        limit, offset = to_limit_offset(page, page_size)
        self._ensure_client_exists(client_id)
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
        self._ensure_client_exists(client_id)
        city_id = data["city_id"]
        self._ensure_city_exists(city_id)

        building = BuildingModel(
            owner_id=client_id,
            city_id=city_id,
            street=data.get("street"),
            number=data.get("number"),
            construction_year=data.get("construction_year"),
            floors=data.get("floors"),
            surface_area=data.get("surface_area"),
            insured_value=data.get("insured_value"),
            building_type=BuildingType(data["building_type"]),
            risk_indicator=self._risk_indicator(data.get("risk_indicator")),
        )
        self.repo.add(building)
        commit_or_raise(
            self.session,
            "Building",
            "created",
            message="Building could not be created. "
            "Please verify the provided data.",
        )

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
        building = self.get_building_by_id(building_id)

        self._ensure_owner_unchanged(building_id, data)
        self._apply_update_fields(building, data)
        commit_or_raise(self.session, "Building", "updated")

        logger.info(
            "Updated building id=%s fields=%s",
            building.id,
            list(data.keys()),
        )
        return building

    def delete_building(self, building_id: int) -> None:
        """Delete a building; refused once it has policies."""
        building = self.get_building_by_id(building_id)
        if self.repo.has_policies(building_id):
            logger.info(
                "Delete building refused: building has policies "
                "building_id=%s",
                building_id,
            )
            raise ConflictError("policies", BUILDING_HAS_POLICIES)

        self.repo.delete(building)
        commit_or_raise(self.session, "Building", "deleted")
        logger.info("Deleted building id=%s", building_id)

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
            self._ensure_city_exists(data["city_id"])
            building.city_id = data["city_id"]

        if "building_type" in data:
            building.building_type = BuildingType(data["building_type"])

        if "risk_indicator" in data:
            building.risk_indicator = self._risk_indicator(
                data["risk_indicator"]
            )

        for field in PLAIN_UPDATE_FIELDS:
            if field in data:
                setattr(building, field, data[field])

    def _ensure_client_exists(self, client_id: int) -> None:
        if not self.client_repo.get_by_id(client_id):
            logger.info("Client not found client_id=%s", client_id)
            raise NotFoundError("Client", client_id)

    def _ensure_city_exists(self, city_id: int) -> None:
        if not self.geo_repo.city_exists(city_id):
            logger.info("City not found city_id=%s", city_id)
            raise NotFoundError("City", city_id)

    @staticmethod
    def _risk_indicator(raw: str | None) -> RiskIndicator | None:
        return RiskIndicator(raw) if raw is not None else None
