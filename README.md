# InsuranceApp

Application for a Romanian insurance company that manages building insurance policies: a Flask REST API (`app/`) and a React web interface (`frontend/`). The project is developed incrementally, following an API-first approach and clean architecture principles.

This README reflects the functionality implemented up to **Sprint 4** (web interface), including the later UI redesign.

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

The backend exposes a REST API designed to be easy to extend, test, and maintain. The web interface uses this API for both user groups.

---

## Project Structure

```
app/            Flask application (models, repositories, services, schemas, routes)
migrations/     Alembic / Flask-Migrate database migrations
scripts/        Seed scripts (geography)
tests/          Unit and integration tests (pytest)
frontend/       React + TypeScript web interface (Vite)
run.py, wsgi.py Application entry points
```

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
  * Group key and name (broker reports show the broker's name and code, e.g. `Ionescu Asigurari SRL (BRK-DEMO-01)`)
  * Policy count
  * Total final premium
  * Total final premium in base currency

**Expiration sync integration**

* `flask expire-policies` command, meant to run daily from a scheduler (see [Policy Expiration](#policy-expiration))
* Daily expiration sync also runs before the first `/api/` request of each day, as a safety net
* Sync guard persisted in `app_state` to avoid multiple runs in the same day

---

### Sprint 4 - Web Interface

New functionality added:

**Frontend** (see [Web Interface](#web-interface-frontend))

* React single-page app for brokers and administrators
* Romanian / English, day / night theme
* 4-step "New policy" wizard with live premium breakdown
* Admin pages for metadata, brokers and reports (chart + CSV export)
* Redesigned UI ("Bucharest interwar modernism"): petrol side rail, brass accent, Jost + Inter fonts,
  and the premium drawn as a building facade

**Backend support**

* `POST /api/brokers/policies/preview`: premium calculation without saving, with breakdown
  (fee, risk and broker percentages)
* `GET /api/brokers/counties/{id}` and `GET /api/brokers/cities/{id}` (with parent county / country)
* CORS on `/api/*` (Flask-Cors), exposing the pagination headers; origins set via `CORS_ORIGINS`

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

**Backend**

* Python 3.11+
* Flask
* Flask-Smorest
* Flask-Cors
* SQLAlchemy
* Flask-Migrate
* Marshmallow
* PostgreSQL
* Pytest

**Frontend**

* Vite, React, TypeScript
* Mantine UI, TanStack Query, React Router
* react-i18next, Recharts, dayjs

---

## Requirements

* Python 3.11+
* Pip
* Node.js 20+ and npm (for the web interface)
* Docker (optional, for local PostgreSQL)

---

## Configuration

Environment variables:

* `DATABASE_URL` (required)
* `LOG_LEVEL` (optional, default: INFO)
* `LOG_DIR` (optional, default: logs)
* `CORS_ORIGINS` (optional, default: http://localhost:5173; comma-separated origins allowed to call the API)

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

Optionally, add demo data so the web interface and reports have more to show:

```
python -m scripts.seed_demo
```

Place names are Romanian, with diacritics (București, Timișoara, Iași, Țările de Jos, München).
It also seeds geography and adds currencies (RON, EUR, USD, GBP, CHF inactive), fees, risk factors,
6 brokers, about 40 clients with 70 buildings in Romania, the Netherlands, Germany and Italy, and 160
policies from 2024 to 2027 in every status (draft, active, expired, cancelled). It only adds rows:
existing data is left unchanged and running it again skips what already exists.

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

## Web Interface (frontend/)

A React + TypeScript single-page app for brokers and administrators lives in `frontend/`.

* **Stack:** Vite, React, TypeScript, Mantine UI (with date pickers), TanStack Query, React Router,
  react-i18next, Recharts
* **Look:** "Bucharest interwar modernism": a petrol-green side rail, a single brass accent, Jost for
  headings and Inter for text (both self-hosted). The fonts and colours are defined in `src/theme.ts`,
  `src/theme.css` and `src/fonts.css`
* **Languages:** Romanian (default) / English, switched with the flag buttons at the bottom of the side rail
  (the choice is remembered). Dates, amounts, number inputs and the CSV export follow the chosen language
* **Theme:** day / night switch at the bottom of the side rail (both modes checked for WCAG AA contrast)
* **Roles:** switch between *Broker* and *Administrator* at the top of the side rail (the API has no
  authentication yet)
* **Phones:** the side rail becomes a menu behind a burger button, and the wizard shows a compact stepper
* **Broker:** clients (search by name or CNP/CUI, create, edit), client detail with buildings and policies,
  cascading country / county / city selection, policies list with status and date filters, policy detail
  with timeline and activate / cancel (with reason), and a 4-step **New policy** wizard that shows the
  final premium before saving (via `POST /api/brokers/policies/preview`)
* **Premium facade:** on the wizard summary and the policy detail, the premium is drawn as a building:
  the base premium is the ground floor, each fee / risk / commission adjustment is a storey (dashed when it
  lowers the price) and the final premium is the roof, with the formula and the RON equivalent underneath
* **Admin:** brokers, currencies, fees, risk factors (activate / deactivate with a switch) and reports
  (filters applied as you type, summary with total / policy count / average premium, chart, table and
  CSV export with `;` separators and comma decimals in Romanian)
* **Deleting:** a client or a building can be deleted from the client page only while it has no policies;
  brokers are never deleted, only deactivated, so issued policies and reports keep their broker
* **Errors:** API validation errors are shown next to the related form fields or as notifications
* **Loading:** each page is loaded on first visit, so heavy libraries (Recharts, date pickers) stay out
  of the initial download

Source layout (`frontend/src/`):

```
api/          HTTP client and typed API calls
assets/       Self-hosted fonts
components/   App layout, shared UI (page header, status badge, premium facade, date / percent inputs)
features/     Pages: broker/ (clients, policies, wizard) and admin/ (metadata, brokers, reports)
i18n/         Romanian and English translations
lib/          Formatting, form helpers, validators, save / error handling hooks
types/        Types matching the API responses
```

Run it (Node.js 20+), with the Flask API running on port 5000:

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. In development, Vite proxies `/api` to `http://localhost:5000`
(set `API_URL` to use another backend). The Flask API also allows CORS from the origins in
`CORS_ORIGINS` (default `http://localhost:5173`, comma-separated).

Other scripts:

* `npm run build` - type-check and build for production (output in `frontend/dist/`)
* `npm run preview` - serve the production build locally
* `npm run lint` - lint with oxlint

---

## Policy Expiration

Active policies whose end date has passed are marked as expired by:

```
flask --env-file .env --app run expire-policies
```

Schedule it once a day (cron on Linux / macOS, Task Scheduler on Windows). As a safety net, the API also
runs the same sync before the first `/api/` request of each day; the date of the last run is stored in the
`app_state` table, so it runs at most once per day.

---

## API Endpoints (High-Level)

Interactive API documentation (Swagger UI, generated by Flask-Smorest): http://localhost:5000/swagger-ui

### Broker - Geography

* GET `/api/brokers/countries`
* GET `/api/brokers/countries/{countryId}/counties`
* GET `/api/brokers/counties/{countyId}/cities`
* GET `/api/brokers/counties/{id}` (county with its country)
* GET `/api/brokers/cities/{id}` (city with its county and country)

### Broker - Clients

* GET `/api/brokers/clients`
* GET `/api/brokers/clients/{id}`
* POST `/api/brokers/clients`
* PUT `/api/brokers/clients/{id}`
* DELETE `/api/brokers/clients/{id}` (also deletes its buildings; `409` if the client has policies)

### Broker - Buildings

* GET `/api/brokers/clients/{clientId}/buildings`
* GET `/api/brokers/buildings/{id}`
* POST `/api/brokers/clients/{clientId}/buildings`
* PUT `/api/brokers/buildings/{id}`
* DELETE `/api/brokers/buildings/{id}` (`409` if the building has policies)

### Broker - Policies

* GET `/api/brokers/policies`
* GET `/api/brokers/policies/{id}`
* POST `/api/brokers/policies/preview` (calculate premium without saving)
* POST `/api/brokers/policies` (create draft)
* POST `/api/brokers/policies/{id}/activate`
* POST `/api/brokers/policies/{id}/cancel`

### Admin - Metadata

* GET / POST `/api/admin/currencies`, PUT `/api/admin/currencies/{id}`
* GET `/api/admin/currencies/active`
* POST `/api/admin/currencies/{id}/activate` / `deactivate`
* GET / POST `/api/admin/fees`, PUT `/api/admin/fees/{id}`
* GET `/api/admin/fees/active`
* POST `/api/admin/fees/{id}/activate` / `deactivate`
* GET / POST `/api/admin/risk-factors`, PUT `/api/admin/risk-factors/{id}`
* POST `/api/admin/risk-factors/{id}/activate` / `deactivate`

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

Query parameters are validated with schemas (`@blp.arguments(..., location="query")`), so an invalid
value (for example `page=abc`) returns `400` and the parameters appear in Swagger UI.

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
* Includes report integration tests, expiration-sync tests and policy preview tests

---

## Code Quality Notes

* Business logic is isolated from routes
* Validation is enforced at schema and service level
* Errors return clear, consistent messages
* Logging covers key domain events
