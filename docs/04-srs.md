# Software Requirements Specification (SRS)

**Project:** `[YOUR COMPANY NAME]` Industrial Engineering Web Platform & Quote Portal  
**Version:** 1.0  
**Standard Alignment:** Adapted from IEEE 830 / ISO/IEC/IEEE 29148 structure.

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, data, interface, security, and non-functional requirements for the `[YOUR COMPANY NAME]` full-stack web application—an industrial product catalog, interactive 3D inspection platform, WhatsApp-first quote builder, and staff administration system.

### 1.2 Scope
The system serves two primary audiences:
- **External Visitors (Engineers, Procurement Officers, Prospective Distributors):** Discover industrial components (valves, fittings, manifolds, tubing, gauges, transmitters, and related equipment), inspect 3D models/galleries, download verified documentation, and submit multi-item quote requests via WhatsApp or fallback web enquiry forms.
- **Internal Staff (Admins, Editors, Sales Engineers):** Authenticate securely to manage products, specifications, 3D assets, downloadable resources, site configuration, and incoming customer enquiries.

### 1.3 Definitions & Acronyms
- **SKU:** Stock Keeping Unit.
- **GLB:** Binary glTF 3D model format (`model/gltf-binary`).
- **RBAC:** Role-Based Access Control.
- **PII:** Personally Identifiable Information.
- **SRS / PRD:** Software / Product Requirements Document.

---

## 2. User Roles & Permissions Matrix

| Role | Access Scope |
| :--- | :--- |
| **Public Visitor** | Browse published products, industries, about, resources; use 3D viewer; build & send WhatsApp quotes; submit fallback quote, contact, and distributor forms. No login required. |
| **SALES** (Staff) | View/search enquiries, assign enquiries, update enquiry status & internal notes, export CSV. Read-only access to products/resources. |
| **EDITOR** (Staff) | Create/edit/publish/archive products, categories, specs, media, 3D models, resources, and content pages. Cannot manage staff users or system security settings. |
| **ADMIN** (Staff) | Full access: all `EDITOR` + `SALES` permissions plus Site Settings (`[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]`, contact details) and Staff User management. |

---

## 3. Functional Requirements

### 3.1 Public Catalog & Product Discovery (`FR-CAT`)
- **FR-CAT-01:** The Home page shall present a clear headline describing `[YOUR COMPANY NAME]`'s manufacturing/supply scope and prominent actions for **Browse Products**, **Request a Quote**, and **Talk to an Engineer**.
- **FR-CAT-02:** The Home page shall display featured product categories, manufacturing capabilities, quality/certification statements (owner-supplied only), and industries served.
- **FR-CAT-03:** The `/products` directory shall support keyword search across product name, SKU, short description, and material summary.
- **FR-CAT-04:** The `/products` directory shall support multi-facet filtering by **Product Type/Category**, **Material**, **Pressure Range**, **Connection Type**, **Size**, and **Application/Industry**, with server-backed pagination.
- **FR-CAT-05:** Each product card shall display an image (with descriptive `alt` text), short description, **View Details** link, and **Add to Quote** button.
- **FR-CAT-06:** Each `/products/[slug]` detail page shall display verified specifications, material/connection options, linked downloadable documents, related products, and quote actions.
- **FR-CAT-07:** Specifications whose values are unknown or unverified (`specValue == null` or `isVerified == false`) shall explicitly display `Not verified / Contact Engineering` and shall never display fabricated numbers.

### 3.2 Interactive 3D Product Viewer (`FR-3D`)
- **FR-3D-01:** When a published product has a valid `model3dUrl`, `/products/[slug]` shall render an interactive 3D viewer supporting mouse drag/scroll and mobile touch rotate/pinch-zoom.
- **FR-3D-02:** The 3D viewer shall provide accessible controls for **Reset View**, **Auto-Rotate Toggle**, and **Fullscreen** (plus a visible **View Photo Gallery** toggle).
- **FR-3D-03:** The 3D viewer shall display a clear loading indicator while fetching/decoding the `.glb` asset.
- **FR-3D-04:** If a product has no 3D model, WebGL is unavailable, or the model fails to load, the page shall automatically render the standard product image gallery without page errors.
- **FR-3D-05:** Every 3D viewer instance shall display an explicit notice clarifying that the 3D model is not a certified engineering drawing or manufacturing specification unless verified by `[YOUR COMPANY NAME]`.

### 3.3 WhatsApp Quote Builder (`FR-WAQ`)
- **FR-WAQ-01:** Visitors shall be able to add multiple products to a persistent quote list without logging in or granting WhatsApp access to browse.
- **FR-WAQ-02:** For each item in the quote list, the visitor shall be able to adjust **quantity**, **preferred specifications** (material, connection, size, pressure), and per-item notes, plus overall **application details** and optional **reference file attachments** (drawings/datasheets).
- **FR-WAQ-03:** The Quote Builder shall present a multi-step progress flow (`Items & Specs` -> `Contact Details` -> `Review & Send`) allowing items to be edited before sending.
- **FR-WAQ-04:** Contact fields shall collect only information needed to respond (`contactName`, `companyName`, `email` or `phone`, optional `country`).
- **FR-WAQ-05:** Clicking **"Send quote request on WhatsApp"** shall construct a pre-filled `https://wa.me/<digits_only>?text=<encoded>` link targeting `[WHATSAPP NUMBER]` (formatted strictly as country code + digits only) containing selected products, quantities, specs, application notes, and contact details.
- **FR-WAQ-06:** The UI shall clearly inform the visitor that clicking the button opens WhatsApp and that **they must press Send inside WhatsApp** to submit the message.
- **FR-WAQ-07:** When optional attachments are selected, the UI shall explicitly explain that **WhatsApp may require attaching files manually** inside the chat and shall never claim files were sent automatically.
- **FR-WAQ-08:** The Quote Builder shall provide a **Fallback Web Form** (`POST /api/quote-enquiries`) that stores the complete enquiry in the database if WhatsApp is unavailable.

### 3.4 Informational, Resource & Lead Pages (`FR-INF`)
- **FR-INF-01:** `/industries` and `/industries/[slug]` shall list and detail only industries served by `[YOUR COMPANY NAME]` as configured by staff.
- **FR-INF-02:** `/about` shall present company story, facilities, manufacturing capabilities, quality assurance process, and team profiles using owner-supplied details (or clearly labeled sample placeholders).
- **FR-INF-03:** `/resources` shall provide searchable, category-filterable access to catalogues, datasheets, certificates, technical guides, and FAQs.
- **FR-INF-04:** `/distributors` shall explain distributor onboarding criteria and provide a validated distributor enquiry submission form.
- **FR-INF-05:** `/contact` shall display verified phone (`tel:`), email (`mailto:`), WhatsApp link, office locations, optional map (only if provided), and a validated general contact form.

### 3.5 Staff Administration (`FR-ADM`)
- **FR-ADM-01:** Staff must authenticate at `/admin/login` using email and password verified against Argon2id hashes; unauthenticated requests to `/admin/*` or `/api/admin/*` must be rejected (`302` redirect or `401`).
- **FR-ADM-02:** Authorized staff shall be able to Create, Read, Update, Publish, and Archive products and categories, including specs (with `isVerified` flag), images, `.glb` 3D models, linked resources, and availability.
- **FR-ADM-03:** Authorized staff shall be able to view, search, filter, assign, add internal notes to, and update statuses of enquiries (`QUOTE_FALLBACK`, `CONTACT`, `DISTRIBUTOR`).
- **FR-ADM-04:** Authorized staff shall be able to export filtered enquiries to a valid, formula-injection-safe CSV file.
- **FR-ADM-05:** Authorized staff shall be able to upload/manage resources, update contact details, update `[WHATSAPP NUMBER]`, and edit basic site/industry/about content.
- **FR-ADM-06:** All admin forms shall provide field-level validation errors and clear success/error status feedback.

---

## 4. Non-Functional Requirements (`NFR`)

| ID | Category | Requirement |
| :--- | :--- | :--- |
| **NFR-01** | **Performance** | Public catalog & detail pages achieve LCP `< 2.5s` on simulated 4G mobile; 3D viewer code-split and lazy-loaded so it does not block initial page render. |
| **NFR-02** | **Responsiveness** | Full usability from `320px` mobile screens to `1440px+` desktop viewports with zero horizontal overflow. |
| **NFR-03** | **Accessibility** | WCAG 2.1 Level AA compliance: keyboard navigation, `44x44px` minimum mobile tap targets, semantic landmarks, `alt` text on images, accessible contrast ratios (`>= 4.5:1` normal text). |
| **NFR-04** | **Security** | Server-side Zod validation on all inputs; RBAC checks on all admin endpoints; HTTP-only `Secure` `SameSite=Lax` cookies; rate limiting & honeypot spam defense; magic-byte upload verification; zero secrets or customer PII leaked to client bundles. |
| **NFR-05** | **SEO** | Unique page `<title>` and `<meta description>`, dynamic `/sitemap.xml`, `/robots.txt`, and Schema.org `Organization`/`Product` JSON-LD without fabricated reviews or prices. |
| **NFR-06** | **Maintainability** | Modular TypeScript codebase, Prisma schema migrations, `.env.example`, and comprehensive developer setup/deployment documentation. |
| **NFR-07** | **Factual Integrity** | Sample content must be visibly marked as sample data; system must never auto-generate or imply unverified certifications, addresses, specs, or performance claims. |
