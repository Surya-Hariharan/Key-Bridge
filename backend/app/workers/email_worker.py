import time
import smtplib
from email.message import EmailMessage
from redis import Redis
from sqlalchemy.orm import Session
from ..dependencies.redis_client import get_redis
from ..dependencies.database import get_db, SessionLocal
from ..config.settings import settings
from ..storage.models import OOBToken


def send_email(recipient: str, token: str):
    msg = EmailMessage()
    msg["Subject"] = "Your verification token"
    msg["From"] = "no-reply@example.com"
    msg["To"] = recipient
    msg.set_content(f"Use this token to verify: {token}")
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=5) as smtp:
            if settings.SMTP_USER and settings.SMTP_PASS:
                smtp.starttls()
                smtp.login(settings.SMTP_USER, settings.SMTP_PASS)
            smtp.send_message(msg)
    except Exception as e:
        print(f"SMTP error: {e}; fallback print EMAIL -> {recipient}: {token}")


def run_worker():
    redis: Redis = get_redis()
    while True:
        item = redis.brpop("email_queue", timeout=5)
        if item:
            _, token = item
            token_str = token.decode()
            db: Session = SessionLocal()
            try:
                row = db.query(OOBToken).filter(OOBToken.token == token_str).one_or_none()
                if row:
                    send_email(row.recipient_email, token_str)
                else:
                    print(f"Token {token_str} not found; skipping email")
            finally:
                db.close()
        else:
            time.sleep(1)
import time
import smtplib
from email.mime.text import MIMEText
from typing import Optional
from ..dependencies.redis_client import get_redis
from ..dependencies.database import get_db
from ..services.token_service import mark_delivered
from ..config.settings import settings
from ..utils.logger import audit

QUEUE = "email_queue"

def _build_email(recipient_email: str, verification_url: str) -> MIMEText:
    msg = MIMEText(f"Please verify your token: {verification_url}")
    msg["Subject"] = "Secure Token Verification"
    msg["From"] = settings.SMTP_USER or "noreply@example.com"
    msg["To"] = recipient_email
    return msg

def _send_email(msg: MIMEText) -> bool:
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_USER)
            server.send_message(msg)
        return True
    except Exception:
        return False

def run_once(token_id: str, recipient_email: str, compact_jws: Optional[str] = None) -> bool:
    verification_url = f"https://example.com/verify?token_id={token_id}"
    if compact_jws:
        verification_url += f"&jws={compact_jws}"
    msg = _build_email(recipient_email, verification_url)
    if _send_email(msg):
        audit("token_delivered", token_id=token_id, recipient_email=recipient_email, outcome="success")
        for db in get_db():
            mark_delivered(db, token_id)
        return True
    audit("token_delivery_failed", token_id=token_id, recipient_email=recipient_email, outcome="failure")
    return False

def worker_loop(max_retries: int = 3, backoff_base: float = 0.5):
    r = get_redis()
    while True:
        item = r.lpop(QUEUE)
        if not item:
            time.sleep(0.5)
            continue
        # Expect item format: token_id|recipient_email|compact_jws(optional)
        parts = item.split("|")
        token_id = parts[0]
        recipient_email = parts[1] if len(parts) > 1 else ""
        compact_jws = parts[2] if len(parts) > 2 else None
        attempt = 0
        while attempt < max_retries:
            if run_once(token_id, recipient_email, compact_jws):
                break
            attempt += 1
            time.sleep(backoff_base * (2 ** attempt))

if __name__ == "__main__":
    worker_loop()
