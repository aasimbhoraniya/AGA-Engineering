"""Authentication, scrypt password hashing, signed sessions, CSRF, and RBAC matrix."""

import hashlib
import hmac
import secrets
import time
from typing import Any, Dict, Optional, Set

from .config import settings

ROLES_ORDER = ["VIEWER", "SALES", "EDITOR", "ADMIN", "SUPER_ADMIN"]

ROLE_CAPABILITIES: Dict[str, Set[str]] = {
    "VIEWER": {"admin.view", "products.view", "resources.view"},
    "SALES": {
        "admin.view",
        "products.view",
        "resources.view",
        "enquiries.view",
        "enquiries.manage",
        "enquiries.export",
    },
    "EDITOR": {
        "admin.view",
        "products.view",
        "products.edit",
        "categories.edit",
        "media.upload",
        "resources.view",
        "resources.edit",
        "content.edit",
    },
    "ADMIN": {
        "admin.view",
        "products.view",
        "products.edit",
        "categories.edit",
        "media.upload",
        "resources.view",
        "resources.edit",
        "content.edit",
        "enquiries.view",
        "enquiries.manage",
        "enquiries.export",
        "enquiries.delete",
        "settings.edit",
        "audit.view",
    },
    "SUPER_ADMIN": {
        "admin.view",
        "products.view",
        "products.edit",
        "categories.edit",
        "media.upload",
        "resources.view",
        "resources.edit",
        "content.edit",
        "enquiries.view",
        "enquiries.manage",
        "enquiries.export",
        "enquiries.delete",
        "settings.edit",
        "audit.view",
        "users.manage",
        "products.hard_delete",
    },
}


def has_capability(role: str, capability: str) -> bool:
    return capability in ROLE_CAPABILITIES.get(role, set())


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, n_s, r_s, p_s, salt_hex, dk_hex = stored_hash.split("$")
        if algo != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def sign_session_id(raw_token: str) -> str:
    sig = hmac.new(settings.AUTH_SECRET.encode("utf-8"), raw_token.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{raw_token}.{sig}"


def verify_session_cookie(cookie_value: str) -> Optional[str]:
    if not cookie_value or "." not in cookie_value:
        return None
    raw_token, sig = cookie_value.rsplit(".", 1)
    expected = hmac.new(settings.AUTH_SECRET.encode("utf-8"), raw_token.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return raw_token


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def verify_csrf(session: Optional[Dict[str, Any]], submitted_token: str) -> bool:
    if not session or not submitted_token:
        return False
    return hmac.compare_digest(str(session.get("csrf_token", "")), str(submitted_token))


def session_cookie_header(signed_value: str, max_age: int) -> str:
    secure_flag = "; Secure" if settings.is_production else ""
    return f"aga_session={signed_value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{secure_flag}"


def clear_session_cookie_header() -> str:
    secure_flag = "; Secure" if settings.is_production else ""
    return f"aga_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0{secure_flag}"


def now_ts() -> int:
    return int(time.time())
