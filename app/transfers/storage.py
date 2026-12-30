"""Server-side file encryption, storage, and download grants."""
import hashlib
import hmac
import os
import secrets
from pathlib import Path
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from werkzeug.utils import secure_filename

from app.crypto.token_digests import token_digest
from app.settings import settings
from app.infrastructure.postgres import db_manager
from app.transfers.file_types import FileTypeValidator


class TransferError(ValueError):
    """A transfer failed validation or exceeded a configured limit."""


def matches_invitation(metadata, invitation):
    if not isinstance(invitation, str) or not 0 < len(invitation) <= 256:
        return False
    expected = metadata.get("invite_token_hash")
    if expected:
        return hmac.compare_digest(expected, token_digest(invitation))
    legacy = metadata.get("key_share")
    return bool(legacy and hmac.compare_digest(token_digest(legacy), token_digest(invitation)))


class FileEncryptionService:
    ENCRYPTED_FILES_DIR = Path(settings.ENCRYPTED_FILES_DIR).resolve()

    @classmethod
    def storage_path(cls, stored_path):
        root = cls.ENCRYPTED_FILES_DIR
        path = Path(stored_path.replace("\\", "/"))
        if path.parts and path.parts[0] in {root.name, "encrypted_messages"}:
            path = Path(*path.parts[1:])
        if path.is_absolute() or ".." in path.parts:
            raise TransferError("Invalid storage path")
        resolved = (root / path).resolve()
        if resolved == root or not resolved.is_relative_to(root):
            raise TransferError("Invalid storage path")
        return resolved

    @staticmethod
    def wrapping_cipher(key_id=None):
        if key_id is None or key_id == settings.MASTER_KEY_ID:
            value = settings.MASTER_KEY
        else:
            value = settings.PREVIOUS_MASTER_KEYS.get(key_id)
        if not value:
            raise TransferError("File wrapping key is unavailable")
        return AESGCM(bytes.fromhex(value))

    @classmethod
    def store_files(cls, cursor, session_id, sender_id, files, paths, max_downloads=-1):
        if not files:
            return []
        # Serialize accounting across workers until the file rows have committed.
        cursor.execute("SELECT pg_advisory_xact_lock(749220516)")
        cursor.execute(
            """SELECT COUNT(*) AS count FROM encrypted_files
               WHERE session_id = %s AND NOT is_deleted""", (session_id,)
        )
        if cursor.fetchone()["count"] + len(files) > settings.MAX_FILES_PER_SESSION:
            raise TransferError("Too many files for this session")
        cursor.execute(
            """SELECT (SELECT COALESCE(SUM(encrypted_size_bytes), 0)
                       FROM encrypted_files WHERE NOT is_deleted) +
                      (SELECT COALESCE(SUM(size_bytes), 0) FROM transfer_storage_deletions) AS total"""
        )
        if cursor.fetchone()["total"] + sum(len(file["content"]) for file in files) > settings.MAX_TOTAL_STORAGE_MB * 1024**2:
            raise TransferError("File storage quota exceeded")

        cipher = cls.wrapping_cipher()
        result = []
        for file in files:
            name = secure_filename(file["name"])
            content = file["content"]
            if not name or len(name) > 500 or not content:
                raise TransferError("Invalid filename or empty file")
            valid, _ = FileTypeValidator.validate_file_content(name, content)
            if not valid:
                raise TransferError("File content does not match its extension")
            file_id = uuid4()
            path = cls.storage_path(f"{file_id}.enc")
            key = AESGCM.generate_key(bit_length=256)
            nonce = os.urandom(12)
            wrap_nonce = os.urandom(12)
            ciphertext = AESGCM(key).encrypt(nonce, content, file_id.bytes)
            envelope = wrap_nonce + cipher.encrypt(wrap_nonce, key, file_id.bytes)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                paths.append(path)
                output.write(ciphertext[:-16])
            cursor.execute(
                """INSERT INTO encrypted_files
                   (id, session_id, file_path, original_filename, file_size_bytes,
                    encrypted_size_bytes, nonce, tag, uploaded_by, content_type,
                    checksum_sha256, max_downloads, wrapped_key, wrapping_key_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    str(file_id), session_id, path.name, name, len(content), len(ciphertext) - 16,
                    nonce, ciphertext[-16:], sender_id,
                    FileTypeValidator.detect_content_type(name, content),
                    hashlib.sha256(content).hexdigest(), max_downloads, envelope,
                    settings.MASTER_KEY_ID,
                ),
            )
            result.append({"file_id": str(file_id), "filename": name, "size": len(content)})
        return result

    @staticmethod
    def _eligible_file(cursor, session_id, file_id, receiver_id):
        cursor.execute(
            """SELECT f.*, s.metadata
               FROM sessions s JOIN encrypted_files f ON f.session_id = s.session_id
               WHERE s.session_id = %s AND f.id = %s AND s.receiver_id = %s
                 AND (s.approach = 'oob' OR (%s AND s.approach = 'server')) AND s.status = 'ACTIVE'
                 AND s.expires_at > NOW() AND s.transfer_revoked_at IS NULL
                 AND NOT f.is_deleted
                 AND (f.max_downloads = -1 OR f.download_count < f.max_downloads)
               FOR UPDATE OF s, f""",
            (session_id, file_id, receiver_id, settings.APP_ENV not in {"staging", "production"}),
        )
        return cursor.fetchone()

    @classmethod
    def issue_grant(cls, session_id, file_id, receiver_id, invitation):
        with db_manager.get_cursor() as cursor:
            file = cls._eligible_file(cursor, session_id, file_id, receiver_id)
            if not file or not matches_invitation(file["metadata"] or {}, invitation):
                return None
            grant = secrets.token_urlsafe(32)
            cursor.execute(
                """INSERT INTO file_download_grants (token_hash, file_id, user_id, expires_at)
                   VALUES (%s, %s, %s, NOW() + INTERVAL '2 minutes')
                   ON CONFLICT (file_id, user_id) DO UPDATE
                   SET token_hash = EXCLUDED.token_hash, expires_at = EXCLUDED.expires_at""",
                (token_digest(grant), file_id, receiver_id),
            )
            return grant

    @classmethod
    def redeem_grant(cls, session_id, file_id, receiver_id, grant):
        with db_manager.get_cursor() as cursor:
            file = cls._eligible_file(cursor, session_id, file_id, receiver_id)
            if not file:
                return None
            cursor.execute(
                """DELETE FROM file_download_grants
                   WHERE token_hash = %s AND file_id = %s AND user_id = %s
                     AND expires_at > NOW() RETURNING file_id""",
                (token_digest(grant), file_id, receiver_id),
            )
            if not cursor.fetchone():
                return None

            aad = UUID(file_id).bytes
            if file["wrapped_key"]:
                envelope = bytes(file['wrapped_key'])
                cipher = cls.wrapping_cipher(file['wrapping_key_id'])
                key = cipher.decrypt(envelope[:12], envelope[12:], aad)
                if not file['bind_content_to_file']:
                    aad = None
            else:
                legacy_key = (file["metadata"] or {}).get("temp_encryption_key")
                if not legacy_key:
                    raise TransferError("Legacy file requires migration")
                key = bytes.fromhex(legacy_key)
                aad = None
            ciphertext = cls.storage_path(file["file_path"]).read_bytes()
            plaintext = AESGCM(key).decrypt(bytes(file["nonce"]), ciphertext + bytes(file["tag"]), aad)
            cursor.execute(
                """UPDATE encrypted_files SET download_count = download_count + 1,
                       last_downloaded_at = NOW(), last_downloaded_by = %s WHERE id = %s""",
                (receiver_id, file_id),
            )
            return plaintext, file["original_filename"]
