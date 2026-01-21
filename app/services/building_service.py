from __future__ import annotations

import logging
from typing import Any, Dict, Sequence, Tuple, Union

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.scoping import scoped_session

from app.models import BuildingModel, CityModel, ClientModel
from app.models.building import BuildingType, RiskIndicator
from app.services.errors import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class BuildingService:
    def __init__(self, session: Union[Session, scoped_session]):
        self.session = session

    def list_client_buildings(
        self,
        client_id: int,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[Sequence[BuildingModel], int]:
        if page < 1:
            raise ValidationError("page must be >= 1")
        if page_size < 1 or page_size > 100:
            raise ValidationError("page_size must be between 1 and 100")

        logger.debug(
            "Listing buildings for client",
            extra={"client_id": client_id, "page": page, "page_size": page_size},
        )

        client = self.session.get(ClientModel, client_id)
        if not client:
            logger.warning(
                "Client not found when listing buildings",
                extra={"client_id": client_id},
            )
            raise NotFoundError("client", client_id)

        count_stmt = (
            select(func.count())
            .select_from(BuildingModel)
            .where(BuildingModel.owner_id == client_id)
        )
        total = self.session.execute(count_stmt).scalar_one()

        stmt = (
            select(BuildingModel)
            .where(BuildingModel.owner_id == client_id)
            .options(selectinload(BuildingModel.city))
            .order_by(BuildingModel.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List client buildings completed",
            extra={
                "client_id": client_id,
                "result_count": len(items),
                "total": total,
                "page": page,
            },
        )
        return items, total

    def get_building_by_id(self, building_id: int) -> BuildingModel:
        logger.debug("Fetching building by id", extra={"building_id": building_id})

        building = self.session.get(BuildingModel, building_id)
        if not building:
            logger.warning("Building not found", extra={"building_id": building_id})
            raise NotFoundError("building", building_id)
        return building

    def create_building_for_client(
        self, client_id: int, data: Dict[str, Any]
    ) -> BuildingModel:
        logger.info(
            "Creating building for client",
            extra={"client_id": client_id, "city_id": data.get("city_id")},
        )

        errors = {}

        insured_value = data.get("insured_value")
        if insured_value is not None:
            try:
                insured_value = float(insured_value)
                data["insured_value"] = insured_value
            except (ValueError, TypeError):
                errors["insured_value"] = "Insured value must be a number"
                insured_value = None

        client = self.session.get(ClientModel, client_id)
        if not client:
            raise NotFoundError("client", client_id)

        city_id = data.get("city_id")
        city = self.session.get(CityModel, city_id) if city_id is not None else None
        if not city:
            errors["city_id"] = "City not found"

        if not data.get("street") or not str(data["street"]).strip():
            errors["street"] = "Street is required"
        if not data.get("number") or not str(data["number"]).strip():
            errors["number"] = "Number is required"
        if not data.get("building_type"):
            errors["building_type"] = "Building type is required"
        if insured_value is None:
            if "insured_value" not in errors:
                errors["insured_value"] = "Insured value is required"
        elif insured_value < 0:
            errors["insured_value"] = "Insured value must be >= 0"

        if errors:
            raise ValidationError(errors)

        risk_indicator = (
            RiskIndicator(data["risk_indicator"])
            if data.get("risk_indicator")
            else None
        )

        building = BuildingModel()
        building.owner_id = client_id
        if city_id:
            building.city_id = city_id
        building.street = data["street"]
        building.number = data["number"]
        building.construction_year = data.get("construction_year")
        building.building_type = BuildingType(data["building_type"])
        building.floors = data.get("floors")
        building.surface_area = data.get("surface_area")
        building.insured_value = insured_value
        building.risk_indicator = risk_indicator

        self.session.add(building)
        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            logger.warning(
                "Building creation failed (IntegrityError)",
                extra={"client_id": client_id, "city_id": city_id},
                exc_info=e,
            )
            raise ValidationError({"db": "invalid building data"}) from e

        self.session.refresh(building)
        logger.info(
            "Building created",
            extra={
                "building_id": building.id,
                "client_id": client_id,
                "city_id": city_id,
            },
        )
        return building

    def update_building(self, building_id: int, data: Dict[str, Any]) -> BuildingModel:
        logger.info("Updating building", extra={"building_id": building_id})

        building = self.session.get(BuildingModel, building_id)
        if building is None:
            raise NotFoundError("building", building_id)

        errors = {}

        if "owner_id" in data:
            errors["owner_id"] = "owner_id cannot be updated"

        if "city_id" in data and data["city_id"] is not None:
            city_id = int(data["city_id"])
            city = self.session.get(CityModel, city_id)
            if not city:
                errors["city_id"] = "City not found"

        if "insured_value" in data and data["insured_value"] is not None:
            try:
                insured_value = float(data["insured_value"])
                data["insured_value"] = insured_value
                if insured_value < 0:
                    errors["insured_value"] = "Insured value must be >= 0"
            except (ValueError, TypeError):
                errors["insured_value"] = "Insured value must be a number"

        if errors:
            raise ValidationError(errors)

        if "city_id" in data and data["city_id"] is not None:
            building.city_id = int(data["city_id"])
        if "building_type" in data and data["building_type"] is not None:
            building.building_type = BuildingType(data["building_type"])
        if "risk_indicator" in data:
            building.risk_indicator = (
                RiskIndicator(data["risk_indicator"])
                if data.get("risk_indicator")
                else None
            )
        if "street" in data and data["street"] is not None:
            building.street = data["street"].strip()
        if "number" in data and data["number"] is not None:
            building.number = data["number"].strip()
        if "construction_year" in data:
            building.construction_year = data.get("construction_year")
        if "floors" in data:
            building.floors = data.get("floors")
        if "surface_area" in data:
            building.surface_area = data.get("surface_area")

        try:
            self.session.commit()
        except IntegrityError as e:
            self.session.rollback()
            logger.warning(
                "Building update failed (IntegrityError)",
                extra={"building_id": building_id},
                exc_info=e,
            )
            raise ValidationError({"db": "invalid update data"}) from e

        self.session.refresh(building)
        logger.info("Building updated", extra={"building_id": building.id})
        return building
