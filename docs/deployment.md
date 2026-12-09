# Foundry Commerce deployment

This is a demo application, not a real store. The Docker setup uses a non-root Gunicorn process, WhiteNoise for collected static assets, and PostgreSQL 16 on a private Compose network. It is intended for a single Linux server (amd64 or arm64); the target architecture still needs verification.

## Local container smoke run

Install Docker Engine and the Compose plugin using Docker's official instructions for your operating system. Check free disk space and verify that port 8000 is unused. Clone the repository and select the deployment branch if it has not been merged.

Create an untracked `.env` using `umask 077` and a text editor. Generate two independent random secrets (for example, run `openssl rand -hex 32` twice). Do not reuse these example values or commit the file.

```dotenv
DJANGO_SECRET_KEY=REPLACE_WITH_A_UNIQUE_RANDOM_SECRET
POSTGRES_PASSWORD=REPLACE_WITH_A_DIFFERENT_RANDOM_SECRET
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_SECURE_SSL_REDIRECT=false
DJANGO_TRUST_PROXY=false
FOUNDRY_PORT=8000
```

The HTTP-only configuration is for a local smoke test. Do not expose this configuration publicly.

```sh
docker compose config --quiet
docker compose build
docker compose run --rm web python manage.py migrate --noinput
docker compose run --rm web python manage.py seed_demo
docker compose up -d --wait
curl --fail http://127.0.0.1:8000/healthz/
```

The database has a named persistent volume. It is not published to the host. The web port is bound to host loopback. From another computer, use an SSH tunnel to inspect the local service instead of exposing port 8000. Do not use the development server for production.

## Public demo (after local verification)

Use a domain you are authorized to manage. Set its A/AAAA records to the appropriate server address. Allow only necessary public ports through the cloud and host firewalls: HTTPS/HTTP for the reverse proxy and restricted SSH for administration. Do not expose PostgreSQL or Gunicorn directly.

Configure a host-level HTTPS reverse proxy such as Caddy. Example Caddyfile (replace the placeholder with your actual domain):

```caddyfile
foundry.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Caddy obtains certificates for eligible public domains and supplies forwarded headers. Follow its official installation and configuration instructions. Ensure only the trusted local proxy can reach the web port. Update the private `.env`:

```dotenv
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,foundry.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://foundry.example.com
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_TRUST_PROXY=true
```

Keep localhost/127.0.0.1 in allowed hosts for the health probe. Only enable trusted-proxy mode when the proxy overwrites the incoming forwarded-protocol header. Recreate the web service using `docker compose up -d --force-recreate web` after changing environment values. Verify HTTPS, redirects, static assets, authentication, registration, catalog filtering, inventory changes, order isolation and the admin login. The health endpoint intentionally allows HTTP and discloses only readiness.

Create a staff account privately with `docker compose run --rm web python manage.py createsuperuser`. Never share staff credentials, real customer records or payment details. Use synthetic demo data exclusively.

## Updates and backups

Before applying updates, create a backup and test it on an isolated database. Example from the repository directory (keep the resulting SQL file private):

```sh
umask 077
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > foundry-backup.sql
```

Copy encrypted backups off the server using an authorized method. A backup is only useful if you can restore it. Do not use `docker compose down --volumes` on a deployment: that removes the database volume.

Review and test a new release before updating. For a single instance, stop the web service during schema changes, rebuild, run migrations once, and restart the application. Verify readiness and logs. Plan any rollback together with its schema compatibility; restoring a backup can discard data written since the backup.

## Release checklist

- GitHub Actions passing for the exact commit.
- Verify the target ARM64 image build and resource usage.
- Verify TLS and static assets on the actual domain.
- Review Django deployment warnings (`docker compose run --rm web python manage.py check --deploy`).
- Add shared-cache throttling and reverse-proxy abuse protections before broad public exposure; the current app throttle uses per-process memory.
- Review historical committed secrets/database and rotate any exposed credentials.
- Set up monitoring, encrypted off-host backups and a restore drill.
- Perform a real desktop/mobile browser review; use synthetic demo accounts.

Do not treat this guide as proof of a live deployment. The infrastructure and domain must be configured and tested by an authorized operator.
