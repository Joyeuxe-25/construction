import os
from urllib.parse import parse_qs, unquote, urlparse
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR=Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR/".env")
ON_VERCEL=os.getenv("VERCEL")=="1"
def env_bool(name,default=False):return os.getenv(name,str(default)).strip().lower() in {"1","true","yes","on"}
SECRET_KEY=os.getenv("DJANGO_SECRET_KEY") or os.getenv("SECRET_KEY") or ("" if ON_VERCEL else "development-only-change-this-secret-key")
DEBUG=env_bool("DJANGO_DEBUG",not ON_VERCEL)
if not SECRET_KEY or (ON_VERCEL and SECRET_KEY=="development-only-change-this-secret-key"):raise RuntimeError("Set DJANGO_SECRET_KEY in the deployment environment.")
if not DEBUG and not (os.getenv("DJANGO_SECRET_KEY") or os.getenv("SECRET_KEY")):raise RuntimeError("DJANGO_SECRET_KEY is required when DEBUG is false")
host_values=os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1" if not ON_VERCEL else "")
ALLOWED_HOSTS=[x.strip() for x in host_values.split(",") if x.strip()]
if ON_VERCEL and os.getenv("VERCEL_URL") and os.getenv("VERCEL_URL") not in ALLOWED_HOSTS:ALLOWED_HOSTS.append(os.getenv("VERCEL_URL"))
if ON_VERCEL and not ALLOWED_HOSTS:raise RuntimeError("Set DJANGO_ALLOWED_HOSTS or allow VERCEL_URL in the deployment environment.")
INSTALLED_APPS=["django.contrib.admin","django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions","django.contrib.messages","django.contrib.staticfiles","corsheaders","rest_framework","django_filters","drf_spectacular","rest_framework_simplejwt.token_blacklist","accounts","companies","sites","workers","attendance","inventory","progress","issues","inspections","notifications","reports"]
MIDDLEWARE=["django.middleware.security.SecurityMiddleware","corsheaders.middleware.CorsMiddleware","django.contrib.sessions.middleware.SessionMiddleware","django.middleware.common.CommonMiddleware","django.middleware.csrf.CsrfViewMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware","django.contrib.messages.middleware.MessageMiddleware","django.middleware.clickjacking.XFrameOptionsMiddleware"]
ROOT_URLCONF="config.urls"
TEMPLATES=[{"BACKEND":"django.template.backends.django.DjangoTemplates","DIRS":[],"APP_DIRS":True,"OPTIONS":{"context_processors":["django.template.context_processors.request","django.contrib.auth.context_processors.auth","django.contrib.messages.context_processors.messages"]}}]
WSGI_APPLICATION="config.wsgi.application"
ASGI_APPLICATION="config.asgi.application"
DATABASE_URL=os.getenv("DATABASE_URL","").strip()
DB_ENGINE=os.getenv("DB_ENGINE","django.db.backends.sqlite3")
if DATABASE_URL:
    parsed_db=urlparse(DATABASE_URL)
    if parsed_db.scheme not in {"postgres","postgresql","postgresql+psycopg"}:raise RuntimeError("DATABASE_URL must use a PostgreSQL URL scheme.")
    query=parse_qs(parsed_db.query)
    db_options={key:values[-1] for key,values in query.items() if values}
    DATABASES={"default":{"ENGINE":"django.db.backends.postgresql","NAME":unquote(parsed_db.path.lstrip("/")),"USER":unquote(parsed_db.username or ""),"PASSWORD":unquote(parsed_db.password or ""),"HOST":parsed_db.hostname or "","PORT":str(parsed_db.port or 5432),"CONN_MAX_AGE":0,"OPTIONS":db_options}}
elif DB_ENGINE.endswith("sqlite3"):
    # SQLite serializes writes at the database level. Keep a busy timeout so
    # short concurrent write transactions can complete without a row lock.
    SQLITE_DB_PATH=Path(os.getenv("SQLITE_DB_PATH","db.sqlite3"))
    if not SQLITE_DB_PATH.is_absolute():SQLITE_DB_PATH=BASE_DIR/SQLITE_DB_PATH
    DATABASES={"default":{"ENGINE":DB_ENGINE,"NAME":SQLITE_DB_PATH,"OPTIONS":{"timeout":20}}}
else:
    DATABASES={"default":{"ENGINE":DB_ENGINE,"NAME":os.getenv("DB_NAME","smart_construction"),"USER":os.getenv("DB_USER","smart_construction"),"PASSWORD":os.getenv("DB_PASSWORD",""),"HOST":os.getenv("DB_HOST","127.0.0.1"),"PORT":os.getenv("DB_PORT","5432"),"CONN_MAX_AGE":60}}
AUTH_USER_MODEL="accounts.User"
AUTH_PASSWORD_VALIDATORS=[{"NAME":"django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},{"NAME":"django.contrib.auth.password_validation.MinimumLengthValidator"},{"NAME":"django.contrib.auth.password_validation.CommonPasswordValidator"},{"NAME":"django.contrib.auth.password_validation.NumericPasswordValidator"}]
LANGUAGE_CODE="en-us"
TIME_ZONE="Africa/Kigali"
USE_I18N=True
USE_TZ=True
STATIC_URL="static/"
STATIC_ROOT=BASE_DIR/"staticfiles"
MEDIA_URL="/media/"
MEDIA_ROOT=BASE_DIR/"media"
DEFAULT_AUTO_FIELD="django.db.models.BigAutoField"
REST_FRAMEWORK={"DEFAULT_AUTHENTICATION_CLASSES":["rest_framework_simplejwt.authentication.JWTAuthentication"],"DEFAULT_PERMISSION_CLASSES":["rest_framework.permissions.IsAuthenticated"],"DEFAULT_FILTER_BACKENDS":["django_filters.rest_framework.DjangoFilterBackend","rest_framework.filters.SearchFilter","rest_framework.filters.OrderingFilter"],"DEFAULT_PAGINATION_CLASS":"rest_framework.pagination.PageNumberPagination","PAGE_SIZE":25,"DEFAULT_SCHEMA_CLASS":"drf_spectacular.openapi.AutoSchema","URL_FORMAT_OVERRIDE":None}
SIMPLE_JWT={"ACCESS_TOKEN_LIFETIME":timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES","15"))),"REFRESH_TOKEN_LIFETIME":timedelta(days=int(os.getenv("JWT_REFRESH_DAYS","7"))),"ROTATE_REFRESH_TOKENS":True,"BLACKLIST_AFTER_ROTATION":True,"UPDATE_LAST_LOGIN":True}
SPECTACULAR_SETTINGS={"TITLE":"Smart Construction API","DESCRIPTION":"Construction operations and access-controlled company APIs.","VERSION":"1.0.0","SERVE_INCLUDE_SCHEMA":False}
CORS_ALLOWED_ORIGINS=[x.strip() for x in os.getenv("DJANGO_CORS_ALLOWED_ORIGINS","http://localhost:5500,http://127.0.0.1:5500,https://joyeuxe-25.github.io").split(",") if x.strip()]
CORS_ALLOW_CREDENTIALS=True
CSRF_TRUSTED_ORIGINS=[x.strip() for x in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS",",".join(CORS_ALLOWED_ORIGINS)).split(",") if x.strip()]
if ON_VERCEL:
    SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO","https")
EMAIL_BACKEND=os.getenv("EMAIL_BACKEND","django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL=os.getenv("DEFAULT_FROM_EMAIL","noreply@localhost")
EMAIL_HOST=os.getenv("EMAIL_HOST","")
EMAIL_PORT=int(os.getenv("EMAIL_PORT","587"))
EMAIL_USE_TLS=env_bool("EMAIL_USE_TLS",True)
EMAIL_USE_SSL=env_bool("EMAIL_USE_SSL",False)
EMAIL_HOST_USER=os.getenv("EMAIL_HOST_USER","")
EMAIL_HOST_PASSWORD=os.getenv("EMAIL_HOST_PASSWORD","")
COMPANY_INVITATION_EXPIRY_DAYS=int(os.getenv("COMPANY_INVITATION_EXPIRY_DAYS","7"))
INVITATION_ACCEPT_URL=os.getenv("INVITATION_ACCEPT_URL","")
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS="DENY"
SESSION_COOKIE_HTTPONLY=True
CSRF_COOKIE_HTTPONLY=True
if not DEBUG:
    SECURE_SSL_REDIRECT=True
    SECURE_HSTS_SECONDS=31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS=True
    SECURE_HSTS_PRELOAD=True
    SESSION_COOKIE_SECURE=True
    CSRF_COOKIE_SECURE=True
    SECURE_REFERRER_POLICY="same-origin"
