# Product Requirements Document (PRD)

**Product Name:** `[YOUR COMPANY NAME]` Digital Product Catalog & WhatsApp Quote Platform  
**Version:** 1.0  
**Owner:** `[YOUR COMPANY NAME]`  
**Business-Category Reference:** Industrial fluid-control, instrumentation valves, tube fittings, manifolds, tubing, gauges, and transmitters (reference category only; 100% original branding, copy, and architecture).

---

## 1. Executive Summary & Problem Statement

### 1.1 Problem
Industrial engineers and procurement specialists sourcing valves, fittings, manifolds, tubing, gauges, and transmitters frequently encounter slow PDF-only catalogs, unclear specification sheets, lack of visual/3D clarity on port geometry, and cumbersome multi-page RFQ portals that delay urgent plant or project procurement.

### 1.2 Vision & Solution
Build a clean, credible, mobile-friendly full-stack web platform for **`[YOUR COMPANY NAME]`** that lets buyers:
1. Search and filter technical components rapidly by type, material, pressure range, connection, size, and application.
2. Inspect available products in an **interactive 3D viewer** (with automatic photo-gallery fallback).
3. Assemble a multi-item **Quote Request** and transmit a structured summary directly to **`[WHATSAPP NUMBER]`** via click-to-chat—or submit through a tracked fallback web form—backed by a secure **Staff Admin Portal**.

---

## 2. Target Personas & Jobs-to-be-Done

| Persona | Primary Goal | Pain Points Solved |
| :--- | :--- | :--- |
| **Instrumentation / Process Engineer** | Verify material compatibility, pressure rating, and end connections before specifying a part. | Transparent spec tables (never guessing unknown ratings), downloadable datasheets, and 3D spatial inspection. |
| **Procurement / Buyer** | Request an accurate multi-SKU quote quickly—often from a mobile phone on-site. | Persistent multi-item Quote Builder with pre-filled WhatsApp summary + web fallback form. |
| **Prospective Distributor** | Evaluate product breadth and apply for regional distribution partnership. | Dedicated `/distributors` page with simple intake form. |
| **Internal Sales & Engineering Staff** | Keep catalog accurate, respond to enquiries fast, and track RFQ status. | Role-based `/admin` dashboard with product/spec CRUD, resource uploads, and CSV enquiry export. |

---

## 3. Product Scope & Release Plan

### 3.1 Must-Have Features (MVP / V1.0)
1. **Public Experience (9 Core Areas):**
   - **Home (`/`):** Company positioning headline, 3 primary CTAs (`Browse Products`, `Request a Quote`, `Talk to an Engineer`), featured categories, capabilities, owner-supplied quality/certification details, and industries served.
   - **Product Directory (`/products`) & Detail (`/products/[slug]`):** Keyword search, multi-facet filters (type, material, pressure, connection, size, application), pagination, product cards (`View Details`, `Add to Quote`), detailed specs with explicit unverified indicators, downloads, and related products.
   - **Interactive 3D Viewer:** Orbit/zoom/pan on desktop & touch, Reset View, Auto-Rotate, loading state, automatic image-gallery fallback, and non-engineering-drawing disclaimer.
   - **WhatsApp Quote Builder (`/quote` + Drawer):** Multi-product cart, quantities, preferred specs, application notes, optional file reference selector, 3-step review flow, `wa.me/<digits>` link to `[WHATSAPP NUMBER]`, explicit "Press Send in WhatsApp" & manual-attachment notices, plus DB-backed fallback form.
   - **Industries & Applications (`/industries`, `/industries/[slug]`):** Owner-verified industry use cases linked to relevant products.
   - **About & Manufacturing (`/about`):** Company story, facilities, capabilities, quality process, and team profiles.
   - **Resources (`/resources`):** Searchable/filterable catalogues, datasheets, certificates, FAQs, and technical guides.
   - **Distributor Enquiries (`/distributors`):** Onboarding overview and validated enquiry form.
   - **Contact (`/contact`):** Verified phone, email, WhatsApp link, office locations, optional map, and contact form.
2. **Staff Admin Dashboard (`/admin`):**
   - Role-based auth (`ADMIN`, `EDITOR`, `SALES`).
   - Products & Categories management (create, edit, publish, archive, specs, images, `.glb` models, docs, availability).
   - Enquiries inbox (search, assign, status workflow, CSV export).
   - Resources, content pages, `[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]`, and contact settings management.
3. **Trust, Legal & Data Honesty Guardrails:**
   - Sample content visibly marked as `[SAMPLE DATA]` until replaced by verified owner information.
   - Zero fabricated addresses, certs, logos, specs, or performance claims.

### 3.2 Out of Scope for V1.0 (Future Phases)
- Automated WhatsApp Business Cloud API bots (deliberately excluded in favor of transparent user-initiated click-to-chat).
- Online credit-card checkout or live ERP pricing/inventory sync.
- Customer self-service login portal.

---

## 4. User Stories & Acceptance Criteria

### Epic 1: Technical Product Discovery
- **US-1.1:** As an engineer, I want to filter products by category, material (`SS 316`, `Brass`, etc.), pressure range, connection, size, and application so I can shortlist compatible components in under 30 seconds.
  - *Acceptance Criteria:* Filters update results via URL params; empty states offer filter reset; pagination works smoothly on mobile and desktop.
- **US-1.2:** As a buyer, I want to see which specs are verified versus pending verification so I don't order the wrong pressure-rated part.
  - *Acceptance Criteria:* Unverified specs show `Not verified — contact engineering` instead of blank or guessed values.

### Epic 2: Interactive 3D Inspection
- **US-2.1:** As an engineer on mobile or desktop, I want to rotate and zoom a 3D valve/fitting model and reset the camera easily.
  - *Acceptance Criteria:* Touch drag + pinch zoom work cleanly; Reset View restores initial framing; loading spinner/progress is shown; if model fails or is absent, photo gallery displays seamlessly; disclaimer is clearly visible.

### Epic 3: WhatsApp Quote Builder
- **US-3.1:** As a procurement officer, I want to add multiple items with different quantities and preferred specs into one quote, review everything, and open WhatsApp with a pre-filled message.
  - *Acceptance Criteria:* Multi-step flow shows progress and allows editing items; `wa.me` uses digits-only `[WHATSAPP NUMBER]`; clear guidance reminds the user to press Send in WhatsApp and attach selected files manually; fallback web form works if WhatsApp is unavailable.

### Epic 4: Staff Operations
- **US-4.1:** As a staff admin, I want to publish/archive products, upload datasheets and `.glb` models, manage fallback enquiries, and export CSV reports safely.
  - *Acceptance Criteria:* Unauthenticated access is blocked; validation errors appear inline; CSV export prevents spreadsheet formula injection; settings changes to `[YOUR COMPANY NAME]` and `[WHATSAPP NUMBER]` reflect immediately on the public site.

---

## 5. Success Metrics & Launch Readiness Criteria

| Metric / Gate | Target |
| :--- | :--- |
| **Quote Flow Completion** | Visitor can add 2+ products, fill details, and generate a valid `wa.me` link in `< 90 seconds` on mobile. |
| **Core Web Vitals (Catalog & Product Detail)** | LCP `< 2.5s`, CLS `< 0.1`, 0 uncaught console/runtime errors in Chrome DevTools audit. |
| **Accessibility** | 0 critical WCAG AA violations on main public flows and keyboard-navigable quote/3D controls. |
| **Security Verification** | Admin routes protected by RBAC; public endpoints return 0 PII/secrets; upload validation rejects spoofed file types. |
| **Content Verification Gate** | Owner replaces `[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]`, contact details, and sample catalog records before disabling `isSampleDataActive`. |
