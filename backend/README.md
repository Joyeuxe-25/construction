# Smart Construction Django API

Backend-only Django REST API. The default local database is SQLite at `backend/db.sqlite3`. No fictional operational fixtures are installed.

## Architecture

`config/` contains settings, URL routing, ASGI and WSGI. Apps: `accounts`, `companies`, `sites`, `workers`, `attendance`, `inventory`, `progress`, `issues`, `inspections`, `notifications` and `reports`. Company memberships grant organizational roles; site assignments scope users to sites. Initial migrations, including the custom email-based user model migration, are included.

## Requirements and setup

- Python 3.12 (also pinned for the Vercel runtime)
- No database server is required for local development

From `backend/` in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

The supplied `.env.example` selects SQLite. `SQLITE_DB_PATH=db.sqlite3` resolves relative to the backend directory. No PostgreSQL credentials are needed. For a future PostgreSQL deployment, set `DB_ENGINE=django.db.backends.postgresql`, configure `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`, and install a PostgreSQL adapter with `pip install "psycopg[binary]>=3.2,<4"`.

Set a unique `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=False`, then configure allowed hosts, CORS and a real email backend before deployment. Password reset uses the configured email backend; the local default prints reset details to the console.

## Vercel deployment (backend only)

Connect the existing `Joyeuxe-25/construction` repository to one Vercel project and set **Root Directory** to `backend`. Do not create one project per Django app. Vercel's Python framework preset detects Django from `manage.py` and loads the configured WSGI application; `pyproject.toml` pins Python 3.12, is the single source of Python dependency versions, and declares `config.wsgi:application`. `requirements.txt` points pip at that same project metadata rather than maintaining a second dependency list. The `vercel.json` function settings include the generated SQLite schema and exclude tests and local virtual environments. The build hook runs `collectstatic` and prepares the empty SQLite schema. Vercel also performs its normal Django static collection. The sibling `frontend/` and GitHub Pages workflow are outside this project root.

Set these Vercel environment variables before deploying:

- `DJANGO_SECRET_KEY`: a newly generated, private production secret. Do not reuse the example or commit it.
- `DJANGO_DEBUG`: `False`.
- `DJANGO_ALLOWED_HOSTS`: comma-separated Vercel deployment/custom hostnames. Vercel's `VERCEL_URL` is added automatically for the current deployment.
- `DJANGO_CORS_ALLOWED_ORIGINS`: include exactly `https://joyeuxe-25.github.io` (plus any local origins needed for preview testing).
- `DJANGO_CSRF_TRUSTED_ORIGINS`: include the relevant HTTPS web origins if using Django session/admin forms; JWT API calls from the static frontend do not use cookie authentication.
- `JWT_ACCESS_MINUTES` and `JWT_REFRESH_DAYS`: optional overrides; defaults are 15 minutes and 7 days.
- `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, and the `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` variables if real SMTP delivery is configured. The default console email backend is not a hosted delivery service.
- `INVITATION_ACCEPT_URL` and `COMPANY_INVITATION_EXPIRY_DAYS` as needed.

The initial Vercel build runs `build.py` to collect static assets and create an empty, migrated `vercel.sqlite3` schema snapshot. `config/wsgi.py` copies it into temporary storage so the SQLite API can be smoke-tested with writable instance-local storage. `.vercelignore` excludes the local `db.sqlite3`, its sidecars, environment files and local media from the deployment; the local database is not removed or modified. Vercel Functions have ephemeral, per-instance filesystems: writes can disappear on cold start/redeployment and instances do not share SQLite changes. Do not enter or retain real construction-company records in this deployment. A managed PostgreSQL database is required before operational use.

For a future PostgreSQL deployment, `DATABASE_URL` takes precedence over SQLite and is parsed by Django settings. Installations include the `psycopg` binary adapter. Configure a provider URL only after provisioning the database; run migrations against that database deliberately (not against the local SQLite file). Uploaded profile pictures and company logos currently use Django's filesystem storage under `MEDIA_ROOT`; those uploads are also ephemeral on Vercel. Configure durable object storage before relying on uploaded files.

Vercel's Django Python Function is not `runserver`. Connect the Git repository, choose `backend/` as Root Directory, keep the Python preset/build defaults, add the environment variables above, and deploy from the Vercel dashboard after reviewing this change. The supported local Vercel emulator can be used with `vercel dev` (Vercel CLI 50.38.0 or newer). No deployment is performed by this change.

After deployment, test `https://<your-vercel-host>/api/docs/` for the API schema UI and `https://<your-vercel-host>/api/schema/` for OpenAPI JSON. Then set the frontend deployment's `SMART_CONSTRUCTION_API_URL` to `https://<your-vercel-host>/api/v1/` and verify browser CORS requests from the GitHub Pages origin. A successful local import or Vercel build is not proof of a successful hosted deployment.

## Database and server

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py runserver
```

`migrate` creates `db.sqlite3` and all Django and application tables. SQLite enforces the declared unique, check, and foreign-key constraints. Inventory operations run in database transactions. SQLite does not implement effective row-level `select_for_update()` locking, so stock updates use atomic SQL expressions; stock-out additionally uses a conditional `UPDATE ... WHERE current_quantity >= quantity`. This prevents a concurrent stock-out from taking the stored balance below zero. SQLite still serializes writes at database level and can be less suitable for sustained concurrent production traffic than PostgreSQL.

## Tests

```powershell
python manage.py test accounts companies sites workers attendance inventory progress issues inspections notifications reports
```

The suite covers email registration/login, membership uniqueness and multiple-company roles, cross-company engineer access, company isolation by object ID, supervisor site restriction, worker records, attendance duplicate prevention, inventory transaction arithmetic and negative-stock rejection, progress/issues/inspection/notification records, and actual dashboard counts.

## Authentication and API

Send `Authorization: Bearer <access>` for protected endpoints. Public registration creates a normal account with no membership; a company administrator grants memberships separately.

- `POST /api/v1/accounts/register/`, `/login/`, `/token/refresh/`, `/logout/`
- `GET/PATCH /api/v1/accounts/me/`; password change and reset endpoints under `/api/v1/accounts/password/`
- `/api/v1/companies/`, `/api/v1/memberships/`
- `/api/v1/invitations/` (company-admin create/list/detail, resend/cancel; public token `check` and `accept` actions). New-user acceptance supplies `token`, `password`, and optional first/last name; existing users authenticate then accept with `token`.
- `/api/v1/sites/`, `/api/v1/site-assignments/`
- `/api/v1/workers/`, `/api/v1/attendance/` (includes `/summary/`)
- `/api/v1/materials/`, `/api/v1/inventory/`, `/api/v1/inventory/transactions/`
- `/api/v1/progress/`, `/api/v1/issues/`, `/api/v1/inspections/` (issue and inspection detail resources expose read-only `/history/`; global read-only history collections are `/api/v1/issue-status-history/` and `/api/v1/inspection-status-history/`)
- `/api/v1/notifications/` (unread count and read actions)
- `/api/v1/dashboard/`
- `/api/v1/reports/{attendance|inventory|consumption|progress|issues|inspections|sites}/export/?format=csv|xlsx|pdf`

OpenAPI JSON is at `/api/schema/`; Swagger UI is at `/api/docs/`; ReDoc is at `/api/redoc/`. The schema documents protected endpoints with bearer JWT authentication; invitation token check and accept and account registration/reset are public. DRF pagination, filtering, search and ordering are enabled where configured. Report filters accept `company`, `site`, `start_date`, `end_date`, `status`, and `worker` where relevant. Exports contain scoped database records only and return downloadable files; empty reports include headers and an empty indication. The console email backend prints invitation and reset messages to the server console for local inspection. It does not deliver real email. Set Django's `EMAIL_BACKEND`, `DEFAULT_FROM_EMAIL`, and optionally `INVITATION_ACCEPT_URL` for a future email provider and frontend invitation URL.

## Security and current limits

Operational querysets are scoped to active company memberships and, except for company administrators, active site assignments. Mutations perform role and ownership checks. Historical records are protected from hard deletion; memberships and assignments can be deactivated. Assignment, issue assignment, inspection status, threshold-crossing low-stock, completed-stage progress, and invitation events generate notifications for relevant users. Issue and inspection status histories are append-only through the API. Inventory uses SQLite-compatible atomic updates and a conditional stock-out update; SQLite serializes writes and does not provide effective row-level `select_for_update()` locking. No external regulator integration is claimed.
