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
backup_path=$(mktemp ../foundry-backup.XXXXXX)
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "$backup_path"
```

Copy encrypted backups off the server using an authorized method. A backup is only useful if you can restore it. Do not use `docker compose down --volumes` on a deployment: that removes the database volume.

Review and test a new release before updating. For a single instance, stop the web service during schema changes, rebuild, run migrations once, and restart the application. Verify readiness and logs. Plan any rollback together with its schema compatibility; restoring a backup can discard data written since the backup.


## Continuous deployment (GitHub Actions)

The CI workflow includes an opt-in production job. Both test jobs must pass for the exact
`main` SHA, including on manual dispatch. Feature branches and PRs never deploy.
Set repository variable `FOUNDRY_CD_ENABLED=true` only after the following bootstrap.
The deployed app's .env remains on the server; do not store it in GitHub.

1. On the existing server, as the checkout owner, verify the running release and
   `git status --short`, `sudo -n docker compose ps`, and
   `curl -f http://127.0.0.1:8000/healthz/` from /opt/apps/foundry-commerce.
   Keep the checkout detached at the currently deployed commit. Do not switch to
   a new revision just to install the script.
2. Fetch the reviewed deployment branch or main and extract its
   `scripts/deploy-production.sh` from the reviewed commit with
   `git show <reviewed-commit>:scripts/deploy-production.sh > /tmp/foundry-deploy`.
   Review it, run `bash -n /tmp/foundry-deploy` and install it using
   `sudo install -o root -g root -m 0755 /tmp/foundry-deploy /usr/local/bin/foundry-deploy`.
   Remove the temporary copy. The production script is deliberately not executed
   directly from the application checkout. Review and reinstall it when it changes.
3. Generate a dedicated Ed25519 SSH key on your local computer, with no passphrase
   for unattended CI. Never reuse your administrative key. Append only its public
   key to the existing ubuntu user's authorized_keys as a single line:
   `restrict,command="/usr/local/bin/foundry-deploy" ssh-ed25519 <public-key> foundry-actions`.
   Preserve existing administrative keys. Do not use ssh-copy-id for this key,
   because the restriction is required. Test that a non-SHA command is rejected.
   The deploy key is limited to this script, but trusted main code and Docker
   access remain privileged. Protect repository writes accordingly.
4. In repository Settings → Environments, create `production` and restrict
   deployment branches to main (where available). Add environment secret
   `FOUNDRY_DEPLOY_KEY` containing the dedicated private key, and
   `FOUNDRY_KNOWN_HOSTS` containing the server's verified SSH host key line:
   `foundry.boussetta.me ssh-ed25519 <host-public-key>`. Obtain the host public key
   from `/etc/ssh/ssh_host_ed25519_key.pub` on the already trusted SSH session.
   Never use an unverified ssh-keyscan or disable host-key checking.
5. Verify that GitHub's hosted runners can reach SSH under the existing network
   policy. Do not broaden restricted SSH ingress merely to make this work;
   a suitably restricted runner/network path may be needed. Confirm the server
   and Actions usage remain within your intended billing limits.
6. Set repository Actions variable `FOUNDRY_CD_ENABLED` to `true`. Merge the
   reviewed deployment PR, or dispatch Django checks on main if already merged.
   Check both CI jobs, the deploy job, public HTTPS and application behavior.

The script locks deployments, fetches main, verifies the requested revision
is still its tip, builds the ARM64 web image before stopping the current
container, saves a private PostgreSQL custom-format backup, applies migrations,
recreates the web service and checks readiness over HTTP and local TLS. The
runner also checks public HTTPS. It does not reseed or delete the production
volume. Short downtime is expected during migrations. A failed backup attempts
to restart the original container; failures after migration starts require
manual inspection, not automatic schema rollback.

Backups and the last successful deployed SHA are stored in
`~/.local/share/foundry-deploy/` on the server. Monitor disk usage, establish
retention, encrypted off-host copies, and test restoration before real use.
A backup is not a tested recovery plan. Compose configuration changes
are intentionally blocked by the script pending manual infrastructure review;
after a successful manual release update the deployed-sha marker to its exact SHA.
Do not modify the marker merely to bypass the guard. For recovery, disable CD,
inspect the database migration state, logs and backup, and decide whether a
forward fix or compatible rollback is appropriate. Do not blindly restore or
delete the volume.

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
