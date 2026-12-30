"""Wrap legacy file keys and rotate file and note envelopes in bounded batches."""
import argparse
import os
from uuid import UUID

from psycopg2 import sql

from app.settings import settings
from app.database.postgres import db_manager
from app.crypto.token_digests import token_digest
from app.transfers.encrypted_files import FileEncryptionService
from app.transfers.notes import decrypt_note, encrypt_note


def rewrap_batch(batch_size):
    cipher = FileEncryptionService.wrapping_cipher()
    with db_manager.get_cursor() as cursor:
        cursor.execute(
            """SELECT f.id, f.wrapped_key, f.wrapping_key_id, s.metadata
               FROM encrypted_files f JOIN sessions s ON s.session_id = f.session_id
               WHERE NOT f.is_deleted AND (
                   (f.wrapped_key IS NULL AND s.metadata ? 'temp_encryption_key')
                   OR (f.wrapped_key IS NOT NULL AND f.wrapping_key_id <> %s)
               )
               ORDER BY f.id LIMIT %s FOR UPDATE OF s, f""",
            (settings.MASTER_KEY_ID, batch_size),
        )
        files = cursor.fetchall()
        for file in files:
            aad = UUID(str(file["id"])).bytes
            wrapped = file["wrapped_key"]
            if wrapped:
                wrapped = bytes(wrapped)
                previous = FileEncryptionService.wrapping_cipher(file["wrapping_key_id"])
                key = previous.decrypt(wrapped[:12], wrapped[12:], aad)
            else:
                key = bytes.fromhex(file["metadata"]["temp_encryption_key"])
                if len(key) != 32:
                    raise ValueError("Invalid legacy file key length")
            nonce = os.urandom(12)
            cursor.execute(
                """UPDATE encrypted_files SET wrapped_key = %s, wrapping_key_id = %s,
                       bind_content_to_file = CASE WHEN wrapped_key IS NULL THEN FALSE ELSE bind_content_to_file END
                   WHERE id = %s""",
                (nonce + cipher.encrypt(nonce, key, aad), settings.MASTER_KEY_ID, file["id"]),
            )
        return len(files)


def scrub_legacy_metadata():
    with db_manager.get_cursor() as cursor:
        cursor.execute(
            """UPDATE sessions s SET metadata = s.metadata - 'temp_encryption_key'
               WHERE s.metadata ? 'temp_encryption_key' AND NOT EXISTS (
                   SELECT 1 FROM encrypted_files f
                   WHERE f.session_id = s.session_id AND NOT f.is_deleted AND f.wrapped_key IS NULL
               )"""
        )
        cursor.execute(
            """SELECT session_id, metadata->>'key_share' AS invite FROM sessions
               WHERE approach = 'oob' AND metadata ? 'key_share' FOR UPDATE"""
        )
        for row in cursor.fetchall():
            cursor.execute(
                """UPDATE sessions SET metadata = (metadata - 'key_share') ||
                       jsonb_build_object('invite_token_hash', %s::text) WHERE session_id = %s""",
                (token_digest(row["invite"]), row["session_id"]),
            )


def rotate_note_batch(table, primary_key, batch_size):
    identifiers = (sql.Identifier(table), sql.Identifier(primary_key))
    current_key = settings.MASTER_KEY_ID
    with db_manager.get_cursor() as cursor:
        cursor.execute(sql.SQL(
            """SELECT {1} AS row_id, session_id, note_ciphertext, note_key_id FROM {0}
               WHERE note_key_id <> %s ORDER BY {1} LIMIT %s FOR UPDATE"""
        ).format(*identifiers), (current_key, batch_size))
        notes = cursor.fetchall()
        for row in notes:
            session_id = row["session_id"]
            note = decrypt_note(session_id, row["note_ciphertext"], row["note_key_id"])
            cursor.execute(sql.SQL(
                "UPDATE {0} SET note_ciphertext = %s, note_key_id = %s WHERE {1} = %s"
            ).format(*identifiers), (encrypt_note(session_id, note, current_key), current_key, row["row_id"]))
        return len(notes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 1000:
        parser.error("batch size must be between 1 and 1000")
    if "DB_URL" not in settings.model_fields_set:
        parser.error("Set DB_URL explicitly before rewrapping keys")
    db_manager.init_pool(settings.DB_URL, 1, 2)
    try:
        count = 0
        while processed := rewrap_batch(args.batch_size):
            count += processed
        scrub_legacy_metadata()
        note_count = 0
        for table, primary_key in (("sessions", "session_id"), ("deleted_sessions_archive", "archive_id")):
            while processed := rotate_note_batch(table, primary_key, args.batch_size):
                note_count += processed
        print(f"File envelopes updated: {count}")
        print(f"Transfer notes updated: {note_count}")
    finally:
        db_manager.close_pool()


if __name__ == "__main__":
    main()
