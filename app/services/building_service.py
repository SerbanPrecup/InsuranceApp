import logging
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import BuildingModel, BuildingType, RiskIndicator
from app.repositories.building_repository import BuildingRepository
from app.repositories.client_repository import ClientRepository
from app.services.errors import ValidationError, NotFoundError

logger = logging.getLogger(__name__)


class BuildingService:
    def __init__(
        self,
        session: Session,
        repo: BuildingRepository | None = None,
        client_repo: ClientRepository | None = None,
    ):
        self.session = session
        self.repo = repo or BuildingRepository(session)
        self.client_repo = client_repo or ClientRepository(session)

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

        insured_value = data.get("insured_value")
        if insured_value is None or insured_value <= 0:
            raise ValidationError("insured_value must be > 0.")

        try:
            building_type = BuildingType(data["building_type"])
        except Exception as exc:
            raise ValidationError("Invalid building_type.") from exc

        risk_indicator = None
        if data.get("risk_indicator") is not None:
            try:
                risk_indicator = RiskIndicator(data["risk_indicator"])
            except Exception as exc:
                raise ValidationError("Invalid risk_indicator.") from exc

        building = BuildingModel(
            owner_id=client_id,
            city_id=data["city_id"],
            street=data["street"].strip(),
            number=data["number"].strip(),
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
            logger.exception(
                (
                    "IntegrityError while creating building "
                    "client_id=%s city_id=%s"
                ),
                client_id,
                data.get("city_id"),
            )
            self.session.rollback()
            raise ValidationError(
                "Integrity error (invalid city_id or other constraint)."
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

        if "owner_id" in data:
            logger.info(
                "Attempt to change building owner building_id=%s",
                building_id,
            )
            raise ValidationError("Building owner cannot be changed.")

        self._update_address_fields(building, data)
        self._update_basic_fields(building, data)
        self._update_building_type(building, data)
        self._update_risk_indicator(building, data)

        self._validate_insured_value(data)

        try:
            self.session.commit()
        except IntegrityError as exc:
            logger.exception(
                "IntegrityError while updating building id=%s",
                building.id,
            )
            self.session.rollback()
            raise ValidationError("Integrity error.") from exc

        logger.info(
            "Updated building id=%s fields=%s",
            building.id,
            list(data.keys()),
        )
        return building

    def _update_address_fields(
        self, building: BuildingModel, data: dict
    ) -> None:
        for field in ("street", "number"):
            if field in data and data[field] is not None:
                setattr(building, field, data[field].strip())

    def _update_basic_fields(
        self, building: BuildingModel, data: dict
    ) -> None:
        for field in (
            "construction_year",
            "floors",
            "surface_area",
            "insured_value",
            "city_id",
        ):
            if field in data:
                setattr(building, field, data[field])

    def _update_building_type(
        self, building: BuildingModel, data: dict
    ) -> None:
        if "building_type" in data and data["building_type"] is not None:
            try:
                building.building_type = BuildingType(data["building_type"])
            except Exception as exc:
                raise ValidationError("Invalid building_type.") from exc

    def _update_risk_indicator(
        self, building: BuildingModel, data: dict
    ) -> None:
        if "risk_indicator" not in data:
            return

        value = data["risk_indicator"]
        if value is None:
            building.risk_indicator = None
            return

        try:
            building.risk_indicator = RiskIndicator(value)
        except Exception as exc:
            raise ValidationError("Invalid risk_indicator.") from exc

    def _validate_insured_value(self, data: dict) -> None:
        if (
            "insured_value" in data
            and data["insured_value"] is not None
            and data["insured_value"] <= 0
        ):
            raise ValidationError("insured_value must be > 0.")

    @staticmethod
    def _to_limit_offset(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValidationError({"page": "must be >= 1"})
        if page_size < 1 or page_size > 200:
            raise ValidationError({"page_size": "must be between 1 and 200"})
        return page_size, (page - 1) * page_size
