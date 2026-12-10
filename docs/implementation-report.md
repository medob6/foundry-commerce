# Foundry storefront implementation report

## Architecture and visual direction

Foundry remains a modular Django monolith with Django REST Framework. Django templates and a small progressive-enhancement script render the storefront; there is no frontend build step. The layout uses a dark navigation and cinematic hero, photographic category tiles, editorial feature, benefit strip, product grid and dark footer. CSS uses responsive grids and media queries, visible keyboard focus, a skip link, semantic forms, accessible labels and a collapsible mobile menu. Pages include catalog, search, collections, product, bag, demo checkout, account, orders, about and custom error states. Screenshots are in `docs/screenshots/`.

## Data and compatibility

Existing `Category`, `Product`, `Order`, and `Review` models and API routes remain. Migration `0004` adds `Checkout` (user, unique UUID reference, creation time, total) and `CheckoutLine` (protected product and checkout references, product name, unit price and quantity snapshots). No existing records are removed or rewritten. The additive `seed_demo` command uses `get_or_create` by category and name: reruns do not reset stock, prices or descriptions. It deliberately does not modify old catalog items. The catalog image URL is retained for API compatibility; local seeded images are under `/static/product/images/`.

## Authentication and API

Storefront authentication uses Django's session authentication, password hashing and validation, CSRF protection, and Django's login/logout views. Order detail queries are scoped to the authenticated owner. DRF retains JWT authentication, existing staff/owner permissions and pagination. Existing endpoints and filters are documented in the README and `/api/docs/`. API single-product orders and storefront checkouts are separate records: the storefront history displays legacy API orders separately, and `/api/orders/` continues to expose the original order model. Historical API orders are not deleted or backfilled.

## Bag, checkout and inventory

The bag stores product IDs and quantities in the Django session, not prices. Pages calculate totals from current database prices. POST endpoints add, update and remove items, and validate current availability. Checkout requires a signed-in user, recalculates prices on the server, locks product rows in stable ID order on PostgreSQL, checks every line, and uses conditional stock updates in one database transaction. Checkout lines and the total snapshot the price at order time; a failure rolls the entire transaction back. A unique per-checkout UUID, a post-lock duplicate check, and a disabled submit button prevent repeated requests from reserving stock twice. A repeated completed submission resolves to the same order. No real payment or delivery occurs.

## Tests and deployment

Django tests cover the prior API, authentication/authorization, multi-line price calculation, stock rollback, cart updates, duplicate submission and non-destructive seeding. PostgreSQL additionally exercises simultaneous competing purchases. Playwright smoke tests check desktop and 320px mobile layout, image loading, mobile navigation, search, two-product bag, registration and checkout; optional screenshots are saved locally. CI runs SQLite and PostgreSQL suites and builds a temporary Docker Compose deployment with PostgreSQL, Gunicorn and WhiteNoise. Static files are collected at build time. No production configuration or secrets are changed by this implementation.

## Image provenance

The local WebP assets in `product/static/product/images/` were generated specifically for this project using the built-in OpenAI image-generation tool; they are original synthetic imagery and do not use the supplied reference image's photography or artwork. Prompts requested: (1) a wide, unbranded streetwear editorial photograph in a concrete passage with dark negative space; (2) a 2×2 unbranded product contact sheet of a black tee, charcoal hoodie, black cap and cream sweatshirt; (3) a 2×2 unbranded product contact sheet of a canvas tote, knit beanie, socks and crossbody bag. Contact sheets were cropped into separate WebP files and the hero converted to WebP. Multiple synthetic catalog products share category imagery; images are illustrative, not photographs of physical inventory. No external image host is needed for seeded products.

## Limitations

This is a demonstration: no payment, shipping, taxes, fulfillment, returns, email verification or password-reset workflow is implemented. Catalog products have no size/color variants. Existing external image URLs are retained for compatibility and may depend on their original hosts. Legacy API orders do not have price snapshots, so their historic totals cannot be displayed. Session carts are device/browser specific. Inventory can also be changed by staff or direct ORM operations, so writes outside the checkout services must preserve the same invariants. SQLite does not provide PostgreSQL's row-lock semantics. Shared category images are illustrative, not unique product photography. Production deployments should review accessibility, legal copy, observability, security, recovery and concurrent workload behavior before real commerce use.
