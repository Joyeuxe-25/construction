"""Prepare a clean SQLite schema snapshot for Vercel smoke-test instances."""
import os
from pathlib import Path

from django.core.management import call_command

BASE_DIR = Path(__file__).resolve().parent


def main():
    if os.getenv("DATABASE_URL") or not os.getenv("DB_ENGINE", "django.db.backends.sqlite3").endswith("sqlite3"):
        print("External database configured; SQLite schema snapshot skipped.")
        return
    # This deliberately creates a fresh schema-only deployment snapshot. The
    # local db.sqlite3 is excluded from Vercel and is never opened or changed.
    os.environ["SQLITE_DB_PATH"] = str(BASE_DIR / "vercel.sqlite3")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django

    django.setup()
    call_command("migrate", interactive=False, verbosity=1)


if __name__ == "__main__":
    main()
