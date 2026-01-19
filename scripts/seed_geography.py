from __future__ import annotations

from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import CountryModel, CountyModel, CityModel


DATA = {
    "Romania": {
        "Cluj": ["Cluj-Napoca", "Turda"],
        "Bihor": ["Oradea", "Salonta"],
    },
    "Netherlands": {
        "Noord-Holland": ["Amsterdam", "Haarlem"],
        "Zuid-Holland": ["Rotterdam", "Den Haag"],
    },
}


def seed() -> None:
    app = create_app()

    with app.app_context():
        for country_name, counties in DATA.items():
            country = db.session.execute(
                select(CountryModel).where(CountryModel.name == country_name)
            ).scalar_one_or_none()

            if not country:
                country = CountryModel(name=country_name)
                db.session.add(country)
                db.session.flush()

            for county_name, cities in counties.items():
                county = db.session.execute(
                    select(CountyModel).where(
                        CountyModel.country_id == country.id,
                        CountyModel.name == county_name,
                    )
                ).scalar_one_or_none()

                if not county:
                    county = CountyModel(
                        name=county_name,
                        country_id=country.id,
                    )
                    db.session.add(county)
                    db.session.flush()

                for city_name in cities:
                    city = db.session.execute(
                        select(CityModel).where(
                            CityModel.county_id == county.id,
                            CityModel.name == city_name,
                        )
                    ).scalar_one_or_none()

                    if not city:
                        db.session.add(
                            CityModel(
                                name=city_name,
                                county_id=county.id,
                            )
                        )

        db.session.commit()
        print("Geography seed completed successfully.")


if __name__ == "__main__":
    seed()
