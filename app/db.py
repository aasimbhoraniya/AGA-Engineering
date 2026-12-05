"""Database initialization, schema, search, and domain query helpers."""

import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Tuple

from .config import settings


if settings.DATABASE_URL:
    import psycopg
    from psycopg.rows import dict_row

    DatabaseIntegrityError = psycopg.IntegrityError
else:
    DatabaseIntegrityError = sqlite3.IntegrityError


def _postgres_placeholders(sql: str) -> str:
    out: List[str] = []
    quote: Optional[str] = None
    i = 0
    while i < len(sql):
        char = sql[i]
        if quote:
            out.append(char)
            if char == quote:
                if i + 1 < len(sql) and sql[i + 1] == quote:
                    out.append(sql[i + 1])
                    i += 1
                else:
                    quote = None
        elif char in {"'", '"'}:
            quote = char
            out.append(char)
        elif char == "?":
            out.append("%s")
        else:
            out.append(char)
        i += 1
    return "".join(out)


class PostgresConnection:
    def __init__(self, connection: Any):
        self._connection = connection

    def execute(self, sql: str, params: Any = ()) -> Any:
        translated = _postgres_placeholders(sql)
        return self._connection.execute(translated, params)

    def executescript(self, sql: str) -> None:
        for statement in sql.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


def get_connection() -> Any:
    if settings.DATABASE_URL:
        connection = psycopg.connect(settings.DATABASE_URL, row_factory=dict_row, connect_timeout=10)
        return PostgresConnection(connection)

    conn = sqlite3.connect(str(settings.DATABASE_PATH), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


@contextmanager
def db_session() -> Iterator[Any]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def new_id() -> str:
    return uuid.uuid4().hex[:24]


def init_db() -> None:
    with db_session() as conn:
        schema = """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'VIEWER',
                active INTEGER NOT NULL DEFAULT 1,
                last_login_at INTEGER,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                token_hash TEXT UNIQUE NOT NULL,
                csrf_token TEXT NOT NULL,
                expires_at INTEGER NOT NULL,
                last_active_at INTEGER NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS categories (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                image_url TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'PUBLISHED',
                seo_title TEXT NOT NULL DEFAULT '',
                seo_description TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                sku TEXT UNIQUE,
                name TEXT NOT NULL,
                summary TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category_id TEXT NOT NULL REFERENCES categories(id),
                status TEXT NOT NULL DEFAULT 'DRAFT',
                availability TEXT NOT NULL DEFAULT 'AVAILABLE',
                materials_json TEXT NOT NULL DEFAULT '[]',
                connections_json TEXT NOT NULL DEFAULT '[]',
                sizes_json TEXT NOT NULL DEFAULT '[]',
                applications_json TEXT NOT NULL DEFAULT '[]',
                industries_json TEXT NOT NULL DEFAULT '[]',
                pressure_min_bar REAL,
                pressure_max_bar REAL,
                pressure_display TEXT NOT NULL DEFAULT '',
                temp_range TEXT NOT NULL DEFAULT '',
                is_featured INTEGER NOT NULL DEFAULT 0,
                is_sample INTEGER NOT NULL DEFAULT 0,
                related_ids_json TEXT NOT NULL DEFAULT '[]',
                seo_title TEXT NOT NULL DEFAULT '',
                seo_description TEXT NOT NULL DEFAULT '',
                published_at INTEGER,
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_products_status_cat ON products(status, category_id);

            CREATE TABLE IF NOT EXISTS slug_redirects (
                old_slug TEXT PRIMARY KEY,
                new_slug TEXT NOT NULL,
                category_slug TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS product_specs (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                group_name TEXT NOT NULL DEFAULT 'General',
                label TEXT NOT NULL,
                value TEXT,
                unit TEXT NOT NULL DEFAULT '',
                is_verified INTEGER NOT NULL DEFAULT 1,
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS product_options (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                kind TEXT NOT NULL,
                label TEXT NOT NULL,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS product_images (
                id TEXT PRIMARY KEY,
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                url TEXT NOT NULL,
                alt_text TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                rights_note TEXT NOT NULL DEFAULT 'Owner supplied / generated'
            );

            CREATE TABLE IF NOT EXISTS product_models (
                id TEXT PRIMARY KEY,
                product_id TEXT UNIQUE NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                glb_url TEXT NOT NULL,
                poster_url TEXT NOT NULL DEFAULT '',
                size_bytes INTEGER NOT NULL DEFAULT 0,
                triangle_count INTEGER,
                verified INTEGER NOT NULL DEFAULT 0,
                verified_note TEXT NOT NULL DEFAULT '',
                rights_note TEXT NOT NULL DEFAULT 'Illustrative 3D model owned by AGA Engineering'
            );

            CREATE TABLE IF NOT EXISTS resources (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                description TEXT NOT NULL DEFAULT '',
                file_url TEXT NOT NULL DEFAULT '',
                mime_type TEXT NOT NULL DEFAULT '',
                size_bytes INTEGER NOT NULL DEFAULT 0,
                version TEXT NOT NULL DEFAULT '1.0',
                faq_answer TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'PUBLISHED',
                is_sample INTEGER NOT NULL DEFAULT 0,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS product_resources (
                product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                resource_id TEXT NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
                PRIMARY KEY (product_id, resource_id)
            );

            CREATE TABLE IF NOT EXISTS industries (
                id TEXT PRIMARY KEY,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                summary TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                typical_uses_json TEXT NOT NULL DEFAULT '[]',
                category_slugs_json TEXT NOT NULL DEFAULT '[]',
                hero_image_url TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'PUBLISHED',
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS enquiries (
                id TEXT PRIMARY KEY,
                reference TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'NEW',
                name TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                country TEXT NOT NULL DEFAULT '',
                application TEXT NOT NULL DEFAULT '',
                delivery_location TEXT NOT NULL DEFAULT '',
                needed_by TEXT NOT NULL DEFAULT '',
                message TEXT NOT NULL DEFAULT '',
                assignee_id TEXT REFERENCES users(id) ON DELETE SET NULL,
                consent_at INTEGER NOT NULL,
                ip_hash TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_enquiries_status_created ON enquiries(status, created_at DESC);

            CREATE TABLE IF NOT EXISTS enquiry_items (
                id TEXT PRIMARY KEY,
                enquiry_id TEXT NOT NULL REFERENCES enquiries(id) ON DELETE CASCADE,
                product_id TEXT,
                name TEXT NOT NULL,
                sku TEXT NOT NULL DEFAULT '',
                quantity INTEGER NOT NULL DEFAULT 1,
                options TEXT NOT NULL DEFAULT '',
                specs TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS enquiry_attachments (
                id TEXT PRIMARY KEY,
                enquiry_id TEXT NOT NULL REFERENCES enquiries(id) ON DELETE CASCADE,
                storage_key TEXT NOT NULL,
                original_name TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                scan_status TEXT NOT NULL DEFAULT 'VERIFIED_SIGNATURE'
            );

            CREATE TABLE IF NOT EXISTS enquiry_notes (
                id TEXT PRIMARY KEY,
                enquiry_id TEXT NOT NULL REFERENCES enquiries(id) ON DELETE CASCADE,
                author_id TEXT REFERENCES users(id) ON DELETE SET NULL,
                author_name TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS site_settings (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL,
                updated_by TEXT NOT NULL DEFAULT 'system',
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                actor_id TEXT,
                actor_email TEXT NOT NULL,
                action TEXT NOT NULL,
                entity TEXT NOT NULL,
                entity_id TEXT NOT NULL DEFAULT '',
                summary TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL
            );
        """
        if settings.DATABASE_URL:
            conn.executescript(schema)
        else:
            conn.executescript(
                schema
                + """
            CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
                product_id UNINDEXED,
                name,
                sku,
                summary,
                category_name,
                materials,
                connections,
                applications,
                specs_text
            );
                """
            )


def rebuild_product_fts(conn: Any, product_id: Optional[str] = None) -> None:
    if settings.DATABASE_URL:
        return
    if product_id:
        conn.execute("DELETE FROM products_fts WHERE product_id = ?", (product_id,))
        rows = conn.execute(
            """
            SELECT p.*, c.name AS category_name
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE p.id = ?
            """,
            (product_id,),
        ).fetchall()
    else:
        conn.execute("DELETE FROM products_fts")
        rows = conn.execute(
            """
            SELECT p.*, c.name AS category_name
            FROM products p
            JOIN categories c ON c.id = p.category_id
            """
        ).fetchall()

    for r in rows:
        specs = conn.execute(
            "SELECT label, value, unit FROM product_specs WHERE product_id = ?",
            (r["id"],),
        ).fetchall()
        specs_text = " ".join(f"{s['label']} {s['value'] or ''} {s['unit']}" for s in specs)
        conn.execute(
            """
            INSERT INTO products_fts(product_id, name, sku, summary, category_name, materials, connections, applications, specs_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                r["id"],
                r["name"],
                r["sku"] or "",
                r["summary"],
                r["category_name"],
                " ".join(json.loads(r["materials_json"] or "[]")),
                " ".join(json.loads(r["connections_json"] or "[]")),
                " ".join(json.loads(r["applications_json"] or "[]")),
                specs_text,
            ),
        )


def get_site_settings(conn: Any) -> Dict[str, Any]:
    rows = conn.execute("SELECT key, value_json FROM site_settings").fetchall()
    out: Dict[str, Any] = {}
    for row in rows:
        try:
            out[row["key"]] = json.loads(row["value_json"])
        except json.JSONDecodeError:
            out[row["key"]] = row["value_json"]
    return out


def set_site_setting(conn: Any, key: str, value: Any, actor: str) -> None:
    now = int(time.time())
    conn.execute(
        """
        INSERT INTO site_settings(key, value_json, updated_by, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET
            value_json = excluded.value_json,
            updated_by = excluded.updated_by,
            updated_at = excluded.updated_at
        """,
        (key, json.dumps(value), actor, now),
    )


def log_audit(
    conn: Any,
    actor_id: Optional[str],
    actor_email: str,
    action: str,
    entity: str,
    entity_id: str = "",
    summary: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs(id, actor_id, actor_email, action, entity, entity_id, summary, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (new_id(), actor_id, actor_email, action, entity, entity_id, summary[:400], int(time.time())),
    )


def query_products(
    conn: Any,
    q: str = "",
    category_slug: str = "",
    materials: Optional[List[str]] = None,
    connections: Optional[List[str]] = None,
    sizes: Optional[List[str]] = None,
    applications: Optional[List[str]] = None,
    min_pressure_bar: Optional[float] = None,
    max_pressure_bar: Optional[float] = None,
    sort: str = "relevance",
    page: int = 1,
    per_page: int = 12,
    published_only: bool = True,
) -> Dict[str, Any]:
    materials = [m for m in (materials or []) if m]
    connections = [c for c in (connections or []) if c]
    sizes = [s for s in (sizes or []) if s]
    applications = [a for a in (applications or []) if a]

    where_clauses: List[str] = []
    params: List[Any] = []

    if published_only:
        where_clauses.append("p.status = 'PUBLISHED'")
        where_clauses.append("c.status = 'PUBLISHED'")

    if category_slug:
        where_clauses.append("c.slug = ?")
        params.append(category_slug)

    if min_pressure_bar is not None:
        where_clauses.append("(p.pressure_max_bar IS NOT NULL AND p.pressure_max_bar >= ?)")
        params.append(min_pressure_bar)

    if max_pressure_bar is not None:
        where_clauses.append("(p.pressure_min_bar IS NOT NULL AND p.pressure_min_bar <= ?)")
        params.append(max_pressure_bar)

    # FTS + partial SKU/name fallback
    fts_ids: Optional[List[str]] = None
    q_clean = (q or "").strip()
    if q_clean:
        tokens = [t.replace('"', "") for t in q_clean.split() if t.strip()]
        fts_query = " AND ".join(f'"{t}"*' for t in tokens)
        if not settings.DATABASE_URL:
            try:
                fts_rows = conn.execute(
                    "SELECT product_id FROM products_fts WHERE products_fts MATCH ? ORDER BY rank",
                    (fts_query,),
                ).fetchall()
                fts_ids = [r["product_id"] for r in fts_rows]
            except sqlite3.Error:
                fts_ids = []

        like_pat = f"%{q_clean.lower()}%"
        like_rows = conn.execute(
            """
            SELECT id FROM products
            WHERE lower(name) LIKE ? OR lower(coalesce(sku,'')) LIKE ? OR lower(summary) LIKE ?
            """,
            (like_pat, like_pat, like_pat),
        ).fetchall()
        merged_ids = list(dict.fromkeys((fts_ids or []) + [r["id"] for r in like_rows]))
        if not merged_ids:
            return {"items": [], "total": 0, "page": 1, "per_page": per_page, "total_pages": 1, "facets": {}}
        placeholders = ",".join("?" for _ in merged_ids)
        where_clauses.append(f"p.id IN ({placeholders})")
        params.extend(merged_ids)

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    rows = conn.execute(
        f"""
        SELECT p.*, c.slug AS category_slug, c.name AS category_name,
               (SELECT url FROM product_images img WHERE img.product_id = p.id ORDER BY img.sort_order ASC LIMIT 1) AS primary_image,
               (SELECT alt_text FROM product_images img WHERE img.product_id = p.id ORDER BY img.sort_order ASC LIMIT 1) AS primary_alt,
               (SELECT glb_url FROM product_models mdl WHERE mdl.product_id = p.id LIMIT 1) AS model_glb_url
        FROM products p
        JOIN categories c ON c.id = p.category_id
        {where_sql}
        """,
        params,
    ).fetchall()

    # Compute facet counts & filter multi-valued JSON attributes in Python (fast for catalog sizes up to thousands)
    def match_any(json_str: str, targets: List[str]) -> bool:
        if not targets:
            return True
        vals = {v.lower() for v in json.loads(json_str or "[]")}
        return any(t.lower() in vals for t in targets)

    filtered: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["materials"] = json.loads(item["materials_json"] or "[]")
        item["connections"] = json.loads(item["connections_json"] or "[]")
        item["sizes"] = json.loads(item["sizes_json"] or "[]")
        item["applications"] = json.loads(item["applications_json"] or "[]")
        item["industries"] = json.loads(item["industries_json"] or "[]")
        if not match_any(item["materials_json"], materials):
            continue
        if not match_any(item["connections_json"], connections):
            continue
        if not match_any(item["sizes_json"], sizes):
            continue
        if not match_any(item["applications_json"], applications):
            continue
        filtered.append(item)

    # Facet aggregation across all published products in current search/category scope
    all_pub = conn.execute(
        """
        SELECT p.materials_json, p.connections_json, p.sizes_json, p.applications_json, c.slug AS cat_slug, c.name AS cat_name
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.status = 'PUBLISHED' AND c.status = 'PUBLISHED'
        """
    ).fetchall()
    facets: Dict[str, Dict[str, int]] = {
        "categories": {},
        "materials": {},
        "connections": {},
        "sizes": {},
        "applications": {},
    }
    cat_names: Dict[str, str] = {}
    for r in all_pub:
        cat_names[r["cat_slug"]] = r["cat_name"]
        facets["categories"][r["cat_slug"]] = facets["categories"].get(r["cat_slug"], 0) + 1
        for key, col in [
            ("materials", "materials_json"),
            ("connections", "connections_json"),
            ("sizes", "sizes_json"),
            ("applications", "applications_json"),
        ]:
            for v in json.loads(r[col] or "[]"):
                facets[key][v] = facets[key].get(v, 0) + 1

    # Sorting
    if sort == "name_asc":
        filtered.sort(key=lambda x: x["name"].lower())
    elif sort == "name_desc":
        filtered.sort(key=lambda x: x["name"].lower(), reverse=True)
    elif sort == "newest":
        filtered.sort(key=lambda x: x["created_at"], reverse=True)
    elif sort == "pressure_desc":
        filtered.sort(key=lambda x: x["pressure_max_bar"] or 0.0, reverse=True)
    else:
        if q_clean and fts_ids:
            rank_map = {pid: i for i, pid in enumerate(fts_ids)}
            filtered.sort(key=lambda x: rank_map.get(x["id"], 99999))
        else:
            filtered.sort(key=lambda x: (-x["is_featured"], x["name"].lower()))

    total = len(filtered)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    paged = filtered[start : start + per_page]

    return {
        "items": paged,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "facets": facets,
        "category_names": cat_names,
    }
