"""HTTP server, multipart parser, public/admin route handlers, and API endpoints."""

import json
import mimetypes
import os
import re
import sqlite3
import time
from email.parser import BytesParser
from email.policy import default as email_default_policy
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

from .auth import (
    ROLES_ORDER,
    clear_session_cookie_header,
    has_capability,
    hash_password,
    hash_token,
    now_ts,
    session_cookie_header,
    sign_session_id,
    verify_csrf,
    verify_password,
    verify_session_cookie,
)
from .config import settings
from .db import (
    db_session,
    DatabaseIntegrityError,
    get_site_settings,
    init_db,
    log_audit,
    new_id,
    query_products,
    rebuild_product_fts,
    set_site_setting,
)
from .seed import seed_database
from .security import (
    ALLOWED_DOC_TYPES,
    ALLOWED_IMAGE_TYPES,
    ALLOWED_MODEL_TYPES,
    ALLOWED_VISITOR_ATTACHMENT_TYPES,
    check_honeypot_and_timing,
    clean_text,
    detect_magic_mime,
    hash_ip,
    is_valid_email,
    rate_limiter,
    sanitize_csv_cell,
    security_headers,
    slugify,
)
from .storage import read_private_upload, read_public_upload, save_private_upload, save_public_upload
from .views_admin import (
    render_admin_audit,
    render_admin_categories,
    render_admin_content,
    render_admin_dashboard,
    render_admin_enquiries,
    render_admin_enquiry_detail,
    render_admin_login,
    render_admin_product_editor,
    render_admin_products,
    render_admin_resources,
    render_admin_settings,
    render_admin_users,
)
from .views_public import (
    render_404_page,
    render_about_page,
    render_compare_page,
    render_contact_page,
    render_distributors_page,
    render_home_page,
    render_industries_page,
    render_legal_page,
    render_product_detail,
    render_products_directory,
    render_quote_page,
    render_resources_page,
)
from .whatsapp import normalize_whatsapp_number


def _parse_multipart(content_type: str, body: bytes) -> Tuple[Dict[str, List[str]], Dict[str, List[Dict[str, Any]]]]:
    fields: Dict[str, List[str]] = {}
    files: Dict[str, List[Dict[str, Any]]] = {}
    if not content_type:
        return fields, files
    if "application/x-www-form-urlencoded" in content_type:
        parsed = parse_qs(body.decode("utf-8", errors="replace"), keep_blank_values=True)
        return parsed, files
    if "multipart/form-data" not in content_type:
        return fields, files

    raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
    msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
    for part in msg.iter_parts():
        cd = part.get("Content-Disposition", "")
        if "form-data" not in cd:
            continue
        name = part.get_param("name", header="Content-Disposition")
        filename = part.get_param("filename", header="Content-Disposition")
        payload = part.get_payload(decode=True) or b""
        if not name:
            continue
        if filename:
            if len(payload) > 0:
                files.setdefault(name, []).append({"filename": filename, "data": payload})
        else:
            fields.setdefault(name, []).append(payload.decode("utf-8", errors="replace"))
    return fields, files


def _first(fields: Dict[str, List[str]], key: str, default: str = "") -> str:
    vals = fields.get(key)
    return vals[0] if vals else default


class AGAHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy default stderr logging; keep structured clean output
        pass

    def _client_ip(self) -> str:
        return self.client_address[0] if self.client_address else "127.0.0.1"

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        content_type: str,
        extra_headers: Optional[Dict[str, str]] = None,
        is_html: bool = False,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        for k, v in security_headers(is_html=is_html).items():
            self.send_header(k, v)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _send_html(self, status: int, html_str: str, extra_headers: Optional[Dict[str, str]] = None) -> None:
        self._send_bytes(status, html_str.encode("utf-8"), "text/html; charset=utf-8", extra_headers, is_html=True)

    def _send_json(self, status: int, obj: Any) -> None:
        self._send_bytes(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _redirect(self, location: str, status: int = 303, extra_headers: Optional[Dict[str, str]] = None) -> None:
        self.send_response(status)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for k, v in security_headers(is_html=False).items():
            self.send_header(k, v)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()

    def _read_body(self, max_bytes: int = 40 * 1024 * 1024) -> Optional[bytes]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length < 0 or length > max_bytes:
            return None
        return self.rfile.read(length) if length > 0 else b""

    def _get_session(self, conn: sqlite3.Connection) -> Optional[Dict[str, Any]]:
        raw_cookie = self.headers.get("Cookie", "")
        if not raw_cookie:
            return None
        jar = cookies.SimpleCookie()
        jar.load(raw_cookie)
        morsel = jar.get("aga_session")
        if not morsel:
            return None
        raw_token = verify_session_cookie(morsel.value)
        if not raw_token:
            return None
        th = hash_token(raw_token)
        now = now_ts()
        row = conn.execute(
            """
            SELECT s.id AS session_id, s.csrf_token, s.expires_at, s.last_active_at,
                   u.id AS user_id, u.email, u.name, u.role, u.active
            FROM sessions s JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
            """,
            (th,),
        ).fetchone()
        if not row or not row["active"]:
            return None
        idle_limit = settings.SESSION_IDLE_MINUTES * 60
        if row["expires_at"] < now or (now - row["last_active_at"]) > idle_limit:
            conn.execute("DELETE FROM sessions WHERE id = ?", (row["session_id"],))
            return None
        conn.execute("UPDATE sessions SET last_active_at = ? WHERE id = ?", (now, row["session_id"]))
        return {
            "session_id": row["session_id"],
            "csrf_token": row["csrf_token"],
            "user": {"id": row["user_id"], "email": row["email"], "name": row["name"], "role": row["role"]},
        }

    def _serve_static(self, rel_path: str) -> None:
        clean = unquote(rel_path).lstrip("/")
        target = (settings.STATIC_DIR / clean).resolve()
        if not str(target).startswith(str(settings.STATIC_DIR)) or not target.is_file():
            self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
            return
        ext = target.suffix.lower()
        mime_map = {
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".glb": "model/gltf-binary",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".pdf": "application/pdf",
            ".svg": "image/svg+xml",
        }
        mime = mime_map.get(ext) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        data = target.read_bytes()
        if not settings.is_production:
            cache = "no-cache"
        else:
            cache = "public, max-age=3600" if ext in {".css", ".js", ".png", ".jpg", ".glb", ".pdf"} else "no-cache"
        self._send_bytes(200, data, mime, {"Cache-Control": cache})

    def _serve_uploaded_asset(self, conn: Any, path: str) -> None:
        pathname = unquote(path[len("/uploads/"):])
        if not re.fullmatch(r"public/[A-Za-z0-9_-]+\.[A-Za-z0-9]+", pathname):
            self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
            return
        url = f"/uploads/{pathname}"
        row = conn.execute(
            """
            SELECT 1
            FROM product_images i
            JOIN products p ON p.id = i.product_id
            JOIN categories c ON c.id = p.category_id
            WHERE i.url = ? AND p.status = 'PUBLISHED' AND c.status = 'PUBLISHED'
            UNION ALL
            SELECT 1
            FROM product_models m
            JOIN products p ON p.id = m.product_id
            JOIN categories c ON c.id = p.category_id
            WHERE m.glb_url = ? AND p.status = 'PUBLISHED' AND c.status = 'PUBLISHED'
            UNION ALL
            SELECT 1 FROM resources WHERE file_url = ? AND status = 'PUBLISHED'
            LIMIT 1
            """,
            (url, url, url),
        ).fetchone()
        if not row and not self._get_session(conn):
            self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
            return
        if not row:
            row = conn.execute(
                """
                SELECT 1 FROM product_images WHERE url = ?
                UNION ALL SELECT 1 FROM product_models WHERE glb_url = ?
                UNION ALL SELECT 1 FROM resources WHERE file_url = ?
                LIMIT 1
                """,
                (url, url, url),
            ).fetchone()
            if not row:
                self._send_bytes(404, b"Not Found", "text/plain; charset=utf-8")
                return

        data = read_public_upload(pathname)
        if data is None:
            self._send_bytes(404, b"File Missing", "text/plain; charset=utf-8")
            return
        ext = Path(pathname).suffix.lower()
        mime = {
            ".glb": "model/gltf-binary",
            ".pdf": "application/pdf",
        }.get(ext) or mimetypes.guess_type(pathname)[0] or "application/octet-stream"
        cache = "public, max-age=3600" if settings.is_production else "no-cache"
        self._send_bytes(200, data, mime, {"Cache-Control": cache})

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query, keep_blank_values=True)

        if path.startswith("/static/"):
            self._serve_static(path[len("/static/"):])
            return

        with db_session() as conn:
            if path.startswith("/uploads/"):
                self._serve_uploaded_asset(conn, path)
                return

            # Utility & SEO routes
            if path == "/api/health":
                conn.execute("SELECT 1").fetchone()
                self._send_json(200, {"status": "ok", "env": settings.APP_ENV})
                return

            if path == "/robots.txt":
                txt = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\nSitemap: {settings.PUBLIC_SITE_URL}/sitemap.xml\n"
                self._send_bytes(200, txt.encode("utf-8"), "text/plain; charset=utf-8")
                return

            if path == "/sitemap.xml":
                urls = ["/", "/products", "/industries", "/about", "/resources", "/distributors", "/contact"]
                for c in conn.execute("SELECT slug FROM categories WHERE status='PUBLISHED'").fetchall():
                    urls.append(f"/products/{c['slug']}")
                for p in conn.execute("SELECT p.slug, c.slug AS cslug FROM products p JOIN categories c ON c.id=p.category_id WHERE p.status='PUBLISHED' AND c.status='PUBLISHED'").fetchall():
                    urls.append(f"/products/{p['cslug']}/{p['slug']}")
                for i in conn.execute("SELECT slug FROM industries WHERE status='PUBLISHED'").fetchall():
                    urls.append(f"/industries/{i['slug']}")
                items_xml = "".join(f"<url><loc>{settings.PUBLIC_SITE_URL}{u}</loc></url>" for u in urls)
                xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items_xml}</urlset>'
                self._send_bytes(200, xml.encode("utf-8"), "application/xml; charset=utf-8")
                return

            if path == "/api/products/lookup":
                q = (qs.get("q") or [""])[0].strip()
                if len(q) < 2:
                    self._send_json(200, {"categories": [], "products": []})
                    return
                pat = f"%{q.lower()}%"
                cats = [dict(r) for r in conn.execute("SELECT slug, name FROM categories WHERE status='PUBLISHED' AND lower(name) LIKE ? LIMIT 4", (pat,)).fetchall()]
                prods = query_products(conn, q=q, per_page=6)["items"]
                self._send_json(
                    200,
                    {
                        "categories": cats,
                        "products": [{"name": p["name"], "slug": p["slug"], "sku": p.get("sku") or "", "category_slug": p["category_slug"]} for p in prods],
                    },
                )
                return

            # Admin routes
            if path == "/admin/login":
                self._send_html(200, render_admin_login())
                return

            if path.startswith("/admin") or path.startswith("/api/admin"):
                sess = self._get_session(conn)
                if not sess:
                    if path.startswith("/api/"):
                        self._send_json(401, {"error": "Unauthorized"})
                    else:
                        self._redirect("/admin/login")
                    return
                user = sess["user"]
                csrf = sess["csrf_token"]
                role = user["role"]
                flash_s = (qs.get("ok") or [""])[0]
                flash_e = (qs.get("err") or [""])[0]

                if path == "/admin":
                    self._send_html(200, render_admin_dashboard(conn, user, csrf))
                    return
                if path == "/admin/products":
                    if not has_capability(role, "products.view"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_products(conn, user, csrf, (qs.get("q") or [""])[0], (qs.get("status") or [""])[0], flash_s, flash_e))
                    return
                if path == "/admin/products/new":
                    if not has_capability(role, "products.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_product_editor(conn, user, csrf, None, flash_s, flash_e))
                    return
                if path.startswith("/admin/products/"):
                    if not has_capability(role, "products.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    pid = path.split("/")[-1]
                    self._send_html(200, render_admin_product_editor(conn, user, csrf, pid, flash_s, flash_e))
                    return
                if path == "/admin/categories":
                    if not has_capability(role, "categories.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_categories(conn, user, csrf, flash_s, flash_e))
                    return
                if path == "/admin/enquiries":
                    if not has_capability(role, "enquiries.view"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_enquiries(conn, user, csrf, (qs.get("q") or [""])[0], (qs.get("status") or [""])[0], (qs.get("type") or [""])[0]))
                    return
                if path.startswith("/admin/enquiries/"):
                    if not has_capability(role, "enquiries.view"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    eid = path.split("/")[-1]
                    self._send_html(200, render_admin_enquiry_detail(conn, user, csrf, eid, flash_s, flash_e))
                    return
                if path == "/api/admin/enquiries/export":
                    if not has_capability(role, "enquiries.export"):
                        self._send_json(403, {"error": "Forbidden"})
                        return
                    self._handle_export_csv(conn, user, qs)
                    return
                if path.startswith("/api/admin/attachments/"):
                    if not has_capability(role, "enquiries.view"):
                        self._send_json(403, {"error": "Forbidden"})
                        return
                    att_id = path.split("/")[-1]
                    att = conn.execute("SELECT * FROM enquiry_attachments WHERE id=?", (att_id,)).fetchone()
                    if not att:
                        self._send_bytes(404, b"Not Found", "text/plain")
                        return
                    data = read_private_upload(att["storage_key"])
                    if data is None:
                        self._send_bytes(404, b"File Missing", "text/plain")
                        return
                    self._send_bytes(
                        200,
                        data,
                        att["mime_type"],
                        {
                            "Content-Disposition": f'attachment; filename="{clean_text(att["original_name"], 80)}"',
                            "Cache-Control": "private, no-store",
                        },
                    )
                    return
                if path == "/admin/resources":
                    if not has_capability(role, "resources.view"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_resources(conn, user, csrf, flash_s, flash_e))
                    return
                if path == "/admin/content":
                    if not has_capability(role, "content.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_content(conn, user, csrf, flash_s, flash_e))
                    return
                if path == "/admin/settings":
                    if not has_capability(role, "settings.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_settings(conn, user, csrf, flash_s, flash_e))
                    return
                if path == "/admin/users":
                    if not has_capability(role, "users.manage"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_users(conn, user, csrf, flash_s, flash_e))
                    return
                if path == "/admin/audit":
                    if not has_capability(role, "audit.view"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Insufficient permissions.</div>', user, csrf))
                        return
                    self._send_html(200, render_admin_audit(conn, user, csrf))
                    return

            # Public routes
            if path == "/":
                self._send_html(200, render_home_page(conn))
                return
            if path == "/products":
                self._send_html(200, render_products_directory(conn, qs))
                return
            if path.startswith("/products/"):
                parts = path[len("/products/"):].split("/")
                if len(parts) == 1:
                    cat = conn.execute("SELECT slug FROM categories WHERE slug=? AND status='PUBLISHED'", (parts[0],)).fetchone()
                    if cat:
                        self._send_html(200, render_products_directory(conn, qs, category_slug=parts[0]))
                        return
                elif len(parts) == 2:
                    html_out = render_product_detail(conn, parts[0], parts[1])
                    if html_out:
                        self._send_html(200, html_out)
                        return
                    redir = conn.execute("SELECT new_slug, category_slug FROM slug_redirects WHERE old_slug=?", (parts[1],)).fetchone()
                    if redir:
                        self._redirect(f"/products/{redir['category_slug']}/{redir['new_slug']}", status=301)
                        return
                self._send_html(404, render_404_page(conn))
                return
            if path == "/compare":
                self._send_html(200, render_compare_page(conn, (qs.get("slugs") or [""])[0]))
                return
            if path == "/quote":
                self._send_html(200, render_quote_page(conn, (qs.get("ok") or [""])[0], (qs.get("err") or [""])[0]))
                return
            if path == "/industries":
                self._send_html(200, render_industries_page(conn) or render_404_page(conn))
                return
            if path.startswith("/industries/"):
                slug = path.split("/", 2)[2]
                out = render_industries_page(conn, slug)
                self._send_html(200 if out else 404, out or render_404_page(conn))
                return
            if path == "/about":
                self._send_html(200, render_about_page(conn))
                return
            if path == "/resources":
                self._send_html(200, render_resources_page(conn, (qs.get("q") or [""])[0], (qs.get("type") or [""])[0]))
                return
            if path == "/distributors":
                self._send_html(200, render_distributors_page(conn, (qs.get("ok") or [""])[0], (qs.get("err") or [""])[0]))
                return
            if path == "/contact":
                self._send_html(200, render_contact_page(conn, (qs.get("ok") or [""])[0], (qs.get("err") or [""])[0]))
                return
            if path in {"/privacy", "/terms"}:
                self._send_html(200, render_legal_page(conn, path.lstrip("/")))
                return

            self._send_html(404, render_404_page(conn))

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        raw_body = self._read_body()
        if raw_body is None:
            self._send_json(413, {"error": "Payload too large"})
            return
        fields, files = _parse_multipart(self.headers.get("Content-Type", ""), raw_body)

        with db_session() as conn:
            # Public enquiry submission (Fallback quote / Contact / Distributor)
            if path == "/api/enquiries":
                self._handle_public_enquiry(conn, fields, files)
                return

            # Admin Login
            if path == "/admin/login":
                ip = self._client_ip()
                allowed, _ = rate_limiter.allow(f"login:{ip}", limit=5, window_seconds=900)
                if not allowed:
                    self._send_html(429, render_admin_login("Too many sign-in attempts. Please wait 15 minutes and try again."))
                    return
                email = clean_text(_first(fields, "email"), 254).lower()
                password = _first(fields, "password")
                user = conn.execute("SELECT * FROM users WHERE lower(email)=?", (email,)).fetchone()
                if not user or not user["active"] or not verify_password(password, user["password_hash"]):
                    self._send_html(401, render_admin_login("Invalid email or password."))
                    return

                raw_token = os.urandom(32).hex()
                csrf = os.urandom(24).hex()
                now = now_ts()
                expires = now + settings.SESSION_ABSOLUTE_HOURS * 3600
                conn.execute(
                    "INSERT INTO sessions(id, user_id, token_hash, csrf_token, expires_at, last_active_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (new_id(), user["id"], hash_token(raw_token), csrf, expires, now, now),
                )
                conn.execute("UPDATE users SET last_login_at=? WHERE id=?", (now, user["id"]))
                log_audit(conn, user["id"], user["email"], "LOGIN", "User", user["id"], "Staff sign-in")
                cookie_hdr = session_cookie_header(sign_session_id(raw_token), settings.SESSION_ABSOLUTE_HOURS * 3600)
                self._redirect("/admin", extra_headers={"Set-Cookie": cookie_hdr})
                return

            # Protected Admin POST actions
            if path.startswith("/admin"):
                sess = self._get_session(conn)
                if not sess:
                    self._redirect("/admin/login")
                    return
                if not verify_csrf(sess, _first(fields, "csrf_token")):
                    self._send_html(403, render_admin_layout("CSRF Error", '<div class="alert alert-danger">Security token mismatch. Please refresh and try again.</div>', sess["user"], sess["csrf_token"]))
                    return
                user = sess["user"]
                role = user["role"]

                if path == "/admin/logout":
                    conn.execute("DELETE FROM sessions WHERE id=?", (sess["session_id"],))
                    self._redirect("/admin/login", extra_headers={"Set-Cookie": clear_session_cookie_header()})
                    return

                if path == "/admin/products/new" or re.match(r"^/admin/products/[^/]+$", path):
                    if not has_capability(role, "products.edit"):
                        self._send_html(403, render_admin_layout("Forbidden", '<div class="alert alert-danger">Forbidden.</div>', user, sess["csrf_token"]))
                        return
                    pid = None if path == "/admin/products/new" else path.split("/")[-1]
                    self._handle_save_product(conn, user, fields, pid)
                    return

                if re.match(r"^/admin/products/[^/]+/image$", path) and has_capability(role, "media.upload"):
                    pid = path.split("/")[-2]
                    self._handle_upload_product_image(conn, user, pid, fields, files)
                    return

                if re.match(r"^/admin/products/[^/]+/media/delete$", path) and has_capability(role, "media.upload"):
                    pid = path.split("/")[-3]
                    img_id = _first(fields, "image_id")
                    conn.execute("DELETE FROM product_images WHERE id=? AND product_id=?", (img_id, pid))
                    self._redirect(f"/admin/products/{pid}?ok=Image+removed")
                    return

                if re.match(r"^/admin/products/[^/]+/model$", path) and has_capability(role, "media.upload"):
                    pid = path.split("/")[-2]
                    self._handle_upload_product_model(conn, user, pid, fields, files)
                    return

                if re.match(r"^/admin/products/[^/]+/delete$", path) and has_capability(role, "products.hard_delete"):
                    pid = path.split("/")[-2]
                    conn.execute("DELETE FROM products WHERE id=?", (pid,))
                    rebuild_product_fts(conn)
                    log_audit(conn, user["id"], user["email"], "DELETE", "Product", pid, "Hard deleted product")
                    self._redirect("/admin/products?ok=Product+permanently+deleted")
                    return

                if path == "/admin/categories" and has_capability(role, "categories.edit"):
                    name = clean_text(_first(fields, "name"), 120)
                    slug = slugify(_first(fields, "slug") or name)
                    desc = clean_text(_first(fields, "description"), 500)
                    order = int(_first(fields, "sort_order", "10") or "10")
                    status = _first(fields, "status", "PUBLISHED")
                    conn.execute(
                        """
                        INSERT INTO categories(id, slug, name, description, sort_order, status)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(slug) DO UPDATE SET name=excluded.name, description=excluded.description, sort_order=excluded.sort_order, status=excluded.status
                        """,
                        (new_id(), slug, name, desc, order, status),
                    )
                    log_audit(conn, user["id"], user["email"], "UPSERT", "Category", slug, f"Saved category {name}")
                    self._redirect("/admin/categories?ok=Category+saved")
                    return

                if re.match(r"^/admin/enquiries/[^/]+$", path) and has_capability(role, "enquiries.manage"):
                    eid = path.split("/")[-1]
                    status = _first(fields, "status", "NEW")
                    assignee = _first(fields, "assignee_id") or None
                    note = clean_text(_first(fields, "note_body"), 1000)
                    conn.execute("UPDATE enquiries SET status=?, assignee_id=?, updated_at=? WHERE id=?", (status, assignee, now_ts(), eid))
                    if note:
                        conn.execute(
                            "INSERT INTO enquiry_notes(id, enquiry_id, author_id, author_name, body, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                            (new_id(), eid, user["id"], user["name"], note, now_ts()),
                        )
                    log_audit(conn, user["id"], user["email"], "UPDATE", "Enquiry", eid, f"Status={status}")
                    self._redirect(f"/admin/enquiries/{eid}?ok=Enquiry+updated")
                    return

                if path == "/admin/resources" and has_capability(role, "resources.edit"):
                    self._handle_save_resource(conn, user, fields, files)
                    return

                if path == "/admin/content" and has_capability(role, "content.edit"):
                    for k in ["hero_headline", "hero_intro", "about_story", "manufacturing_overview", "distributor_criteria"]:
                        set_site_setting(conn, k, clean_text(_first(fields, k), 2000), user["email"])
                    log_audit(conn, user["id"], user["email"], "UPDATE", "Content", "site_content", "Updated content blocks")
                    self._redirect("/admin/content?ok=Content+blocks+updated")
                    return

                if path == "/admin/settings" and has_capability(role, "settings.edit"):
                    wa_norm = normalize_whatsapp_number(_first(fields, "whatsapp_number"))
                    if not wa_norm:
                        self._redirect("/admin/settings?err=WhatsApp+number+must+be+8+to+15+digits+with+country+code")
                        return
                    set_site_setting(conn, "company_name", clean_text(_first(fields, "company_name"), 120), user["email"])
                    set_site_setting(conn, "tagline", clean_text(_first(fields, "tagline"), 160), user["email"])
                    set_site_setting(conn, "whatsapp_number", wa_norm, user["email"])
                    set_site_setting(conn, "primary_contact_name", clean_text(_first(fields, "primary_contact_name"), 120), user["email"])
                    set_site_setting(conn, "phones", [x.strip() for x in _first(fields, "phones_csv").split(",") if x.strip()], user["email"])
                    set_site_setting(conn, "emails", [x.strip() for x in _first(fields, "emails_csv").split(",") if x.strip()], user["email"])
                    set_site_setting(conn, "map_embed_url", clean_text(_first(fields, "map_embed_url"), 500), user["email"])
                    set_site_setting(conn, "show_sample_banner", _first(fields, "show_sample_banner") == "1", user["email"])
                    log_audit(conn, user["id"], user["email"], "UPDATE", "SiteSetting", "settings", "Updated site & WhatsApp settings")
                    self._redirect("/admin/settings?ok=Settings+saved")
                    return

                if path == "/admin/users" and has_capability(role, "users.manage"):
                    name = clean_text(_first(fields, "name"), 80)
                    email = clean_text(_first(fields, "email"), 254).lower()
                    pwd = _first(fields, "password")
                    new_role = _first(fields, "role", "VIEWER")
                    if not is_valid_email(email) or len(pwd) < 12 or new_role not in ROLES_ORDER:
                        self._redirect("/admin/users?err=Valid+email,+12%2B+char+password,+and+valid+role+required")
                        return
                    try:
                        uid = new_id()
                        conn.execute(
                            "INSERT INTO users(id, email, name, password_hash, role, active, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
                            (uid, email, name, hash_password(pwd), new_role, now_ts(), now_ts()),
                        )
                        log_audit(conn, user["id"], user["email"], "CREATE", "User", uid, f"Created {email} ({new_role})")
                        self._redirect("/admin/users?ok=Staff+user+created")
                    except DatabaseIntegrityError:
                        self._redirect("/admin/users?err=Email+already+exists")
                    return

                if path == "/admin/users/toggle" and has_capability(role, "users.manage"):
                    tid = _first(fields, "target_id")
                    if tid == user["id"]:
                        self._redirect("/admin/users?err=Cannot+disable+your+own+account")
                        return
                    row = conn.execute("SELECT active FROM users WHERE id=?", (tid,)).fetchone()
                    if row:
                        new_state = 0 if row["active"] else 1
                        conn.execute("UPDATE users SET active=?, updated_at=? WHERE id=?", (new_state, now_ts(), tid))
                        if new_state == 0:
                            conn.execute("DELETE FROM sessions WHERE user_id=?", (tid,))
                        log_audit(conn, user["id"], user["email"], "TOGGLE", "User", tid, f"active={new_state}")
                    self._redirect("/admin/users?ok=User+status+updated")
                    return

            self._send_json(404, {"error": "Endpoint not found"})

    def _handle_public_enquiry(self, conn: sqlite3.Connection, fields: Dict[str, List[str]], files: Dict[str, List[Dict[str, Any]]]) -> None:
        ip = self._client_ip()
        redirect_to = _first(fields, "redirect_to", "/quote")
        if redirect_to not in {"/quote", "/contact", "/distributors"}:
            redirect_to = "/quote"

        allowed, _ = rate_limiter.allow(f"enq:{ip}", limit=5, window_seconds=600)
        if not allowed:
            self._redirect(f"{redirect_to}?err=Too+many+attempts.+Please+wait+a+few+minutes+and+try+again.")
            return

        spam_err = check_honeypot_and_timing(_first(fields, "website_hp"), _first(fields, "rendered_at"))
        if spam_err:
            self._redirect(f"{redirect_to}?err={spam_err.replace(' ', '+')}")
            return

        etype = _first(fields, "type", "QUOTE")
        if etype not in {"QUOTE", "CONTACT", "DISTRIBUTOR"}:
            etype = "QUOTE"
        name = clean_text(_first(fields, "name"), 80)
        email = clean_text(_first(fields, "email"), 254)
        phone = clean_text(_first(fields, "phone"), 30)
        company = clean_text(_first(fields, "company"), 120)
        country = clean_text(_first(fields, "country"), 100)
        application = clean_text(_first(fields, "application"), 300)
        message = clean_text(_first(fields, "message"), 2000)
        consent = _first(fields, "consent")

        if len(name) < 2:
            self._redirect(f"{redirect_to}?err=Enter+your+name+so+we+know+who+to+reply+to.")
            return
        if not is_valid_email(email):
            self._redirect(f"{redirect_to}?err=Check+the+email+address.+It+should+look+like+name@company.com.")
            return
        if consent != "1":
            self._redirect(f"{redirect_to}?err=Please+confirm+privacy+consent+before+submitting.")
            return

        # Validate attachments (up to 3, max 10 MB each, magic bytes verified)
        uploaded_atts: List[Dict[str, Any]] = []
        raw_files = files.get("attachments", [])[:3]
        for fobj in raw_files:
            fname = Path(fobj["filename"]).name
            ext = Path(fname).suffix.lower()
            if ext not in ALLOWED_VISITOR_ATTACHMENT_TYPES:
                self._redirect(f"{redirect_to}?err=We+cannot+accept+that+file+type.+Allowed:+PDF,+JPG,+PNG,+DWG,+DXF,+STEP.")
                return
            if len(fobj["data"]) > settings.MAX_ATTACHMENT_BYTES:
                self._redirect(f"{redirect_to}?err=File+is+larger+than+10+MB.+Choose+a+smaller+file+or+attach+it+in+WhatsApp.")
                return
            mime = detect_magic_mime(fobj["data"], ext)
            if not mime:
                self._redirect(f"{redirect_to}?err=File+signature+check+failed+for+" + fname.replace(" ", "+"))
                return
            skey = save_private_upload(fname, fobj["data"], mime)
            uploaded_atts.append({"key": skey, "orig": fname, "mime": mime, "size": len(fobj["data"])})

        now = now_ts()
        eid = new_id()
        seq = conn.execute("SELECT COUNT(*) AS c FROM enquiries").fetchone()["c"] + 1
        ref = f"ENQ-{time.strftime('%Y')}-{seq:06d}"

        conn.execute(
            """
            INSERT INTO enquiries(id, reference, type, status, name, company, email, phone, country, application, message, consent_at, ip_hash, created_at, updated_at)
            VALUES (?, ?, ?, 'NEW', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (eid, ref, etype, name, company, email, phone, country, application, message, now, hash_ip(ip), now, now),
        )

        # Save quote line items if provided
        try:
            items = json.loads(_first(fields, "items_json", "[]"))
            if isinstance(items, list):
                for it in items[:30]:
                    if not isinstance(it, dict):
                        continue
                    qty = max(1, min(999999, int(it.get("quantity", 1) or 1)))
                    conn.execute(
                        "INSERT INTO enquiry_items(id, enquiry_id, product_id, name, sku, quantity, options, specs, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            new_id(),
                            eid,
                            clean_text(str(it.get("id", "")), 40) or None,
                            clean_text(str(it.get("name", "Product")), 140),
                            clean_text(str(it.get("sku", "")), 64),
                            qty,
                            clean_text(str(it.get("options", "")), 200),
                            clean_text(str(it.get("specs", "")), 500),
                            clean_text(str(it.get("notes", "")), 300),
                        ),
                    )
        except Exception:
            pass

        for att in uploaded_atts:
            conn.execute(
                "INSERT INTO enquiry_attachments(id, enquiry_id, storage_key, original_name, mime_type, size_bytes, scan_status) VALUES (?, ?, ?, ?, ?, ?, 'CLEAN_SIGNATURE')",
                (new_id(), eid, att["key"], att["orig"], att["mime"], att["size"]),
            )

        self._redirect(f"{redirect_to}?ok=Request+received.+Your+reference+is+{ref}.")

    def _handle_save_product(self, conn: sqlite3.Connection, user: Dict[str, Any], fields: Dict[str, List[str]], pid: Optional[str]) -> None:
        name = clean_text(_first(fields, "name"), 140)
        sku = clean_text(_first(fields, "sku"), 64) or None
        slug = slugify(_first(fields, "slug") or name)
        category_id = _first(fields, "category_id")
        summary = clean_text(_first(fields, "summary"), 300)
        description = clean_text(_first(fields, "description"), 4000)
        availability = _first(fields, "availability", "AVAILABLE")
        status = _first(fields, "status", "DRAFT")
        is_featured = 1 if _first(fields, "is_featured") == "1" else 0
        is_sample = 1 if _first(fields, "is_sample") == "1" else 0

        if not name or not summary:
            target = f"/admin/products/{pid}" if pid else "/admin/products/new"
            self._redirect(f"{target}?err=Name+and+summary+are+required")
            return
        if status == "PUBLISHED" and is_sample and settings.is_production:
            self._redirect(f"/admin/products/{pid}?err=Sample+records+cannot+be+published+in+production")
            return

        def csv_list(k: str) -> str:
            return json.dumps([x.strip() for x in _first(fields, k).split(",") if x.strip()])

        def opt_float(k: str) -> Optional[float]:
            v = _first(fields, k).strip()
            try:
                return float(v) if v else None
            except ValueError:
                return None

        now = now_ts()
        if pid:
            old = conn.execute("SELECT p.slug, c.slug AS cslug FROM products p JOIN categories c ON c.id=p.category_id WHERE p.id=?", (pid,)).fetchone()
            if old and old["slug"] != slug:
                cat_row = conn.execute("SELECT slug FROM categories WHERE id=?", (category_id,)).fetchone()
                conn.execute(
                    """
                    INSERT INTO slug_redirects(old_slug, new_slug, category_slug, created_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(old_slug) DO UPDATE SET
                        new_slug=excluded.new_slug,
                        category_slug=excluded.category_slug,
                        created_at=excluded.created_at
                    """,
                    (old["slug"], slug, cat_row["slug"] if cat_row else old["cslug"], now),
                )
            conn.execute(
                """
                UPDATE products SET slug=?, sku=?, name=?, summary=?, description=?, category_id=?, status=?, availability=?,
                    materials_json=?, connections_json=?, sizes_json=?, applications_json=?,
                    pressure_min_bar=?, pressure_max_bar=?, pressure_display=?, temp_range=?,
                    is_featured=?, is_sample=?, seo_title=?, seo_description=?, updated_at=?
                WHERE id=?
                """,
                (
                    slug, sku, name, summary, description, category_id, status, availability,
                    csv_list("materials_csv"), csv_list("connections_csv"), csv_list("sizes_csv"), csv_list("applications_csv"),
                    opt_float("pressure_min_bar"), opt_float("pressure_max_bar"), clean_text(_first(fields, "pressure_display"), 120),
                    clean_text(_first(fields, "temp_range"), 120), is_featured, is_sample,
                    clean_text(_first(fields, "seo_title"), 160), clean_text(_first(fields, "seo_description"), 260), now, pid,
                ),
            )
            target_id = pid
        else:
            target_id = new_id()
            conn.execute(
                """
                INSERT INTO products(
                    id, slug, sku, name, summary, description, category_id, status, availability,
                    materials_json, connections_json, sizes_json, applications_json,
                    pressure_min_bar, pressure_max_bar, pressure_display, temp_range,
                    is_featured, is_sample, seo_title, seo_description, published_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    target_id, slug, sku, name, summary, description, category_id, status, availability,
                    csv_list("materials_csv"), csv_list("connections_csv"), csv_list("sizes_csv"), csv_list("applications_csv"),
                    opt_float("pressure_min_bar"), opt_float("pressure_max_bar"), clean_text(_first(fields, "pressure_display"), 120),
                    clean_text(_first(fields, "temp_range"), 120), is_featured, is_sample,
                    clean_text(_first(fields, "seo_title"), 160), clean_text(_first(fields, "seo_description"), 260),
                    now if status == "PUBLISHED" else None, now, now,
                ),
            )

        # Replace spec rows
        conn.execute("DELETE FROM product_specs WHERE product_id=?", (target_id,))
        for idx, line in enumerate(_first(fields, "specs_lines").splitlines()):
            if not line.strip():
                continue
            parts = [pt.strip() for pt in line.split("|")]
            grp = parts[0] if len(parts) > 0 and parts[0] else "General"
            lbl = parts[1] if len(parts) > 1 else ""
            val = parts[2] if len(parts) > 2 and parts[2] else None
            unit = parts[3] if len(parts) > 3 else ""
            ver = 1 if (len(parts) <= 4 or parts[4] != "0") and val is not None else 0
            if lbl:
                conn.execute(
                    "INSERT INTO product_specs(id, product_id, group_name, label, value, unit, is_verified, sort_order) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (new_id(), target_id, grp, lbl, val, unit, ver, idx),
                )

        rebuild_product_fts(conn, target_id)
        log_audit(conn, user["id"], user["email"], "SAVE", "Product", target_id, f"Saved {name} ({status})")
        self._redirect(f"/admin/products/{target_id}?ok=Product+saved")

    def _handle_upload_product_image(self, conn: sqlite3.Connection, user: Dict[str, Any], pid: str, fields: Dict[str, List[str]], files: Dict[str, List[Dict[str, Any]]]) -> None:
        up = (files.get("image_file") or [None])[0]
        alt = clean_text(_first(fields, "alt_text"), 150)
        if not up or not alt:
            self._redirect(f"/admin/products/{pid}?err=Image+file+and+alt+text+are+required")
            return
        ext = Path(up["filename"]).suffix.lower()
        if ext not in ALLOWED_IMAGE_TYPES or len(up["data"]) > settings.MAX_IMAGE_BYTES or not detect_magic_mime(up["data"], ext):
            self._redirect(f"/admin/products/{pid}?err=Invalid+image+file+(JPG/PNG/WebP,+max+10+MB)")
            return
        image_url = save_public_upload(up["filename"], up["data"], detect_magic_mime(up["data"], ext) or "application/octet-stream")
        conn.execute(
            "INSERT INTO product_images(id, product_id, url, alt_text, sort_order) VALUES (?, ?, ?, ?, 0)",
            (new_id(), pid, image_url, alt),
        )
        log_audit(conn, user["id"], user["email"], "UPLOAD_IMAGE", "Product", pid, Path(image_url).name)
        self._redirect(f"/admin/products/{pid}?ok=Image+uploaded")

    def _handle_upload_product_model(self, conn: sqlite3.Connection, user: Dict[str, Any], pid: str, fields: Dict[str, List[str]], files: Dict[str, List[Dict[str, Any]]]) -> None:
        up = (files.get("glb_file") or [None])[0]
        if not up:
            self._redirect(f"/admin/products/{pid}?err=GLB+file+is+required")
            return
        ext = Path(up["filename"]).suffix.lower()
        if ext not in ALLOWED_MODEL_TYPES or len(up["data"]) > settings.MAX_GLB_BYTES or not detect_magic_mime(up["data"], ext):
            self._redirect(f"/admin/products/{pid}?err=Invalid+glTF+2.0+.glb+file+(max+10+MB)")
            return
        model_url = save_public_upload(up["filename"], up["data"], "model/gltf-binary")
        verified = 1 if _first(fields, "verified") == "1" else 0
        vnote = clean_text(_first(fields, "verified_note"), 200)
        conn.execute(
            """
            INSERT INTO product_models(id, product_id, glb_url, size_bytes, verified, verified_note)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(product_id) DO UPDATE SET glb_url=excluded.glb_url, size_bytes=excluded.size_bytes, verified=excluded.verified, verified_note=excluded.verified_note
            """,
            (new_id(), pid, model_url, len(up["data"]), verified, vnote),
        )
        log_audit(conn, user["id"], user["email"], "UPLOAD_GLB", "Product", pid, Path(model_url).name)
        self._redirect(f"/admin/products/{pid}?ok=3D+model+uploaded")

    def _handle_save_resource(self, conn: sqlite3.Connection, user: Dict[str, Any], fields: Dict[str, List[str]], files: Dict[str, List[Dict[str, Any]]]) -> None:
        title = clean_text(_first(fields, "title"), 160)
        rtype = _first(fields, "type", "DATASHEET")
        cat = clean_text(_first(fields, "category"), 80) or "General"
        desc = clean_text(_first(fields, "description"), 800)
        faq_ans = clean_text(_first(fields, "faq_answer"), 2000)
        slug = slugify(title)

        file_url = ""
        mime = ""
        sbytes = 0
        up = (files.get("doc_file") or [None])[0]
        if up:
            ext = Path(up["filename"]).suffix.lower()
            if ext not in ALLOWED_DOC_TYPES or len(up["data"]) > settings.MAX_DOC_BYTES or not detect_magic_mime(up["data"], ext):
                self._redirect("/admin/resources?err=Only+valid+PDF+files+up+to+25+MB+are+allowed")
                return
            file_url = save_public_upload(up["filename"], up["data"], "application/pdf")
            mime = "application/pdf"
            sbytes = len(up["data"])

        conn.execute(
            """
            INSERT INTO resources(id, slug, title, type, category, description, file_url, mime_type, size_bytes, faq_answer, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PUBLISHED', ?)
            ON CONFLICT(slug) DO UPDATE SET title=excluded.title, description=excluded.description, faq_answer=excluded.faq_answer, updated_at=excluded.updated_at
            """,
            (new_id(), slug, title, rtype, cat, desc, file_url, mime, sbytes, faq_ans, now_ts()),
        )
        log_audit(conn, user["id"], user["email"], "SAVE", "Resource", slug, title)
        self._redirect("/admin/resources?ok=Resource+saved")

    def _handle_export_csv(self, conn: sqlite3.Connection, user: Dict[str, Any], qs: Dict[str, List[str]]) -> None:
        q = (qs.get("q") or [""])[0]
        status = (qs.get("status") or [""])[0]
        etype = (qs.get("type") or [""])[0]
        sql = "SELECT * FROM enquiries WHERE 1=1"
        params: List[Any] = []
        if q:
            sql += " AND (lower(reference) LIKE ? OR lower(name) LIKE ? OR lower(company) LIKE ? OR lower(email) LIKE ?)"
            pat = f"%{q.lower()}%"
            params.extend([pat, pat, pat, pat])
        if status:
            sql += " AND status = ?"
            params.append(status)
        if etype:
            sql += " AND type = ?"
            params.append(etype)
        sql += " ORDER BY created_at DESC"
        rows = conn.execute(sql, params).fetchall()

        lines = [",".join(["Reference", "Type", "Status", "Name", "Company", "Email", "Phone", "Country", "Application", "Message", "Created"])]
        for r in rows:
            lines.append(
                ",".join(
                    sanitize_csv_cell(v)
                    for v in [
                        r["reference"], r["type"], r["status"], r["name"], r["company"],
                        r["email"], r["phone"], r["country"], r["application"], r["message"],
                        time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["created_at"])),
                    ]
                )
            )
        csv_bytes = ("\r\n".join(lines)).encode("utf-8")
        log_audit(conn, user["id"], user["email"], "EXPORT_CSV", "Enquiry", "", f"Exported {len(rows)} rows")
        self._send_bytes(
            200,
            csv_bytes,
            "text/csv; charset=utf-8",
            {"Content-Disposition": 'attachment; filename="aga-enquiries-export.csv"'},
        )


class ExclusiveHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"


def run_server() -> None:
    init_db()
    seed_database()
    addr = (settings.APP_HOST, settings.APP_PORT)
    httpd = ExclusiveHTTPServer(addr, AGAHandler)
    print(f"AGA Engineering web platform running at http://{settings.APP_HOST}:{settings.APP_PORT}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run_server()
