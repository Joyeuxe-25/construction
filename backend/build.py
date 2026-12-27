"""Prepare a clean SQLite schema snapshot for Vercel smoke-test instances."""
import os
from pathlib import Path

from django.core.management import call_command

BASE_DIR = Path(__file__).resolve().parent


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    sqlite_deployment = not os.getenv("DATABASE_URL") and os.getenv("DB_ENGINE", "django.db.backends.sqlite3").endswith("sqlite3")
    if sqlite_deployment:
        # This deliberately creates a schema-only deployment snapshot. The
        # local db.sqlite3 is excluded and is never opened or changed.
        os.environ["SQLITE_DB_PATH"] = str(BASE_DIR / "vercel.sqlite3")
    import django

    django.setup()
    call_command("collectstatic", interactive=False, verbosity=1)
    if sqlite_deployment:
        call_command("migrate", interactive=False, verbosity=1)
    else:
        print("External database configured; SQLite schema snapshot skipped.")


if __name__ == "__main__":
    main()
