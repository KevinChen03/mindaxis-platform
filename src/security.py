import base64
import hashlib
import hmac
import os
import re
import secrets
import tempfile
import time
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
    load_dotenv(Path(__file__).with_name(".env"))
except Exception:
    pass


PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 260_000
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_session_secret_key() -> str:
    configured_secret = os.getenv("SESSION_SECRET_KEY") or os.getenv("SECRET_KEY")
    if configured_secret:
        return configured_secret
    if os.getenv("APP_ENV", "").lower() in {"production", "prod"}:
        raise RuntimeError("Configure SESSION_SECRET_KEY for production.")

    secret_file = Path(__file__).with_name(".session_secret")
    try:
        if not secret_file.exists():
            # Publish a complete private file even if several workers start together.
            with tempfile.NamedTemporaryFile(dir=secret_file.parent, prefix=".session_secret.",
                                             delete=False) as tmp:
                tmp_path = Path(tmp.name)
                tmp.write(secrets.token_urlsafe(48).encode("ascii"))
            try:
                os.link(tmp_path, secret_file)
            except FileExistsError:
                pass
            finally:
                tmp_path.unlink()
        secret = secret_file.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError("Cannot initialize the session key. Set SESSION_SECRET_KEY.") from exc
    if not secret:
        raise RuntimeError("Empty session key. Set SESSION_SECRET_KEY.")
    return secret


SESSION_SECRET_KEY = get_session_secret_key()


def normalize_account_email(account_email: str) -> str:
    return account_email.strip().lower()


def is_valid_account_email(account_email: str) -> bool:
    return bool(EMAIL_PATTERN.match(normalize_account_email(account_email)))


def hash_password(password: str) -> str:
    salt = secrets.token_urlsafe(24)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    )
    encoded_digest = base64.b64encode(digest).decode("ascii")
    return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt}${encoded_digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False

    parts = stored_hash.split("$")
    if len(parts) == 4 and parts[0] == PASSWORD_ALGORITHM:
        _, iterations, salt, expected_digest = parts
        try:
            iteration_count = int(iterations)
        except ValueError:
            return False

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iteration_count,
        )
        encoded_digest = base64.b64encode(digest).decode("ascii")
        return hmac.compare_digest(encoded_digest, expected_digest)

    legacy_digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy_digest, stored_hash)


def password_needs_upgrade(stored_hash: str) -> bool:
    return not stored_hash.startswith(f"{PASSWORD_ALGORITHM}$")


def create_launch_token(subject_id: int, purpose: str, nonce: str = "") -> str:
    issued_at = str(int(time.time()))
    payload = f"{purpose}:{subject_id}:{issued_at}:{nonce}" if nonce else f"{purpose}:{subject_id}:{issued_at}"
    signature = hmac.new(
        SESSION_SECRET_KEY.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
    return f"{issued_at}.{nonce}.{encoded_signature}" if nonce else f"{issued_at}.{encoded_signature}"


def verify_launch_token(
    token: str,
    subject_id: int,
    purpose: str,
    ttl_seconds: int = 3600,
) -> bool:
    if not token or "." not in token:
        return False

    parts = token.split(".")
    if len(parts) == 2:
        issued_at, provided_signature = parts
        nonce = ""
    elif len(parts) == 3:
        issued_at, nonce, provided_signature = parts
    else:
        return False
    try:
        issued_at_int = int(issued_at)
    except ValueError:
        return False

    now = int(time.time())
    if issued_at_int > now or now - issued_at_int > ttl_seconds:
        return False

    payload = f"{purpose}:{subject_id}:{issued_at}:{nonce}" if nonce else f"{purpose}:{subject_id}:{issued_at}"
    expected_signature = hmac.new(
        SESSION_SECRET_KEY.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    expected_encoded = base64.urlsafe_b64encode(expected_signature).decode("ascii").rstrip("=")
    return hmac.compare_digest(expected_encoded, provided_signature)
