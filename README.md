# FOUNDRY — Built for the everyday

Foundry is a streetwear storefront and Django REST Framework portfolio project. Its catalog, customers, and orders are synthetic: checkout collects no payment details and does not ship products.

The application combines server-rendered Django pages with the existing `/api/` endpoints. It includes catalog search, category filtering, sorting and pagination; product details; a session-based multi-item bag; accounts; and demo checkout with transactional inventory checks and price snapshots. The legacy single-product order API remains available.

## Local development

Requirements: Python 3.12+ and optionally PostgreSQL or Docker Compose.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=true
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/. Create an account through the storefront. Migration `0005` adds up to 24 synthetic products; `seed_demo` is an optional additive repair command. Both preserve matching existing products and their stock, prices, and descriptions. SQLite is the default; set `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER` and `POSTGRES_PASSWORD` to use PostgreSQL. Copy `.env.example` for the full configuration. Never use development credentials in production.

For Docker, follow [deployment instructions](docs/deployment.md). The existing Compose, Gunicorn, WhiteNoise and CI/CD configuration is retained. A container build collects static assets; migrations are an explicit operation and initialize the synthetic catalog.

## Testing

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
