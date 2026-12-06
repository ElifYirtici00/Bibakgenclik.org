# Deploying Bibakgenclik

The example runs Django through Gunicorn on a private Unix socket. Nginx terminates HTTPS and serves collected static assets. PostgreSQL stores application data. GitHub Pages can host static content and has no Python or PostgreSQL runtime. Use a Linux VM with these components or a managed Python host with PostgreSQL, TLS, and a persistent private media volume.

For Oracle Cloud ARM64 and a Porkbun domain, use the [OCI deployment runbook](ORACLE-CLOUD.md).

## Before deployment

1. Rotate every signing key, PostgreSQL password, and SMTP password that appeared in Git. Keep the old signing keys out of any fallback list and plan for users to sign in again. Check for reuse in other environments. The existing Git history and any clones can retain the old credentials.
2. Take restorable PostgreSQL and media backups and rehearse the restore in staging. Check staff permissions, especially access to older adults' records, visits, and photo inlines. Review existing approved volunteers because this release leaves all existing approval flags in place. Production signup uses manual approval by default.
3. Provision a supported PostgreSQL release with a private network endpoint. Use a role scoped to the application database and a role that can run schema migrations. The web application role should have only the object permissions needed to run the site. Use `verify-full` with the database provider's CA and DNS name. Restrict PostgreSQL to the application hosts.
4. Provision DNS and certificates covering both hostnames before enabling the complete nginx configuration. This configuration assumes nginx directly receives client connections. If it sits behind another proxy, configure trusted real-IP handling before relying on per-IP login limits.

## Credential rotation and repository history

Rotate and revoke exposed credentials before publication. Keep replacements in a restricted environment file or a secret manager. Use distinct credentials for local development and production.

1. **PostgreSQL.** Confirm which instance and role you are changing and identify services using it. In an interactive, authorized `psql` session on the correct instance, run `\password your_app_role` and enter the replacement at the prompts. For a managed database, use the provider’s rotation flow. Update `DB_PASSWORD` in the corresponding environment, preserving the database name, TLS settings, and role grants. Reconnect the application, verify a fresh connection with a read-only query, and confirm the old password fails on a new connection. If the incident review calls for ending existing authenticated connections, coordinate that separately. [PostgreSQL psql reference](https://www.postgresql.org/docs/current/app-psql.html)
2. **Gmail SMTP.** In the sender’s Google Account, revoke the exposed app password. With 2-Step Verification enabled and app passwords permitted for the account, create a new app password dedicated to SMTP and store it as `EMAIL_HOST_PASSWORD`. Keep local email on the console backend. In authorized staging, verify delivery to an approved test mailbox before enabling SMTP for production. [Google App Passwords guidance](https://support.google.com/accounts/answer/185833?hl=en)
3. **Django signing key.** Generate a unique production key in a private terminal with `python -c 'import secrets; print(secrets.token_urlsafe(64))'`. Store it as `SECRET_KEY`, leave the compromised key out of `SECRET_KEY_FALLBACKS`, and plan for users to sign in again and replace affected signed links. Apply the change through the approved release process. [Django signing-key settings](https://docs.djangoproject.com/en/6.0/ref/settings/#secret-key)

After updating the existing local development `.env`, verify connectivity with a fresh read-only Django connection. Run this from the project root using the local virtual environment. It reads no application rows and prints no connection settings.

```sh
python manage.py shell <<'PYTHON'
from django.db import connection

connection.settings_dict["OPTIONS"]["options"] = "-c default_transaction_read_only=on -c statement_timeout=5000"
try:
    with connection.cursor() as cursor:
        cursor.execute("SHOW transaction_read_only")
        assert cursor.fetchone() == ("on",)
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)
except Exception as error:
    raise SystemExit(f"Read-only database check failed: {type(error).__name__}") from None
print("Read-only database connection verified.")
PYTHON
```

### Rehearse the Git cleanup

Inventory the local and remote refs before creating a private backup. Keep the original-history bundle, any private remediation inputs, and the temporary clone outside the project and out of shared storage. The bundle intentionally retains the pre-cleanup history. Export the reviewed uncommitted source separately, since a bundle captures committed refs only. Exclude local environment files, private uploads, database exports, and virtual environments from the source export.

Use a current Git version with `git cat-file --batch-command` and git-filter-repo 2.47 or newer. The following commands assume the advertised remote refs have already been inventoried and are covered by the bundle. Set the three path variables to absolute paths inside a restricted directory. Keep the rewrite directory separate from the original checkout. Put exact escaped credential matches in the private replacement file with a neutral replacement, such as `REDACTED`.

```sh
git bundle create "$PRIVATE_BACKUP_BUNDLE" --all
git bundle verify "$PRIVATE_BACKUP_BUNDLE"
git clone --mirror "$PRIVATE_BACKUP_BUNDLE" "$ISOLATED_REWRITE_DIR"
git -C "$ISOLATED_REWRITE_DIR" filter-repo \
  --sensitive-data-removal --no-fetch \
  --replace-text "$PRIVATE_REPLACEMENTS_FILE" \
  --replace-message "$PRIVATE_REPLACEMENTS_FILE" \
  --invert-paths --path media/
git -C "$ISOLATED_REWRITE_DIR" fsck --full --no-reflogs
```

Rescan all rewritten refs, commit and tag messages, and stored objects for credential matches and previously identified private media. Check for database exports and real application records. Check out the cleaned branch in a second isolated clone and overlay the reviewed current working files. Historical settings may contain redaction placeholders, so the release candidate must include the current environment-based settings. Run the application tests and deployment checks on that candidate.

### Approve the release and publish

1. Recheck the live ref inventory, freeze affected refs during the cleanup, and review branch protection, signatures, open pull requests, forks, and collaborator clones. Confirm that rotation and invalidation are complete.
2. In a working clone of the **cleaned** history, stage only the reviewed release files. Review the staged paths and diff, run `git diff --cached --check`, and verify the environment-based settings are in the staged snapshot. Repeat the secret and private-data scan before committing. Suggested commit message `Prepare bi’BAK for production deployment`.
3. With explicit approval, publish to an empty GitHub repository with a normal push. Updating an existing affected branch requires separate authorization for the history rewrite. Reconfirm the expected remote tip and use an explicit lease for that branch. Coordinate fresh clones and any GitHub Support request for cached views or pull-request refs. Existing forks and collaborators’ copies require separate follow-up.
4. After publication, fetch into a fresh clone and repeat the history audit. Enable secret scanning and push protection where available. Production deployment is a separate approval.

[GitHub guide to removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

## Layout and configuration

- `/srv/bibak/app` holds the application checkout. Install Python 3.12 and run `/srv/bibak/venv/bin/python -m pip install -r /srv/bibak/app/requirements.txt` in a clean virtual environment.
- `/srv/bibak/staticfiles` is writable by the account running `collectstatic` and readable by nginx. Create `/srv/bibak/media` with mode `0700` and owner `bibak`. Keep the existing upload subdirectories when migrating media. Nginx forwards `/media/` to Django for staff authorization.
- Copy `production.env.example` to `/etc/bibak/production.env`. Restrict it to root for the systemd service or to the appropriate deployment account. Fill in the real database and SMTP settings and notification recipient lists. Set `DEBUG=False` in the service environment. Set `TRUST_HTTPS_PROXY=True` only when the application is reachable exclusively through a trusted proxy that overwrites `X-Forwarded-Proto`, as in this example.
- Generate a fresh signing key with `python -c 'import secrets; print(secrets.token_urlsafe(64))'` in a private terminal and store it in the production environment. Keep the value out of command arguments and logs.
- The root `.env.example` is for development. Django loads a repository-local `.env` when development configuration is in use. Its format is one unquoted `KEY=value` pair per line, with full-line comments. Exported variables take precedence.

## Release sequence

Run the following management commands from the application directory with the release environment injected and with the appropriate deployment credentials. Use the temporary console email backend during staging smoke tests. Set up and test actual SMTP only with an approved test mailbox.

```sh
/srv/bibak/venv/bin/python manage.py check --deploy
/srv/bibak/venv/bin/python manage.py migrate --plan
/srv/bibak/venv/bin/python manage.py migrate --noinput
/srv/bibak/venv/bin/python manage.py collectstatic --noinput
```

Install `bibak.service` as a systemd service after adjusting the user, group, and paths if needed. Include `nginx.conf` in nginx's HTTP context, removing conflicting default virtual-host declarations through the host's normal configuration workflow. Run `nginx -t` on the target with its certificates before reloading. Service startup, reload, and traffic cutover are separate deployment steps.

The Django deploy check reports `security.W005` and `security.W021` with the supplied HSTS scope. HTTPS and HSTS are enabled for the site hosts. Enable `HSTS_INCLUDE_SUBDOMAINS` only after verifying HTTPS across every subdomain. Enable `HSTS_PRELOAD` only after reviewing the browser preload requirements and operational consequences.

In staging, verify signup and staff approval, login and logout, map tiles and search, visit request and completion, allowed and denied photo access, and both hostnames over HTTPS. Test mobile navigation and uploads as part of the same pass. Schedule database and media backups, session expiry cleanup, and monitoring for HTTP errors, SMTP failures, and storage capacity. Keep admin accounts to a small group and add MFA or restrict administrative access at the network edge.

## Tests and data handling

`python manage.py test --noinput` uses in-memory SQLite, temporary media, and console email by default. The approval-email assertion uses Django's in-memory outbox. To test PostgreSQL, set `BIBAK_TEST_PG_SOCKET` to the socket directory of a dedicated disposable PostgreSQL instance on port `55432`. Set `BIBAK_TEST_PG_USER` if the cluster role differs from the current username. The suite creates and removes the isolated database `bibak_isolated_test`.

New visit uploads are stored as normalized JPEGs with a generated filename. Historical files remain on disk and are served through the staff-only route. Review retention, consent, and access policy for Turkish national identity numbers, phone numbers, recipient names, approximate locations, visit notes, and photos. Inspect historical mail and backups under the same policy. The application still shows names, needs, and approximate map locations to approved volunteers for the visit workflow. Review whether those fields and the site's third-party map and font services are appropriate for your privacy requirements.

Upstream references include the [Django deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/), [GitHub Pages hosting documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site), and [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/).
