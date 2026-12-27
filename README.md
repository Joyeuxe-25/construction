# Smart Construction

The static frontend lives in `frontend/`; the Django API lives separately in `backend/`. The frontend uses Django as the source of business data and stores only access/refresh tokens in `sessionStorage`. It does not load LocalStorage demonstration records.

## Run locally

1. Start Django from `backend/` with `python manage.py runserver`.
2. Serve `frontend/` using a static web server (for example, `python -m http.server 5500` from that directory).
3. Open `http://localhost:5500/` and sign in with an account registered in Django.

On localhost, the frontend uses `http://127.0.0.1:8000/api/v1/`. A deployed page requires the API URL setting below.

## GitHub Pages

The workflow at `.github/workflows/deploy-pages.yml` deploys only the contents of `frontend/` when `main` is pushed or when manually started from Actions. Enable **GitHub Pages → Build and deployment → GitHub Actions** in the repository settings. The frontend remains under its existing subdirectory in source; relative asset paths work at the repository Pages subpath.

For deployment, add a repository Actions variable named `SMART_CONSTRUCTION_API_URL` with the HTTPS Django API URL ending in `/api/v1/`, for example `https://api.example.invalid/api/v1/` (replace with the actual deployed API). The workflow injects it into the deployment artifact. If it is absent, the hosted frontend displays an API configuration message. Do not put credentials or secrets in this variable.

The deployed Django service must allow the exact GitHub Pages origin through `DJANGO_CORS_ALLOWED_ORIGINS` (such as `https://OWNER.github.io`, not a guessed owner or repository URL). Configure HTTPS, hosts, authentication, and production email on Django separately. A local backend is not a production integration.

## Current API integration notes

The frontend uses the implemented `/api/v1/` account, company, invitation, site, worker, attendance, material/inventory, progress, issue/history, inspection/history, notification, dashboard, and report routes. Report files are downloaded from Django as CSV, XLSX, or PDF.

The backend does not expose a current-user membership/site-assignment endpoint to ordinary members, and its membership serializer returns a user ID rather than user profile details. The UI does not invent a role or user profile to fill this gap. Django remains authoritative for permissions and returns errors when an operation is not allowed. Profile photo upload and a dedicated worker attendance-history resource are also not exposed by the current API.
