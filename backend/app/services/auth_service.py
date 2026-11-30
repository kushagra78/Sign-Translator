"""
Authentication and authorization utilities: password hashing and HS256 JWT tokens.
"""

import base64
import hashlib
import hmac
import json
import time
from functools import wraps
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.models.database import get_db_connection


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Werkzeug's salted PBKDF2/scrypt."""
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return check_password_hash(password_hash, password)


def create_access_token(
    user_id: int,
    email: str,
    role: str,
    secret_key: str,
    expiry_hours: int = 24,
) -> str:
    """Generate a signed HS256 JWT token."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + expiry_hours * 3600,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_access_token(token: str, secret_key: str) -> dict | None:
    """Verify signature and expiration of an HS256 JWT token."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            secret_key.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    return None


def get_optional_user() -> dict | None:
    """Return authenticated user row dict if a valid Bearer token is present, else None."""
    token = _extract_bearer_token()
    if not token:
        return None
    payload = decode_access_token(token, current_app.config["SECRET_KEY"])
    if not payload or "sub" not in payload:
        return None
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute(
            """
            SELECT id, full_name, email, role, bio, preferred_language, avatar_color, created_at, updated_at
            FROM users WHERE id = ?
            """,
            (payload["sub"],),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def token_required(fn):
    """Decorator requiring a valid Bearer JWT token and existing user record."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_optional_user()
        if not user:
            return jsonify({"error": "Authentication required or token expired."}), 401
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    """Decorator requiring an authenticated user with role == 'admin'."""

    @wraps(fn)
    @token_required
    def wrapper(*args, **kwargs):
        if g.current_user.get("role") != "admin":
            return jsonify({"error": "Administrator privileges required."}), 403
        return fn(*args, **kwargs)

    return wrapper
