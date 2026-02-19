from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from dataclasses import dataclass


@dataclass
class AuthPayload:
    user_id: str
    role: str


class SecurityManager:
    """Small utility for password hashing and signed token generation."""

    def __init__(self, secret: str | None = None) -> None:
        self.secret = (secret or os.getenv("APP_SECRET") or "dev-secret").encode()

    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str, password_hash: str) -> bool:
        return hmac.compare_digest(self.hash_password(password), password_hash)

    def issue_token(self, user_id: str, role: str) -> str:
        payload = json.dumps({"user_id": user_id, "role": role}, separators=(",", ":")).encode()
        signature = hmac.new(self.secret, payload, hashlib.sha256).hexdigest().encode()
        return base64.urlsafe_b64encode(payload + b"." + signature).decode()

    def parse_token(self, token: str) -> AuthPayload:
        raw = base64.urlsafe_b64decode(token.encode())
        payload, signature = raw.rsplit(b".", 1)
        expected = hmac.new(self.secret, payload, hashlib.sha256).hexdigest().encode()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("invalid token signature")
        data = json.loads(payload.decode())
        return AuthPayload(user_id=data["user_id"], role=data["role"])
