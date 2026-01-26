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

CITY_NOT_FOUND_ERROR = "City not found"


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
        errors: Dict[str, Any] = {}

        insured_value = self._parse_insured_value(data, errors, required=True)

        self._get_client_or_raise(client_id)

        city_id = data.get("city_id")
        self._validate_city_required(city_id, errors)

        self._validate_required_fields(data, errors)

        if errors:
            raise ValidationError(errors)

        risk_indicator = self._parse_risk_indicator(data)

        building = self._build_new_building(
            client_id=client_id,
            city_id=city_id,
            data=data,
            insured_value=insured_value,
            risk_indicator=risk_indicator,
        )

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

        errors: Dict[str, Any] = {}

        if "owner_id" in data:
            errors["owner_id"] = "owner_id cannot be updated"

        self._validate_city_update(data, errors)
        self._parse_insured_value(data, errors, required=False)

        if errors:
            raise ValidationError(errors)

        self._apply_update_fields(building, data)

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

    def _get_client_or_raise(self, client_id: int) -> ClientModel:
        client = self.session.get(ClientModel, client_id)
        if not client:
            raise NotFoundError("client", client_id)
        return client

    def _validate_city_required(self, city_id: Any, errors: Dict[str, Any]) -> None:
        if city_id is None:
            errors["city_id"] = CITY_NOT_FOUND_ERROR
            return
        city = self.session.get(CityModel, city_id)
        if not city:
            errors["city_id"] = CITY_NOT_FOUND_ERROR

    def _validate_city_update(
        self, data: Dict[str, Any], errors: Dict[str, Any]
    ) -> None:
        if "city_id" not in data or data["city_id"] is None:
            return
        city_id = int(data["city_id"])
        city = self.session.get(CityModel, city_id)
        if not city:
            errors["city_id"] = CITY_NOT_FOUND_ERROR

    def _validate_required_fields(
        self, data: Dict[str, Any], errors: Dict[str, Any]
    ) -> None:
        if not data.get("street") or not str(data["street"]).strip():
            errors["street"] = "Street is required"
        if not data.get("number") or not str(data["number"]).strip():
            errors["number"] = "Number is required"
        if not data.get("building_type"):
            errors["building_type"] = "Building type is required"

    def _parse_insured_value(
        self,
        data: Dict[str, Any],
        errors: Dict[str, Any],
        required: bool,
    ) -> Union[float, None]:
        if "insured_value" not in data or data.get("insured_value") is None:
            if required and "insured_value" not in errors:
                errors["insured_value"] = "Insured value is required"
            return None

        try:
            insured_value = float(data["insured_value"])
            data["insured_value"] = insured_value
        except (ValueError, TypeError):
            errors["insured_value"] = "Insured value must be a number"
            return None

        if insured_value < 0:
            errors["insured_value"] = "Insured value must be >= 0"

        return insured_value

    def _parse_risk_indicator(self, data: Dict[str, Any]) -> Union[RiskIndicator, None]:
        if data.get("risk_indicator"):
            return RiskIndicator(data["risk_indicator"])
        return None

    def _build_new_building(
        self,
        client_id: int,
        city_id: Any,
        data: Dict[str, Any],
        insured_value: Union[float, None],
        risk_indicator: Union[RiskIndicator, None],
    ) -> BuildingModel:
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
        return building

    def _apply_update_fields(
        self, building: BuildingModel, data: Dict[str, Any]
    ) -> None:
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
