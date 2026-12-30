"""Apply Key-Bridge schema changes to the explicitly configured PostgreSQL database."""
import argparse
import os
import re
import sys
from itertools import chain
from pathlib import Path

from dotenv import dotenv_values
import psycopg2
from psycopg2 import sql


SCHEMA = Path(__file__).resolve().parents[1] / "database" / "migrations"
FIRST_UPGRADE = 13
MIGRATION_FILENAME = re.compile(r"([0-9]{4})_[a-z0-9]+(?:_[a-z0-9]+)*\.sql")


def migration_files():
    migrations = {}
    for path in sorted(SCHEMA.glob("*.sql")):
        match = MIGRATION_FILENAME.fullmatch(path.name)
        if not match:
            raise ValueError(f"Invalid migration filename: {path.name}")
        version = int(match[1])
        if version in migrations:
            raise ValueError(f"Duplicate migration version {version:04d}: {migrations[version].name}, {path.name}")
        migrations[version] = path
    if not migrations:
        raise ValueError(f"No SQL migrations found in {SCHEMA}")
    return migrations.items()


def migrate_transfer_notes(cursor):
    for table, primary_key in (("sessions", "session_id"), ("deleted_sessions_archive", "archive_id")):
        identifiers = (sql.Identifier(table), sql.Identifier(primary_key))
        with cursor.connection.cursor(name=f"legacy_notes_{table}") as notes:
            notes.execute(sql.SQL(
                "SELECT {1}, session_id, message FROM {0} WHERE message <> ''"
            ).format(*identifiers))
            first_note = notes.fetchone()
            if first_note is not None:
                # Bootstrap has no legacy notes and therefore needs no master key.
                from app.settings import settings
                from app.transfers.notes import encrypt_note

                key_id = settings.MASTER_KEY_ID
                update = sql.SQL(
                    "UPDATE {0} SET note_ciphertext = %s, note_key_id = %s WHERE {1} = %s"
                ).format(*identifiers)
                for row_id, session_id, message in chain((first_note,), notes):
                    encrypted = encrypt_note(session_id, message, key_id)
                    cursor.execute(update, (encrypted, key_id, row_id))
        cursor.execute(sql.SQL("ALTER TABLE {} DROP COLUMN message").format(identifiers[0]))


def migrate(dsn, bootstrap):
    files = migration_files()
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
        for version, path in files:
            if not bootstrap and version < FIRST_UPGRADE:
                continue
            cursor.execute("SELECT 1 FROM keybridge_schema_versions WHERE version = %s", (version,))
            if cursor.fetchone():
                continue
            cursor.execute(path.read_text(encoding="utf-8-sig"))
            if version == 19:
                migrate_transfer_notes(cursor)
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
    if not __package__:
        sys.path.insert(0, str(SCHEMA.parents[1]))
    sys.exit(main())
