"""Signed tokens that carry who you are, your role and when it expires."""
import base64
import hashlib
import hmac
import time
from dataclasses import dataclass

CUSTOMER, CATEGORY_MANAGER, MARKETING_LEAD, POLICY_EDITOR = "customer", "category_manager", "marketing_lead", "policy_editor"
LIFETIME = 8 * 3600


@dataclass(frozen=True)
class Identity:
    role: str
    id: str


def make_token(identity: Identity, secret: str, now: float | None = None) -> str:
    return _sign(f"{identity.role}:{identity.id}:{int(now or time.time()) + LIFETIME}", secret)


def verify_token(token: str, secret: str, now: float | None = None) -> Identity | None:
    """Returns who is calling, or None if the token was changed or is too old."""
    claims = token.partition(".")[0]
    if not hmac.compare_digest(token.encode(), _sign(claims, secret).encode()):
        return None
    role, name, expires = claims.split(":")
    return Identity(role, name) if int(expires) > (now or time.time()) else None


def _sign(claims: str, secret: str) -> str:
    signature = hmac.new(secret.encode(), claims.encode(), hashlib.sha256).digest()
    return f"{claims}.{base64.urlsafe_b64encode(signature).decode()}"
