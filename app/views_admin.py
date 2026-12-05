"""Protected Staff Admin Dashboard HTML views (RBAC-enforced)."""

import json
import sqlite3
import time
from typing import Any, Dict, List, Optional

from .auth import ROLES_ORDER, has_capability
from .config import settings
from .db import get_site_settings
from .security import h
from .whatsapp import normalize_whatsapp_number


def render_admin_login(error: str = "") -> str:
    err_html = f'<div class="alert alert-danger" role="alert">{h(error)}</div>' if error else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>Staff Sign In | AGA Engineering</title>
  <link rel="stylesheet" href="/static/css/main.css">
</head>
<body style="background:var(--surface-50);min-height:100vh;display:flex;align-items:center;justify-content:center;padding:16px;">
  <main style="width:100%;max-width:420px;">
    <div class="card">
      <div class="card-body">
        <div style="margin-bottom:10px;"><a href="/" style="font-size:0.88rem;">← Back to public website</a></div>
        <h1>Staff Portal Sign In</h1>
        <p class="muted" style="font-size:0.9rem;">Authorized AGA Engineering personnel only.</p>
        {err_html}
        <form action="/admin/login" method="post" class="form-grid">
          <div class="field-group">
            <label class="field-label" for="login-email">Staff Email</label>
            <input id="login-email" name="email" type="email" autocomplete="username" required>
          </div>
          <div class="field-group">
            <label class="field-label" for="login-pass">Password</label>
            <input id="login-pass" name="password" type="password" autocomplete="current-password" required>
          </div>
          <button type="submit" class="btn btn-primary">Sign In</button>
        </form>
      </div>
    </div>
  </main>
</body>
</html>"""


def render_admin_layout(
    title: str,
    body_html: str,
    user: Dict[str, Any],
    csrf_token: str,
    active_tab: str = "dashboard",
    flash_success: str = "",
    flash_error: str = "",
) -> str:
    role = user["role"]
    links = [
        ("dashboard", "/admin", "Dashboard", True),
        ("products", "/admin/products", "Products", has_capability(role, "products.view")),
        ("categories", "/admin/categories", "Categories", has_capability(role, "categories.edit")),
        ("enquiries", "/admin/enquiries", "Enquiries", has_capability(role, "enquiries.view")),
        ("resources", "/admin/resources", "Resources & FAQs", has_capability(role, "resources.view")),
        ("content", "/admin/content", "Industries & Content", has_capability(role, "content.edit")),
        ("settings", "/admin/settings", "Site Settings", has_capability(role, "settings.edit")),
        ("users", "/admin/users", "Staff Users", has_capability(role, "users.manage")),
        ("audit", "/admin/audit", "Audit Log", has_capability(role, "audit.view")),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="admin-nav-link {"active" if active_tab==k else ""}">{h(lbl)}</a>'
        for k, href, lbl, allowed in links
        if allowed
    )
    alerts = ""
    if flash_success:
        alerts += f'<div class="alert alert-success" role="status">{h(flash_success)}</div>'
    if flash_error:
        alerts += f'<div class="alert alert-danger" role="alert">{h(flash_error)}</div>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>{h(title)} | Staff Admin</title>
  <link rel="stylesheet" href="/static/css/main.css">
</head>
<body>
  <div class="admin-shell">
    <aside class="admin-sidebar">
      <div style="padding:4px 10px 16px;border-bottom:1px solid rgba(255,255,255,0.14);margin-bottom:14px;">
        <strong style="color:#fff;font-size:1.05rem;">AGA Staff Admin</strong>
        <div style="font-size:0.78rem;color:#94A3B8;margin-top:4px;">{h(user['name'])}<br><span class="badge" style="margin-top:4px;">{h(role)}</span></div>
      </div>
      <nav aria-label="Admin navigation">{nav_html}</nav>
      <div style="margin-top:24px;padding-top:14px;border-top:1px solid rgba(255,255,255,0.14);display:grid;gap:8px;">
        <a href="/" target="_blank" class="btn btn-sm btn-outline-light">View Public Site ↗</a>
        <form action="/admin/logout" method="post">
          <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
          <button type="submit" class="btn btn-sm btn-outline-light" style="width:100%;">Sign Out</button>
        </form>
      </div>
    </aside>
    <main class="admin-main">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px;flex-wrap:wrap;">
        <span class="badge">{h(settings.APP_ENV.upper())}</span>
      </div>
      {alerts}
      {body_html}
    </main>
  </div>
</body>
</html>"""


def render_admin_dashboard(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str) -> str:
    new_enq = conn.execute("SELECT COUNT(*) AS c FROM enquiries WHERE status='NEW'").fetchone()["c"]
    pub_prod = conn.execute("SELECT COUNT(*) AS c FROM products WHERE status='PUBLISHED'").fetchone()["c"]
    draft_prod = conn.execute("SELECT COUNT(*) AS c FROM products WHERE status='DRAFT'").fetchone()["c"]
    unverified_specs = conn.execute("SELECT COUNT(DISTINCT product_id) AS c FROM product_specs WHERE value IS NULL OR is_verified=0").fetchone()["c"]
    recent_enqs = conn.execute("SELECT * FROM enquiries ORDER BY created_at DESC LIMIT 5").fetchall()

    enq_rows = "".join(
        f'<tr><td class="mono"><a href="/admin/enquiries/{h(e["id"])}">{h(e["reference"])}</a></td><td>{h(e["type"])}</td><td>{h(e["name"])}</td><td><span class="badge">{h(e["status"])}</span></td></tr>'
        for e in recent_enqs
    ) or '<tr><td colspan="4" class="muted">No web/fallback enquiries recorded yet.</td></tr>'

    body = f"""
    <h1>Dashboard</h1>
    <div class="grid-4" style="margin:18px 0 28px;">
      <div class="stat-card"><div class="muted" style="font-size:0.86rem;">New Enquiries</div><div class="stat-value">{new_enq}</div></div>
      <div class="stat-card"><div class="muted" style="font-size:0.86rem;">Published Products</div><div class="stat-value">{pub_prod}</div></div>
      <div class="stat-card"><div class="muted" style="font-size:0.86rem;">Draft Products</div><div class="stat-value">{draft_prod}</div></div>
      <div class="stat-card"><div class="muted" style="font-size:0.86rem;">Products w/ Pending Specs</div><div class="stat-value">{unverified_specs}</div></div>
    </div>
    <div class="card"><div class="card-body">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <h2 style="margin:0;">Recent Enquiries</h2>
        {'<a href="/admin/enquiries" class="btn btn-sm btn-outline">Open Inbox</a>' if has_capability(user["role"], "enquiries.view") else ''}
      </div>
      <div class="table-wrap"><table class="spec-table"><thead><tr><th>Reference</th><th>Type</th><th>Contact</th><th>Status</th></tr></thead><tbody>{enq_rows}</tbody></table></div>
    </div></div>
    """
    return render_admin_layout("Dashboard", body, user, csrf_token, "dashboard")


def render_admin_products(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, q: str = "", status_filter: str = "", flash_s: str = "", flash_e: str = "") -> str:
    sql = """
    SELECT p.*, c.name AS category_name,
           (SELECT COUNT(*) FROM product_images i WHERE i.product_id=p.id) AS img_count,
           (SELECT COUNT(*) FROM product_models m WHERE m.product_id=p.id) AS model_count
    FROM products p JOIN categories c ON c.id=p.category_id WHERE 1=1
    """
    params: List[Any] = []
    if q:
        sql += " AND (lower(p.name) LIKE ? OR lower(coalesce(p.sku,'')) LIKE ?)"
        params.extend([f"%{q.lower()}%", f"%{q.lower()}%"])
    if status_filter:
        sql += " AND p.status = ?"
        params.append(status_filter)
    sql += " ORDER BY p.updated_at DESC"
    rows = conn.execute(sql, params).fetchall()

    can_edit = has_capability(user["role"], "products.edit")
    tr_html = ""
    for r in rows:
        sample_b = '<span class="badge badge-warn">Sample</span>' if r["is_sample"] else ""
        model_b = '<span class="badge badge-avail">3D</span>' if r["model_count"] else '<span class="muted">No 3D</span>'
        actions = f'<a href="/admin/products/{h(r["id"])}" class="btn btn-sm btn-outline">Edit</a>' if can_edit else ""
        tr_html += f"""
        <tr>
          <td><strong>{h(r['name'])}</strong> {sample_b}<div class="mono muted" style="font-size:0.8rem;">{h(r['sku'] or '—')}</div></td>
          <td>{h(r['category_name'])}</td>
          <td><span class="badge">{h(r['status'])}</span></td>
          <td>{model_b} · {r['img_count']} img</td>
          <td>{actions}</td>
        </tr>
        """

    body = f"""
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px;">
      <h1 style="margin:0;">Products Catalog</h1>
      {'<a href="/admin/products/new" class="btn btn-amber">+ Add Product</a>' if can_edit else ''}
    </div>
    <form method="get" style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px;">
      <input type="search" name="q" value="{h(q)}" placeholder="Search name or SKU..." style="max-width:280px;">
      <select name="status" style="max-width:180px;">
        <option value="">All Statuses</option>
        <option value="PUBLISHED" {'selected' if status_filter=='PUBLISHED' else ''}>Published</option>
        <option value="DRAFT" {'selected' if status_filter=='DRAFT' else ''}>Draft</option>
        <option value="ARCHIVED" {'selected' if status_filter=='ARCHIVED' else ''}>Archived</option>
      </select>
      <button type="submit" class="btn btn-primary">Filter</button>
    </form>
    <div class="table-wrap"><table class="spec-table">
      <thead><tr><th>Product / SKU</th><th>Category</th><th>Status</th><th>Media</th><th>Action</th></tr></thead>
      <tbody>{tr_html or '<tr><td colspan="5" class="muted">No products found.</td></tr>'}</tbody>
    </table></div>
    """
    return render_admin_layout("Products", body, user, csrf_token, "products", flash_s, flash_e)


def render_admin_product_editor(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, product_id: Optional[str] = None, flash_s: str = "", flash_e: str = "") -> str:
    cats = conn.execute("SELECT * FROM categories ORDER BY sort_order ASC, name ASC").fetchall()
    p: Dict[str, Any] = {
        "id": "", "slug": "", "sku": "", "name": "", "summary": "", "description": "",
        "category_id": cats[0]["id"] if cats else "", "status": "DRAFT", "availability": "AVAILABLE",
        "materials": [], "connections": [], "sizes": [], "applications": [], "industries": [],
        "pressure_min_bar": "", "pressure_max_bar": "", "pressure_display": "", "temp_range": "",
        "is_featured": 0, "is_sample": 0, "seo_title": "", "seo_description": "",
    }
    specs: List[Dict[str, Any]] = []
    images: List[Dict[str, Any]] = []
    model: Optional[Dict[str, Any]] = None

    if product_id:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not row:
            return render_admin_layout("Product Not Found", '<div class="alert alert-danger">Product not found.</div>', user, csrf_token, "products")
        p = dict(row)
        p["materials"] = json.loads(p.get("materials_json") or "[]")
        p["connections"] = json.loads(p.get("connections_json") or "[]")
        p["sizes"] = json.loads(p.get("sizes_json") or "[]")
        p["applications"] = json.loads(p.get("applications_json") or "[]")
        p["industries"] = json.loads(p.get("industries_json") or "[]")
        specs = [dict(r) for r in conn.execute("SELECT * FROM product_specs WHERE product_id=? ORDER BY sort_order ASC", (product_id,)).fetchall()]
        images = [dict(r) for r in conn.execute("SELECT * FROM product_images WHERE product_id=? ORDER BY sort_order ASC", (product_id,)).fetchall()]
        mr = conn.execute("SELECT * FROM product_models WHERE product_id=?", (product_id,)).fetchone()
        model = dict(mr) if mr else None

    cat_opts = "".join(f'<option value="{h(c["id"])}" {"selected" if c["id"]==p["category_id"] else ""}>{h(c["name"])}</option>' for c in cats)

    blockers: List[str] = []
    if not p["name"]:
        blockers.append("Product name is required.")
    if not p["summary"]:
        blockers.append("Short summary is required.")
    if product_id and not images and not model:
        blockers.append("At least one image or 3D model should be attached before publishing.")
    if p.get("is_sample") and settings.is_production:
        blockers.append("Sample-flagged records cannot be published in production.")
    blocker_box = (
        f'<div class="alert alert-warn"><strong>Pre-publish checklist:</strong><ul style="margin:6px 0 0;padding-left:18px;">{"".join(f"<li>{h(b)}</li>" for b in blockers)}</ul></div>'
        if blockers else '<div class="alert alert-success">Ready to publish.</div>'
    )

    spec_lines = "\n".join(f"{s['group_name']} | {s['label']} | {s['value'] or ''} | {s['unit']} | {1 if s['is_verified'] else 0}" for s in specs)
    action_url = f"/admin/products/{h(product_id)}" if product_id else "/admin/products/new"

    media_section = ""
    if product_id:
        img_list = "".join(
            f'<div style="display:flex;align-items:center;gap:12px;padding:8px;border:1px solid var(--border-200);border-radius:6px;margin-bottom:8px;">'
            f'<img src="{h(img["url"])}" alt="{h(img["alt_text"])}" style="width:72px;height:54px;object-fit:cover;border-radius:4px;">'
            f'<div style="flex:1;"><div>{h(img["alt_text"])}</div><div class="muted" style="font-size:0.8rem;">{h(img["url"])}</div></div>'
            f'<form action="/admin/products/{h(product_id)}/media/delete" method="post"><input type="hidden" name="csrf_token" value="{h(csrf_token)}"><input type="hidden" name="image_id" value="{h(img["id"])}"><button type="submit" class="btn btn-sm btn-outline">Delete</button></form></div>'
            for img in images
        )
        model_info = (
            f'<div class="alert alert-info"><strong>Active 3D GLB:</strong> <span class="mono">{h(model["glb_url"])}</span> ({round((model["size_bytes"] or 0)/1024, 1)} KB) · Verified: {"Yes" if model["verified"] else "No (Illustrative)"}</div>'
            if model else '<p class="muted">No 3D .glb model uploaded yet.</p>'
        )
        media_section = f"""
        <div class="grid-2" style="margin-top:24px;">
          <div class="card"><div class="card-body">
            <h2>Product Images</h2>
            {img_list or '<p class="muted">No images yet.</p>'}
            <form action="/admin/products/{h(product_id)}/image" method="post" enctype="multipart/form-data" class="form-grid" style="margin-top:12px;">
              <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
              <div class="field-group"><label class="field-label">Upload Image (JPG/PNG/WebP, max 10 MB)</label><input type="file" name="image_file" accept=".jpg,.jpeg,.png,.webp" required></div>
              <div class="field-group"><label class="field-label">Descriptive Alt Text (required)</label><input type="text" name="alt_text" maxlength="150" required placeholder="e.g., SS316 Needle Valve, isometric view"></div>
              <button type="submit" class="btn btn-outline btn-sm">Upload Image</button>
            </form>
          </div></div>

          <div class="card"><div class="card-body">
            <h2>Interactive 3D Model (.glb)</h2>
            {model_info}
            <form action="/admin/products/{h(product_id)}/model" method="post" enctype="multipart/form-data" class="form-grid">
              <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
              <div class="field-group"><label class="field-label">Upload glTF 2.0 Binary (.glb, max 10 MB)</label><input type="file" name="glb_file" accept=".glb" required></div>
              <div class="field-group"><label class="field-label">Verification Note (optional)</label><input type="text" name="verified_note" placeholder="e.g., Checked against Rev B drawing"></div>
              <label style="display:flex;gap:8px;font-size:0.9rem;"><input type="checkbox" name="verified" value="1" style="width:auto;min-height:auto;"> Mark 3D dimensions as verified by company</label>
              <button type="submit" class="btn btn-outline btn-sm">Upload 3D Model</button>
            </form>
          </div></div>
        </div>
        """

    hard_delete_btn = ""
    if product_id and has_capability(user["role"], "products.hard_delete"):
        hard_delete_btn = f"""
        <form action="/admin/products/{h(product_id)}/delete" method="post" style="margin-top:16px;" onsubmit="return confirm('Permanently delete this product? This cannot be undone.');">
          <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
          <button type="submit" class="btn btn-danger btn-sm">Hard Delete Product (Super Admin)</button>
        </form>
        """

    body = f"""
    <div style="margin-bottom:12px;"><a href="/admin/products">← Back to Products</a></div>
    <h1>{'Edit Product: ' + h(p['name']) if product_id else 'New Product'}</h1>
    {blocker_box}
    <div class="card"><div class="card-body">
      <form action="{action_url}" method="post" class="form-grid">
        <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Product Name *</label><input type="text" name="name" value="{h(p['name'])}" required></div>
          <div class="field-group"><label class="field-label">Part Code / SKU</label><input type="text" name="sku" value="{h(p.get('sku') or '')}"></div>
        </div>
        <div class="grid-3">
          <div class="field-group"><label class="field-label">URL Slug</label><input type="text" name="slug" value="{h(p['slug'])}" placeholder="auto-generated if blank"></div>
          <div class="field-group"><label class="field-label">Category *</label><select name="category_id">{cat_opts}</select></div>
          <div class="field-group"><label class="field-label">Availability</label>
            <select name="availability">
              <option value="AVAILABLE" {'selected' if p['availability']=='AVAILABLE' else ''}>Available</option>
              <option value="MADE_TO_ORDER" {'selected' if p['availability']=='MADE_TO_ORDER' else ''}>Made to Order</option>
              <option value="ON_REQUEST" {'selected' if p['availability']=='ON_REQUEST' else ''}>On Request</option>
              <option value="DISCONTINUED" {'selected' if p['availability']=='DISCONTINUED' else ''}>Discontinued</option>
            </select>
          </div>
        </div>
        <div class="field-group"><label class="field-label">Short Summary *</label><input type="text" name="summary" value="{h(p['summary'])}" required maxlength="300"></div>
        <div class="field-group"><label class="field-label">Full Technical Description</label><textarea name="description">{h(p['description'])}</textarea></div>
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Materials (comma-separated)</label><input type="text" name="materials_csv" value="{h(', '.join(p['materials']))}"></div>
          <div class="field-group"><label class="field-label">Connections (comma-separated)</label><input type="text" name="connections_csv" value="{h(', '.join(p['connections']))}"></div>
        </div>
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Sizes (comma-separated)</label><input type="text" name="sizes_csv" value="{h(', '.join(p['sizes']))}"></div>
          <div class="field-group"><label class="field-label">Applications (comma-separated)</label><input type="text" name="applications_csv" value="{h(', '.join(p['applications']))}"></div>
        </div>
        <div class="grid-4">
          <div class="field-group"><label class="field-label">Pressure Min (bar)</label><input type="number" step="any" name="pressure_min_bar" value="{h(p['pressure_min_bar'] if p['pressure_min_bar'] is not None else '')}"></div>
          <div class="field-group"><label class="field-label">Pressure Max (bar)</label><input type="number" step="any" name="pressure_max_bar" value="{h(p['pressure_max_bar'] if p['pressure_max_bar'] is not None else '')}"></div>
          <div class="field-group"><label class="field-label">Pressure Display</label><input type="text" name="pressure_display" value="{h(p['pressure_display'])}"></div>
          <div class="field-group"><label class="field-label">Temperature Range</label><input type="text" name="temp_range" value="{h(p['temp_range'])}"></div>
        </div>
        <div class="field-group">
          <label class="field-label">Specification Rows (one per line: Group | Label | Value (blank=Not specified) | Unit | 1=Verified / 0=Unverified)</label>
          <textarea name="specs_lines" rows="5" class="mono" style="font-size:0.85rem;">{h(spec_lines)}</textarea>
        </div>
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Status</label>
            <select name="status">
              <option value="DRAFT" {'selected' if p['status']=='DRAFT' else ''}>Draft</option>
              <option value="PUBLISHED" {'selected' if p['status']=='PUBLISHED' else ''}>Published</option>
              <option value="ARCHIVED" {'selected' if p['status']=='ARCHIVED' else ''}>Archived</option>
            </select>
          </div>
          <div style="display:flex;gap:18px;align-items:center;padding-top:24px;">
            <label style="display:flex;gap:6px;"><input type="checkbox" name="is_featured" value="1" {'checked' if p['is_featured'] else ''} style="width:auto;min-height:auto;"> Featured on Home</label>
            <label style="display:flex;gap:6px;"><input type="checkbox" name="is_sample" value="1" {'checked' if p['is_sample'] else ''} style="width:auto;min-height:auto;"> Flag as Sample Data</label>
          </div>
        </div>
        <div class="grid-2">
          <div class="field-group"><label class="field-label">SEO Title</label><input type="text" name="seo_title" value="{h(p['seo_title'])}"></div>
          <div class="field-group"><label class="field-label">SEO Meta Description</label><input type="text" name="seo_description" value="{h(p['seo_description'])}"></div>
        </div>
        <div><button type="submit" class="btn btn-primary">Save Product</button></div>
      </form>
    </div></div>
    {media_section}
    {hard_delete_btn}
    """
    return render_admin_layout("Product Editor", body, user, csrf_token, "products", flash_s, flash_e)


def render_admin_categories(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, flash_s: str = "", flash_e: str = "") -> str:
    cats = conn.execute("SELECT * FROM categories ORDER BY sort_order ASC, name ASC").fetchall()
    rows_html = "".join(
        f'<tr><td><strong>{h(c["name"])}</strong><div class="mono muted">{h(c["slug"])}</div></td><td>{h(c["description"])}</td><td><span class="badge">{h(c["status"])}</span></td><td>{c["sort_order"]}</td></tr>'
        for c in cats
    )
    body = f"""
    <h1>Categories</h1>
    <div class="grid-2" style="align-items:start;">
      <div class="table-wrap"><table class="spec-table"><thead><tr><th>Name</th><th>Description</th><th>Status</th><th>Order</th></tr></thead><tbody>{rows_html}</tbody></table></div>
      <div class="card"><div class="card-body">
        <h2>Add / Update Category</h2>
        <form action="/admin/categories" method="post" class="form-grid">
          <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
          <div class="field-group"><label class="field-label">Category Name *</label><input type="text" name="name" required></div>
          <div class="field-group"><label class="field-label">Slug (optional)</label><input type="text" name="slug" placeholder="auto-from-name"></div>
          <div class="field-group"><label class="field-label">Description</label><textarea name="description"></textarea></div>
          <div class="grid-2">
            <div class="field-group"><label class="field-label">Sort Order</label><input type="number" name="sort_order" value="10"></div>
            <div class="field-group"><label class="field-label">Status</label><select name="status"><option value="PUBLISHED">Published</option><option value="DRAFT">Draft</option></select></div>
          </div>
          <button type="submit" class="btn btn-primary">Save Category</button>
        </form>
      </div></div>
    </div>
    """
    return render_admin_layout("Categories", body, user, csrf_token, "categories", flash_s, flash_e)


def render_admin_enquiries(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, q: str = "", status: str = "", etype: str = "") -> str:
    sql = """
    SELECT e.*, u.name AS assignee_name,
           (SELECT COUNT(*) FROM enquiry_items i WHERE i.enquiry_id=e.id) AS item_count
    FROM enquiries e LEFT JOIN users u ON u.id=e.assignee_id WHERE 1=1
    """
    params: List[Any] = []
    if q:
        sql += " AND (lower(e.reference) LIKE ? OR lower(e.name) LIKE ? OR lower(e.company) LIKE ? OR lower(e.email) LIKE ?)"
        pat = f"%{q.lower()}%"
        params.extend([pat, pat, pat, pat])
    if status:
        sql += " AND e.status = ?"
        params.append(status)
    if etype:
        sql += " AND e.type = ?"
        params.append(etype)
    sql += " ORDER BY e.created_at DESC"
    rows = conn.execute(sql, params).fetchall()

    tr = "".join(
        f"""
        <tr>
          <td class="mono"><a href="/admin/enquiries/{h(r['id'])}">{h(r['reference'])}</a></td>
          <td>{h(r['type'])}</td>
          <td><strong>{h(r['name'])}</strong><div class="muted" style="font-size:0.84rem;">{h(r['company'] or r['email'])}</div></td>
          <td>{r['item_count']}</td>
          <td><span class="badge">{h(r['status'])}</span></td>
          <td>{h(r['assignee_name'] or 'Unassigned')}</td>
          <td>{time.strftime('%Y-%m-%d %H:%M', time.localtime(r['created_at']))}</td>
        </tr>
        """
        for r in rows
    ) or '<tr><td colspan="7" class="muted">No enquiries match these filters.</td></tr>'

    export_qs = f"?q={h(q)}&status={h(status)}&type={h(etype)}"
    body = f"""
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:16px;">
      <h1 style="margin:0;">Enquiries Inbox</h1>
      <a href="/api/admin/enquiries/export{export_qs}" class="btn btn-amber">Export Filtered CSV</a>
    </div>
    <form method="get" style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px;">
      <input type="search" name="q" value="{h(q)}" placeholder="Search reference, name, company, email..." style="max-width:280px;">
      <select name="type" style="max-width:160px;">
        <option value="">All Types</option>
        <option value="QUOTE" {'selected' if etype=='QUOTE' else ''}>Quote</option>
        <option value="CONTACT" {'selected' if etype=='CONTACT' else ''}>Contact</option>
        <option value="DISTRIBUTOR" {'selected' if etype=='DISTRIBUTOR' else ''}>Distributor</option>
      </select>
      <select name="status" style="max-width:170px;">
        <option value="">All Statuses</option>
        {''.join(f'<option value="{s}" {"selected" if status==s else ""}>{s}</option>' for s in ["NEW","IN_REVIEW","QUOTE_SENT","CLOSED_WON","CLOSED_LOST","SPAM"])}
      </select>
      <button type="submit" class="btn btn-primary">Filter</button>
    </form>
    <div class="table-wrap"><table class="spec-table">
      <thead><tr><th>Reference</th><th>Type</th><th>Customer</th><th>Items</th><th>Status</th><th>Assignee</th><th>Received</th></tr></thead>
      <tbody>{tr}</tbody>
    </table></div>
    """
    return render_admin_layout("Enquiries", body, user, csrf_token, "enquiries")


def render_admin_enquiry_detail(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, enquiry_id: str, flash_s: str = "", flash_e: str = "") -> str:
    enq = conn.execute("SELECT * FROM enquiries WHERE id=?", (enquiry_id,)).fetchone()
    if not enq:
        return render_admin_layout("Not Found", '<div class="alert alert-danger">Enquiry not found.</div>', user, csrf_token, "enquiries")
    items = conn.execute("SELECT * FROM enquiry_items WHERE enquiry_id=?", (enquiry_id,)).fetchall()
    atts = conn.execute("SELECT * FROM enquiry_attachments WHERE enquiry_id=?", (enquiry_id,)).fetchall()
    notes = conn.execute("SELECT * FROM enquiry_notes WHERE enquiry_id=? ORDER BY created_at DESC", (enquiry_id,)).fetchall()
    staff = conn.execute("SELECT id, name, role FROM users WHERE active=1 ORDER BY name ASC").fetchall()

    items_html = "".join(
        f'<tr><td>{h(i["name"])}</td><td class="mono">{h(i["sku"])}</td><td>{i["quantity"]}</td><td>{h(i["options"])}</td><td>{h(i["specs"])} {h(i["notes"])}</td></tr>'
        for i in items
    ) or '<tr><td colspan="5" class="muted">No product line items attached.</td></tr>'

    atts_html = "".join(
        f'<li><a href="/api/admin/attachments/{h(a["id"])}" download>{h(a["original_name"])}</a> ({round(a["size_bytes"]/1024, 1)} KB · {h(a["scan_status"])})</li>'
        for a in atts
    ) or '<li class="muted">No attachments uploaded.</li>'

    notes_html = "".join(
        f'<div style="padding:10px;border-bottom:1px solid var(--border-200);"><strong>{h(n["author_name"])}</strong> <span class="muted" style="font-size:0.8rem;">{time.strftime("%Y-%m-%d %H:%M", time.localtime(n["created_at"]))}</span><div>{h(n["body"])}</div></div>'
        for n in notes
    ) or '<p class="muted">No internal notes yet.</p>'

    staff_opts = '<option value="">Unassigned</option>' + "".join(
        f'<option value="{h(s["id"])}" {"selected" if s["id"]==enq["assignee_id"] else ""}>{h(s["name"])} ({h(s["role"])})</option>'
        for s in staff
    )
    status_opts = "".join(
        f'<option value="{s}" {"selected" if s==enq["status"] else ""}>{s}</option>'
        for s in ["NEW", "IN_REVIEW", "QUOTE_SENT", "CLOSED_WON", "CLOSED_LOST", "SPAM"]
    )

    body = f"""
    <div style="margin-bottom:12px;"><a href="/admin/enquiries">← Back to Enquiries</a></div>
    <h1>Enquiry <span class="mono">{h(enq['reference'])}</span> <span class="badge">{h(enq['status'])}</span></h1>
    <div class="grid-2" style="align-items:start;">
      <div class="card"><div class="card-body">
        <h2>Contact & Project Information</h2>
        <p><strong>Type:</strong> {h(enq['type'])}<br>
           <strong>Name:</strong> {h(enq['name'])}<br>
           <strong>Company:</strong> {h(enq['company'] or '—')}<br>
           <strong>Email:</strong> {h(enq['email'] or '—')}<br>
           <strong>Phone:</strong> {h(enq['phone'] or '—')}<br>
           <strong>Country:</strong> {h(enq['country'] or '—')}<br>
           <strong>Application:</strong> {h(enq['application'] or '—')}<br>
           <strong>Message:</strong> {h(enq['message'] or '—')}</p>
        <h3>Attachments</h3>
        <ul style="padding-left:18px;">{atts_html}</ul>
      </div></div>

      <div class="card"><div class="card-body">
        <h2>Workflow Assignment & Notes</h2>
        <form action="/admin/enquiries/{h(enq['id'])}" method="post" class="form-grid">
          <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
          <div class="field-group"><label class="field-label">Status</label><select name="status">{status_opts}</select></div>
          <div class="field-group"><label class="field-label">Assigned Staff</label><select name="assignee_id">{staff_opts}</select></div>
          <div class="field-group"><label class="field-label">Add Internal Note</label><textarea name="note_body" placeholder="Optional note recorded with timestamp..."></textarea></div>
          <button type="submit" class="btn btn-primary">Update Enquiry</button>
        </form>
        <h3 style="margin-top:18px;">Notes Timeline</h3>
        {notes_html}
      </div></div>
    </div>

    <div class="card" style="margin-top:20px;"><div class="card-body">
      <h2>Requested Line Items</h2>
      <div class="table-wrap"><table class="spec-table"><thead><tr><th>Product</th><th>SKU</th><th>Qty</th><th>Options</th><th>Specs / Notes</th></tr></thead><tbody>{items_html}</tbody></table></div>
    </div></div>
    """
    return render_admin_layout(f"Enquiry {enq['reference']}", body, user, csrf_token, "enquiries", flash_s, flash_e)


def render_admin_resources(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, flash_s: str = "", flash_e: str = "") -> str:
    rows = conn.execute("SELECT * FROM resources ORDER BY updated_at DESC").fetchall()
    can_edit = has_capability(user["role"], "resources.edit")
    tr = "".join(
        f'<tr><td><strong>{h(r["title"])}</strong><div class="muted">{h(r["category"])}</div></td><td><span class="badge">{h(r["type"])}</span></td><td>{h(r["version"])}</td><td>{h(r["status"])}</td></tr>'
        for r in rows
    )
    add_form = ""
    if can_edit:
        add_form = f"""
        <div class="card"><div class="card-body">
          <h2>Add Resource or FAQ</h2>
          <form action="/admin/resources" method="post" enctype="multipart/form-data" class="form-grid">
            <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
            <div class="field-group"><label class="field-label">Title / Question *</label><input type="text" name="title" required></div>
            <div class="grid-2">
              <div class="field-group"><label class="field-label">Type</label>
                <select name="type"><option value="DATASHEET">Datasheet</option><option value="CATALOGUE">Catalogue</option><option value="CERTIFICATE">Certificate</option><option value="GUIDE">Technical Guide</option><option value="FAQ">FAQ</option></select>
              </div>
              <div class="field-group"><label class="field-label">Category Label</label><input type="text" name="category" value="Technical Guides"></div>
            </div>
            <div class="field-group"><label class="field-label">Description</label><textarea name="description"></textarea></div>
            <div class="field-group"><label class="field-label">FAQ Answer (if Type = FAQ)</label><textarea name="faq_answer"></textarea></div>
            <div class="field-group"><label class="field-label">Upload PDF File (optional for FAQ, max 25 MB)</label><input type="file" name="doc_file" accept=".pdf"></div>
            <button type="submit" class="btn btn-primary">Save Resource</button>
          </form>
        </div></div>
        """
    body = f"""
    <h1>Resources & FAQs</h1>
    <div class="grid-2" style="align-items:start;">
      <div class="table-wrap"><table class="spec-table"><thead><tr><th>Title</th><th>Type</th><th>Ver</th><th>Status</th></tr></thead><tbody>{tr}</tbody></table></div>
      {add_form}
    </div>
    """
    return render_admin_layout("Resources", body, user, csrf_token, "resources", flash_s, flash_e)


def render_admin_content(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, flash_s: str = "", flash_e: str = "") -> str:
    site = get_site_settings(conn)
    body = f"""
    <h1>Website Content Blocks</h1>
    <div class="card"><div class="card-body">
      <form action="/admin/content" method="post" class="form-grid">
        <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
        <div class="field-group"><label class="field-label">Hero Headline *</label><input type="text" name="hero_headline" value="{h(site.get('hero_headline',''))}" required></div>
        <div class="field-group"><label class="field-label">Hero Introduction *</label><textarea name="hero_intro" required>{h(site.get('hero_intro',''))}</textarea></div>
        <div class="field-group"><label class="field-label">About Company Story</label><textarea name="about_story">{h(site.get('about_story',''))}</textarea></div>
        <div class="field-group"><label class="field-label">Manufacturing Overview</label><textarea name="manufacturing_overview">{h(site.get('manufacturing_overview',''))}</textarea></div>
        <div class="field-group"><label class="field-label">Distributor Criteria</label><textarea name="distributor_criteria">{h(site.get('distributor_criteria',''))}</textarea></div>
        <button type="submit" class="btn btn-primary">Save Content</button>
      </form>
    </div></div>
    """
    return render_admin_layout("Content", body, user, csrf_token, "content", flash_s, flash_e)


def render_admin_settings(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, flash_s: str = "", flash_e: str = "") -> str:
    site = get_site_settings(conn)
    wa_digits = normalize_whatsapp_number(str(site.get("whatsapp_number", ""))) or ""
    test_link = f"https://wa.me/{wa_digits}?text=Test%20link%20from%20AGA%20Admin" if wa_digits else "#"

    body = f"""
    <h1>Site & WhatsApp Settings</h1>
    <div class="card"><div class="card-body">
      <form action="/admin/settings" method="post" class="form-grid">
        <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Company Name *</label><input type="text" name="company_name" value="{h(site.get('company_name',''))}" required></div>
          <div class="field-group"><label class="field-label">Tagline</label><input type="text" name="tagline" value="{h(site.get('tagline',''))}"></div>
        </div>
        <div class="grid-2">
          <div class="field-group">
            <label class="field-label">WhatsApp Number (digits only with country code, 8–15 digits) *</label>
            <input type="text" name="whatsapp_number" class="mono" value="{h(site.get('whatsapp_number',''))}" required placeholder="e.g., 919930898964">
            <span class="field-help">Active link preview: <a href="{h(test_link)}" target="_blank" rel="noopener noreferrer">Test wa.me/{h(wa_digits)} ↗</a></span>
          </div>
          <div class="field-group"><label class="field-label">Primary Contact Name</label><input type="text" name="primary_contact_name" value="{h(site.get('primary_contact_name',''))}"></div>
        </div>
        <div class="grid-2">
          <div class="field-group"><label class="field-label">Verified Phones (comma-separated)</label><input type="text" name="phones_csv" value="{h(', '.join(site.get('phones') or []))}"></div>
          <div class="field-group"><label class="field-label">Verified Emails (comma-separated)</label><input type="text" name="emails_csv" value="{h(', '.join(site.get('emails') or []))}"></div>
        </div>
        <div class="field-group"><label class="field-label">Optional Google Maps Embed URL (leave blank to hide map)</label><input type="url" name="map_embed_url" value="{h(site.get('map_embed_url',''))}"></div>
        <label style="display:flex;gap:8px;"><input type="checkbox" name="show_sample_banner" value="1" {'checked' if site.get('show_sample_banner') else ''} style="width:auto;min-height:auto;"> Show public sample-data notice banner</label>
        <button type="submit" class="btn btn-primary">Save Settings</button>
      </form>
    </div></div>
    """
    return render_admin_layout("Settings", body, user, csrf_token, "settings", flash_s, flash_e)


def render_admin_users(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str, flash_s: str = "", flash_e: str = "") -> str:
    users = conn.execute("SELECT id, email, name, role, active, last_login_at FROM users ORDER BY created_at ASC").fetchall()
    tr = "".join(
        f"""
        <tr>
          <td><strong>{h(u['name'])}</strong><div class="muted">{h(u['email'])}</div></td>
          <td><span class="badge">{h(u['role'])}</span></td>
          <td>{'Active' if u['active'] else 'Disabled'}</td>
          <td>
            <form action="/admin/users/toggle" method="post" style="display:inline;">
              <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
              <input type="hidden" name="target_id" value="{h(u['id'])}">
              <button type="submit" class="btn btn-sm btn-outline">{'Disable' if u['active'] else 'Enable'}</button>
            </form>
          </td>
        </tr>
        """
        for u in users
    )
    role_opts = "".join(f'<option value="{r}">{r}</option>' for r in ROLES_ORDER)
    body = f"""
    <h1>Staff Users & Roles</h1>
    <div class="grid-2" style="align-items:start;">
      <div class="table-wrap"><table class="spec-table"><thead><tr><th>User</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{tr}</tbody></table></div>
      <div class="card"><div class="card-body">
        <h2>Create Staff Account</h2>
        <form action="/admin/users" method="post" class="form-grid">
          <input type="hidden" name="csrf_token" value="{h(csrf_token)}">
          <div class="field-group"><label class="field-label">Full Name *</label><input type="text" name="name" required></div>
          <div class="field-group"><label class="field-label">Email *</label><input type="email" name="email" required></div>
          <div class="field-group"><label class="field-label">Password (min 12 chars) *</label><input type="password" name="password" minlength="12" required></div>
          <div class="field-group"><label class="field-label">Role</label><select name="role">{role_opts}</select></div>
          <button type="submit" class="btn btn-primary">Create User</button>
        </form>
      </div></div>
    </div>
    """
    return render_admin_layout("Staff Users", body, user, csrf_token, "users", flash_s, flash_e)


def render_admin_audit(conn: sqlite3.Connection, user: Dict[str, Any], csrf_token: str) -> str:
    logs = conn.execute("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 100").fetchall()
    tr = "".join(
        f'<tr><td class="mono" style="font-size:0.82rem;">{time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(l["created_at"]))}</td><td>{h(l["actor_email"])}</td><td><span class="badge">{h(l["action"])}</span></td><td>{h(l["entity"])}</td><td>{h(l["summary"])}</td></tr>'
        for l in logs
    )
    body = f"""
    <h1>Audit Log (Latest 100 Events)</h1>
    <div class="table-wrap"><table class="spec-table"><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Summary</th></tr></thead><tbody>{tr}</tbody></table></div>
    """
    return render_admin_layout("Audit Log", body, user, csrf_token, "audit")
