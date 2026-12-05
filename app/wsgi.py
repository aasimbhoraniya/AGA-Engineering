"""Vercel WSGI adapter for the existing HTTP route handlers."""

import io
import threading
from email.message import Message
from http import HTTPStatus
from typing import Any, Callable, Dict, Iterable, List, Tuple

from .config import settings
from .db import db_session, init_db
from .seed import seed_database
from .server import AGAHandler


_ready = False
_initialization_lock = threading.Lock()
_EXPECTED_TABLES = {
    "users",
    "sessions",
    "categories",
    "products",
    "slug_redirects",
    "product_specs",
    "product_options",
    "product_images",
    "product_models",
    "resources",
    "product_resources",
    "industries",
    "enquiries",
    "enquiry_items",
    "enquiry_attachments",
    "enquiry_notes",
    "site_settings",
    "audit_logs",
}


def _ensure_database_ready() -> None:
    global _ready
    if not settings.IS_VERCEL or _ready:
        return
    with _initialization_lock:
        if _ready:
            return
        with db_session() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(74120358)")
            rows = conn.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                """
            ).fetchall()
            existing_tables = {row["table_name"] for row in rows}
            if existing_tables and not _EXPECTED_TABLES.issubset(existing_tables):
                raise RuntimeError(
                    "The connected PostgreSQL database has an incompatible schema; no application data was changed."
                )
            if not existing_tables:
                init_db()
            seed_database()
        _ready = True


class _VercelHandler(AGAHandler):
    def send_response(self, code: int, message: Any = None) -> None:
        self._wsgi_status = code

    def send_header(self, keyword: str, value: str) -> None:
        self._wsgi_headers.append((keyword, value))

    def end_headers(self) -> None:
        pass


def application(
    environ: Dict[str, Any],
    start_response: Callable[[str, List[Tuple[str, str]]], Any],
) -> Iterable[bytes]:
    _ensure_database_ready()
    handler = _VercelHandler.__new__(_VercelHandler)
    handler.command = str(environ.get("REQUEST_METHOD", "GET")).upper()
    path = str(environ.get("PATH_INFO", "/"))
    query = str(environ.get("QUERY_STRING", ""))
    handler.path = f"{path}?{query}" if query else path
    handler.client_address = (str(environ.get("REMOTE_ADDR", "127.0.0.1")), 0)
    handler.headers = Message()
    for key, value in environ.items():
        if key.startswith("HTTP_"):
            header = key[5:].replace("_", "-").title()
            handler.headers[header] = str(value)
    if environ.get("CONTENT_TYPE"):
        handler.headers["Content-Type"] = str(environ["CONTENT_TYPE"])
    if environ.get("CONTENT_LENGTH"):
        handler.headers["Content-Length"] = str(environ["CONTENT_LENGTH"])
    handler.rfile = io.BytesIO(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or "0")))
    handler.wfile = io.BytesIO()
    handler._wsgi_status = 500
    handler._wsgi_headers = []

    if handler.command == "GET":
        handler.do_GET()
    elif handler.command == "HEAD":
        handler.do_HEAD()
    elif handler.command == "POST":
        handler.do_POST()
    else:
        handler._send_bytes(405, b"Method Not Allowed", "text/plain; charset=utf-8", {"Allow": "GET, HEAD, POST"})

    status = HTTPStatus(handler._wsgi_status)
    start_response(f"{status.value} {status.phrase}", handler._wsgi_headers)
    return [handler.wfile.getvalue()]
