"""Apply Key-Bridge schema changes to the explicitly configured PostgreSQL database."""
import argparse
import os
import sys
from pathlib import Path

from dotenv import dotenv_values
import psycopg2


SCHEMA = Path(__file__).resolve().parents[1] / "database" / "migrations"
FIRST_UPGRADE = 13


def migrate(dsn, bootstrap):
    files = sorted(SCHEMA.glob("[0-9][0-9]_*.sql"))
    with psycopg2.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(749220515)")
        cursor.execute("SELECT to_regclass('public.users') IS NOT NULL")
        exists = cursor.fetchone()[0]
        if bootstrap == exists:
            raise ValueError("Bootstrap requires an empty database" if bootstrap
                             else "No existing schema. Use --bootstrap on an empty database")
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS keybridge_schema_versions (
                   version INTEGER PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
               )"""
        )
        for file in files:
            version = int(file.name[:2])
            if not bootstrap and version < FIRST_UPGRADE:
                continue
            cursor.execute("SELECT 1 FROM keybridge_schema_versions WHERE version = %s", (version,))
            if cursor.fetchone():
                continue
            cursor.execute(file.read_text(encoding="utf-8-sig"))
            cursor.execute("INSERT INTO keybridge_schema_versions (version) VALUES (%s)", (version,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", action="store_true", help="Initialize a newly created empty database")
    args = parser.parse_args()
    dsn = os.environ.get("DB_URL") or dotenv_values(os.getenv("ENV_FILE", ".env")).get("DB_URL")
    if not dsn:
        parser.error("Set DB_URL explicitly before applying migrations")
    try:
        migrate(dsn, args.bootstrap)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    except psycopg2.Error as exc:
        parser.exit(1, f"Migration failed and transaction rolled back ({exc.pgcode or 'connection error'})\n")
    print("Schema is up to date.")


if __name__ == "__main__":
    sys.exit(main())
