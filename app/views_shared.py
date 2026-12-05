"""Shared HTML layout, original AGA Engineering SVG emblem, navigation, drawers, and SEO helpers."""

import json
import time
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from .config import settings
from .security import h
from .whatsapp import normalize_whatsapp_number

WHATSAPP_ICON_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
    '<path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2 22l5.25-1.38'
    'a9.87 9.87 0 0 0 4.79 1.23h.01c5.46 0 9.91-4.45 9.91-9.91A9.85 9.85 0 0 0 12.04 2z'
    'm5.77 14.08c-.24.68-1.42 1.3-1.97 1.38-.51.08-1.16.11-1.87-.12-.43-.14-.99-.32-1.7-.63'
    '-3-1.29-4.96-4.3-5.11-4.5-.15-.2-1.22-1.62-1.22-3.09 0-1.47.77-2.19 1.04-2.49.27-.3.59-.38.79-.38'
    '.2 0 .4 0 .57.01.18.01.43-.07.67.51.24.59.82 2.04.89 2.19.07.15.12.33.02.53-.1.2-.15.33-.3.5'
    '-.15.18-.32.4-.45.54-.15.15-.31.31-.13.61.18.3.79 1.31 1.7 2.12 1.17 1.04 2.16 1.36 2.46 1.51'
    '.3.15.48.13.66-.08.18-.2.76-.89.96-1.2.2-.3.4-.25.67-.15.27.1 1.74.82 2.04.97.3.15.5.22.57.34'
    '.08.13.08.73-.16 1.41z"/></svg>'
)

AGA_LOGO_SVG = (
    '<svg width="38" height="38" viewBox="0 0 48 48" fill="none" aria-hidden="true">'
    '<rect width="48" height="48" rx="8" fill="#0B2A4A"/>'
    '<circle cx="24" cy="24" r="15" stroke="#F2A900" stroke-width="2.5" stroke-dasharray="5 3"/>'
    '<path d="M13 31L21 15H25L33 31H28.5L26.9 27.5H19.1L17.5 31H13ZM20.6 24H25.4L23 18.8L20.6 24Z" fill="#FFFFFF"/>'
    '<path d="M29 19H36M30 24H37M31 29H36" stroke="#F2A900" stroke-width="2.4" stroke-linecap="round"/>'
    '</svg>'
)


def talk_to_engineer_href(site: Dict[str, Any], custom_msg: str = "") -> str:
    digits = normalize_whatsapp_number(str(site.get("whatsapp_number", "")))
    if not digits:
        return "/contact"
    msg = custom_msg or str(site.get("whatsapp_greeting") or f"Hello {site.get('company_name', 'AGA Engineering')} team, I would like to speak with an engineer.")
    return f"https://wa.me/{digits}?text={quote(msg, safe='')}"


def availability_badge(avail: str) -> str:
    mapping = {
        "AVAILABLE": ("Available / Standard", "badge-avail"),
        "MADE_TO_ORDER": ("Made to Order", "badge-order"),
        "ON_REQUEST": ("Configured on Request", "badge-warn"),
        "DISCONTINUED": ("Discontinued", "badge-danger"),
    }
    label, cls = mapping.get(avail, (avail, ""))
    return f'<span class="badge {cls}">{h(label)}</span>'


def render_product_card(p: Dict[str, Any]) -> str:
    cat_slug = p.get("category_slug", "products")
    detail_url = f"/products/{h(cat_slug)}/{h(p['slug'])}"
    img_url = p.get("primary_image") or "/static/images/products/needle-valve.png"
    alt = p.get("primary_alt") or f"{p['name']}, product view"

    chips: List[str] = []
    if p.get("materials"):
        chips.append(f'<span class="spec-chip">{h(", ".join(p["materials"][:2]))}</span>')
    if p.get("pressure_display"):
        chips.append(f'<span class="spec-chip mono">{h(p["pressure_display"])}</span>')
    if p.get("connections"):
        chips.append(f'<span class="spec-chip">{h(", ".join(p["connections"][:2]))}</span>')

    sample_tag = '<span class="badge badge-warn">Sample Data</span>' if p.get("is_sample") else ""
    sku_html = f'<span class="mono muted" style="font-size:0.8rem;">{h(p["sku"])}</span>' if p.get("sku") else ""

    return f"""
    <article class="card">
      <a href="{detail_url}" class="card-thumb" aria-label="View {h(p['name'])} details">
        <img src="{h(img_url)}" alt="{h(alt)}" width="800" height="600" loading="lazy">
      </a>
      <div class="card-body">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          {sku_html}
          <div style="display:flex;gap:4px;flex-wrap:wrap;">{availability_badge(p.get('availability','AVAILABLE'))}{sample_tag}</div>
        </div>
        <h3 style="margin-top:4px;"><a href="{detail_url}" style="color:var(--navy-900);">{h(p['name'])}</a></h3>
        <p class="muted" style="font-size:0.9rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-bottom:4px;">{h(p['summary'])}</p>
        <div class="spec-chip-row">{''.join(chips)}</div>
        <div class="card-actions">
          <a href="{detail_url}" class="btn btn-outline btn-sm" style="flex:1;">View Details</a>
          <button type="button" class="btn btn-amber btn-sm" style="flex:1;"
            data-add-quote
            data-product-id="{h(p['id'])}"
            data-product-slug="{h(p['slug'])}"
            data-category-slug="{h(cat_slug)}"
            data-product-name="{h(p['name'])}"
            data-product-sku="{h(p.get('sku') or '')}">Add to Quote</button>
          <button type="button" class="btn btn-sm btn-outline"
            data-compare-btn
            data-compare-slug="{h(p['slug'])}"
            data-compare-name="{h(p['name'])}"
            aria-label="Compare {h(p['name'])}">Compare</button>
        </div>
      </div>
    </article>
    """


def render_public_layout(
    title: str,
    description: str,
    body_html: str,
    site: Dict[str, Any],
    categories: List[Dict[str, Any]],
    active_nav: str = "",
    canonical_path: str = "/",
    noindex: bool = False,
    json_ld_objects: Optional[List[Dict[str, Any]]] = None,
    extra_scripts: str = "",
    body_class: str = "",
) -> str:
    company = site.get("company_name") or "AGA Engineering"
    tagline = site.get("tagline") or "Where Innovation Meets Quality"
    phones = site.get("phones") or ["+91-9930898964"]
    emails = site.get("emails") or ["sales@agaengg.com"]
    wa_href = talk_to_engineer_href(site)
    canonical_url = f"{settings.PUBLIC_SITE_URL}{canonical_path}"

    robots_meta = '<meta name="robots" content="noindex, nofollow">' if noindex else '<meta name="robots" content="index, follow">'
    ld_scripts = ""
    for obj in (json_ld_objects or []):
        ld_scripts += f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'

    cat_dropdown_items = "".join(
        f'<a class="nav-dropdown-item" href="/products/{h(c["slug"])}">{h(c["name"])}</a>'
        for c in categories
    )
    cat_mobile_items = "".join(
        f'<a class="nav-dropdown-item" style="padding-left:20px;" href="/products/{h(c["slug"])}">• {h(c["name"])}</a>'
        for c in categories
    )

    sample_banner = ""
    if site.get("show_sample_banner"):
        sample_banner = (
            '<div class="alert alert-warn" style="margin:0;border-radius:0;text-align:center;">'
            '<strong>Notice:</strong> Some catalog items are marked as Sample Data awaiting verified owner specifications.'
            "</div>"
        )

    def nav_cls(key: str) -> str:
        return "nav-link active" if active_nav == key else "nav-link"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{h(title)}</title>
  <meta name="description" content="{h(description)}">
  <link rel="canonical" href="{h(canonical_url)}">
  {robots_meta}
  <meta property="og:title" content="{h(title)}">
  <meta property="og:description" content="{h(description)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{h(canonical_url)}">
  <link rel="stylesheet" href="/static/css/main.css?v=20261205c">
  {ld_scripts}
</head>
<body class="{h(body_class)}">
  <a href="#main-content" class="skip-link">Skip to main content</a>
  {sample_banner}
  <header class="site-header">
    <div class="topbar-utility">
      <div class="container topbar-utility-inner">
        <div>ISO 9001:2015 · ISO 14001:2015 · ISO 45001:2018 · CE PED/2014/68/EU</div>
        <div style="display:flex;gap:14px;flex-wrap:wrap;">
          <a href="tel:{h(phones[0].replace(' ', ''))}">{h(phones[0])}</a>
          <a href="mailto:{h(emails[0])}">{h(emails[0])}</a>
        </div>
      </div>
    </div>
    <div class="container header-main">
      <a href="/" class="brand-link" aria-label="{h(company)} Home">
        {AGA_LOGO_SVG}
        <span>
          {h(company)}
          <span class="brand-sub">{h(tagline)}</span>
        </span>
      </a>

      <nav class="desktop-nav" aria-label="Primary navigation">
        <div class="nav-dropdown">
          <a href="/products" class="{nav_cls('products')}">Products ▾</a>
          <div class="nav-dropdown-panel">
            <a class="nav-dropdown-item" href="/products" style="font-weight:700;border-bottom:1px solid var(--border-200);margin-bottom:4px;">All Products Directory</a>
            {cat_dropdown_items}
          </div>
        </div>
        <a href="/industries" class="{nav_cls('industries')}">Industries</a>
        <a href="/resources" class="{nav_cls('resources')}">Resources</a>
        <a href="/about" class="{nav_cls('about')}">About</a>
        <a href="/distributors" class="{nav_cls('distributors')}">Distributors</a>
        <a href="/contact" class="{nav_cls('contact')}">Contact</a>
      </nav>

      <div class="header-actions">
        <div class="header-search-wrap">
          <form action="/products" method="get" role="search">
            <label for="header-search-input" class="sr-only">Search products or SKU</label>
            <input id="header-search-input" name="q" type="search" class="header-search-input" placeholder="Search valves, SKU..." autocomplete="off">
          </form>
          <div id="header-search-suggestions" class="search-suggestions" role="region" aria-label="Search suggestions"></div>
        </div>

        <button type="button" class="btn btn-amber btn-sm" data-open-quote-drawer aria-label="Open Quote Tray">
          <span>Quote (<span data-quote-count>0</span>)</span>
        </button>

        <a href="{h(wa_href)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp btn-sm" style="display:none;" id="header-wa-desktop">
          {WHATSAPP_ICON_SVG} <span>Engineer</span>
        </a>
        <style>@media (min-width:1024px){{#header-wa-desktop{{display:inline-flex !important;}}}}</style>

        <button type="button" class="mobile-menu-btn" data-open-mobile-menu aria-label="Open navigation menu">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
        </button>
      </div>
    </div>
  </header>

  <main id="main-content" tabindex="-1">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
            {AGA_LOGO_SVG}
            <strong style="color:#fff;font-size:1.1rem;">{h(company)}</strong>
          </div>
          <p style="font-size:0.9rem;color:#CBD5E1;">{h(site.get('about_story',''))}</p>
          <p style="font-size:0.84rem;color:#94A3B8;margin-bottom:0;">{h(site.get('warranty_statement',''))}</p>
        </div>
        <div>
          <h4>Product Categories</h4>
          <ul style="list-style:none;padding:0;margin:0;display:grid;gap:6px;font-size:0.9rem;">
            {''.join(f'<li><a href="/products/{h(c["slug"])}">{h(c["name"])}</a></li>' for c in categories)}
          </ul>
        </div>
        <div>
          <h4>Company & Resources</h4>
          <ul style="list-style:none;padding:0;margin:0;display:grid;gap:6px;font-size:0.9rem;">
            <li><a href="/industries">Industries Served</a></li>
            <li><a href="/about">About & Manufacturing</a></li>
            <li><a href="/resources">Catalogues & Datasheets</a></li>
            <li><a href="/distributors">Distributor Enquiries</a></li>
            <li><a href="/quote">WhatsApp Quote Builder</a></li>
            <li><a href="/contact">Contact Us</a></li>
          </ul>
        </div>
        <div>
          <h4>Verified Contact</h4>
          <p style="font-size:0.88rem;margin-bottom:8px;">
            <strong>{h(site.get('primary_contact_name','Sales Engineering'))}</strong><br>
            {'<br>'.join(f'<a href="tel:{h(ph.replace(" ", ""))}">{h(ph)}</a>' for ph in phones)}<br>
            {' · '.join(f'<a href="mailto:{h(em)}">{h(em)}</a>' for em in emails)}
          </p>
          <a href="{h(wa_href)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp btn-sm">
            {WHATSAPP_ICON_SVG} Chat on WhatsApp
          </a>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; {time.strftime('%Y')} {h(company)}. All rights reserved.</span>
        <div style="display:flex;gap:16px;">
          <a href="/privacy">Privacy Policy</a>
          <a href="/terms">Terms</a>
          <a href="/admin">Staff Portal</a>
        </div>
      </div>
    </div>
  </footer>

  <!-- Mobile Navigation Drawer -->
  <div id="mobile-menu-drawer" class="drawer-backdrop" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Mobile Navigation">
    <div class="drawer-panel">
      <div class="drawer-header">
        <strong>{h(company)} Menu</strong>
        <button type="button" class="btn btn-sm btn-outline" data-close-drawer>Close</button>
      </div>
      <div class="drawer-body">
        <form action="/products" method="get" style="margin-bottom:14px;">
          <label for="mobile-search-input" class="sr-only">Search products</label>
          <div style="display:flex;gap:6px;">
            <input id="mobile-search-input" name="q" type="search" placeholder="Search valves, SKU...">
            <button type="submit" class="btn btn-primary btn-sm">Go</button>
          </div>
        </form>
        <nav aria-label="Mobile navigation" style="display:grid;gap:4px;">
          <a class="nav-dropdown-item" href="/">Home</a>
          <a class="nav-dropdown-item" href="/products"><strong>All Products</strong></a>
          {cat_mobile_items}
          <a class="nav-dropdown-item" href="/industries">Industries</a>
          <a class="nav-dropdown-item" href="/resources">Resources</a>
          <a class="nav-dropdown-item" href="/about">About & Manufacturing</a>
          <a class="nav-dropdown-item" href="/distributors">Distributors</a>
          <a class="nav-dropdown-item" href="/contact">Contact</a>
          <a class="nav-dropdown-item" href="/quote">Quote Builder</a>
        </nav>
      </div>
      <div class="drawer-footer">
        <a href="{h(wa_href)}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp" style="width:100%;">
          {WHATSAPP_ICON_SVG} Talk to an Engineer
        </a>
      </div>
    </div>
  </div>

  <!-- Mini Quote Drawer -->
  <div id="quote-drawer" class="drawer-backdrop" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Your Quote Request">
    <div class="drawer-panel">
      <div class="drawer-header">
        <strong>Quote Request (<span data-quote-count>0</span>)</strong>
        <button type="button" class="btn btn-sm btn-outline" data-close-drawer>Close</button>
      </div>
      <div id="quote-drawer-body" class="drawer-body"></div>
      <div class="drawer-footer">
        <a href="/quote" class="btn btn-amber" style="width:100%;">Continue to Quote & WhatsApp →</a>
      </div>
    </div>
  </div>

  <!-- Product Comparison Tray -->
  <div id="compare-bar" class="compare-bar" role="region" aria-label="Product Comparison">
    <span data-compare-names style="font-size:0.88rem;"></span>
    <a href="/compare" data-compare-link class="btn btn-amber btn-sm">Compare Specs</a>
    <button type="button" class="btn btn-outline-light btn-sm" data-compare-clear>Clear</button>
  </div>

  <div id="toast-region" class="toast-region" aria-live="polite"></div>

  <script src="/static/js/glb-viewer.js?v=20261205c"></script>
  <script src="/static/js/app.js?v=20261205c"></script>
  {extra_scripts}
</body>
</html>
"""
