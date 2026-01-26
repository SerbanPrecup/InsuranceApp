# jan_2026_Serban-Marian.Precup
# InsuranceApp Backend (Sprint 1)

This project is a backend for a Romanian insurance company. It covers the Sprint 1 scope: clients, buildings, and geography.

## Scope (Sprint 1)

In scope:
- Clients (create, update, search, view details)
- Buildings (create, update, list by client, view details)
- Geography (countries, counties, cities)

Out of scope for this sprint:
- Policies
- Brokers and administrators
- Metadata and reports

## Features

- REST API for brokers
- Validation with clear error messages
- Pagination for list endpoints
- Centralized error handling
- Logging for key actions

## Tech Stack

- Python + Flask
- Flask-Smorest + Marshmallow
- SQLAlchemy + Flask-Migrate
- Pytest for tests

## Requirements

- Python 3.11+
- Pip

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```
pip install -r requirements.txt
```

## Database

The app uses PostgreSQL via Docker Compose. Provide the connection string via the `DATABASE_URL` environment variable.

```
docker compose up -d
```

Example DATABASE_URL for Postgres (use your own credentials):

```
postgresql://<user>:<password>@localhost:5432/insurance
```

Windows PowerShell example:

```
$env:DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

Linux/macOS example:

```
export DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

Optional seed for geography data (loads .env automatically):

```
python -m scripts.seed_geography
```

## Run the app

```
python run.py
```

If you want to be explicit with the .env file when using the Flask CLI:

```
flask --env-file .env --app run run
```

The API will be available at http://localhost:5000.

## API Endpoints (Broker)

Clients:
- GET /api/brokers/clients?name=&identifier=&page=&page_size=
- GET /api/brokers/clients/{clientId}
- POST /api/brokers/clients
- PUT /api/brokers/clients/{clientId}

Buildings:
- GET /api/brokers/clients/{clientId}/buildings?page=&page_size=
- GET /api/brokers/buildings/{buildingId}
- POST /api/brokers/clients/{clientId}/buildings
- PUT /api/brokers/buildings/{buildingId}

Geography:
- GET /api/brokers/countries?page=&page_size=
- GET /api/brokers/countries/{countryId}/counties?page=&page_size=
- GET /api/brokers/counties/{countyId}/cities?page=&page_size=

## Tests

Run all tests with coverage:

```
pytest --cov=app
```

Tests use `.env.test` and a separate PostgreSQL database (default: `insurance_test`).
If the test database doesn't exist, it will be created automatically when tests start.
Make sure the Postgres container is running:

```
docker compose up -d
```

## Notes

- This sprint does not include policies, brokers, or admin features.
- Validation rules include required fields and positive numeric values.
