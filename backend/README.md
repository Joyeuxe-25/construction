# Smart Construction Django API

Backend-only Django REST API. The default local database is SQLite at `backend/db.sqlite3`. No fictional operational fixtures are installed.

## Architecture

`config/` contains settings, URL routing, ASGI and WSGI. Apps: `accounts`, `companies`, `sites`, `workers`, `attendance`, `inventory`, `progress`, `issues`, `inspections`, `notifications` and `reports`. Company memberships grant organizational roles; site assignments scope users to sites. Initial migrations, including the custom email-based user model migration, are included.

## Requirements and setup

- Python 3.11 or newer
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
