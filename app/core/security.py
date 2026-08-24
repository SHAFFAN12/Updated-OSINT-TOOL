"""
Security utilities: JWT tokens, password hashing, input sanitization,
and the SecurityHeadersMiddleware injected into the FastAPI app.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import time
from typing import Any, Dict, Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


def _jwt_secret() -> bytes:
    return os.getenv("JWT_SECRET", "osint-jwt-secret-change-in-production").encode("utf-8")


def _salt() -> bytes:
    return os.getenv("SALT", "osint_salt_change_in_production").encode("utf-8")


def sanitize_input(text: str) -> str:
    if not isinstance(text, str):
        return text
    clean = re.sub(r"<script.*?>.*?</script>", "", text, flags=re.DOTALL | re.IGNORECASE)
    clean = re.sub(r"<[^>]+>", "", clean)
    return clean.strip()


def hash_password(password: str) -> str:
    return hmac.new(_salt(), password.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_password(plain: str, hashed: str) -> bool:
    return hmac.compare_digest(hash_password(plain), hashed)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (4 - len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_jwt_token(payload: Dict[str, Any], expire_seconds: int = 43200) -> str:
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = payload.copy()
    body["exp"] = int(time.time()) + expire_seconds
    payload_enc = _b64url_encode(json.dumps(body).encode())
    sig_input = f"{header}.{payload_enc}".encode()
    sig = _b64url_encode(hmac.new(_jwt_secret(), sig_input, hashlib.sha256).digest())
    return f"{header}.{payload_enc}.{sig}"


def verify_jwt_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        header, payload_enc, sig = token.split(".")
        sig_input = f"{header}.{payload_enc}".encode()
        expected = _b64url_encode(hmac.new(_jwt_secret(), sig_input, hashlib.sha256).digest())
        if not hmac.compare_digest(expected, sig):
            return None
        data = json.loads(_b64url_decode(payload_enc).decode())
        if data.get("exp", 0) < time.time():
            return None
        return data
    except Exception:
        return None


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; object-src 'none';"
        )
        return response
