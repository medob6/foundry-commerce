#!/usr/bin/env bash
# Install a reviewed copy outside the checkout; use as an SSH forced command.
set -euo pipefail
umask 077

target=${SSH_ORIGINAL_COMMAND:-}
if [[ ! "$target" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Expected a full commit SHA" >&2
  exit 2
fi

state="$HOME/.local/share/foundry-deploy"
mkdir -p "$state/backups"
chmod 700 "$state" "$state/backups"
exec 9>"$state/deploy.lock"
flock -n 9 || { echo "Another deployment is running" >&2; exit 1; }

cd /opt/apps/foundry-commerce
if [[ -n "$(git status --porcelain)" ]]; then
  echo "Checkout is not clean; refusing deployment" >&2
  exit 1
fi
git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main
if [[ "$(git rev-parse refs/remotes/origin/main)" != "$target" ]]; then
  echo "Refusing a superseded or non-main revision" >&2
  exit 1
fi

compose() { sudo -n docker compose "$@"; }
# Fail before making changes if noninteractive Docker access is unavailable.
sudo -n docker info >/dev/null
test -f .env
# Do not automatically apply infrastructure/volume configuration changes.
if [[ ! -f "$state/deployed-sha" ]]; then
  # On first setup the operator must be on the known live revision.
  git rev-parse HEAD > "$state/deployed-sha"
fi
baseline="$(cat "$state/deployed-sha")"
if [[ ! "$baseline" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid deployed revision marker" >&2
  exit 1
fi
if ! git diff --quiet "$baseline" "$target" -- compose.yaml; then
  echo "Compose configuration changed; review and deploy infrastructure manually" >&2
  exit 1
fi
git switch --detach "$target"
compose config --quiet
# Keep the existing web container serving while the new image builds.
compose build web
# A newer revision may have arrived during the ARM64 build.
git fetch --no-tags origin refs/heads/main:refs/remotes/origin/main
if [[ "$(git rev-parse refs/remotes/origin/main)" != "$target" ]]; then
  echo "A newer main revision arrived during the build; refusing stale deployment" >&2
  exit 1
fi

# Quiesce the web service before taking a pre-migration backup.
# Before migration, the original stopped container can safely be restarted.
# Once migration begins, never auto-restore data or start schema-incompatible code.
migration_started=0
release_failed() {
  echo "Deployment failed; inspect Docker status and any saved backup." >&2
  if [[ "$migration_started" == 0 ]]; then
    compose start web || echo "Could not restart original web container" >&2
  fi
}
trap release_failed ERR
compose stop web
backup="$state/backups/$(date -u +%Y%m%dT%H%M%SZ)-$target.dump"
compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$backup.tmp"
test -s "$backup.tmp"
mv "$backup.tmp" "$backup"
echo "Pre-migration database backup saved."
migration_started=1
compose run --rm --no-deps web python manage.py migrate --noinput
compose up -d --no-build --no-deps --wait --wait-timeout 120 web
curl --fail --silent --show-error --max-time 15 http://127.0.0.1:8000/healthz/
echo
curl --fail --silent --show-error --max-time 20 --resolve foundry.boussetta.me:443:127.0.0.1 https://foundry.boussetta.me/healthz/
echo
printf '%s\n' "$target" > "$state/deployed-sha"
echo "Deployed $target"
