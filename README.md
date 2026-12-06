# bi’BAK

bi’BAK is a Turkish-language volunteer coordination application for Sakarya University’s youth and volunteering initiative. It helps staff manage support needs for older adults and lets approved volunteers request, record, and complete visits.

## Features

- Volunteer registration, sign-in, and staff approval. Development allows immediate access after signup by default. Production requires staff approval by default.
- A searchable map for approved volunteers and authorized staff. It displays approximate locations and current visit status.
- Visit requests and completion records with notes and photos. Uploaded photos are validated, converted to JPEG, and made available to staff with the required permissions.
- A Django admin interface for managing volunteers, older adults’ records, and visits. Configurable email notifications cover new registrations, visit requests, and approval.

## Stack and architecture

Python 3.12, Django 6.0, PostgreSQL with Psycopg, and Pillow power the application. The frontend uses Django templates, CSS, and JavaScript, with Leaflet and OpenStreetMap for the map. The production reference setup uses Gunicorn, nginx, and systemd.

| Location | Responsibility |
| --- | --- |
| `ana_proje/` | Django settings, routes, WSGI and ASGI entry points, and isolated test settings |
| `harita_app/` | Authentication, volunteer and visit workflows, models, forms, admin, templates, static assets, and tests |
| `deploy/` | Production environment example, Gunicorn service, nginx configuration, and deployment runbook |

Django handles authentication, visit workflows, and authorization. PostgreSQL stores application records. The production proxy serves collected static assets and forwards private media requests to Django for permission checks.

## Local installation

Install Python 3.12 and start a local PostgreSQL instance. Create a dedicated development database and grant a local login role ownership of it. Use an empty database and synthetic records for manual testing.

From the repository root, create a virtual environment and install the pinned dependencies.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For a fresh checkout, copy the environment example and restrict its permissions. If a local `.env` already exists, review its settings in place.

```sh
cp .env.example .env
chmod 600 .env
```

Set `DB_NAME`, `DB_USER`, and `DB_PASSWORD` to the dedicated local database values. Set a unique local `SECRET_KEY`, which you can generate in a private terminal with `python -c 'import secrets; print(secrets.token_urlsafe(64))'`. Keep `DEBUG=True` and use `django.core.mail.backends.console.EmailBackend` for local email. See [the development environment example](.env.example) for the remaining options.

Run the following commands against the dedicated development database.

```sh
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Open [the local site](http://127.0.0.1:8000/) or [Django admin](http://127.0.0.1:8000/admin/). Add synthetic older-adult records in the admin to exercise the map and visit flow. To test the approval flow locally, set `VOLUNTEER_APPROVAL_REQUIRED=True` before starting the server.

## Tests

```sh
python manage.py check
python manage.py test --noinput
```

The test command uses isolated SQLite, temporary media storage, and console email. The approval-email assertion uses Django’s in-memory outbox. See the [deployment runbook](deploy/README.md#tests-and-data-handling) for running the suite against a disposable PostgreSQL instance.

## Deployment

Use a Linux host or managed Python hosting with a private PostgreSQL endpoint and persistent private storage for uploads. The [deployment runbook](deploy/README.md) covers environment provisioning, TLS, backup restoration, migrations, static collection, the Gunicorn service, nginx, and staging smoke tests. Start with the [production environment example](deploy/production.env.example) and supply production secrets through a restricted environment file or your hosting provider’s secret store. GitHub Pages supports static hosting. The Django backend needs a Python runtime and PostgreSQL.

Keep real environment files, database backups, private uploads, production credentials, and real personal records outside Git. The current source tree contains public design assets, placeholder configuration, and synthetic test fixtures.
