"""Comprehensive unit & HTTP integration tests for AGA Engineering Web Platform."""

import http.cookiejar
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Isolate test DB & uploads in temp directory
_TMP = tempfile.mkdtemp(prefix="aga_test_")
os.environ["DATABASE_PATH"] = str(Path(_TMP) / "test.db")
os.environ["PRIVATE_UPLOAD_DIR"] = str(Path(_TMP) / "private")
os.environ["PUBLIC_UPLOAD_DIR"] = str(Path(_TMP) / "public")
os.environ["APP_ENV"] = "development"
os.environ["SEED_ADMIN_PASSWORD"] = "test-only-" + os.urandom(16).hex()

from app.auth import has_capability, hash_password, verify_password  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import _postgres_placeholders, db_session, init_db, query_products  # noqa: E402
from app.security import detect_magic_mime, sanitize_csv_cell  # noqa: E402
from app.seed import seed_database  # noqa: E402
from app.server import AGAHandler  # noqa: E402
from app.wsgi import application  # noqa: E402
from app.whatsapp import build_whatsapp_url, normalize_whatsapp_number  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TestCoreLogic(unittest.TestCase):
    def test_postgres_placeholder_translation_preserves_quoted_question_marks(self):
        sql = "SELECT ?, '?' AS literal, \"?\" AS identifier, ?"
        self.assertEqual(
            _postgres_placeholders(sql),
            "SELECT %s, '?' AS literal, \"?\" AS identifier, %s",
        )

    def test_whatsapp_normalization_and_budget(self):
        self.assertEqual(normalize_whatsapp_number("+91-99308 98964"), "919930898964")
        self.assertIsNone(normalize_whatsapp_number("123"))
        items = [{"name": f"Needle Valve #{i}", "sku": f"AGA-NV-{i}", "quantity": i + 1, "specs": "SS316 6000 psig"} for i in range(40)]
        res = build_whatsapp_url(
            "+91-9930898964",
            "AGA Engineering",
            "Q-20261205-1001",
            items,
            {"application": "Refinery"},
            {"name": "Alex Engineer", "company": "Process Corp", "email": "alex@process.example"},
            ["skid.pdf"],
        )
        self.assertIsNotNone(res["url"])
        self.assertTrue(res["url"].startswith("https://wa.me/919930898964?text="))
        self.assertLessEqual(len(res["url"]), 1900)
        self.assertTrue(res["truncated"])
        self.assertGreater(res["omitted_count"], 0)

    def test_security_helpers(self):
        hsh = hash_password("StrongPassword!123")
        self.assertTrue(verify_password("StrongPassword!123", hsh))
        self.assertFalse(verify_password("wrong", hsh))

        self.assertEqual(sanitize_csv_cell("=CMD()"), "\"'=CMD()\"")
        self.assertEqual(sanitize_csv_cell("+1+1"), "\"'+1+1\"")
        self.assertEqual(sanitize_csv_cell("Normal Co."), '"Normal Co."')

        self.assertEqual(detect_magic_mime(b"%PDF-1.7\n...", ".pdf"), "application/pdf")
        self.assertIsNone(detect_magic_mime(b"MZ_FAKE_EXE", ".pdf"))
        self.assertEqual(detect_magic_mime(b"glTF\x02\x00\x00\x00\x20\x00\x00\x00", ".glb"), "model/gltf-binary")
        self.assertIsNone(detect_magic_mime(b"glTF\x01\x00\x00\x00\x20\x00\x00\x00", ".glb"))

    def test_rbac_matrix(self):
        self.assertTrue(has_capability("SALES", "enquiries.export"))
        self.assertFalse(has_capability("SALES", "products.edit"))
        self.assertTrue(has_capability("EDITOR", "products.edit"))
        self.assertFalse(has_capability("EDITOR", "enquiries.view"))
        self.assertFalse(has_capability("ADMIN", "users.manage"))
        self.assertTrue(has_capability("SUPER_ADMIN", "users.manage"))


class TestHTTPIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        seed_database(force=True)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), AGAHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get(self, path: str):
        req = urllib.request.Request(self.base + path)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8", errors="replace"), dict(resp.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", errors="replace"), dict(e.headers)

    def test_public_pages_and_seo(self):
        for route in [
            "/", "/products", "/products/manifolds",
            "/products/manifolds/manifold-valves-5-way",
            "/products/gauges-transmitters/industrial-pressure-gauges-and-transmitters",
            "/quote", "/industries", "/industries/oil-and-gas",
            "/about", "/resources", "/distributors", "/contact",
            "/privacy", "/terms", "/sitemap.xml", "/robots.txt", "/api/health",
        ]:
            status, body, _ = self._get(route)
            self.assertEqual(status, 200, f"Route {route} returned {status}")
            if route == "/products/manifolds/manifold-valves-5-way":
                self.assertIn("data-3d-viewer", body)
                self.assertIn("data-bg-choice=\"blueprint\"", body)
                self.assertIn("data-3d-preset=\"iso\"", body)
                self.assertIn("data-gallery-slider", body)
                self.assertIn("Illustrative 3D model, not an engineering drawing", body)
            if route == "/products/gauges-transmitters/industrial-pressure-gauges-and-transmitters":
                self.assertIn("Not specified.", body)

        status404, _, _ = self._get("/products/manifolds/does-not-exist")
        self.assertEqual(status404, 404)

    def test_search_and_filter(self):
        status, body, _ = self._get("/api/products/lookup?q=manifold")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertGreater(len(data["products"]), 0)

        with db_session() as conn:
            res = query_products(conn, materials=["Inconel"])
            self.assertGreaterEqual(res["total"], 1)

    def test_admin_auth_and_enquiry_flow(self):
        # Unauthenticated /admin redirects
        opener_no_redir = urllib.request.build_opener(NoRedirect())
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            opener_no_redir.open(self.base + "/admin")
        self.assertEqual(ctx.exception.code, 303)

        # Submit fallback quote enquiry
        cj = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        payload = urllib.parse.urlencode({
            "type": "QUOTE",
            "redirect_to": "/quote",
            "name": "Priya Test",
            "email": "priya@example.com",
            "company": "=EVIL_CO",
            "consent": "1",
            "items_json": json.dumps([{"name": "Needle Valve", "sku": "AGA-NV", "quantity": 5}]),
        }).encode("utf-8")
        with opener.open(urllib.request.Request(self.base + "/api/enquiries", data=payload, method="POST")) as resp:
            html = resp.read().decode("utf-8")
            self.assertIn("ENQ-", html)

        # Sign in as SUPER_ADMIN
        login_data = urllib.parse.urlencode({
            "email": settings.SEED_ADMIN_EMAIL,
            "password": settings.SEED_ADMIN_PASSWORD,
        }).encode("utf-8")
        with opener.open(urllib.request.Request(self.base + "/admin/login", data=login_data, method="POST")) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("Dashboard", resp.read().decode("utf-8"))

        # Export CSV and verify formula neutralization
        with opener.open(self.base + "/api/admin/enquiries/export") as resp:
            csv_txt = resp.read().decode("utf-8")
            self.assertIn("'=EVIL_CO", csv_txt)


class TestWSGIIntegration(unittest.TestCase):
    def test_health_route_through_wsgi_adapter(self):
        captured = {}
        environ = {
            "REQUEST_METHOD": "GET",
            "PATH_INFO": "/api/health",
            "QUERY_STRING": "",
            "CONTENT_LENGTH": "0",
            "REMOTE_ADDR": "127.0.0.1",
            "wsgi.input": io.BytesIO(b""),
        }

        body = b"".join(application(environ, lambda status, headers: captured.update(status=status, headers=headers)))
        self.assertEqual(captured["status"], "200 OK")
        self.assertEqual(json.loads(body), {"status": "ok", "env": settings.APP_ENV})


if __name__ == "__main__":
    unittest.main(verbosity=2)
