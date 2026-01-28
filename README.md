# InsuranceApp Backend (Sprint 1)

Backend service for a Romanian insurance company. Sprint 1 covers clients, buildings, and geography.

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
- Pagination with response headers
- Centralized error handling
- Logging to console and file

## Tech Stack

- Python 3.11+
- Flask + Flask-Smorest
- SQLAlchemy + Flask-Migrate
- Marshmallow for validation
- Pytest for tests

## Requirements

- Python 3.11+
- Pip
- Docker (optional, for local PostgreSQL)

## Configuration

Environment variables:
- DATABASE_URL (required) – SQLAlchemy connection string
- LOG_LEVEL (optional, default: INFO)
- LOG_DIR (optional, default: logs)

Example DATABASE_URL:

```
postgresql://<user>:<password>@localhost:5432/insurance
```

Windows PowerShell:

```
$env:DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

Linux/macOS:

```
export DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```
pip install -r requirements.txt
```

## Database (optional Docker)

Start a local PostgreSQL container:

```
docker compose up -d
```

## Optional seed for geography

The seed script loads .env automatically:

```
python -m scripts.seed_geography
```

## Run the app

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

## Pagination

List endpoints return these headers:
- X-Total-Count
- X-Page
- X-Page-Size

Defaults:
- Clients and buildings: page_size=20
- Geography: page_size=100

## Tests

Run all tests with coverage:

```
pytest --cov=app
```

Tests use an in-memory SQLite database, so no external database is required.

## Notes

- This sprint does not include policies, brokers, or admin features.
- Validation rules include required fields and positive numeric values.
