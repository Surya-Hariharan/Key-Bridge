"""Exercise real API flows against an explicitly selected disposable PostgreSQL database."""
import io
import os
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4


@unittest.skipUnless(os.getenv("KEYBRIDGE_TEST_DB_URL"), "requires disposable PostgreSQL")
class TransfersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.storage = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.storage.cleanup)
        environment = patch.dict(os.environ, {
            "ENV": "test",
            "ENV_FILE": os.path.join(cls.storage.name, "missing.env"),
            "DB_URL": os.environ["KEYBRIDGE_TEST_DB_URL"],
            "ENABLE_MAINTENANCE": "false",
            "RATE_LIMIT_STORAGE_URI": "memory://",
            "MASTER_KEY": "19" * 32,
            "JWT_SECRET": "synthetic-jwt-secret-only-for-offline-tests-01",
            "SESSION_SECRET": "synthetic-session-secret-only-for-offline-tests-02",
            "ENCRYPTED_FILES_DIR": cls.storage.name,
        })
        environment.start()
        cls.addClassCleanup(environment.stop)
        from app.main import app
        from app.database.postgres import db_manager
        cls.client = app.test_client()
        cls.addClassCleanup(db_manager.close_pool)
        cls.db = db_manager

    def register(self):
        email = f"fixture{uuid4().hex[:14]}@gmail.com"
        password = "synthetic-fixture-password"
        with patch("app.notifications.smtp.send_otp_email") as send:
            # The registration route imports the worker into the app factory's scope.
            from app.main import create_app
            client = create_app().test_client()
            result = client.post("/auth/register", json={
                "email": email, "password": password, "role": "ADMIN",
            })
            self.assertEqual(result.status_code, 202, result.get_json())
            code = send.call_args.args[1]
            result = client.post("/auth/verify-otp", json={"email": email, "otp": "invalid"})
            self.assertEqual(result.status_code, 400)
            result = client.post("/auth/verify-otp", json={"email": email, "otp": code})
            self.assertEqual(result.status_code, 200, result.get_json())
            self.assertEqual(result.get_json()["user"]["role"], "NORMAL_USER")
        result = self.client.post("/auth/login", json={"email": email, "password": password})
        self.assertEqual(result.status_code, 200, result.get_json())
        return email, result.get_json()

    @staticmethod
    def auth(tokens):
        return {"Authorization": "Bearer " + tokens["access_token"]}

    def test_admin_reads_reports_and_cannot_delete_last_admin(self):
        import sys
        from scripts.promote_admin import main as promote_admin

        email, normal = self.register()
        summary = "/admin/dashboard/summary"
        self.assertEqual(self.client.get(summary, headers=self.auth(normal)).status_code, 403)
        with patch.object(sys, "argv", ["promote_admin", email]):
            promote_admin()
        self.assertEqual(self.client.get("/auth/me", headers=self.auth(normal)).status_code, 401)
        login = self.client.post("/auth/login", json={
            "email": email, "password": "synthetic-fixture-password",
        })
        self.assertEqual(login.status_code, 200)
        admin = login.get_json()
        self.assertEqual(admin["user"]["role"], "ADMIN")
        headers = self.auth(admin)
        for path in (
            summary, "/admin/users", "/admin/sessions", "/admin/security/insights",
            "/admin/mitm/statistics", "/admin/reports/sessions", "/admin/reports/users",
        ):
            with self.subTest(path=path):
                response = self.client.get(path, headers=headers)
                self.assertEqual(response.status_code, 200)
        report = self.client.get("/admin/reports/users?format=csv", headers=headers)
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.mimetype, "text/csv")
        response = self.client.patch(f"/admin/users/{admin['user']['user_id']}",
                                     headers=headers, json={"is_active": False})
        self.assertEqual(response.status_code, 400)

    def test_production_settings_reject_unsafe_defaults(self):
        from pydantic import ValidationError
        from app.settings import Settings

        good = {
            "ENV": "production",
            "DB_URL": os.environ["KEYBRIDGE_TEST_DB_URL"],
            "RATE_LIMIT_STORAGE_URI": "redis://127.0.0.1:6379/0",
            "JWT_SECRET": "synthetic-signing-secret-for-settings-tests-001",
            "SESSION_SECRET": "synthetic-session-secret-for-settings-tests-002",
            "MASTER_KEY": "a3" * 32,
            "SMTP_USE_TLS": True,
            "FRONTEND_URL": "https://keybridge.example.invalid",
        }
        self.assertEqual(Settings(_env_file=None, **good).APP_ENV, "production")
        for overrides in (
            {"JWT_SECRET": None}, {"SESSION_SECRET": good["JWT_SECRET"]},
            {"MASTER_KEY": "malformed"}, {"RATE_LIMIT_STORAGE_URI": "memory://"},
            {"SMTP_USE_TLS": False}, {"INTERCEPTX_ENABLED": True},
        ):
            with self.subTest(fields=tuple(overrides)), self.assertRaises(ValidationError):
                Settings(_env_file=None, **(good | overrides))

    def test_registration_transfer_and_revocation(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for path in ("/dev/create-verified-user", "/api/users/check-admin"):
            self.assertEqual(self.client.post(path).status_code, 404)
        self.assertEqual(self.client.delete("/admin/purge").status_code, 404)
        _, sender = self.register()
        receiver_email, receiver = self.register()
        _, stranger = self.register()
        self.assertEqual(
            self.client.get("/interceptx/stats", headers=self.auth(stranger)).status_code, 403
        )
        note = "Confidential fixture note — 私用"
        with patch("app.transfers.invitation_outbox.send_session_invite_email", return_value=True) as send:
            result = self.client.post("/sessions/create", headers=self.auth(sender), data={
                "receiver_email": receiver_email, "sender_email": "forged@example.invalid",
                "message": note,
                "files": (io.BytesIO(b"offline transfer fixture"), "fixture.txt"),
            })
            self.assertEqual(result.status_code, 201, result.get_json())
            invitation = send.call_args.kwargs["key_share"]
            self.assertNotEqual(send.call_args.kwargs["sender_email"], "forged@example.invalid")
            self.assertNotIn("message", send.call_args.kwargs)
        info = result.get_json()["session"]
        session_id, file_id = info["session_id"], info["files"][0]["file_id"]
        for path in ("/sessions/my-sessions", f"/sessions/{session_id}/status"):
            listing = self.client.get(path, headers=self.auth(receiver))
            self.assertEqual(listing.status_code, 200, listing.get_json())
            data = listing.get_json()
            if "sessions" in data:
                received = next(item for item in data["sessions"] if item["session_id"] == session_id)
            else:
                received = data["session"]
            self.assertEqual(received["message"], note)
            self.assertNotIn(invitation, listing.get_data(as_text=True))
            self.assertNotIn("temp_encryption_key", listing.get_data(as_text=True))
        with self.db.get_cursor() as cursor:
            cursor.execute("SELECT metadata, note_ciphertext FROM sessions WHERE session_id = %s", (session_id,))
            stored = cursor.fetchone()
            self.assertEqual(set(stored["metadata"]), {"invite_token_hash"})
            self.assertNotIn(note.encode("utf-8"), bytes(stored["note_ciphertext"]))
            cursor.execute("SELECT wrapped_key FROM encrypted_files WHERE id = %s", (file_id,))
            self.assertEqual(len(cursor.fetchone()["wrapped_key"]), 60)

        join = {"session_id": session_id, "key_share": invitation}
        self.assertEqual(self.client.get(
            f"/sessions/{session_id}/status", headers=self.auth(stranger),
        ).status_code, 404)
        self.assertEqual(self.client.post("/sessions/join", json=join, headers=self.auth(stranger)).status_code, 403)
        joined = self.client.post("/sessions/join", json=join, headers=self.auth(receiver))
        self.assertEqual(joined.status_code, 200)
        self.assertEqual(joined.get_json()["session"]["message"], note)

        def access(identity):
            return self.client.post(f"/sessions/{session_id}/access", headers=self.auth(identity),
                                    json={"file_id": file_id, "client_key_half": invitation})

        self.assertEqual(access(stranger).status_code, 403)
        grant = access(receiver)
        self.assertEqual(grant.status_code, 200, grant.get_json())
        self.assertNotIn("Set-Cookie", grant.headers)
        download = f"/sessions/{session_id}/download/{file_id}"
        headers = self.auth(receiver) | {"X-Download-Grant": grant.get_json()["download_grant"]}
        self.assertEqual(self.client.get(download, headers=headers).data, b"offline transfer fixture")
        self.assertEqual(self.client.get(download, headers=headers).status_code, 403)
        next_grant = access(receiver).get_json()["download_grant"]
        self.assertEqual(self.client.post(f"/sessions/{session_id}/revoke-key",
                                         headers=self.auth(sender)).status_code, 200)
        self.assertEqual(self.client.get(download, headers=headers | {"X-Download-Grant": next_grant}).status_code, 403)

    def test_legacy_envelopes_and_key_rotation(self):
        import json
        from hashlib import sha256
        from datetime import datetime, timedelta, timezone
        from pathlib import Path
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from app.settings import settings
        from app.transfers.encrypted_files import FileEncryptionService
        from scripts.rotate_file_keys import rewrap_batch, scrub_legacy_metadata

        _, sender = self.register()
        receiver_mail, receiver = self.register()
        session_id, file_id = str(uuid4()), str(uuid4())
        now = datetime.now(timezone.utc)
        invitation, plaintext = "synthetic-legacy-invitation", b"legacy fixture"
        file_key, nonce = AESGCM.generate_key(bit_length=256), os.urandom(12)
        encrypted = AESGCM(file_key).encrypt(nonce, plaintext, None)
        path = Path(self.storage.name, f"{session_id}_{file_id}.enc")
        path.write_bytes(encrypted[:-16])
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """INSERT INTO sessions (session_id, sender_id, receiver_id, receiver_email, status,
                                          approach, created_at, activated_at, expires_at, metadata)
                   VALUES (%s, %s, %s, %s, 'ACTIVE', 'oob', %s, %s, %s, %s)""",
                (session_id, sender["user"]["user_id"], receiver["user"]["user_id"], receiver_mail,
                 now, now, now + timedelta(hours=1),
                 json.dumps({"temp_encryption_key": file_key.hex(), "key_share": invitation})),
            )
            cursor.execute(
                """INSERT INTO encrypted_files (id, session_id, file_path, original_filename,
                       file_size_bytes, encrypted_size_bytes, nonce, tag, uploaded_by, checksum_sha256)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (file_id, session_id, path.name, "legacy.txt", len(plaintext),
                 len(encrypted) - 16, nonce, encrypted[-16:], sender["user"]["user_id"], sha256(plaintext).hexdigest()),
            )
        while rewrap_batch(10):
            pass
        scrub_legacy_metadata()
        grant = FileEncryptionService.issue_grant(session_id, file_id, receiver["user"]["user_id"], invitation)
        self.assertEqual(FileEncryptionService.redeem_grant(
            session_id, file_id, receiver["user"]["user_id"], grant
        ), (plaintext, "legacy.txt"))

        with patch.multiple(settings, MASTER_KEY="28" * 32, MASTER_KEY_ID="fixture-new",
                            PREVIOUS_MASTER_KEYS={settings.MASTER_KEY_ID: settings.MASTER_KEY}):
            while rewrap_batch(10):
                pass
            with self.db.get_cursor() as cursor:
                cursor.execute("SELECT wrapping_key_id FROM encrypted_files WHERE id = %s", (file_id,))
                self.assertEqual(cursor.fetchone()["wrapping_key_id"], "fixture-new")
            grant = FileEncryptionService.issue_grant(session_id, file_id, receiver["user"]["user_id"], invitation)
            self.assertEqual(FileEncryptionService.redeem_grant(
                session_id, file_id, receiver["user"]["user_id"], grant
            ), (plaintext, "legacy.txt"))
            # Restore the fixture database's original wrapping version for other tests.
            with patch.multiple(settings, MASTER_KEY="19" * 32, MASTER_KEY_ID="v1",
                                PREVIOUS_MASTER_KEYS={"fixture-new": "28" * 32}):
                while rewrap_batch(10):
                    pass

    def test_mail_retry_concurrent_grant_and_cleanup(self):
        from concurrent.futures import ThreadPoolExecutor
        from pathlib import Path
        from app.main import app
        from app.maintenance.cleanup import CleanupService
        from app.transfers.invitation_outbox import retry_invitations

        _, sender = self.register()
        receiver_email, receiver = self.register()
        with patch("app.transfers.invitation_outbox.send_session_invite_email", side_effect=OSError):
            result = self.client.post("/sessions/create", headers=self.auth(sender), data={
                "receiver_email": receiver_email,
                "files": (io.BytesIO(b"concurrency fixture"), "fixture.txt"),
            })
        self.assertEqual(result.status_code, 201, result.get_json())
        self.assertEqual(result.get_json()["delivery_status"], "queued")
        info = result.get_json()["session"]
        session_id, file_id = info["session_id"], info["files"][0]["file_id"]
        with self.db.get_cursor() as cursor:
            cursor.execute(
                "UPDATE transfer_email_outbox SET next_attempt_at = NOW() WHERE session_id = %s",
                (session_id,),
            )
            cursor.execute("SELECT file_path FROM encrypted_files WHERE id = %s", (file_id,))
            path = Path(self.storage.name, cursor.fetchone()["file_path"])
        self.assertTrue(path.is_file())
        with patch("app.transfers.invitation_outbox.send_session_invite_email", return_value=True) as send:
            self.assertGreaterEqual(retry_invitations(), 1)
            invitation = next(call.kwargs["key_share"] for call in send.call_args_list
                              if call.kwargs["session_id"] == session_id)
        self.assertEqual(self.client.post("/sessions/join", headers=self.auth(receiver),
                                         json={"session_id": session_id, "key_share": invitation}).status_code, 200)
        grant = self.client.post(f"/sessions/{session_id}/access", headers=self.auth(receiver),
                                 json={"file_id": file_id, "client_key_half": invitation}).get_json()
        headers = self.auth(receiver) | {"X-Download-Grant": grant["download_grant"]}

        def download(_):
            return app.test_client().get(f"/sessions/{session_id}/download/{file_id}", headers=headers).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(download, range(2))), [200, 403])

        self.assertEqual(
            self.client.delete(f"/sessions/{session_id}/delete", headers=self.auth(sender)).status_code, 200
        )
        self.assertGreaterEqual(CleanupService.cleanup_expired_files()["files_deleted"], 1)
        self.assertFalse(path.exists())
        with self.db.get_cursor() as cursor:
            cursor.execute("SELECT 1 FROM audit_logs WHERE action = %s AND resource_id = %s",
                           ("SESSION_DELETED", session_id))
            self.assertIsNotNone(cursor.fetchone())

    def test_password_reset_revokes_sessions_and_consumes_code(self):
        email, tokens = self.register()
        with patch("app.notifications.smtp.send_password_reset_email") as send:
            response = self.client.post("/auth/password-reset/request", json={"email": email})
            self.assertEqual(response.status_code, 202)
            otp = send.call_args.args[1]
        reset = {"email": email, "otp": otp, "password": "new-synthetic-fixture-password"}
        self.assertEqual(self.client.post("/auth/password-reset/confirm", json=reset).status_code, 204)
        self.assertEqual(self.client.post("/auth/password-reset/confirm", json=reset).status_code, 400)
        self.assertEqual(self.client.get("/auth/me", headers=self.auth(tokens)).status_code, 401)
        for password, expected in (("synthetic-fixture-password", 401), (reset["password"], 200)):
            response = self.client.post("/auth/login", json={"email": email, "password": password})
            self.assertEqual(response.status_code, expected)

    def test_refresh_rotation_reuse_and_logout(self):
        _, tokens = self.register()
        refresh = {"refresh_token": tokens["refresh_token"]}
        result = self.client.post("/auth/refresh", json=refresh)
        self.assertEqual(result.status_code, 200, result.get_json())
        rotated = result.get_json()
        self.assertNotEqual(rotated["refresh_token"], tokens["refresh_token"])
        self.assertEqual(self.client.post("/auth/refresh", json=refresh).status_code, 401)
        self.assertEqual(self.client.get("/auth/me", headers=self.auth(rotated)).status_code, 401)
        _, second = self.register()
        self.assertEqual(self.client.post("/auth/logout", headers=self.auth(second)).status_code, 204)
        self.assertEqual(self.client.get("/auth/me", headers=self.auth(second)).status_code, 401)
