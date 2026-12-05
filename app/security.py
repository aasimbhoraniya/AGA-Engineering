"""Security utilities: escaping, magic-byte upload checks, rate limiting, CSV sanitization."""

import hashlib
import html
import re
import threading
import time
import uuid
from collections import defaultdict, deque
from typing import Dict, Optional, Tuple

from .config import settings

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SKU_RE = re.compile(r"^[A-Za-z0-9._/\-]{1,64}$")

ALLOWED_IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_DOC_TYPES = {".pdf"}
ALLOWED_MODEL_TYPES = {".glb"}
ALLOWED_VISITOR_ATTACHMENT_TYPES = {".pdf", ".jpg", ".jpeg", ".png", ".dxf", ".step", ".stp", ".dwg"}


def h(value: object) -> str:
    """HTML-escape any dynamic string safely."""
    return html.escape("" if value is None else str(value), quote=True)


def clean_text(value: Optional[str], max_len: int = 500) -> str:
    if not value:
        return ""
    cleaned = _CONTROL_CHARS_RE.sub("", value).strip()
    return cleaned[:max_len]


def is_valid_email(email: str) -> bool:
    return bool(email and len(email) <= 254 and _EMAIL_RE.match(email))


def is_valid_slug(slug: str) -> bool:
    return bool(slug and len(slug) <= 120 and _SLUG_RE.match(slug))


def is_valid_sku(sku: str) -> bool:
    return bool(sku and _SKU_RE.match(sku))


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s or "item"


def hash_ip(ip: str) -> str:
    payload = f"{settings.IP_HASH_SALT}:{ip}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class SlidingRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self) -> None:
        self._buckets: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: int) -> Tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(q[0] + window_seconds - now))
                return False, retry_after
            q.append(now)
            return True, 0


rate_limiter = SlidingRateLimiter()


def detect_magic_mime(data: bytes, ext: str) -> Optional[str]:
    """Verify file signatures (magic bytes) against allowed extension."""
    ext = ext.lower()
    if len(data) < 4:
        return None
    if ext in {".jpg", ".jpeg"} and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if ext == ".png" and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if ext == ".webp" and len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if ext == ".pdf" and data[:5] == b"%PDF-":
        return "application/pdf"
    if ext == ".glb" and len(data) >= 12 and data[:4] == b"glTF":
        version = int.from_bytes(data[4:8], "little")
        if version == 2:
            return "model/gltf-binary"
    if ext == ".step" or ext == ".stp":
        if b"ISO-10303-21" in data[:256]:
            return "application/step"
    if ext == ".dxf":
        if b"SECTION" in data[:256] or b"0\n" in data[:64] or b"0\r\n" in data[:64]:
            return "application/dxf"
    if ext == ".dwg" and data[:2] == b"AC":
        return "application/acad"
    return None


def safe_storage_name(ext: str) -> str:
    clean_ext = re.sub(r"[^a-z0-9.]", "", ext.lower())
    return f"{uuid.uuid4().hex}{clean_ext}"


def sanitize_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @, tab, CR)."""
    raw = "" if value is None else str(value)
    raw = raw.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    if raw and raw[0] in ("=", "+", "-", "@", "\t"):
        raw = "'" + raw
    return '"' + raw.replace('"', '""') + '"'


def check_honeypot_and_timing(honeypot_value: str, form_rendered_at_ms: Optional[str]) -> Optional[str]:
    if honeypot_value and honeypot_value.strip():
        return "Submission rejected by anti-spam filter."
    if form_rendered_at_ms:
        try:
            rendered = int(form_rendered_at_ms)
            elapsed_ms = int(time.time() * 1000) - rendered
            if 0 <= elapsed_ms < 1200:
                return "Please take a moment to review your details before submitting."
        except ValueError:
            pass
    return None


def security_headers(is_html: bool = True) -> Dict[str, str]:
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    }
    if is_html:
        headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-src 'self' https://www.google.com https://maps.google.com; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
    return headers
