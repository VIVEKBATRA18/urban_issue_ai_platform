import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Dict

from app.utils.constants import ADMIN_TOKEN_EXPIRY_MINUTES, ADMIN_TOKEN_SECRET


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_admin_token(email: str) -> str:
    payload = {
        "email": email,
        "exp": int((datetime.now(timezone.utc) + timedelta(minutes=ADMIN_TOKEN_EXPIRY_MINUTES)).timestamp()),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = _b64_encode(payload_bytes)
    signature = hmac.new(
        ADMIN_TOKEN_SECRET.encode("utf-8"),
        payload_b64.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload_b64}.{signature}"


def verify_admin_token(token: str) -> Dict[str, object]:
    try:
        payload_b64, signature = token.split(".", 1)
        expected = hmac.new(
            ADMIN_TOKEN_SECRET.encode("utf-8"),
            payload_b64.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return {"valid": False, "reason": "Invalid signature"}

        payload = json.loads(_b64_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(datetime.now(timezone.utc).timestamp()):
            return {"valid": False, "reason": "Token expired"}
        return {"valid": True, "email": payload.get("email")}
    except Exception:
        return {"valid": False, "reason": "Malformed token"}
