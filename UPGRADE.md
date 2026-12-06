# Apply this modernization to the existing Git repository

This package is a proposed replacement working tree, not a clone or a pushed Git commit. GitHub rejected the branch creation request, and the authoring environment could not clone the repository or install its runtime dependencies. Your original `main` was not changed.

1. Extract the ZIP outside your existing repository. The extracted folder is `ecommerce-modernization`.
2. In your existing `E-commerce-Product-API` clone, check `git status` and commit/stash any unrelated changes. Do not proceed with uncommitted work.
3. Back up the old SQLite database outside the repository if you need it. Do not publish the backup. Use a fresh database for the initial test; importing real data requires verifying the new constraints first.
4. Run these commands from the root of your existing clone, replacing the package path if needed:

```bash
git switch main
git pull --ff-only
git switch -c feat/portfolio-modernization
# Optional: keep an offline copy of the original local database, outside Git.
# cp Ecommerce_api/db.sqlite3 ../ecommerce-db-backup.sqlite3
# Retain the exact original migration files in the new folder.
mkdir -p product/migrations
git mv Ecommerce_api/product/migrations/0001_initial.py product/migrations/
git mv Ecommerce_api/product/migrations/0002_rename_category_id_product_category.py product/migrations/
git mv Ecommerce_api/product/migrations/__init__.py product/migrations/
# After reviewing the original tree and confirming the backup, remove the old tracked layout.
git rm -r Ecommerce_api
# Overlay the reviewed package, excluding original migration files and this guide.
rsync -av --exclude UPGRADE.md --exclude 'product/migrations/0001_initial.py' --exclude 'product/migrations/0002_rename_category_id_product_category.py' --exclude 'product/migrations/__init__.py' /path/to/ecommerce-modernization/ ./
# Inspect any ignored files left in the old directory; do not blindly delete them.
git status --short
```

Then follow the README's quick start and test commands. Open the storefront and test registration, sign-in, filtering, ordering, order history and API documentation. If tests pass and you are satisfied with the diff, stage the intended changes, commit and push:

```bash
git add -A
git diff --cached --stat
git diff --cached
git commit -m "feat: modernize ecommerce API and add storefront"
git push -u origin feat/portfolio-modernization
```

Open a pull request into `main` and wait for CI. Keep the original Git history. Do not force-push or rewrite historical commits merely to clean up the structure. If historic secrets or database records are sensitive, rotate secrets and address history exposure separately with an appropriate backup and coordinated plan.
