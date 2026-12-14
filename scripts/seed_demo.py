"""Populate the database with demo data for the web interface and reports.

Adds currencies, fees, risk factors, brokers, clients, buildings and
policies spread over several years, countries, currencies and statuses.

The script only adds data: it never changes or deletes existing rows, and
running it again skips what was already created (matched by currency code,
fee name, risk factor level + reference, broker code, client identifier and
policy number). Results are the same on every run (fixed random seed).

Usage:
    python -m scripts.seed_demo
"""

from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from dotenv import load_dotenv

# before the app imports: Config reads the environment when imported
load_dotenv()

from sqlalchemy import select  # noqa: E402

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import (  # noqa: E402
    BrokerModel,
    BrokerStatus,
    BuildingModel,
    BuildingType,
    CityModel,
    ClientModel,
    ClientType,
    CountryModel,
    CountyModel,
    CurrencyModel,
    FeeConfigurationModel,
    FeeType,
    PolicyModel,
    PolicyStatus,
    RiskFactorConfigurationModel,
    RiskFactorLevel,
    RiskIndicator,
)
from app.repositories.fee_configuration_repository import (  # noqa: E402
    FeeConfigurationRepository,
)
from app.repositories.risk_factor_configuration_repository import (  # noqa: E402
    RiskFactorConfigurationRepository,
)
from app.services.policy_calculation_service import PolicyCalculationService  # noqa: E402
from scripts.seed_geography import seed as seed_geography  # noqa: E402

SEED = 2026
POLICY_COUNT = 160
POLICY_PREFIX = "DEMO-"

D = Decimal

# code, name, rate to base (RON), active
CURRENCIES = [
    ("RON", "Leu romanesc", D("1.000000"), True),
    ("EUR", "Euro", D("4.970000"), True),
    ("USD", "US Dollar", D("4.600000"), True),
    ("GBP", "Lira sterlina", D("5.850000"), True),
    ("CHF", "Franc elvetian", D("5.250000"), False),
]
# how often each currency is used for new policies
CURRENCY_WEIGHTS = {"RON": 50, "EUR": 30, "USD": 12, "GBP": 8}

# name, type, percentage, effective_from, effective_to, active
FEES = [
    ("Taxa administrare", FeeType.admin_fee, D("0.0200"),
     date(2024, 1, 1), None, True),
    ("Ajustare risc 2025", FeeType.risk_adjustment, D("0.0100"),
     date(2025, 1, 1), date(2025, 12, 31), True),
    ("Taxa procesare 2026", FeeType.admin_fee, D("0.0150"),
     date(2026, 1, 1), None, True),
    ("Bonus comision campanie", FeeType.broker_commission, D("0.0050"),
     date(2026, 3, 1), date(2026, 9, 30), True),
    ("Taxa veche (retrasa)", FeeType.admin_fee, D("0.0300"),
     date(2023, 1, 1), date(2023, 12, 31), False),
]

# level, reference (name for geography, value for building type), %, active
RISK_FACTORS = [
    (RiskFactorLevel.country, "România", D("0.0300"), True),
    (RiskFactorLevel.country, "Țările de Jos", D("0.0500"), True),
    (RiskFactorLevel.country, "Italia", D("0.0400"), True),
    (RiskFactorLevel.county, "Constanța", D("0.0400"), True),
    (RiskFactorLevel.county, "Zuid-Holland", D("0.0300"), True),
    (RiskFactorLevel.city, "București", D("0.0600"), True),
    (RiskFactorLevel.city, "Roma", D("0.0250"), True),
    (RiskFactorLevel.city, "Iași", D("-0.0100"), True),
    (RiskFactorLevel.building_type, "industrial", D("0.0800"), True),
    (RiskFactorLevel.building_type, "office", D("0.0200"), True),
    (RiskFactorLevel.building_type, "residential", D("-0.0200"), False),
]

# code, name, commission, status
BROKERS = [
    ("BRK-DEMO-01", "Ionescu Asigurari SRL", D("0.05"), BrokerStatus.active),
    ("BRK-DEMO-02", "Popa & Asociatii Broker", D("0.04"), BrokerStatus.active),
    ("BRK-DEMO-03", "Transilvania Insurance Broker", D("0.06"),
     BrokerStatus.active),
    ("BRK-DEMO-04", "Dobrogea Broker de Asigurare", D("0.03"),
     BrokerStatus.active),
    ("BRK-DEMO-05", "EuroRisk Partners", D("0.07"), BrokerStatus.active),
    ("BRK-DEMO-06", "Vechi Broker SA", D("0.04"), BrokerStatus.inactive),
]

FIRST_NAMES_M = ["Andrei", "Mihai", "Alexandru", "Ion", "Stefan", "Radu",
                 "Vlad", "Cristian", "Bogdan", "Florin", "Dan", "Sorin"]
FIRST_NAMES_F = ["Maria", "Elena", "Ioana", "Ana", "Andreea", "Cristina",
                 "Alina", "Diana", "Raluca", "Gabriela", "Laura", "Simona"]
LAST_NAMES = ["Popescu", "Ionescu", "Popa", "Stan", "Dumitru", "Constantin",
              "Georgescu", "Marin", "Tudor", "Florea", "Munteanu", "Rusu",
              "Matei", "Barbu", "Neagu", "Lazar", "Moldovan", "Ciobanu"]
COMPANIES = [
    "Agro Vest SRL", "Construct Plus SA", "Delta Logistic SRL",
    "Carpati Industrial SA", "Nord Tech Solutions SRL", "Mega Retail SRL",
    "Danubius Energy SA", "Bega Imobiliare SRL", "Atlas Productie SRL",
    "Fortuna Food SA", "Orizont Birouri SRL", "Litoral Turism SRL",
    "Van Dijk Holding BV", "Alpen Bau GmbH", "Lombarda Tessile SpA",
]
STREETS = ["Strada Mihai Eminescu", "Bulevardul Unirii", "Strada Libertatii",
           "Calea Victoriei", "Strada Florilor", "Bulevardul Revolutiei",
           "Strada Avram Iancu", "Strada Republicii", "Strada Garii",
           "Aleea Teilor", "Strada Industriilor", "Bulevardul Independentei"]
CANCEL_REASONS = [
    "Cererea clientului",
    "Imobil vandut",
    "Neplata primei",
    "Mutat la alt asigurator",
    "Date incorecte la emitere",
]

# share of buildings placed in each country
COUNTRY_WEIGHTS = {"România": 55, "Țările de Jos": 15, "Germania": 15,
                   "Italia": 15}
# foreign companies keep their buildings in their own country
COMPANY_COUNTRY = {"Van Dijk Holding BV": "Țările de Jos",
                   "Alpen Bau GmbH": "Germania",
                   "Lombarda Tessile SpA": "Italia"}

# building type: (weight, insured value range in RON)
BUILDING_TYPES = {
    BuildingType.residential: (60, (150_000, 900_000)),
    BuildingType.office: (25, (800_000, 5_000_000)),
    BuildingType.industrial: (15, (1_500_000, 9_000_000)),
}


def cnp(rng: random.Random, male: bool) -> str:
    """A CNP with a valid control digit."""
    birth = date(1950, 1, 1) + timedelta(days=rng.randint(0, 18_000))
    sex = (1 if male else 2) if birth.year < 2000 else (5 if male else 6)
    body = (
        f"{sex}{birth:%y%m%d}{rng.randint(1, 40):02d}{rng.randint(1, 999):03d}"
    )
    key = "279146358279"
    control = sum(int(a) * int(b) for a, b in zip(body, key)) % 11
    return body + str(1 if control == 10 else control)


def weighted(rng: random.Random, weights: dict):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys])[0]


def get_or_none(model, *conditions):
    return db.session.execute(select(model).where(*conditions)).scalar_one_or_none()


def seed_currencies() -> dict[str, CurrencyModel]:
    result = {}
    for code, name, rate, active in CURRENCIES:
        cur = get_or_none(CurrencyModel, CurrencyModel.code == code)
        if not cur:
            cur = CurrencyModel(code=code, name=name,
                                exchange_rate_to_base=rate, is_active=active)
            db.session.add(cur)
        result[code] = cur
    db.session.flush()
    return result


def seed_fees() -> None:
    for name, ftype, pct, frm, to, active in FEES:
        if not get_or_none(FeeConfigurationModel,
                           FeeConfigurationModel.name == name):
            db.session.add(FeeConfigurationModel(
                name=name, fee_type=ftype, percentage=pct,
                effective_from=frm, effective_to=to, is_active=active,
            ))
    db.session.flush()


def seed_risk_factors() -> None:
    for level, ref, pct, active in RISK_FACTORS:
        if level == RiskFactorLevel.country:
            ref_id = get_or_none(CountryModel, CountryModel.name == ref).id
        elif level == RiskFactorLevel.county:
            ref_id = get_or_none(CountyModel, CountyModel.name == ref).id
        elif level == RiskFactorLevel.city:
            ref_id = get_or_none(CityModel, CityModel.name == ref).id
        else:
            ref_id = ref
        ref_id = str(ref_id)
        if not get_or_none(
            RiskFactorConfigurationModel,
            RiskFactorConfigurationModel.level == level,
            RiskFactorConfigurationModel.reference_id == ref_id,
        ):
            db.session.add(RiskFactorConfigurationModel(
                level=level, reference_id=ref_id,
                adjustment_percentage=pct, is_active=active,
            ))
    db.session.flush()


def seed_brokers() -> list[BrokerModel]:
    result = []
    for i, (code, name, commission, status) in enumerate(BROKERS, start=1):
        broker = get_or_none(BrokerModel, BrokerModel.broker_code == code)
        if not broker:
            broker = BrokerModel(
                broker_code=code, name=name,
                email=f"contact{i}@broker-demo.example.com",
                phone=f"+40 21 555 01{i:02d}",
                commission_percentage=commission, status=status,
            )
            db.session.add(broker)
        result.append(broker)
    db.session.flush()
    return result


def cities_by_country() -> dict[str, list[CityModel]]:
    rows = db.session.execute(
        select(CityModel, CountryModel.name)
        .join(CountyModel, CityModel.county_id == CountyModel.id)
        .join(CountryModel, CountyModel.country_id == CountryModel.id)
    ).all()
    result: dict[str, list[CityModel]] = {}
    for city, country in rows:
        result.setdefault(country, []).append(city)
    return result


def seed_clients_and_buildings(rng: random.Random) -> list[BuildingModel]:
    cities = cities_by_country()
    country_weights = {c: w for c, w in COUNTRY_WEIGHTS.items() if c in cities}
    buildings: list[BuildingModel] = []

    clients = []
    for i in range(24):
        male = i % 2 == 0
        first = rng.choice(FIRST_NAMES_M if male else FIRST_NAMES_F)
        last = rng.choice(LAST_NAMES)
        clients.append(dict(
            client_type=ClientType.individual,
            name=f"{first} {last}",
            identifier=cnp(rng, male),
            email=f"{first}.{last}{i + 1}@mail-demo.example.com".lower(),
            phone=f"07{rng.randint(20, 99)} {i + 1:03d} {rng.randint(100, 999)}",
        ))
    for i, name in enumerate(COMPANIES):
        clients.append(dict(
            client_type=ClientType.company,
            name=name,
            identifier=f"RO{rng.randint(10_000_000, 49_999_999)}",
            email=f"office{i + 1}@company-demo.example.com",
            phone=f"+40 31 400 {i + 1:04d}",
        ))

    for data in clients:
        client = get_or_none(ClientModel,
                             ClientModel.identifier == data["identifier"])
        if client:
            buildings.extend(client.buildings)
            continue

        client = ClientModel(**data)
        db.session.add(client)
        db.session.flush()

        is_company = data["client_type"] == ClientType.company
        home = COMPANY_COUNTRY.get(data["name"])
        for _ in range(rng.randint(1, 4 if is_company else 2)):
            country = home if home in cities \
                else weighted(rng, country_weights)
            city = rng.choice(cities[country])
            if is_company:
                btype = rng.choice([BuildingType.office, BuildingType.industrial])
            else:
                btype = weighted(
                    rng, {t: w for t, (w, _) in BUILDING_TYPES.items()}
                )
            low, high = BUILDING_TYPES[btype][1]
            area = rng.randint(60, 250) if btype == BuildingType.residential \
                else rng.randint(400, 6000)
            risk = None
            roll = rng.random()
            if roll < 0.15:
                risk = RiskIndicator.flood_zone
            elif roll < 0.30:
                risk = RiskIndicator.earthquake

            building = BuildingModel(
                owner_id=client.id,
                city_id=city.id,
                building_type=btype,
                street=rng.choice(STREETS),
                number=str(rng.randint(1, 180)),
                construction_year=rng.randint(1960, 2024),
                floors=rng.randint(1, 4) if btype == BuildingType.residential
                else rng.randint(1, 12),
                surface_area=D(area),
                insured_value=D(rng.randrange(low, high, 5_000)),
                risk_indicator=risk,
            )
            db.session.add(building)
            buildings.append(building)
        db.session.flush()

    return buildings


def as_datetime(day: date, rng: random.Random) -> datetime:
    return datetime.combine(day, time(rng.randint(8, 18), rng.randint(0, 59)))


def seed_policies(rng: random.Random, buildings: list[BuildingModel],
                  brokers: list[BrokerModel],
                  currencies: dict[str, CurrencyModel]) -> int:
    today = date.today()
    calc = PolicyCalculationService(
        fee_repo=FeeConfigurationRepository(db.session),
        risk_repo=RiskFactorConfigurationRepository(db.session),
    )
    range_start = date(2024, 1, 1)
    range_days = (today + timedelta(days=200) - range_start).days
    currency_weights = {c: w for c, w in CURRENCY_WEIGHTS.items()
                        if c in currencies}
    created = 0

    for n in range(1, POLICY_COUNT + 1):
        number = f"{POLICY_PREFIX}{n:04d}"
        building = rng.choice(buildings)
        broker = rng.choice(brokers)
        currency = currencies[weighted(rng, currency_weights)]
        start = range_start + timedelta(days=rng.randint(0, range_days))
        end = start + timedelta(days=rng.choice([182, 365, 365, 365, 730]) - 1)
        roll = rng.random()
        rate = D(str(rng.uniform(0.0015, 0.0035)))

        if get_or_none(PolicyModel, PolicyModel.policy_number == number):
            continue

        # inactive brokers only have old policies
        if broker.status != BrokerStatus.active and end >= today:
            broker = brokers[n % 5]

        if end < today:
            status = PolicyStatus.cancelled if roll < 0.15 \
                else PolicyStatus.expired
        elif start <= today:
            status = PolicyStatus.cancelled if roll < 0.2 \
                else PolicyStatus.active
        else:
            status = PolicyStatus.draft if roll < 0.55 else PolicyStatus.active

        value_in_currency = building.insured_value / currency.exchange_rate_to_base
        base = (value_in_currency * rate).quantize(D("0.01"))
        result = calc.calculate(
            base_premium=base,
            building=building,
            at_date=min(start, today),
            broker_commission_percentage=broker.commission_percentage,
        )

        created_at = as_datetime(
            min(start, today) - timedelta(days=rng.randint(1, 30)), rng
        )
        policy = PolicyModel(
            policy_number=number,
            status=status,
            client_id=building.owner_id,
            building_id=building.id,
            broker_id=broker.id,
            currency_id=currency.id,
            start_date=start,
            end_date=end,
            base_premium=base,
            final_premium=result.final_premium,
            created_at=created_at,
            updated_at=created_at,
        )
        if status != PolicyStatus.draft:
            policy.activated_at = created_at + timedelta(
                hours=rng.randint(1, 72)
            )
        if status == PolicyStatus.cancelled:
            last = min(end, today - timedelta(days=1))
            cancel_day = start + timedelta(
                days=rng.randint(0, max((last - start).days, 0))
            )
            policy.cancelled_at = as_datetime(cancel_day, rng)
            policy.cancellation_reason = rng.choice(CANCEL_REASONS)
            policy.updated_at = policy.cancelled_at

        db.session.add(policy)
        created += 1

    db.session.flush()
    return created


def seed() -> None:
    seed_geography()

    app = create_app()
    with app.app_context():
        rng = random.Random(SEED)
        currencies = seed_currencies()
        seed_fees()
        seed_risk_factors()
        brokers = seed_brokers()
        buildings = seed_clients_and_buildings(rng)
        created = seed_policies(rng, buildings, brokers, currencies)
        db.session.commit()
        print(
            f"Demo seed completed: {len(brokers)} brokers, "
            f"{len(buildings)} buildings, {created} new policies."
        )


if __name__ == "__main__":
    seed()
