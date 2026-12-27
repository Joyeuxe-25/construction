import os
import shutil
import tempfile
from pathlib import Path
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings")

# Vercel's deployment bundle is immutable. For SQLite smoke-test deployments,
# copy the empty, build-migrated schema to writable instance-local /tmp storage.
# Each serverless instance gets its own database; it is never durable or shared.
if os.getenv("VERCEL")=="1" and not os.getenv("DATABASE_URL") and os.getenv("DB_ENGINE","django.db.backends.sqlite3").endswith("sqlite3"):
    seed_db=Path(__file__).resolve().parent.parent/"vercel.sqlite3"
    runtime_db=Path(tempfile.gettempdir())/"smart-construction-vercel.sqlite3"
    if not runtime_db.exists():
        if not seed_db.is_file():raise RuntimeError("Vercel SQLite schema was not generated. Check the Vercel build step.")
        shutil.copyfile(seed_db,runtime_db)
    os.environ["SQLITE_DB_PATH"]=str(runtime_db)

application=get_wsgi_application()
