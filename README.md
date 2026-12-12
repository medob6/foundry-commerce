# Foundry Commerce

Foundry Commerce is an ALX backend capstone revisited as a Django REST Framework API and a demo streetwear storefront. It covers catalog search and filtering, accounts, a session-based shopping bag, and transactional checkout. The catalog is synthetic and checkout collects no payment details.

[Live storefront](https://foundry.boussetta.me/) · [API documentation](https://foundry.boussetta.me/api/docs/) · [GitHub Actions](https://github.com/medob6/foundry-commerce/actions/workflows/ci.yml)

![Foundry Commerce desktop storefront](docs/screenshots/desktop.png)

[Mobile storefront screenshot](docs/screenshots/mobile.png)

## Review the demo

Browse the catalog, try category or price filters, and inspect the API schema without signing in. Use a local instance and a synthetic account to try the shopping bag and checkout.

## Architecture

```mermaid
flowchart LR
    Browser["Browser"] --> Storefront["Django storefront and session bag"]
    Client["API client"] --> API["DRF API and JWT authentication"]
    Storefront --> Checkout["Checkout service"]
    API --> Orders["Legacy order service"]
    Checkout --> DB[("PostgreSQL or local SQLite")]
    Orders --> DB
```

Storefront checkout calculates prices from current product records, validates stock, and writes checkout lines and inventory changes in one transaction. On PostgreSQL, the service locks the product rows during checkout. The original single-product order API uses a separate order path. See the [technical report](docs/implementation-report.md) for the data model, local demo boundaries, and test coverage.

## Local development

Use Python 3.12 or newer. SQLite works out of the box. The deployment and concurrent checkout checks use PostgreSQL.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=true
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/. Create an account through the storefront. Migration `0005` adds up to 24 synthetic products; `seed_demo` is an optional additive repair command. Both preserve matching existing products and their stock, prices, and descriptions. SQLite is the default; set `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` to use PostgreSQL. Copy `.env.example` for the full configuration. Never use development credentials in production.

For local debug runs, Django generates a signing key for the current process. Set a unique `DJANGO_SECRET_KEY` in your ignored `.env` if you want sessions and tokens to survive a restart. Docker and non-debug runs require an explicit key.

For Docker, follow [deployment instructions](docs/deployment.md). The container build collects static assets. Run migrations explicitly to initialize the synthetic catalog. The deployment uses Gunicorn and WhiteNoise.

## Testing

Collect static assets before running the Django suite so the storefront tests can resolve the asset manifest.

```sh
DJANGO_DEBUG=true python manage.py collectstatic --noinput
DJANGO_DEBUG=true python manage.py check
DJANGO_DEBUG=true python manage.py makemigrations --check --dry-run
DJANGO_DEBUG=true python manage.py test
pip install playwright
python -m playwright install chromium
# Against a running, freshly seeded local instance only:
python tests/browser_smoke.py
```

`FOUNDRY_TEST_URL` selects a local test instance and `FOUNDRY_SCREENSHOTS` optionally saves desktop and mobile captures. CI runs Django tests on SQLite and PostgreSQL and uses an isolated Compose deployment for browser smoke tests. The PostgreSQL suite includes a concurrent checkout test; SQLite skips that row-locking-specific test.

## API

The DRF API retains public product/category reads, staff catalog writes, JWT authentication, account-scoped users and orders, and reviews. Browse `/api/docs/` or `/api/schema/` locally. Key routes include `/api/products/`, `/api/categories/` (and legacy `/api/categorys/`), `/api/users/`, `/api/orders/`, `/api/reviews/`, `/api/token/`, and `/api/token/refresh/`. Catalog query parameters include `search`, `category`, `min_price`, `max_price`, `in_stock`, `ordering`, and `page`.

The original `/api/orders/` endpoint creates single-product legacy orders. Storefront checkout uses separate `Checkout` and `CheckoutLine` records; legacy API orders are preserved and displayed separately in storefront order history. See the [technical report](docs/implementation-report.md) for data model, checkout behavior, asset provenance, testing and limitations.
