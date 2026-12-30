"""Run a browser transfer and scan its logs for synthetic secrets.

Pass a new loopback PostgreSQL database via KEYBRIDGE_BROWSER_DB_URL.
The script runs temporary loopback-only HTTP and SMTP processes.
"""
from base64 import b64encode, urlsafe_b64encode
from contextlib import contextmanager
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path
from queue import Queue
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen
from uuid import UUID
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time

from aiosmtpd.controller import Controller
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from playwright.sync_api import sync_playwright
import psycopg2

from scripts.migrate_database import migrate


ROOT = Path(__file__).resolve().parents[2]
FILE_NAME = "fixture.txt"


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Mailbox:
    def __init__(self):
        self.messages = Queue()

    async def handle_DATA(self, server, session, envelope):
        self.messages.put(BytesParser(policy=policy.default).parsebytes(envelope.content))
        return "250 Accepted"

    def code(self, recipient, pattern, *, private_note=None):
        message = self.messages.get(timeout=15)
        assert str(message["To"]) == recipient, "Unexpected fixture mail recipient"
        body = message.get_body(preferencelist=("plain",))
        code = re.search(pattern, body.get_content())
        assert code, "Expected fixture email content was missing"
        assert code[1] not in str(message["Subject"]), "Code appeared in SMTP subject"
        if private_note:
            assert private_note not in str(message["Subject"]), "Transfer note appeared in SMTP subject"
            for part in message.iter_parts():
                assert private_note not in part.get_content(), "Transfer note appeared in SMTP body"
        return code[1]


@contextmanager
def service(command, environment, logfile, cwd=ROOT):
    with logfile.open("wb") as output:
        child = subprocess.Popen(command, cwd=cwd, env=environment,
                                 stdout=output, stderr=subprocess.STDOUT)
        try:
            yield
        finally:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)


def ready(url):
    for _ in range(100):
        try:
            with urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except (OSError, URLError):
            time.sleep(0.2)
    raise RuntimeError("Loopback service did not become ready")


def record_page(context, front_log, page_errors, credentials, grants, transfer_responses):
    page = context.new_page()
    page.on("console", lambda message: front_log.append(message.text))
    page.on("pageerror", lambda error: page_errors.append(str(error)))

    def response_received(response):
        path = urlsplit(response.url).path
        content_type = response.headers.get("content-type", "")
        if path.startswith("/sessions/") and content_type.startswith("application/json"):
            transfer_responses.append(response.text())
        if response.status != 200:
            return
        if path == "/auth/login":
            data = response.json()
            credentials.extend([data["access_token"], data["refresh_token"]])
        if path.endswith("/access"):
            grants.append(response.json()["download_grant"])

    page.on("response", response_received)
    return page


def register(page, web, mailbox, address, password, scan_terms):
    page.goto(f"{web}/register")
    page.locator("#name").fill("Browser Test")
    page.locator("#email").fill(address)
    page.get_by_role("button", name="Continue").click()
    page.locator("#password").fill(password)
    page.locator("#confirmPassword").fill(password)
    page.get_by_role("button", name="Create Account").click()
    page.locator("#otp").wait_for()
    code = mailbox.code(address, r"verification code is:\s*([0-9]{6})")
    scan_terms.append(code)
    page.locator("#otp").fill(code)
    page.get_by_role("button", name="Verify & Complete Registration").click()
    page.wait_for_url("**/dashboard")


def verify_storage(dsn, session_id, file_id, invitation, payload, storage, grant, master_key):
    with psycopg2.connect(dsn) as db, db.cursor() as cursor:
        cursor.execute(
            """SELECT s.metadata, f.file_path, f.wrapped_key, f.download_count, f.nonce, f.tag,
                      o.invitation_envelope, o.delivered_at
               FROM sessions s JOIN encrypted_files f USING (session_id)
               JOIN transfer_email_outbox o USING (session_id)
               WHERE s.session_id = %s""", (session_id,),
        )
        metadata, filepath, wrapped_key, count, nonce, tag, email_envelope, delivered_at = cursor.fetchone()
        assert metadata == {"invite_token_hash": sha256(invitation.encode()).hexdigest()}
        assert wrapped_key and len(wrapped_key) == 60 and count == 1
        assert email_envelope is None and delivered_at is not None
        ciphertext = (storage / filepath).read_bytes()
        assert len(ciphertext) == len(payload) and payload not in ciphertext
        envelope = bytes(wrapped_key)
        associated_data = UUID(file_id).bytes
        file_key = AESGCM(bytes.fromhex(master_key)).decrypt(
            envelope[:12], envelope[12:], associated_data,
        )
        assert AESGCM(file_key).decrypt(bytes(nonce), ciphertext + bytes(tag), associated_data) == payload
        cursor.execute("SELECT 1 FROM file_download_grants WHERE token_hash = %s",
                       (sha256(grant.encode()).hexdigest(),))
        assert cursor.fetchone() is None, "Consumed download grant remained in storage"
        return file_key


def run(dsn):
    browser_logs, page_errors, grants, transfer_responses = [], [], [], []
    sender_tokens, receiver_tokens = [], []
    password = "K!9" + secrets.token_urlsafe(20)
    key = secrets.token_hex(32)
    jwt_secret, session_secret = secrets.token_urlsafe(48), secrets.token_urlsafe(48)
    scan_terms = [password, key, jwt_secret, session_secret]
    sender, receiver = (f"kbtest{secrets.token_hex(6)}@gmail.com" for _ in range(2))
    payload = f"Browser transfer fixture {secrets.token_hex(20)}\n".encode()
    private_note = f"Private transfer note {secrets.token_hex(16)}"
    scan_terms.extend((payload.decode().strip(), private_note))

    migrate(dsn, bootstrap=True)
    migrate(dsn, bootstrap=False)
    with tempfile.TemporaryDirectory(prefix="keybridge-browser-run-") as directory:
        work = Path(directory)
        api_port, web_port, smtp_port = (free_port() for _ in range(3))
        api, web = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{web_port}"
        backend_log, vite_log = work / "backend.log", work / "frontend.log"
        storage = work / "ciphertext"
        environment = os.environ | {
            "ENV": "test", "ENV_FILE": str(work / "unused.env"), "DB_URL": dsn,
            "PORT": str(api_port), "CORS_ORIGINS": web, "FRONTEND_URL": web,
            "RATE_LIMIT_STORAGE_URI": "memory://", "ENABLE_MAINTENANCE": "false",
            "INTERCEPTX_ENABLED": "false", "JWT_SECRET": jwt_secret, "SESSION_SECRET": session_secret,
            "MASTER_KEY": key, "MASTER_KEY_ID": "fixture", "PREVIOUS_MASTER_KEYS": "{}",
            "ENCRYPTED_FILES_DIR": str(storage), "SMTP_HOST": "127.0.0.1",
            "SMTP_PORT": str(smtp_port), "SMTP_USE_TLS": "false", "SMTP_USERNAME": "",
            "SMTP_PASSWORD": "", "SMTP_FROM_EMAIL": "fixture@keybridge.invalid",
            "VITE_API_URL": api, "LOG_LEVEL": "INFO",
        }
        mailbox = Mailbox()
        smtp = Controller(mailbox, hostname="127.0.0.1", port=smtp_port)
        smtp.start()
        try:
            with service([sys.executable, "-B", "-m", "app.main"], environment, backend_log), \
                 service(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                          "--port", str(web_port), "--strictPort"], environment, vite_log, ROOT / "frontend"):
                ready(f"{api}/health")
                ready(web)
                print("Loopback API, Vite, PostgreSQL, and SMTP ready.", flush=True)
                with sync_playwright() as playwright:
                    options = {"headless": True}
                    executable = os.getenv("KEYBRIDGE_BROWSER_EXECUTABLE")
                    if executable:
                        options["executable_path"] = executable
                    browser = playwright.chromium.launch(
                        **options, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
                    )
                    try:
                        sender_context = browser.new_context(accept_downloads=True)
                        receiver_context = browser.new_context(accept_downloads=True)
                        author = record_page(sender_context, browser_logs, page_errors, sender_tokens, grants, transfer_responses)
                        recipient = record_page(receiver_context, browser_logs, page_errors, receiver_tokens, grants, transfer_responses)
                        register(author, web, mailbox, sender, password, scan_terms)
                        register(recipient, web, mailbox, receiver, password, scan_terms)
                        print("Browser registration verified through loopback SMTP.", flush=True)

                        author.get_by_role("link", name="Sessions", exact=True).first.click()
                        author.get_by_role("button", name="New Session").click()
                        author.locator("#receiver_email").fill(receiver)
                        author.locator("#message").fill(private_note)
                        author.locator("#file-upload").set_input_files({
                            "name": FILE_NAME, "mimeType": "text/plain", "buffer": payload,
                        })
                        with author.expect_response(lambda res: res.url == f"{api}/sessions/create") as create:
                            author.get_by_role("button", name="Create Transfer").click()
                        created = create.value
                        assert created.status == 201, f"Create transfer returned {created.status}"
                        response = created.json()
                        assert response["email_sent"] is True
                        session_id = response["session"]["session_id"]
                        file_id = response["session"]["files"][0]["file_id"]
                        invitation = mailbox.code(
                            receiver, r"Invitation code:\s*([A-Za-z0-9_-]+)", private_note=private_note,
                        )
                        scan_terms.append(invitation)
                        assert invitation not in created.text()
                        assert "temp_encryption_key" not in created.text()
                        recipient.get_by_role("link", name="Sessions", exact=True).first.click()
                        recipient.get_by_title("Join this session", exact=True).wait_for()
                        recipient.on("dialog", lambda dialog: dialog.accept(invitation))
                        with recipient.expect_response(lambda res: res.url == f"{api}/sessions/join") as join:
                            recipient.get_by_title("Join this session", exact=True).click()
                        assert join.value.status == 200
                        headers = {"Authorization": "Bearer " + sender_tokens[-2]}
                        denied = author.request.post(f"{api}/sessions/{session_id}/access", headers=headers,
                                                     data={"file_id": file_id, "client_key_half": invitation})
                        assert denied.status == 403, "Sender was able to obtain receiver access"
                        recipient.get_by_role("button", name="Show transfer details").click()
                        recipient.get_by_text(private_note, exact=True).wait_for()
                        with recipient.expect_download() as download:
                            recipient.get_by_role("button", name="Download", exact=True).click()
                        assert download.value.suggested_filename == FILE_NAME
                        assert Path(download.value.path()).read_bytes() == payload
                        assert len(grants) == 1, "Expected one browser download grant"
                        print("Recipient joined and downloaded the expected bytes through the browser.", flush=True)

                        receiver_token = receiver_tokens[-2]
                        headers = {"Authorization": "Bearer " + receiver_token, "X-Download-Grant": grants[0]}
                        reused = recipient.request.get(f"{api}/sessions/{session_id}/download/{file_id}", headers=headers)
                        assert reused.status == 403, "Download grant was accepted twice"
                        assert recipient.evaluate("localStorage.getItem('auth-storage')") is None
                        file_key = verify_storage(
                            dsn, session_id, file_id, invitation, payload, storage, grants[0], key,
                        )
                        file_terms = {file_key.hex(), b64encode(file_key).decode().rstrip("="),
                                      urlsafe_b64encode(file_key).decode().rstrip("=")}
                        assert all(term not in response for term in file_terms for response in transfer_responses)
                        scan_terms.extend(file_terms)
                    finally:
                        browser.close()
        finally:
            smtp.stop()

        logs = backend_log.read_text(encoding="utf-8", errors="replace")
        logs += "\n" + vite_log.read_text(encoding="utf-8", errors="replace")
        logs += "\n" + "\n".join(browser_logs + page_errors)
        for term in scan_terms + sender_tokens + receiver_tokens + grants:
            if len(term) == 6 and term.isdigit():
                assert not re.search(rf"\b{term}\b", logs), "OTP found in logs"
            else:
                assert term not in logs, "Synthetic secret or file content found in logs"
        assert "FILE_DOWNLOADED" in logs and "Session invite email sent successfully" in logs
        assert not page_errors, "Browser emitted an uncaught error"
        print("PostgreSQL, ciphertext, grant reuse, and browser/backend logs verified.")


if __name__ == "__main__":
    url = os.environ.get("KEYBRIDGE_BROWSER_DB_URL", "")
    if urlsplit(url).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Set KEYBRIDGE_BROWSER_DB_URL to a fresh, disposable loopback database.")
    run(url)
