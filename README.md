# InsuranceApp Backend

Backend service for a Romanian insurance company that manages building insurance policies. The project is developed incrementally, following an API-first approach and clean architecture principles.

This README reflects the functionality implemented up to **Sprint 3**.

---

## Project Overview

The system serves two main user groups:

**Brokers**

* Manage clients and their buildings
* Create and manage insurance policies

**Administrators**

* Manage metadata (currencies, fees, risk factors)
* Manage brokers (activate/deactivate)
* Access aggregated reports

The backend exposes a REST API designed to be easy to extend, test, and maintain.

---

## Scope by Sprint

### Sprint 1 - Core Domain

Implemented:

* Clients (CRUD, search)
* Buildings (CRUD, list by client)
* Geography (countries, counties, cities)
* Pagination with response headers
* Centralized validation and error handling
* Logging (console + file)

Out of scope:

* Policies
* Brokers & administrators
* Metadata and reports

---

### Sprint 2 - Policies, Brokers & Metadata

New functionality added:

**Policies**

* Create draft policies
* Automatic premium calculation
* Activate and cancel policies
* Automatic daily transition from Active to Expired
* Policy status lifecycle: Draft -> Active -> Cancelled -> Expired (automatic by date)
* List and view policies with filters

**Brokers**

* Broker entity with status (Active / Inactive)
* Broker commission percentage
* Broker validation in policy creation

**Admin Metadata**

* Currencies
* Fee configurations
* Risk factor configurations

**Business Logic**

* Centralized policy calculation service
* Percentage-based premium adjustments
* Date-based activation rules

---

### Sprint 3 - Admin Reporting

New functionality added:

**Reports**

* Aggregated policy reports by Country
* Aggregated policy reports by County
* Aggregated policy reports by City
* Aggregated policy reports by Broker
* All reports grouped by Currency as second key
* Filters for status, currency, date range, and building type
* Report row includes:
  * Group key and name
  * Policy count
  * Total final premium
  * Total final premium in base currency

**Expiration sync integration**

* Daily expiration sync runs once at app startup
* Daily expiration sync runs before broker policy list endpoint
* Daily expiration sync runs before admin report endpoints
* Sync guard persisted in `app_state` to avoid multiple runs in the same day

---

## Key Features

* RESTful API using Flask + Flask-Smorest
* Clear separation of layers:

  * Models (domain)
  * Repositories (data access)
  * Services (business logic)
  * Routes (Web API)
* Marshmallow schemas for validation and serialization
* Pagination via HTTP headers
* Centralized error handling
* Structured logging

---

## Tech Stack

* Python 3.11+
* Flask
* Flask-Smorest
* SQLAlchemy
* Flask-Migrate
* Marshmallow
* PostgreSQL
* Pytest

---

## Requirements

* Python 3.11+
* Pip
* Docker (optional, for local PostgreSQL)

---

## Configuration

Environment variables:

* `DATABASE_URL` (required)
* `LOG_LEVEL` (optional, default: INFO)
* `LOG_DIR` (optional, default: logs)

Example:

```
postgresql://<user>:<password>@localhost:5432/insurance
```

Windows PowerShell:

```
$env:DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

Linux / macOS:

```
export DATABASE_URL="postgresql://<user>:<password>@localhost:5432/insurance"
```

---

## Setup

1. Create and activate a virtual environment
2. Install dependencies:

```
pip install -r requirements.txt
```

3. Apply migrations:

```
flask db upgrade
```

---

## Database (Optional - Docker)

Start a local PostgreSQL instance:

```
docker compose up -d
```

---

## Seed Data

Seed initial geography data:

```
python -m scripts.seed_geography
```

---

## Run the Application

```
flask --env-file .env --app run run
```

API available at:

```
http://localhost:5000
```

---

## API Endpoints (High-Level)

### Broker - Clients

* GET `/api/brokers/clients`
* GET `/api/brokers/clients/{id}`
* POST `/api/brokers/clients`
* PUT `/api/brokers/clients/{id}`

### Broker - Buildings

* GET `/api/brokers/clients/{clientId}/buildings`
* GET `/api/brokers/buildings/{id}`
* POST `/api/brokers/clients/{clientId}/buildings`
* PUT `/api/brokers/buildings/{id}`

### Broker - Policies

* GET `/api/brokers/policies`
* GET `/api/brokers/policies/{id}`
* POST `/api/brokers/policies` (create draft)
* POST `/api/brokers/policies/{id}/activate`
* POST `/api/brokers/policies/{id}/cancel`

### Admin - Metadata

* GET / POST / PUT `/api/admin/currencies`
* GET / POST / PUT `/api/admin/fees`
* GET / POST / PUT `/api/admin/risk-factors`

### Admin - Brokers

* GET `/api/admin/brokers`
* POST `/api/admin/brokers`
* PUT `/api/admin/brokers/{id}`
* POST `/api/admin/brokers/{id}/activate`
* POST `/api/admin/brokers/{id}/deactivate`

### Admin - Reports (Sprint 3)

* GET `/api/admin/reports/policies/by-country?from=&to=&status=&currency=&buildingType=`
* GET `/api/admin/reports/policies/by-county?from=&to=&status=&currency=&buildingType=`
* GET `/api/admin/reports/policies/by-city?from=&to=&status=&currency=&buildingType=`
* GET `/api/admin/reports/policies/by-broker?from=&to=&status=&currency=&buildingType=`

---

## Pagination

List endpoints return:

* `X-Total-Count`
* `X-Page`
* `X-Page-Size`

Defaults:

* Clients, buildings, policies: `page_size=20`
* Geography: `page_size=100`

---

## Testing

Run all tests with coverage:

```
pytest --cov=app
```

* Unit tests validate business logic and services
* Integration tests validate API flows and persistence
* Tests use an isolated test database (SQLite or test PostgreSQL)
* Includes report integration tests and expiration-sync tests

---

## Code Quality Notes

* Business logic is isolated from routes
* Validation is enforced at schema and service level
* Errors return clear, consistent messages
* Logging covers key domain events
