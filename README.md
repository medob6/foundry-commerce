# E-commerce Product API — Foundry

A Django REST Framework e-commerce API with a lightweight, responsive storefront. Originally created in 2024 as my ALX Back-End capstone project, this repository has been revisited to improve architecture, authorization, inventory consistency, developer experience, and documentation while preserving the project's original Django foundation.

Foundry is a demonstration storefront, not a real payment or fulfillment platform.

## Features

- Public product and category catalog with filtering, search, sorting and pagination.
- Account registration, password validation and hashing, JWT access/refresh endpoints, and account-scoped access.
- Staff-only catalog management through the REST API and Django admin.
- Authenticated single-product orders with server-assigned ownership and transactional stock reduction.
- Public product reviews with authenticated creation and owner/staff-only editing and deletion.
- Responsive storefront: catalog search, category selection, sorting, registration, sign-in, demo ordering quantity selection, and order history.
- OpenAPI schema and interactive Swagger UI.
- SQLite for quick local development; optional PostgreSQL configuration for more representative database testing.
- API regression tests and a GitHub Actions workflow for SQLite and PostgreSQL.

## Technology stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.12 |
| Web framework | Django 5.2 LTS |
| API | Django REST Framework |
| Authentication | Simple JWT |
| Database | SQLite / PostgreSQL |
| Frontend | Django templates, HTML, CSS, vanilla JavaScript |
| API documentation | drf-spectacular / Swagger UI |
| Testing and automation | Django test runner, DRF APITestCase, GitHub Actions |

## Architecture

```mermaid
flowchart LR
    Browser[Foundry storefront] -->|JSON / JWT| API[DRF viewsets]
    Client[External API client] --> API
    API --> Permissions[Permissions and queryset scoping]
    Permissions --> Serializers[Validation and serialization]
    Serializers --> Services[Order service]
    Serializers --> ORM[Django ORM]
    Services --> ORM
    ORM --> DB[(SQLite or PostgreSQL)]
    Admin[Django admin] --> ORM
```

This is a modular Django monolith, not a microservice system. The `product` application retains its original app label so that existing migration history is preserved. The service layer isolates the order-placement operation; standard CRUD stays in the framework's viewsets and serializers.

```text
foundry-commerce/
├── .github/workflows/ci.yml
├── config/                  # Project configuration and URL routing
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── product/                 # E-commerce domain application
│   ├── management/commands/seed_demo.py
│   ├── migrations/          # Original migrations + integrity migration
│   ├── static/product/     # Storefront CSS and JavaScript
│   ├── templates/product/  # Storefront HTML
│   ├── admin.py
│   ├── filters.py
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Quick start

Prerequisites: Python 3.12, Git, and pip. Use a fresh database for the first demonstration.

```bash
git clone https://github.com/medob6/foundry-commerce.git
cd foundry-commerce
# If reviewing the modernization before merging, check out its branch first.
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and use `Copy-Item .env.example .env`.

Open:

| URL | Purpose |
| --- | --- |
| http://127.0.0.1:8000/ | Foundry storefront |
| http://127.0.0.1:8000/api/ | REST API root |
| http://127.0.0.1:8000/api/docs/ | Swagger UI |
| http://127.0.0.1:8000/api/schema/ | OpenAPI schema |
| http://127.0.0.1:8000/admin/ | Django administration |

Create a staff administrator with `python manage.py createsuperuser`. The seed command creates synthetic demo products without resetting inventory on subsequent executions. Register a normal account from the storefront to try demo orders.

### Configuration

| Environment variable | Purpose |
| --- | --- |
| `DJANGO_DEBUG` | `true` for local development only |
| `DJANGO_SECRET_KEY` | Unique secret required when debug is disabled |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames |
| `DJANGO_SECURE_SSL_REDIRECT` | HTTPS redirect in non-debug mode; defaults to true |
| `POSTGRES_HOST` | Enables PostgreSQL if set |
| `POSTGRES_PORT` | PostgreSQL port, default 5432 |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database credentials |

Never commit `.env`, the database, user data or private credentials. Production deployment requires an HTTPS-capable server, a production WSGI/ASGI setup, static-file serving, secret management, database backups and appropriate operational configuration. The supplied development server is not a production deployment. For the container-based production runtime, see [Deployment guide](docs/deployment.md).

## REST API reference

All endpoints are under `/api/`. Requests and responses use JSON. Lists use page-number pagination, with 12 records per page by default.

| Resource | Methods | Access |
| --- | --- | --- |
| `/products/` | GET, POST | Public reads; staff creation |
| `/products/{id}/` | GET, PUT, PATCH, DELETE | Public reads; staff writes |
| `/categories/` | GET, POST | Public reads; staff creation |
| `/categories/{id}/` | GET, PUT, PATCH, DELETE | Public reads; staff writes |
| `/users/` | GET, POST | Authenticated scoped reads; public registration |
| `/users/{id}/` | GET, PUT, PATCH, DELETE | Account owner or staff; deletion may be protected |
| `/orders/` | GET, POST | Authenticated; scoped reads and order placement |
| `/orders/{id}/` | GET | Order owner or staff |
| `/reviews/` | GET, POST | Public reads; authenticated creation |
| `/reviews/{id}/` | GET, PUT, PATCH, DELETE | Public reads; owner or staff writes |
| `/token/` | POST | Obtain access and refresh tokens |
| `/token/refresh/` | POST | Obtain a new access token |

The legacy misspelled `/categorys/` route remains as a compatibility alias. Orders intentionally no longer support direct updates or deletion; cancellation/refund flows require an explicit business operation and are outside the current implementation.

### Browse products

```bash
curl 'http://127.0.0.1:8000/api/products/?search=keyboard&in_stock=true&ordering=price&page=1'
```

Supported filters: `category` (numeric category ID), `min_price`, `max_price`, `in_stock` (`true` or `false`), `search`, `ordering` (`price`, `name`, `created_date`, or their descending forms prefixed with `-`), and `page`.

### Register and authenticate

```bash
curl -X POST http://127.0.0.1:8000/api/users/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","email":"demo@example.com","password":"ReplaceWithUniquePass!123"}'

curl -X POST http://127.0.0.1:8000/api/token/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","password":"ReplaceWithUniquePass!123"}'
```

Use your own development password. The token response contains `access` and `refresh` strings. Send the access token as `Authorization: Bearer <access_token>`. Access tokens expire after 30 minutes; refresh tokens after one day.

### Place an order

Replace `ACCESS_TOKEN` with a token from the previous step and `1` with an existing product ID.

```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer ACCESS_TOKEN' \
  -d '{"product":1,"quantity":2}'
```

The API returns HTTP 201 on success and HTTP 400 if quantity is invalid or inventory is insufficient. The authenticated identity determines order ownership; clients cannot assign orders to other users. No payment is collected.

### Submit a review

```bash
curl -X POST http://127.0.0.1:8000/api/reviews/ \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer ACCESS_TOKEN' \
  -d '{"product":1,"rating":5,"comment":"Great demo product."}'
```

Ratings must be between 1 and 5. Reviews are not restricted to verified purchasers in this demonstration.

## Domain model

```mermaid
erDiagram
    CATEGORY ||--o{ PRODUCT : contains
    PRODUCT ||--o{ ORDER : ordered_in
    USER ||--o{ ORDER : places
    PRODUCT ||--o{ REVIEW : receives
    USER ||--o{ REVIEW : writes
```

Prices use fixed-precision decimal fields. Orders retain a reference to their customer and product; products and users referenced by orders cannot be deleted. Categories with products are protected as well. Orders do not currently snapshot prices, support multiple line items or include payment/fulfillment state.

### Inventory consistency

The original implementation reduced stock inside `Order.save()`, making updates and concurrent requests unsafe. The modernization moves that operation into `place_order()` in `product/services.py`.

1. Validate positive quantity.
2. Begin a database transaction.
3. Atomically decrement inventory using a conditional SQL update with a Django `F` expression, only if sufficient stock remains.
4. Create the order in the same transaction.
5. Roll back the stock update if order creation fails.

A database check constraint enforces positive order quantities; another enforces nonnegative product prices. This design avoids the original read-modify-write race in the API order path. Direct ORM writes outside the service do not automatically reserve stock, so order creation is disabled in Django admin. Concurrent requests should still be tested against PostgreSQL before real deployment.

## Security and authorization

- Password validation and Django-managed password hashing.
- JWT authentication; account- and order-scoped queries.
- Staff-only catalog modifications and owner/staff review modifications.
- Secrets supplied through environment variables outside local development.
- Basic scoped throttling for registration and token requests; production use needs shared-cache throttling and deployment-level protections.
- Storefront access tokens remain in JavaScript memory, not persistent browser storage; reloading the page or token expiration requires sign-in again.
- The frontend uses DOM text nodes rather than injecting user-generated HTML.

If the original repository was deployed, rotate its previously committed Django secret and assess whether the historical SQLite database contained real data. Deleting these files from the current revision does not erase them from Git history.

## Tests and quality checks

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The regression suite covers catalog access, filtering, staff-only writes, registration and token refresh, order ownership, stock changes, insufficient stock, zero quantity, review ownership, account isolation and the storefront route. GitHub Actions is configured to run the checks on Python 3.12 and execute the API tests against SQLite and PostgreSQL.

Check the GitHub Actions results for the exact revision you intend to deploy. The deployment smoke job builds the containers, migrates and seeds a temporary PostgreSQL database, checks readiness, and exercises the responsive storefront with Playwright. CI is not a substitute for testing the target server, TLS, backups and restore procedures.

## Project history and future work

The original project was my introduction to backend development during the ALX Back-End program. It taught me REST design, relational data modeling, Django ORM, serializers, authentication, permissions and automated tests. This second iteration revisits the same codebase with a stronger focus on reliability, authorization and maintainability.

Potential next steps: concurrent PostgreSQL integration tests, dependency lockfile, multi-item cart and checkout, price snapshots, explicit order states and cancellation, richer storefront product detail/review screens, accessibility testing, and a deployed demo with screenshots. These features are not claimed as implemented.
