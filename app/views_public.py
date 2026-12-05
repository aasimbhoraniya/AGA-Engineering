"""Public page renderers for AGA Engineering."""

import json
import sqlite3
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

from .config import settings
from .db import get_site_settings, query_products
from .security import h
from .views_shared import (
    WHATSAPP_ICON_SVG,
    availability_badge,
    render_product_card,
    render_public_layout,
    talk_to_engineer_href,
)
from .whatsapp import normalize_whatsapp_number


def _get_published_categories(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM categories WHERE status = 'PUBLISHED' ORDER BY sort_order ASC, name ASC"
    ).fetchall()
    return [dict(r) for r in rows]


def render_home_page(conn: sqlite3.Connection) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    featured_products = query_products(conn, sort="relevance", page=1, per_page=6)["items"]
    industries = [dict(r) for r in conn.execute("SELECT * FROM industries WHERE status='PUBLISHED' ORDER BY sort_order ASC").fetchall()]
    resources = [dict(r) for r in conn.execute("SELECT * FROM resources WHERE status='PUBLISHED' AND type != 'FAQ' ORDER BY updated_at DESC LIMIT 3").fetchall()]

    company = site.get("company_name", "AGA Engineering")
    wa_href = talk_to_engineer_href(site)
    certs = site.get("certifications") or []

    cat_cards = "".join(
        f"""
        <article class="card">
          <a href="/products/{h(c['slug'])}" class="card-thumb">
            <img src="{h(c['image_url'] or '/static/images/products/needle-valve.png')}" alt="{h(c['name'])} category" width="800" height="600" loading="lazy">
          </a>
          <div class="card-body">
            <h3><a href="/products/{h(c['slug'])}" style="color:var(--navy-900);">{h(c['name'])}</a></h3>
            <p class="muted" style="font-size:0.9rem;">{h(c['description'])}</p>
            <div class="card-actions">
              <a href="/products/{h(c['slug'])}" class="btn btn-outline btn-sm" style="width:100%;">Explore {h(c['name'])}</a>
            </div>
          </div>
        </article>
        """
        for c in categories
    )

    cert_cards = "".join(
        f"""
        <div class="card">
          <div class="card-body">
            <span class="badge badge-avail">{h(cert.get('code',''))}</span>
            <h3 style="margin-top:4px;">{h(cert.get('title',''))}</h3>
            <p class="muted" style="font-size:0.88rem;margin-bottom:4px;">Issuer: {h(cert.get('issuer',''))} · Cert No: <span class="mono">{h(cert.get('cert_no',''))}</span></p>
            <p style="font-size:0.88rem;margin-bottom:0;">{h(cert.get('scope',''))}</p>
          </div>
        </div>
        """
        for cert in certs
    )

    ind_chips = "".join(
        f'<a href="/industries/{h(ind["slug"])}" class="btn btn-outline btn-sm">{h(ind["name"])} →</a>'
        for ind in industries
    )

    res_rows = "".join(
        f"""
        <div class="card"><div class="card-body">
          <span class="badge">{h(r['type'])}</span>
          <h3>{h(r['title'])}</h3>
          <p class="muted" style="font-size:0.88rem;">{h(r['description'])}</p>
          <a href="{h(r['file_url'])}" download class="btn btn-outline btn-sm">Download ({h(round((r['size_bytes'] or 0)/1024/1024, 2))} MB)</a>
        </div></div>
        """
        for r in resources
    )

    body = f"""
    <section class="hero-band">
      <div class="container hero-grid">
        <div>
          <span class="badge badge-warn" style="margin-bottom:12px;">Manufacturer, Supplier & Exporter · Mumbai & Palghar, India</span>
          <h1>{h(site.get('hero_headline',''))}</h1>
          <p>{h(site.get('hero_intro',''))}</p>
          <div class="hero-actions">
            <a href="/products" class="btn btn-amber">Browse Products</a>
            <a href="/quote" class="btn btn-outline-light">Request a Quote</a>
            <a href="{h(wa_href)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp">{WHATSAPP_ICON_SVG} Talk to an Engineer</a>
          </div>
        </div>
        <div class="hero-card">
          <img src="/static/images/products/manifold-valve-5way.png" alt="AGA Engineering 5-Way Instrumentation Manifold Valve isometric view" width="800" height="600" style="border-radius:8px;margin-bottom:12px;">
          <div style="font-size:0.88rem;color:#DCE6F0;">
            <strong>Interactive 3D & Instant WhatsApp RFQs</strong><br>
            Inspect valve & fitting geometry in 3D, verify pressure/material specs, and send multi-SKU quote requests straight to our sales engineering desk.
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <div>
            <h2>Product Categories</h2>
            <p class="muted" style="margin-bottom:0;">Instrumentation, hydraulic, and pneumatic fittings, valves, manifolds, and accessories.</p>
          </div>
          <a href="/products" class="btn btn-outline btn-sm">View Full Directory →</a>
        </div>
        <div class="grid-3">{cat_cards}</div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <div>
            <h2>Featured Engineering Products</h2>
            <p class="muted" style="margin-bottom:0;">Explore specifications, inspect 3D models where available, and add multiple items to one quote.</p>
          </div>
          <a href="/products" class="btn btn-primary btn-sm">Filter All Products</a>
        </div>
        <div class="grid-3">{''.join(render_product_card(p) for p in featured_products)}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <div>
            <h2>Quality Certifications & Standards</h2>
            <p class="muted" style="margin-bottom:0;">Verified management systems and Pressure Equipment Directive certifications supplied by {h(company)}.</p>
          </div>
          <a href="/about" class="btn btn-outline btn-sm">Quality & Manufacturing →</a>
        </div>
        <div class="grid-2">{cert_cards}</div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="grid-2" style="align-items:center;">
          <div>
            <h2>Manufacturing & Quality Process</h2>
            <p>{h(site.get('manufacturing_overview',''))}</p>
            <ul style="padding-left:18px;margin-bottom:16px;">
              <li>Two manufacturing units in India (Jogeshwari & Palghar, Maharashtra)</li>
              <li>CNC lathes, single-spindle auto screw machines, capstan lathes & thread rolling</li>
              <li>In-house cleaning, drying, hygienic assembly, and HSE-compliant testing</li>
              <li>{h(site.get('warranty_statement',''))}</li>
            </ul>
            <a href="/about" class="btn btn-primary">Explore Facilities & QA</a>
          </div>
          <div>
            <h2>Industries Served</h2>
            <p class="muted">Select an industry to view relevant component applications and product lines.</p>
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px;">{ind_chips}</div>
            <div class="card">
              <div class="card-body">
                <h3>Partner as a Regional Distributor</h3>
                <p class="muted" style="font-size:0.9rem;">{h(site.get('distributor_criteria',''))}</p>
                <a href="/distributors" class="btn btn-outline btn-sm">Distributor Enquiries →</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <h2>Technical Catalogues & Resources</h2>
          <a href="/resources" class="btn btn-outline btn-sm">All Resources & FAQs →</a>
        </div>
        <div class="grid-3">{res_rows}</div>
      </div>
    </section>
    """

    org_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": company,
        "url": settings.PUBLIC_SITE_URL,
        "email": (site.get("emails") or ["sales@agaengg.com"])[0],
        "telephone": (site.get("phones") or ["+91-9930898964"])[0],
    }

    return render_public_layout(
        title=f"{company} — Instrumentation Valves, Tube Fittings & Manifolds",
        description=site.get("hero_intro", ""),
        body_html=body,
        site=site,
        categories=categories,
        active_nav="home",
        canonical_path="/",
        json_ld_objects=[org_ld],
    )


def render_products_directory(
    conn: sqlite3.Connection,
    params: Dict[str, List[str]],
    category_slug: str = "",
) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)

    q = (params.get("q") or [""])[0].strip()
    materials = params.get("material", [])
    connections = params.get("connection", [])
    sizes = params.get("size", [])
    applications = params.get("application", [])
    sort = (params.get("sort") or ["relevance"])[0]
    unit = (params.get("unit") or ["bar"])[0]
    page = max(1, int((params.get("page") or ["1"])[0] or "1"))

    def parse_float(val: str) -> Optional[float]:
        try:
            return float(val) if val.strip() else None
        except ValueError:
            return None

    p_min_raw = (params.get("pmin") or [""])[0]
    p_max_raw = (params.get("pmax") or [""])[0]
    p_min = parse_float(p_min_raw)
    p_max = parse_float(p_max_raw)
    if unit == "psi":
        p_min_bar = (p_min / 14.5038) if p_min is not None else None
        p_max_bar = (p_max / 14.5038) if p_max is not None else None
    else:
        p_min_bar = p_min
        p_max_bar = p_max

    res = query_products(
        conn,
        q=q,
        category_slug=category_slug,
        materials=materials,
        connections=connections,
        sizes=sizes,
        applications=applications,
        min_pressure_bar=p_min_bar,
        max_pressure_bar=p_max_bar,
        sort=sort,
        page=page,
        per_page=12,
    )

    active_cat = next((c for c in categories if c["slug"] == category_slug), None)
    page_heading = active_cat["name"] if active_cat else "Industrial Product Directory"
    page_desc = active_cat["description"] if active_cat else "Search and filter AGA Engineering valves, tube fittings, manifolds, pipe fittings, and instrumentation accessories."

    facets = res["facets"]
    has_filters = bool(q or category_slug or materials or connections or sizes or applications or p_min is not None or p_max is not None)

    def checkbox_group(title: str, param_name: str, counts: Dict[str, int], selected: List[str], open_default: bool = True) -> str:
        if not counts:
            return ""
        sel_lower = {s.lower() for s in selected}
        opts_html = "".join(
            f"""
            <div class="filter-option">
              <label>
                <input type="checkbox" name="{h(param_name)}" value="{h(val)}" {'checked' if val.lower() in sel_lower else ''}>
                <span>{h(val)}</span>
              </label>
              <span class="muted mono" style="font-size:0.8rem;">({cnt})</span>
            </div>
            """
            for val, cnt in sorted(counts.items(), key=lambda x: (-x[1], x[0].lower()))
        )
        return f"""
        <details class="filter-group" {'open' if open_default else ''}>
          <summary>{h(title)}</summary>
          <div style="margin-top:6px;max-height:210px;overflow-y:auto;">{opts_html}</div>
        </details>
        """

    cat_links = "".join(
        f'<div class="filter-option"><a href="/products/{h(c["slug"])}" style="font-weight:{"700" if c["slug"]==category_slug else "400"};">{h(c["name"])}</a><span class="muted mono" style="font-size:0.8rem;">({facets.get("categories",{}).get(c["slug"],0)})</span></div>'
        for c in categories
    )

    # Active chips
    chips: List[str] = []
    if q:
        chips.append(f'<span class="chip-remove">Search: "{h(q)}"</span>')
    if active_cat:
        chips.append(f'<span class="chip-remove">Category: {h(active_cat["name"])}</span>')
    for lbl, vals in [("Material", materials), ("Connection", connections), ("Size", sizes), ("Application", applications)]:
        for v in vals:
            chips.append(f'<span class="chip-remove">{h(lbl)}: {h(v)}</span>')
    if p_min is not None or p_max is not None:
        chips.append(f'<span class="chip-remove">Pressure ({h(unit)}): {h(p_min_raw or "0")} – {h(p_max_raw or "∞")}</span>')
    chips_html = (
        f'<div class="active-chips">{"".join(chips)} <a href="/products" class="btn btn-sm btn-outline">Clear all filters</a></div>'
        if chips
        else ""
    )

    cards_html = (
        f'<div class="grid-3">{"".join(render_product_card(p) for p in res["items"])}</div>'
        if res["items"]
        else """
        <div class="alert alert-info">
          <h3>No products match your current filters.</h3>
          <p>Try clearing one or more specification filters, or contact our engineering team for custom manufacturing requirements.</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <a href="/products" class="btn btn-primary btn-sm">Clear All Filters</a>
            <a href="/contact" class="btn btn-outline btn-sm">Ask Our Engineering Team</a>
          </div>
        </div>
        """
    )

    # Pagination
    pag_links: List[str] = []
    base_params = {k: v for k, v in params.items() if k != "page"}
    for pg in range(1, res["total_pages"] + 1):
        p_copy = dict(base_params)
        p_copy["page"] = [str(pg)]
        qs = urlencode(p_copy, doseq=True)
        cls = "btn btn-primary btn-sm" if pg == res["page"] else "btn btn-outline btn-sm"
        pag_links.append(f'<a href="?{qs}" class="{cls}" aria-current="{"page" if pg == res["page"] else "false"}">{pg}</a>')
    pagination_html = f'<nav aria-label="Pagination" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:24px;">{"".join(pag_links)}</nav>' if res["total_pages"] > 1 else ""

    base_action = f"/products/{h(category_slug)}" if category_slug else "/products"

    body = f"""
    <section class="section" style="padding-top:28px;">
      <div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a> / <a href="/products">Products</a> {f'/ <span aria-current="page">{h(active_cat["name"])}</span>' if active_cat else ''}
        </nav>

        <div class="section-header">
          <div>
            <h1>{h(page_heading)}</h1>
            <p class="muted" style="margin-bottom:0;">{h(page_desc)}</p>
          </div>
          <div role="status" aria-live="polite" class="mono muted" style="font-size:0.9rem;">
            Showing {len(res['items'])} of {res['total']} products
          </div>
        </div>

        <form action="{base_action}" method="get" style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:20px;">
          <label for="dir-search" class="sr-only">Search products by name, part code, material, or application</label>
          <input id="dir-search" name="q" type="search" value="{h(q)}" placeholder="Search by product name, SKU (e.g. AGA-MV5), material, or connection..." style="flex:1 1 280px;">
          <select name="sort" aria-label="Sort products" style="width:auto;min-width:170px;">
            <option value="relevance" {'selected' if sort=='relevance' else ''}>Sort: Featured / Relevance</option>
            <option value="name_asc" {'selected' if sort=='name_asc' else ''}>Name (A → Z)</option>
            <option value="name_desc" {'selected' if sort=='name_desc' else ''}>Name (Z → A)</option>
            <option value="pressure_desc" {'selected' if sort=='pressure_desc' else ''}>Max Pressure (High → Low)</option>
            <option value="newest" {'selected' if sort=='newest' else ''}>Newest First</option>
          </select>
          <button type="submit" class="btn btn-primary">Search</button>
          <button type="button" id="btn-open-filters" class="btn btn-outline mobile-menu-btn" style="width:auto;padding:0 14px;">Filters</button>
        </form>

        {chips_html}

        <div class="directory-layout">
          <aside id="directory-filter-sidebar" class="filter-sidebar" aria-label="Product specification filters">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <h2 style="font-size:1.05rem;margin:0;">Specification Filters</h2>
              <button type="button" id="btn-close-filters" class="btn btn-sm btn-outline mobile-menu-btn" style="width:auto;padding:0 10px;">Done</button>
            </div>
            <form action="{base_action}" method="get">
              <input type="hidden" name="q" value="{h(q)}">
              <input type="hidden" name="sort" value="{h(sort)}">
              <details class="filter-group" open>
                <summary>Product Type / Category</summary>
                <div style="margin-top:6px;">
                  <div class="filter-option"><a href="/products">All Categories</a></div>
                  {cat_links}
                </div>
              </details>
              {checkbox_group("Material", "material", facets.get("materials", {}), materials, True)}
              {checkbox_group("Connection Type", "connection", facets.get("connections", {}), connections, True)}
              <details class="filter-group" open>
                <summary>Pressure Range</summary>
                <div style="margin-top:8px;display:grid;gap:8px;">
                  <div style="display:flex;gap:8px;align-items:center;">
                    <label><input type="radio" name="unit" value="bar" {'checked' if unit=='bar' else ''}> bar</label>
                    <label><input type="radio" name="unit" value="psi" {'checked' if unit=='psi' else ''}> psi</label>
                  </div>
                  <div style="display:flex;gap:8px;">
                    <input type="number" step="any" name="pmin" value="{h(p_min_raw)}" placeholder="Min" aria-label="Minimum pressure">
                    <input type="number" step="any" name="pmax" value="{h(p_max_raw)}" placeholder="Max" aria-label="Maximum pressure">
                  </div>
                </div>
              </details>
              {checkbox_group("Size", "size", facets.get("sizes", {}), sizes, False)}
              {checkbox_group("Application", "application", facets.get("applications", {}), applications, False)}
              <div style="display:flex;gap:8px;margin-top:14px;">
                <button type="submit" class="btn btn-primary btn-sm" style="flex:1;">Apply Filters</button>
                <a href="/products" class="btn btn-outline btn-sm">Reset</a>
              </div>
            </form>
          </aside>

          <div>
            {cards_html}
            {pagination_html}
          </div>
        </div>
      </div>
    </section>
    """

    return render_public_layout(
        title=active_cat["seo_title"] if active_cat and active_cat.get("seo_title") else f"{page_heading} | {site.get('company_name','AGA Engineering')}",
        description=page_desc,
        body_html=body,
        site=site,
        categories=categories,
        active_nav="products",
        canonical_path=f"/products/{category_slug}" if category_slug else "/products",
        noindex=has_filters,
    )


def render_product_detail(conn: sqlite3.Connection, category_slug: str, product_slug: str) -> Optional[str]:
    row = conn.execute(
        """
        SELECT p.*, c.slug AS category_slug, c.name AS category_name
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.slug = ? AND p.status = 'PUBLISHED' AND c.status = 'PUBLISHED'
        """,
        (product_slug,),
    ).fetchone()
    if not row:
        return None

    p = dict(row)
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    company = site.get("company_name", "AGA Engineering")

    specs = [dict(r) for r in conn.execute("SELECT * FROM product_specs WHERE product_id = ? ORDER BY sort_order ASC", (p["id"],)).fetchall()]
    options = [dict(r) for r in conn.execute("SELECT * FROM product_options WHERE product_id = ?", (p["id"],)).fetchall()]
    images = [dict(r) for r in conn.execute("SELECT * FROM product_images WHERE product_id = ? ORDER BY sort_order ASC", (p["id"],)).fetchall()]
    model_row = conn.execute("SELECT * FROM product_models WHERE product_id = ?", (p["id"],)).fetchone()
    model = dict(model_row) if model_row else None
    resources = [
        dict(r)
        for r in conn.execute(
            """
            SELECT r.* FROM resources r
            JOIN product_resources pr ON pr.resource_id = r.id
            WHERE pr.product_id = ? AND r.status = 'PUBLISHED'
            """,
            (p["id"],),
        ).fetchall()
    ]

    # Related products
    rel_ids = json.loads(p.get("related_ids_json") or "[]")
    related: List[Dict[str, Any]] = []
    if rel_ids:
        placeholders = ",".join("?" for _ in rel_ids)
        rel_rows = conn.execute(
            f"""
            SELECT p.*, c.slug AS category_slug, c.name AS category_name,
                   (SELECT url FROM product_images img WHERE img.product_id = p.id ORDER BY img.sort_order ASC LIMIT 1) AS primary_image,
                   (SELECT alt_text FROM product_images img WHERE img.product_id = p.id ORDER BY img.sort_order ASC LIMIT 1) AS primary_alt
            FROM products p JOIN categories c ON c.id = p.category_id
            WHERE p.id IN ({placeholders}) AND p.status = 'PUBLISHED'
            """,
            rel_ids,
        ).fetchall()
        related = [dict(r) for r in rel_rows]
    if not related:
        related = [
            item for item in query_products(conn, category_slug=p["category_slug"], per_page=4)["items"]
            if item["id"] != p["id"]
        ][:3]
    for r in related:
        r["materials"] = json.loads(r.get("materials_json") or "[]")
        r["connections"] = json.loads(r.get("connections_json") or "[]")

    # Media stage (3D viewer + smooth multi-slide gallery fallback)
    gallery_imgs = images or [{"url": "/static/images/products/needle-valve.png", "alt_text": f"{p['name']}, product view"}]
    primary_img = gallery_imgs[0]["url"]
    primary_alt = gallery_imgs[0]["alt_text"]

    slides_html = "".join(
        f'<div class="gallery-slide"><img src="{h(img["url"])}" alt="{h(img["alt_text"])}" width="800" height="600" data-lightbox-img="{h(img["url"])}" data-lightbox-alt="{h(img["alt_text"])}"></div>'
        for img in gallery_imgs
    )
    dots_html = "".join(
        f'<button type="button" class="gallery-dot {"active" if i==0 else ""}" data-slide-dot="{i}" aria-label="View photo {i+1} of {len(gallery_imgs)}"></button>'
        for i in range(len(gallery_imgs))
    )
    gallery_slider_html = f"""
    <div class="gallery-slider" data-gallery-slider>
      <div class="gallery-slider-viewport">
        <div class="gallery-slider-track" data-slider-track>{slides_html}</div>
        {f'<button type="button" class="gallery-nav-btn prev" data-slide-prev aria-label="Previous photo">‹</button><button type="button" class="gallery-nav-btn next" data-slide-next aria-label="Next photo">›</button>' if len(gallery_imgs) > 1 else ''}
      </div>
      {f'<div class="gallery-dots">{dots_html}</div>' if len(gallery_imgs) > 1 else ''}
    </div>
    """

    if model:
        model_notice = (
            f"Dimensions verified by {h(company)}. {h(model['verified_note'])}"
            if model.get("verified")
            else "Illustrative 3D model, not an engineering drawing. Check the datasheet or contact our team for certified manufacturing dimensions."
        )
        media_html = f"""
        <div class="viewer-shell">
          <div data-3d-panel class="step-panel-active">
            <div data-3d-viewer data-glb-url="{h(model['glb_url'])}" data-product-slug="{h(p['slug'])}">
              <div class="viewer-topbar">
                <span class="mono muted" style="font-size:0.78rem;font-weight:600;">3D STAGE BACKGROUND:</span>
                <div class="bg-swatch-row" role="group" aria-label="3D Showcase Background">
                  <button type="button" class="bg-swatch-btn active" data-bg-choice="studio" aria-pressed="true"><span class="bg-dot" style="background:#E6ECF2;"></span>Studio</button>
                  <button type="button" class="bg-swatch-btn" data-bg-choice="white" aria-pressed="false"><span class="bg-dot" style="background:#FFFFFF;"></span>White</button>
                  <button type="button" class="bg-swatch-btn" data-bg-choice="grid" aria-pressed="false"><span class="bg-dot" style="background:#E2E8F0;"></span>Eng Grid</button>
                  <button type="button" class="bg-swatch-btn" data-bg-choice="blueprint" aria-pressed="false"><span class="bg-dot" style="background:#0B2A4A;"></span>Blueprint</button>
                  <button type="button" class="bg-swatch-btn" data-bg-choice="dark" aria-pressed="false"><span class="bg-dot" style="background:#0F172A;"></span>Dark</button>
                </div>
              </div>
              <div class="viewer-stage bg-studio" data-viewer-stage>
                <canvas class="viewer-canvas" data-viewer-canvas tabindex="0" aria-label="Interactive 3D model of {h(p['name'])}. Drag to rotate, Shift+drag or right-drag to pan, scroll or pinch to zoom, arrow keys to orbit."></canvas>
                <div class="viewer-overlay-loading" data-viewer-loading>
                  <div class="loading-thumb-frame">
                    <img src="{h(primary_img)}" alt="{h(primary_alt)}" width="180" height="135">
                  </div>
                  <div data-viewer-status class="mono" style="font-size:0.85rem;">Loading 3D view...</div>
                  <div class="progress-track"><div class="progress-fill" data-viewer-progress></div></div>
                </div>
                <div class="viewer-hint" data-viewer-hint>Drag to rotate · Right-drag to pan · Scroll/pinch to zoom</div>
                <div class="viewer-telemetry mono" data-viewer-telemetry hidden></div>
                <div class="viewer-toolbar">
                  <button type="button" class="viewer-btn" data-3d-reset aria-label="Reset view">Reset</button>
                  <button type="button" class="viewer-btn" data-3d-zoom-in aria-label="Zoom in">+</button>
                  <button type="button" class="viewer-btn" data-3d-zoom-out aria-label="Zoom out">−</button>
                  <button type="button" class="viewer-btn" data-3d-wireframe aria-pressed="false">Wireframe</button>
                  <button type="button" class="viewer-btn" data-3d-autorotate aria-pressed="false">Auto-rotate</button>
                  <button type="button" class="viewer-btn" data-3d-snapshot aria-label="Save 3D snapshot PNG">Snapshot</button>
                  <button type="button" class="viewer-btn" data-3d-fullscreen aria-pressed="false">Fullscreen</button>
                </div>
              </div>
              <div class="viewer-presets" role="group" aria-label="3D Camera Angle Presets">
                <span class="mono muted" style="font-size:0.78rem;margin-right:4px;">VIEW PRESETS:</span>
                <button type="button" class="viewer-btn" data-3d-preset="iso">Isometric</button>
                <button type="button" class="viewer-btn" data-3d-preset="front">Front</button>
                <button type="button" class="viewer-btn" data-3d-preset="top">Top</button>
                <button type="button" class="viewer-btn" data-3d-preset="side">Side</button>
              </div>
              <div class="sr-only" aria-live="polite" data-viewer-live></div>
            </div>
            <div class="viewer-notice">{model_notice}</div>
          </div>

          <div data-gallery-panel hidden style="padding:14px;" class="step-panel-active">
            <div class="alert alert-info" data-3d-fallback-notice hidden></div>
            {gallery_slider_html}
          </div>
        </div>
        <div class="thumb-strip" role="tablist" aria-label="Product media views">
          <button type="button" class="thumb-btn active" data-tab-3d>3D View</button>
          <button type="button" class="thumb-btn" data-tab-gallery>Photos ({len(gallery_imgs)})</button>
        </div>
        """
    else:
        media_html = f"""
        <div class="viewer-shell" style="padding:14px;">
          {gallery_slider_html}
          <div class="viewer-notice" style="margin-top:10px;border-radius:6px;">Standard product photography shown. Interactive 3D CAD preview is not published for this item.</div>
        </div>
        """

    # Option dropdowns grouped by label
    grouped_opts: Dict[str, List[str]] = {}
    for opt in options:
        grouped_opts.setdefault(opt["label"], []).append(opt["value"])
    option_selectors = "".join(
        f"""
        <div class="field-group">
          <label class="field-label" for="opt-{h(lbl.lower().replace(' ','-'))}">{h(lbl)}</label>
          <select id="opt-{h(lbl.lower().replace(' ','-'))}" data-pdp-option data-option-label="{h(lbl)}">
            {''.join(f'<option value="{h(v)}">{h(v)}</option>' for v in vals)}
          </select>
        </div>
        """
        for lbl, vals in grouped_opts.items()
    )

    # Specs table (explicitly marking unknown/unverified)
    specs_rows = ""
    for sp in specs:
        if sp.get("value") and sp.get("is_verified", 1):
            val_cell = f'<span class="mono">{h(sp["value"])} {h(sp["unit"])}</span>'
        else:
            ask_href = f'/quote?ask={h(p["slug"])}'
            val_cell = f'<span class="muted">Not specified.</span> <a href="{ask_href}">Ask our team</a>'
        specs_rows += f"<tr><th>{h(sp['group_name'])} — {h(sp['label'])}</th><td>{val_cell}</td></tr>"

    if p.get("pressure_max_bar") is not None:
        specs_rows += (
            f'<tr><th>Normalized Max Pressure '
            f'(<button type="button" class="btn btn-sm btn-outline" data-unit-toggle="bar" aria-pressed="true" style="min-height:26px;padding:2px 8px;">bar</button> '
            f'<button type="button" class="btn btn-sm btn-outline" data-unit-toggle="psi" aria-pressed="false" style="min-height:26px;padding:2px 8px;">psi</button>)</th>'
            f'<td class="mono" data-pressure-bar="{h(p["pressure_max_bar"])}">{h(p["pressure_max_bar"])} bar</td></tr>'
        )

    ask_wa = talk_to_engineer_href(site, f"Hello {company} team, I have a technical question about {p['name']} ({p.get('sku','')}).")
    sample_notice = (
        '<div class="alert alert-warn"><strong>Sample Record:</strong> Some specifications for this configured product are awaiting verified engineering input.</div>'
        if p.get("is_sample")
        else ""
    )

    downloads_html = (
        "".join(
            f'<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-bottom:1px solid var(--border-200);">'
            f'<div><strong>{h(r["title"])}</strong><div class="muted" style="font-size:0.84rem;">{h(r["type"])} · PDF · {h(round((r["size_bytes"] or 0)/1024/1024, 2))} MB</div></div>'
            f'<a href="{h(r["file_url"])}" download class="btn btn-outline btn-sm">Download</a></div>'
            for r in resources
        )
        or '<div style="padding:14px;" class="muted">No product-specific files linked yet. Check the <a href="/resources">Resources Library</a>.</div>'
    )

    body = f"""
    <section class="section" style="padding-top:24px;">
      <div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a> / <a href="/products">Products</a> / <a href="/products/{h(p['category_slug'])}">{h(p['category_name'])}</a> / <span aria-current="page">{h(p['name'])}</span>
        </nav>

        {sample_notice}

        <div class="pdp-grid">
          <div>{media_html}</div>

          <div data-pdp-quote-box>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px;">
              {f'<span class="badge mono">{h(p["sku"])}</span> <button type="button" class="btn btn-sm btn-outline" data-copy-sku="{h(p["sku"])}" style="min-height:28px;padding:2px 10px;font-size:0.78rem;">Copy SKU</button>' if p.get("sku") else ''}
              {availability_badge(p.get("availability","AVAILABLE"))}
              {'<span class="badge badge-avail">3D Available</span>' if model else ''}
              <button type="button" class="btn btn-sm btn-outline" onclick="window.print()" style="min-height:28px;padding:2px 10px;font-size:0.78rem;margin-left:auto;">Print Spec Sheet</button>
            </div>
            <div class="sr-only" data-track-recent data-recent-slug="{h(p['slug'])}" data-recent-cat="{h(p['category_slug'])}" data-recent-name="{h(p['name'])}" data-recent-img="{h(primary_img)}"></div>
            <h1>{h(p['name'])}</h1>
            <p style="font-size:1.03rem;">{h(p['summary'])}</p>
            <p class="muted">{h(p['description'])}</p>

            <div class="card" style="margin-top:16px;">
              <div class="card-body">
                <h2 style="font-size:1.05rem;">Configure & Add to Quote</h2>
                <div class="form-grid">
                  {option_selectors}
                  <div class="field-group">
                    <label class="field-label" for="pdp-qty">Quantity</label>
                    <input id="pdp-qty" type="number" min="1" max="999999" value="1" data-pdp-qty style="max-width:140px;">
                  </div>
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">
                  <button type="button" class="btn btn-amber" style="flex:1;"
                    data-add-quote
                    data-product-id="{h(p['id'])}"
                    data-product-slug="{h(p['slug'])}"
                    data-category-slug="{h(p['category_slug'])}"
                    data-product-name="{h(p['name'])}"
                    data-product-sku="{h(p.get('sku') or '')}">Add to Quote</button>
                  <a href="{h(ask_wa)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp" style="flex:1;">{WHATSAPP_ICON_SVG} Ask on WhatsApp</a>
                </div>
                <div class="alert alert-success" data-pdp-added-panel hidden style="margin-top:10px;margin-bottom:0;">
                  Added to your quote. <a href="/quote"><strong>View Quote & Send →</strong></a> or keep browsing.
                </div>
              </div>
            </div>
          </div>
        </div>

        <div style="margin-top:40px;">
          <h2>Technical Specifications</h2>
          <div class="table-wrap">
            <table class="spec-table">
              <tbody>
                <tr><th>Materials Available</th><td>{h(', '.join(json.loads(p['materials_json'] or '[]')) or 'Not specified')}</td></tr>
                <tr><th>End Connections</th><td>{h(', '.join(json.loads(p['connections_json'] or '[]')) or 'Not specified')}</td></tr>
                <tr><th>Size Range</th><td>{h(', '.join(json.loads(p['sizes_json'] or '[]')) or 'Not specified')}</td></tr>
                <tr><th>Pressure Rating</th><td class="mono">{h(p['pressure_display'] or 'Not specified — Ask our team')}</td></tr>
                <tr><th>Temperature Range</th><td class="mono">{h(p['temp_range'] or 'Not specified — Ask our team')}</td></tr>
                {specs_rows}
              </tbody>
            </table>
          </div>
        </div>

        <div style="margin-top:36px;">
          <h2>Datasheets & Downloads</h2>
          <div class="card">{downloads_html}</div>
        </div>

        {f'<div style="margin-top:40px;"><h2>Related Products</h2><div class="grid-3">{"".join(render_product_card(rp) for rp in related)}</div></div>' if related else ''}
        <div id="recently-viewed-section" hidden style="margin-top:40px;">
          <h2>Recently Viewed Products</h2>
          <div id="recently-viewed-grid" class="grid-4"></div>
        </div>
      </div>
    </section>

    <div id="gallery-lightbox" class="lightbox-backdrop" hidden role="dialog" aria-modal="true" aria-label="Product photo zoom">
      <div class="lightbox-content">
        <button type="button" id="lightbox-close" class="btn btn-amber btn-sm" style="margin-bottom:10px;">Close Zoom (Esc)</button>
        <img id="lightbox-img" src="" alt="">
      </div>
    </div>

    <div class="mobile-sticky-bar">
      <button type="button" class="btn btn-amber" style="flex:1;"
        data-add-quote
        data-product-id="{h(p['id'])}"
        data-product-slug="{h(p['slug'])}"
        data-category-slug="{h(p['category_slug'])}"
        data-product-name="{h(p['name'])}"
        data-product-sku="{h(p.get('sku') or '')}">Add to Quote</button>
      <a href="{h(ask_wa)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp" style="flex:1;">{WHATSAPP_ICON_SVG} WhatsApp</a>
    </div>
    """

    prod_ld: Dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": p["name"],
        "description": p["summary"],
        "sku": p.get("sku") or "",
        "brand": {"@type": "Brand", "name": company},
        "image": f"{settings.PUBLIC_SITE_URL}{primary_img}",
    }

    return render_public_layout(
        title=p.get("seo_title") or f"{p['name']} | {company}",
        description=p.get("seo_description") or p["summary"],
        body_html=body,
        site=site,
        categories=categories,
        active_nav="products",
        canonical_path=f"/products/{p['category_slug']}/{p['slug']}",
        json_ld_objects=[prod_ld],
        body_class="has-sticky-bar",
    )


def render_compare_page(conn: sqlite3.Connection, slugs_csv: str) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    slugs = [s.strip() for s in slugs_csv.split(",") if s.strip()][:3]
    products: List[Dict[str, Any]] = []
    for sl in slugs:
        row = conn.execute(
            "SELECT p.*, c.slug AS category_slug, c.name AS category_name FROM products p JOIN categories c ON c.id=p.category_id WHERE p.slug=? AND p.status='PUBLISHED'",
            (sl,),
        ).fetchone()
        if row:
            products.append(dict(row))

    if not products:
        body = """
        <section class="section"><div class="container">
          <h1>Compare Products</h1>
          <div class="alert alert-info">No products selected for comparison yet. Use the <strong>Compare</strong> button on any product card in the <a href="/products">Product Directory</a>.</div>
        </div></section>
        """
    else:
        headers = "".join(f'<th><a href="/products/{h(p["category_slug"])}/{h(p["slug"])}">{h(p["name"])}</a><div class="mono muted">{h(p.get("sku") or "")}</div></th>' for p in products)
        rows = [
            ("Category", [p["category_name"] for p in products]),
            ("Availability", [p["availability"] for p in products]),
            ("Materials", [", ".join(json.loads(p["materials_json"] or "[]")) or "Not specified" for p in products]),
            ("Connections", [", ".join(json.loads(p["connections_json"] or "[]")) or "Not specified" for p in products]),
            ("Size Range", [", ".join(json.loads(p["sizes_json"] or "[]")) or "Not specified" for p in products]),
            ("Pressure Rating", [p["pressure_display"] or "Not specified" for p in products]),
            ("Temperature Range", [p["temp_range"] or "Not specified" for p in products]),
        ]
        rows_html = "".join(
            f'<tr><th>{h(lbl)}</th>{"".join(f"<td>{h(v)}</td>" for v in vals)}</tr>'
            for lbl, vals in rows
        )
        body = f"""
        <section class="section"><div class="container">
          <h1>Side-by-Side Technical Comparison</h1>
          <p class="muted">Compare verified engineering parameters before adding products to your quote.</p>
          <div class="table-wrap"><table class="spec-table"><thead><tr><th>Parameter</th>{headers}</tr></thead><tbody>{rows_html}</tbody></table></div>
          <div style="margin-top:20px;"><a href="/products" class="btn btn-outline">← Back to Products</a></div>
        </div></section>
        """
    return render_public_layout("Compare Products | AGA Engineering", "Side-by-side industrial product comparison.", body, site, categories, active_nav="products", canonical_path="/compare", noindex=True)


def render_quote_page(conn: sqlite3.Connection, flash_success: str = "", flash_error: str = "", prefill_values: Optional[Dict[str, str]] = None) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    company = site.get("company_name", "AGA Engineering")
    wa_digits = normalize_whatsapp_number(str(site.get("whatsapp_number", ""))) or ""
    emails = site.get("emails") or ["sales@agaengg.com"]
    prefill = prefill_values or {}

    alerts = ""
    if flash_success:
        alerts += f'<div class="alert alert-success" role="status">{h(flash_success)}</div>'
    if flash_error:
        alerts += f'<div class="alert alert-danger" role="alert">{h(flash_error)}</div>'

    body = f"""
    <section class="section" style="padding-top:28px;">
      <div class="container">
        <h1>Request a Quote</h1>
        <p class="muted">Build a multi-product quote request and send it via WhatsApp, or submit directly through our Web Enquiry Form below.</p>
        {alerts}

        <div id="quote-builder-root" data-whatsapp-number="{h(wa_digits)}" data-company-name="{h(company)}">
          <div id="quote-mobile-step-label" class="mono muted" style="margin-bottom:8px;font-weight:600;">Step 1 of 4: Items</div>
          <div class="stepper" role="tablist" aria-label="Quote builder steps">
            <button type="button" class="step-pill active" data-step-btn="1">1. Items & Specs</button>
            <button type="button" class="step-pill" data-step-btn="2">2. Project Details</button>
            <button type="button" class="step-pill" data-step-btn="3">3. Your Details</button>
            <button type="button" class="step-pill" data-step-btn="4">4. Review & Send</button>
          </div>

          <div data-step-panel="1">
            <div id="quote-step1-items"></div>
            <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-top:16px;">
              <div style="display:flex;gap:8px;flex-wrap:wrap;">
                <a href="/products" class="btn btn-outline">+ Add Another Product</a>
                <button type="button" id="btn-clear-quote" class="btn btn-outline">Clear Quote</button>
              </div>
              <button type="button" class="btn btn-primary" data-next-step>Continue to Project Details →</button>
            </div>
          </div>

          <div data-step-panel="2" hidden>
            <div class="card"><div class="card-body form-grid">
              <h2>Project & Application Details</h2>
              <div class="field-group">
                <label class="field-label" for="q-application">Application / Industry</label>
                <input id="q-application" type="text" maxlength="300" placeholder="e.g., Offshore sour gas DP metering skid">
              </div>
              <div class="grid-2">
                <div class="field-group">
                  <label class="field-label" for="q-needed-by">Needed By Date (optional)</label>
                  <input id="q-needed-by" type="date">
                </div>
                <div class="field-group">
                  <label class="field-label" for="q-delivery">Delivery Location (optional)</label>
                  <input id="q-delivery" type="text" maxlength="120" placeholder="City, Country">
                </div>
              </div>
              <div class="field-group">
                <label class="field-label" for="q-manual-files">Optional Drawings / Datasheets (to mention for WhatsApp)</label>
                <span class="field-help">Files stay on your device for WhatsApp. After WhatsApp opens, you may need to attach them yourself. (To upload files directly, use the Web Enquiry Form below.)</span>
                <input id="q-manual-files" type="file" multiple accept=".pdf,.jpg,.jpeg,.png,.dwg,.dxf,.step,.stp">
              </div>
            </div></div>
            <div style="display:flex;justify-content:space-between;margin-top:16px;">
              <button type="button" class="btn btn-outline" data-prev-step>← Back to Items</button>
              <button type="button" class="btn btn-primary" data-next-step>Continue to Your Details →</button>
            </div>
          </div>

          <div data-step-panel="3" hidden>
            <div class="card"><div class="card-body form-grid">
              <h2>Your Contact Details</h2>
              <p class="field-help">We collect only the details needed to prepare and reply to your quotation.</p>
              <div class="grid-2">
                <div class="field-group">
                  <label class="field-label" for="q-name">Full Name <span class="field-req">required</span></label>
                  <input id="q-name" type="text" autocomplete="name" maxlength="80" required>
                  <span id="q-name-error" class="field-error" role="alert"></span>
                </div>
                <div class="field-group">
                  <label class="field-label" for="q-company">Company Name</label>
                  <input id="q-company" type="text" autocomplete="organization" maxlength="120">
                </div>
              </div>
              <div class="grid-2">
                <div class="field-group">
                  <label class="field-label" for="q-email">Work Email (optional for WhatsApp)</label>
                  <input id="q-email" type="email" autocomplete="email" maxlength="254">
                </div>
                <div class="field-group">
                  <label class="field-label" for="q-phone">Phone / WhatsApp Number (optional)</label>
                  <input id="q-phone" type="tel" autocomplete="tel" maxlength="30">
                </div>
              </div>
            </div></div>
            <div style="display:flex;justify-content:space-between;margin-top:16px;">
              <button type="button" class="btn btn-outline" data-prev-step>← Back</button>
              <button type="button" class="btn btn-primary" data-next-step>Review & Send →</button>
            </div>
          </div>

          <div data-step-panel="4" hidden>
            <div class="grid-2" style="align-items:start;">
              <div class="card"><div class="card-body">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                  <h3>Selected Items</h3>
                  <button type="button" class="btn btn-sm btn-outline" data-edit-step="1">Edit Items</button>
                </div>
                <div id="quote-review-summary"></div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
                  <button type="button" class="btn btn-sm btn-outline" data-edit-step="2">Edit Project Details</button>
                  <button type="button" class="btn btn-sm btn-outline" data-edit-step="3">Edit Contact Details</button>
                </div>
              </div></div>

              <div class="card"><div class="card-body">
                <h3>WhatsApp Message Preview</h3>
                <div id="quote-wa-preview" class="wa-preview" aria-label="Read-only preview of WhatsApp quote message"></div>

                <div id="quote-truncated-warning" class="alert alert-warn" hidden style="margin-top:12px;"></div>
                <div id="quote-attach-warning" class="alert alert-warn" hidden style="margin-top:12px;">
                  <strong>Manual Attachment Notice:</strong> WhatsApp may ask you to attach these files yourself. They have not been uploaded automatically.
                </div>

                <div class="alert alert-info" style="margin-top:12px;">
                  This opens WhatsApp with your request already written. <strong>Nothing is sent until you press Send in WhatsApp.</strong>
                </div>

                <div style="display:flex;flex-wrap:wrap;gap:10px;">
                  <a id="btn-send-whatsapp" href="#" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp" style="flex:1;">
                    {WHATSAPP_ICON_SVG} Send quote request on WhatsApp
                  </a>
                  <button type="button" id="btn-copy-wa-message" class="btn btn-outline">Copy Message</button>
                </div>

                <div id="wa-post-click-panel" class="alert alert-success" hidden style="margin-top:14px;">
                  <strong>WhatsApp should have opened. Press Send there to submit your request.</strong><br>
                  <span style="font-size:0.88rem;">If nothing opened, check that WhatsApp is installed or use WhatsApp Web, or submit via the Web Enquiry Form below.</span>
                  <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">
                    <a id="btn-wa-again" href="#" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-whatsapp">Open WhatsApp Again</a>
                    <a href="#fallback-form-card" class="btn btn-sm btn-outline">Use Web Form Instead</a>
                  </div>
                </div>
              </div></div>
            </div>
            <div style="margin-top:16px;">
              <button type="button" class="btn btn-outline" data-prev-step>← Back to Your Details</button>
            </div>
          </div>
        </div>

        <hr style="border:none;border-top:1px solid var(--border-200);margin:36px 0;">

        <div id="fallback-form-card" class="card">
          <div class="card-body">
            <h2>Prefer Not to Use WhatsApp? Submit via Web Enquiry Form</h2>
            <p class="muted">Your quote items above are automatically included. You can also upload up to 3 drawing or datasheet files (PDF, JPG, PNG, DWG, DXF, STEP, max 10 MB each), or email <a href="mailto:{h(emails[0])}">{h(emails[0])}</a>.</p>
            <form action="/api/enquiries" method="post" enctype="multipart/form-data" class="form-grid">
              <input type="hidden" name="type" value="QUOTE">
              <input type="hidden" name="redirect_to" value="/quote">
              <input type="hidden" id="fallback-items-json" name="items_json" value="[]">
              <input type="hidden" name="rendered_at" value="{int(time.time()*1000)}">
              <div class="sr-only" aria-hidden="true"><label>Leave empty <input type="text" name="website_hp" tabindex="-1" autocomplete="off"></label></div>

              <div class="grid-2">
                <div class="field-group">
                  <label class="field-label" for="fb-name">Full Name <span class="field-req">required</span></label>
                  <input id="fb-name" name="name" type="text" required minlength="2" maxlength="80" value="{h(prefill.get('name',''))}">
                </div>
                <div class="field-group">
                  <label class="field-label" for="fb-email">Email Address <span class="field-req">required</span></label>
                  <input id="fb-email" name="email" type="email" required maxlength="254" value="{h(prefill.get('email',''))}">
                </div>
              </div>
              <div class="grid-2">
                <div class="field-group">
                  <label class="field-label" for="fb-company">Company</label>
                  <input id="fb-company" name="company" type="text" maxlength="120" value="{h(prefill.get('company',''))}">
                </div>
                <div class="field-group">
                  <label class="field-label" for="fb-phone">Phone / WhatsApp</label>
                  <input id="fb-phone" name="phone" type="tel" maxlength="30" value="{h(prefill.get('phone',''))}">
                </div>
              </div>
              <div class="field-group">
                <label class="field-label" for="fb-application">Application / Project Details</label>
                <input id="fb-application" name="application" type="text" maxlength="300" value="{h(prefill.get('application',''))}">
              </div>
              <div class="field-group">
                <label class="field-label" for="fb-message">Specifications / Additional Notes</label>
                <textarea id="fb-message" name="message" maxlength="2000">{h(prefill.get('message',''))}</textarea>
              </div>
              <div class="field-group">
                <label class="field-label" for="fb-files">Upload Drawings / Datasheets (up to 3 files, max 10 MB each)</label>
                <input id="fb-files" name="attachments" type="file" multiple accept=".pdf,.jpg,.jpeg,.png,.dwg,.dxf,.step,.stp">
              </div>
              <div>
                <label style="display:flex;align-items:flex-start;gap:8px;font-size:0.9rem;">
                  <input type="checkbox" name="consent" value="1" required style="width:auto;min-height:auto;margin-top:4px;">
                  <span>I agree that {h(company)} may use these details to prepare and respond to my quotation request (<a href="/privacy">Privacy Policy</a>).</span>
                </label>
              </div>
              <div>
                <button type="submit" class="btn btn-primary">Submit Quote Enquiry via Web Form</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </section>
    """
    return render_public_layout("Request a Quote | AGA Engineering", "Build and send a multi-item quote request via WhatsApp or web form.", body, site, categories, active_nav="quote", canonical_path="/quote", noindex=True)


def render_industries_page(conn: sqlite3.Connection, slug: str = "") -> Optional[str]:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    industries = [dict(r) for r in conn.execute("SELECT * FROM industries WHERE status='PUBLISHED' ORDER BY sort_order ASC").fetchall()]

    if slug:
        ind = next((i for i in industries if i["slug"] == slug), None)
        if not ind:
            return None
        uses = json.loads(ind["typical_uses_json"] or "[]")
        cat_slugs = json.loads(ind["category_slugs_json"] or "[]")
        rel_cats = [c for c in categories if c["slug"] in cat_slugs]
        uses_li = "".join(f"<li>{h(u)}</li>" for u in uses)
        cats_html = "".join(
            f'<div class="card"><div class="card-body"><h3>{h(c["name"])}</h3><p class="muted">{h(c["description"])}</p><a href="/products/{h(c["slug"])}" class="btn btn-outline btn-sm">Browse {h(c["name"])}</a></div></div>'
            for c in rel_cats
        )
        body = f"""
        <section class="section" style="padding-top:28px;"><div class="container">
          <nav class="breadcrumbs"><a href="/">Home</a> / <a href="/industries">Industries</a> / <span aria-current="page">{h(ind['name'])}</span></nav>
          <h1>{h(ind['name'])}</h1>
          <p style="font-size:1.06rem;">{h(ind['summary'])}</p>
          <p>{h(ind['description'])}</p>
          <div class="card" style="margin:24px 0;"><div class="card-body">
            <h2>Typical Applications & Product Uses</h2>
            <ul style="padding-left:18px;margin-bottom:0;">{uses_li}</ul>
          </div></div>
          <h2>Relevant Product Categories</h2>
          <div class="grid-3" style="margin-bottom:24px;">{cats_html}</div>
          <a href="/quote" class="btn btn-amber">Request a Project Quote →</a>
        </div></section>
        """
        return render_public_layout(f"{ind['name']} | Industries | AGA Engineering", ind["summary"], body, site, categories, active_nav="industries", canonical_path=f"/industries/{ind['slug']}")

    cards = "".join(
        f"""
        <article class="card"><div class="card-body">
          <h2><a href="/industries/{h(i['slug'])}" style="color:var(--navy-900);">{h(i['name'])}</a></h2>
          <p class="muted">{h(i['summary'])}</p>
          <div class="card-actions"><a href="/industries/{h(i['slug'])}" class="btn btn-outline btn-sm">Explore Applications →</a></div>
        </div></article>
        """
        for i in industries
    )
    body = f"""
    <section class="section" style="padding-top:28px;"><div class="container">
      <h1>Industries & Applications</h1>
      <p class="muted">Process industries and fluid-power sectors served by AGA Engineering components.</p>
      <div class="grid-2">{cards}</div>
    </div></section>
    """
    return render_public_layout("Industries & Applications | AGA Engineering", "Industries served by AGA Engineering instrumentation valves and fittings.", body, site, categories, active_nav="industries", canonical_path="/industries")


def render_about_page(conn: sqlite3.Connection) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    steps = site.get("quality_process_steps") or []
    certs = site.get("certifications") or []
    offices = site.get("offices") or []

    steps_html = "".join(
        f'<div class="card"><div class="card-body"><h3>{h(s["step"])}</h3><p class="muted" style="margin-bottom:0;">{h(s["detail"])}</p></div></div>'
        for s in steps
    )
    certs_html = "".join(
        f'<div class="card"><div class="card-body"><span class="badge badge-avail">{h(c["code"])}</span><h3 style="margin-top:4px;">{h(c["title"])}</h3><p class="muted" style="font-size:0.88rem;">{h(c["issuer"])} · Cert No: <span class="mono">{h(c["cert_no"])}</span></p><p style="margin-bottom:0;font-size:0.9rem;">{h(c["scope"])}</p></div></div>'
        for c in certs
    )
    offices_html = "".join(
        f'<div class="card"><div class="card-body"><h3>{h(o["label"])}</h3><p class="muted" style="margin-bottom:0;">{h(o["address"])}</p></div></div>'
        for o in offices
    )

    body = f"""
    <section class="section" style="padding-top:28px;"><div class="container">
      <h1>About & Manufacturing Capabilities</h1>
      <p style="font-size:1.06rem;">{h(site.get('about_story',''))}</p>
      <p>{h(site.get('manufacturing_overview',''))}</p>

      <div class="grid-2" style="margin:28px 0;">
        <div class="card"><div class="card-body">
          <h2>Key Contact & Sales Leadership</h2>
          <p><strong>{h(site.get('primary_contact_name',''))}</strong></p>
          <p class="muted" style="margin-bottom:0;">{h(site.get('warranty_statement',''))}</p>
        </div></div>
        <div class="card"><div class="card-body">
          <h2>Company Reference Card</h2>
          <img src="/static/images/company/aga-visiting-card.jpg" alt="AGA Engineering official company visiting card" style="max-height:220px;width:auto;border-radius:6px;border:1px solid var(--border-200);">
        </div></div>
      </div>

      <h2>5-Stage Quality & Production Process</h2>
      <div class="grid-3" style="margin-bottom:32px;">{steps_html}</div>

      <h2>Verified Certifications</h2>
      <div class="grid-2" style="margin-bottom:32px;">{certs_html}</div>

      <h2>Facilities & Registered Offices</h2>
      <div class="grid-3">{offices_html}</div>
    </div></section>
    """
    return render_public_layout("About & Manufacturing | AGA Engineering", "Learn about AGA Engineering manufacturing units, CNC machining, QA testing, and ISO/CE certifications.", body, site, categories, active_nav="about", canonical_path="/about")


def render_resources_page(conn: sqlite3.Connection, q: str = "", rtype: str = "") -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    sql = "SELECT * FROM resources WHERE status = 'PUBLISHED'"
    params: List[Any] = []
    if rtype:
        sql += " AND type = ?"
        params.append(rtype)
    if q:
        sql += " AND (lower(title) LIKE ? OR lower(description) LIKE ? OR lower(faq_answer) LIKE ?)"
        pat = f"%{q.lower()}%"
        params.extend([pat, pat, pat])
    sql += " ORDER BY updated_at DESC"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

    docs = [r for r in rows if r["type"] != "FAQ"]
    faqs = [r for r in rows if r["type"] == "FAQ"]

    doc_cards = "".join(
        f"""
        <div class="card"><div class="card-body">
          <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
            <span class="badge">{h(d['type'])}</span>
            <span class="mono muted" style="font-size:0.8rem;">v{h(d['version'])}</span>
          </div>
          <h3>{h(d['title'])}</h3>
          <p class="muted" style="font-size:0.9rem;">{h(d['description'])}</p>
          <div class="card-actions">
            <a href="{h(d['file_url'])}" download class="btn btn-primary btn-sm">Download PDF ({h(round((d['size_bytes'] or 0)/1024/1024, 2))} MB)</a>
          </div>
        </div></div>
        """
        for d in docs
    ) or '<div class="alert alert-info">No downloadable documents match your filter.</div>'

    faq_items = "".join(
        f"""
        <details class="card" style="padding:14px 18px;margin-bottom:10px;">
          <summary style="font-weight:600;color:var(--navy-900);cursor:pointer;">{h(f['title'])}</summary>
          <p style="margin-top:10px;margin-bottom:0;">{h(f['faq_answer'])}</p>
        </details>
        """
        for f in faqs
    ) or '<div class="alert alert-info">No FAQs match your search.</div>'

    body = f"""
    <section class="section" style="padding-top:28px;"><div class="container">
      <h1>Technical Resources & FAQs</h1>
      <p class="muted">Download the official AGA Engineering catalogue, review certification records, and explore technical answers.</p>

      <form action="/resources" method="get" style="display:flex;gap:10px;flex-wrap:wrap;margin:20px 0 28px;">
        <label for="res-q" class="sr-only">Search resources</label>
        <input id="res-q" name="q" type="search" value="{h(q)}" placeholder="Search catalogues, certificates, or FAQs..." style="flex:1 1 260px;">
        <select name="type" aria-label="Filter by resource type" style="width:auto;min-width:190px;">
          <option value="">All Resource Types</option>
          <option value="CATALOGUE" {'selected' if rtype=='CATALOGUE' else ''}>Catalogues</option>
          <option value="DATASHEET" {'selected' if rtype=='DATASHEET' else ''}>Datasheets</option>
          <option value="CERTIFICATE" {'selected' if rtype=='CERTIFICATE' else ''}>Certificates</option>
          <option value="GUIDE" {'selected' if rtype=='GUIDE' else ''}>Technical Guides</option>
          <option value="FAQ" {'selected' if rtype=='FAQ' else ''}>FAQs</option>
        </select>
        <button type="submit" class="btn btn-primary">Filter</button>
        <a href="/resources" class="btn btn-outline">Reset</a>
      </form>

      <h2>Documents, Catalogues & Certificates</h2>
      <div class="grid-3" style="margin-bottom:36px;">{doc_cards}</div>

      <h2>Frequently Asked Questions</h2>
      <div>{faq_items}</div>
    </div></section>
    """
    return render_public_layout("Resources & Catalogues | AGA Engineering", "Download AGA Engineering product catalogues, quality certificates, and FAQs.", body, site, categories, active_nav="resources", canonical_path="/resources")


def render_distributors_page(conn: sqlite3.Connection, flash_success: str = "", flash_error: str = "") -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    steps_li = "".join(f"<li>{h(s)}</li>" for s in (site.get("distributor_steps") or []))
    alerts = ""
    if flash_success:
        alerts += f'<div class="alert alert-success" role="status">{h(flash_success)}</div>'
    if flash_error:
        alerts += f'<div class="alert alert-danger" role="alert">{h(flash_error)}</div>'

    body = f"""
    <section class="section" style="padding-top:28px;"><div class="container">
      <h1>Become a Distributor</h1>
      <p style="font-size:1.05rem;">{h(site.get('distributor_criteria',''))}</p>
      {alerts}
      <div class="grid-2" style="align-items:start;margin-top:24px;">
        <div class="card"><div class="card-body">
          <h2>How Partnership Onboarding Works</h2>
          <ol style="padding-left:18px;display:grid;gap:8px;">{steps_li}</ol>
          <p class="muted" style="margin-bottom:0;">Products are backed by our 12-month warranty and ISO 9001:2015 / CE PED quality systems.</p>
        </div></div>

        <div class="card"><div class="card-body">
          <h2>Distributor Enquiry Form</h2>
          <form action="/api/enquiries" method="post" class="form-grid">
            <input type="hidden" name="type" value="DISTRIBUTOR">
            <input type="hidden" name="redirect_to" value="/distributors">
            <input type="hidden" name="rendered_at" value="{int(time.time()*1000)}">
            <div class="sr-only" aria-hidden="true"><label>Leave empty <input type="text" name="website_hp" tabindex="-1"></label></div>

            <div class="field-group">
              <label class="field-label" for="dst-name">Your Name <span class="field-req">required</span></label>
              <input id="dst-name" name="name" type="text" required minlength="2" maxlength="80">
            </div>
            <div class="field-group">
              <label class="field-label" for="dst-company">Company Name <span class="field-req">required</span></label>
              <input id="dst-company" name="company" type="text" required maxlength="120">
            </div>
            <div class="grid-2">
              <div class="field-group">
                <label class="field-label" for="dst-email">Email <span class="field-req">required</span></label>
                <input id="dst-email" name="email" type="email" required maxlength="254">
              </div>
              <div class="field-group">
                <label class="field-label" for="dst-phone">Phone / WhatsApp</label>
                <input id="dst-phone" name="phone" type="tel" maxlength="30">
              </div>
            </div>
            <div class="field-group">
              <label class="field-label" for="dst-country">Country / Target Territory <span class="field-req">required</span></label>
              <input id="dst-country" name="country" type="text" required maxlength="100" placeholder="e.g., UAE, Saudi Arabia, Gujarat">
            </div>
            <div class="field-group">
              <label class="field-label" for="dst-msg">Company Profile & Product Lines of Interest</label>
              <textarea id="dst-msg" name="message" maxlength="2000"></textarea>
            </div>
            <label style="display:flex;gap:8px;font-size:0.88rem;">
              <input type="checkbox" name="consent" value="1" required style="width:auto;min-height:auto;">
              <span>I consent to AGA Engineering reviewing these details for distributor evaluation (<a href="/privacy">Privacy Policy</a>).</span>
            </label>
            <button type="submit" class="btn btn-primary">Submit Distributor Enquiry</button>
          </form>
        </div></div>
      </div>
    </div></section>
    """
    return render_public_layout("Distributor Enquiries | AGA Engineering", "Apply to become an authorized distributor for AGA Engineering valves and fittings.", body, site, categories, active_nav="distributors", canonical_path="/distributors")


def render_contact_page(conn: sqlite3.Connection, flash_success: str = "", flash_error: str = "") -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    phones = site.get("phones") or []
    emails = site.get("emails") or []
    offices = site.get("offices") or []
    wa_href = talk_to_engineer_href(site)
    map_url = site.get("map_embed_url") or ""

    alerts = ""
    if flash_success:
        alerts += f'<div class="alert alert-success" role="status">{h(flash_success)}</div>'
    if flash_error:
        alerts += f'<div class="alert alert-danger" role="alert">{h(flash_error)}</div>'

    map_section = ""
    if map_url:
        map_section = f"""
        <div class="card" style="margin-top:20px;"><div class="card-body">
          <h3>Location Map</h3>
          <div id="map-embed-slot">
            <button type="button" id="btn-load-map" data-map-url="{h(map_url)}" class="btn btn-outline">Load Interactive Map</button>
          </div>
        </div></div>
        """

    offices_html = "".join(
        f'<div style="margin-bottom:12px;"><strong>{h(o["label"])}</strong><div class="muted" style="font-size:0.92rem;">{h(o["address"])}</div></div>'
        for o in offices
    )

    body = f"""
    <section class="section" style="padding-top:28px;"><div class="container">
      <h1>Contact {h(site.get('company_name','AGA Engineering'))}</h1>
      <p class="muted">Reach our sales and engineering team directly by phone, email, WhatsApp, or the contact form below.</p>
      {alerts}

      <div class="grid-2" style="align-items:start;">
        <div>
          <div class="card"><div class="card-body">
            <h2>Verified Contact Details</h2>
            <p><strong>{h(site.get('primary_contact_name',''))}</strong></p>
            <p><strong>Phone:</strong><br>{'<br>'.join(f'<a href="tel:{h(ph.replace(" ", ""))}">{h(ph)}</a>' for ph in phones)}</p>
            <p><strong>Email:</strong><br>{'<br>'.join(f'<a href="mailto:{h(em)}">{h(em)}</a>' for em in emails)}</p>
            <a href="{h(wa_href)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp" style="width:100%;margin-bottom:16px;">{WHATSAPP_ICON_SVG} Message Us on WhatsApp</a>
            <h3>Offices & Manufacturing Units</h3>
            {offices_html}
          </div></div>
          {map_section}
        </div>

        <div class="card"><div class="card-body">
          <h2>Send a General or Technical Enquiry</h2>
          <form action="/api/enquiries" method="post" class="form-grid">
            <input type="hidden" name="type" value="CONTACT">
            <input type="hidden" name="redirect_to" value="/contact">
            <input type="hidden" name="rendered_at" value="{int(time.time()*1000)}">
            <div class="sr-only" aria-hidden="true"><label>Leave empty <input type="text" name="website_hp" tabindex="-1"></label></div>

            <div class="field-group">
              <label class="field-label" for="con-name">Your Name <span class="field-req">required</span></label>
              <input id="con-name" name="name" type="text" required minlength="2" maxlength="80">
            </div>
            <div class="grid-2">
              <div class="field-group">
                <label class="field-label" for="con-email">Email Address <span class="field-req">required</span></label>
                <input id="con-email" name="email" type="email" required maxlength="254">
              </div>
              <div class="field-group">
                <label class="field-label" for="con-phone">Phone (optional)</label>
                <input id="con-phone" name="phone" type="tel" maxlength="30">
              </div>
            </div>
            <div class="field-group">
              <label class="field-label" for="con-company">Company (optional)</label>
              <input id="con-company" name="company" type="text" maxlength="120">
            </div>
            <div class="field-group">
              <label class="field-label" for="con-msg">Message <span class="field-req">required</span></label>
              <textarea id="con-msg" name="message" required maxlength="2000"></textarea>
            </div>
            <label style="display:flex;gap:8px;font-size:0.88rem;">
              <input type="checkbox" name="consent" value="1" required style="width:auto;min-height:auto;">
              <span>I consent to {h(site.get('company_name','AGA Engineering'))} storing these details to respond to my message (<a href="/privacy">Privacy Policy</a>).</span>
            </label>
            <button type="submit" class="btn btn-primary">Send Message</button>
          </form>
        </div></div>
      </div>
    </div></section>
    """
    return render_public_layout("Contact Us | AGA Engineering", "Contact AGA Engineering in Mumbai & Palghar for industrial valves, fittings, and manifolds.", body, site, categories, active_nav="contact", canonical_path="/contact")


def render_legal_page(conn: sqlite3.Connection, kind: str) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    company = site.get("company_name", "AGA Engineering")
    if kind == "privacy":
        title = "Privacy Policy"
        content = f"""
        <h1>Privacy Policy</h1>
        <p>{h(company)} collects only the contact and technical details you voluntarily submit through our quote, contact, or distributor enquiry forms.</p>
        <p>When using the WhatsApp Quote Builder, your draft stays in your browser's local storage until you click to open WhatsApp on your device. No personal details are sent to our server on the WhatsApp path.</p>
        <p>For data access or deletion requests, contact <a href="mailto:{h((site.get('emails') or ['info@agaengg.com'])[0])}">{h((site.get('emails') or ['info@agaengg.com'])[0])}</a>.</p>
        """
    else:
        title = "Terms of Use & Warranty"
        content = f"""
        <h1>Terms of Use & Warranty</h1>
        <p>Technical specifications displayed on this website reflect verified catalog information where marked. Interactive 3D models are illustrative visual aids unless explicitly marked as verified engineering drawings.</p>
        <p><strong>Product Warranty:</strong> {h(site.get('warranty_statement',''))}</p>
        """
    body = f'<section class="section"><div class="container">{content}</div></section>'
    return render_public_layout(f"{title} | {company}", title, body, site, categories, canonical_path=f"/{kind}")


def render_404_page(conn: sqlite3.Connection) -> str:
    site = get_site_settings(conn)
    categories = _get_published_categories(conn)
    body = """
    <section class="section"><div class="container">
      <h1>Page Not Found (404)</h1>
      <p class="muted">The product, category, or page you requested could not be found or has been archived.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;">
        <a href="/products" class="btn btn-primary">Browse All Products</a>
        <a href="/contact" class="btn btn-outline">Contact Engineering</a>
      </div>
    </div></section>
    """
    return render_public_layout("Page Not Found | AGA Engineering", "Page not found.", body, site, categories, noindex=True)
