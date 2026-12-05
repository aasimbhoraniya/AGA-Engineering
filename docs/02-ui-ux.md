# UI/UX Design Document

**Project:** `[YOUR COMPANY NAME]` Industrial Engineering Web Platform & Quote Portal  
**Version:** 1.0  
**Design Ethos:** Precision-engineered clarity — clean industrial aesthetics, zero decorative clutter, immediate technical scannability, and effortless mobile-to-WhatsApp quoting.

---

## 1. Visual Design System & Brand Identity

Because the competitor link is used solely as a business-category reference, `[YOUR COMPANY NAME]` uses a completely original visual language inspired by precision instrumentation, stainless steel, and technical blueprints.

### 1.1 Color Palette (WCAG AA/AAA Contrast Verified)
| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F8FAFC` | Primary page background (crisp industrial off-white) |
| `--bg-surface` | `#FFFFFF` | Cards, specification tables, quote drawer |
| `--bg-slate-950` | `#0B1320` | Primary dark hero header, footer, high-emphasis industrial bands |
| `--bg-slate-900` | `#111C2D` | Secondary dark panels & admin sidebar |
| `--text-primary` | `#0F172A` | Body headings & primary technical copy |
| `--text-secondary` | `#475569` | Labels, metadata, secondary descriptions |
| `--accent-primary` | `#0F4C81` | Precision Cobalt — primary links, active filter pills, focus outlines |
| `--accent-cta` | `#D97706` | Safety Amber — primary conversion buttons ("Request a Quote", "Add to Quote") |
| `--accent-whatsapp` | `#15803D` | Accessible deep emerald for "Send quote request on WhatsApp" (white text passes WCAG AA) |
| `--border-subtle` | `#E2E8F0` | Card borders, table gridlines |
| `--status-unverified` | `#FEF3C7` / `#92400E` | Badge/text for unverified or "Consult Engineering" specs & `[SAMPLE DATA]` banners |

### 1.2 Typography
- **Primary Sans-Serif:** `Inter` or `IBM Plex Sans` — crisp legibility at small specification sizes.
- **Technical Monospace:** `JetBrains Mono` or `IBM Plex Mono` (with `tabular-nums`) — used for SKUs, pressure ratings (e.g., `6000 PSI / 414 bar`), thread standards (`1/4" NPT`), and reference numbers.
- **Scale:**
  - Hero H1: `clamp(2rem, 4vw, 3.25rem)`, line-height `1.12`
  - Section H2: `1.75rem`–`2.25rem`, line-height `1.2`
  - Body: `1rem` (`16px` minimum), line-height `1.6`
  - Spec table cells: `0.875rem` (`14px`) with generous vertical padding (`10px 14px`)

### 1.3 Sample-Data & Honesty Indicators
- When `isSampleDataActive = true`, a subtle, dismissible informational banner appears at the top or in relevant sections:
  > **Sample Content Notice:** Company details, product records, and certificates shown below are sample placeholders awaiting verification by `[YOUR COMPANY NAME]`.
- Unverified specifications explicitly render `Pending Verification — Contact Engineering` rather than guessing values.

---

## 2. Navigation & Information Architecture

### 2.1 Global Header (Sticky, Single-Row Desktop / Drawer Mobile)
- **Left:** Original geometric SVG valve/manifold emblem + `[YOUR COMPANY NAME]` wordmark.
- **Center Links (Visible, No Hidden Navigation):**
  1. `Products` (with quick category dropdown: Valves, Fittings, Manifolds, Tubing, Gauges, Transmitters)
  2. `Industries`
  3. `Resources`
  4. `About`
  5. `Distributors`
  6. `Contact`
- **Right Actions:**
  - Quick Search trigger (`/` shortcut on desktop)
  - **Quote Tray Button** with live badge count (e.g., `Quote (3)`) — always reachable on desktop & mobile.
- **Mobile Navigation (`< 1024px`):**
  - Hamburger menu button (`44x44px` minimum tap target) opens a full-height accessible drawer with large category links, direct "Talk to an Engineer" link, and "Quote Builder (N)".
  - Sticky bottom action bar on mobile Product Detail pages: `[Add to Quote]` + `[View 3D / Gallery]`.

### 2.2 Footer
- Company summary (verified text only), Quick Links, Product Categories, Verified Contact Details (`tel:`, `mailto:`, WhatsApp click-to-chat), and Staff Portal (`/admin`) subtle link.

---

## 3. Page-by-Page Wireframes & UX Flows

### 3.1 Home (`/`)
1. **Hero Section:**
   - Clear value proposition headline + 1-sentence scope summary.
   - 3 prominent actions:
     1. **Browse Products** (Primary)
     2. **Request a Quote** (Amber CTA -> opens Quote Builder)
     3. **Talk to an Engineer** (Secondary outline -> jumps to WhatsApp/Contact options)
2. **Featured Product Categories Grid:** 6 cards (Valves, Tube Fittings, Instrument Manifolds, Seamless Tubing, Pressure Gauges, Transmitters) linking straight to pre-filtered `/products?category=...`.
3. **Engineering & Manufacturing Capabilities Strip:** Quality processes, machining/testing overview, and owner-verified certification badges (only shown if supplied; otherwise labeled as sample/pending).
4. **Industries Served:** Concise cards linking to `/industries/[slug]`.
5. **How Quoting Works (3-Step Micro-Guide):** Select Products -> Review Specs & Contact Info -> Send via WhatsApp (or Web Form fallback).

### 3.2 Product Directory (`/products`)
- **Top Search Bar:** Instant keyword search by product name, SKU, connection, or material + active filter chips with "Clear all".
- **Filter Panel (Sidebar on Desktop, Slide-over Drawer on Mobile):**
  - Product Type / Category
  - Material (e.g., SS 316, Brass, Carbon Steel, Alloy)
  - Pressure Range
  - Connection Type (NPT, BSP, Compression, Flanged)
  - Size
  - Application / Industry
- **Product Grid (3 cols desktop, 2 cols tablet, 1 col mobile):**
  - Product thumbnail (`4:3` aspect ratio, descriptive `alt`), SKU tag, Title, 2-line description, key verified badges (e.g., Material, Max Pressure — or `Specs on detail page`).
  - Actions: **View Details** + **Add to Quote** (with instant visual confirmation + quantity increment if already added).
- **Empty & Loading States:** Skeleton cards while filtering; helpful empty state with "Reset Filters" and "Ask Engineering for Custom Specs".
- **Pagination:** Accessible numbered pagination + result counter (`Showing 1–12 of 48 products`).

### 3.3 Product Detail Page (`/products/[slug]`) & 3D Viewer
- **Top Split Layout:**
  - **Left Column (Media & 3D Stage):**
    - Toggle tabs when 3D model exists: `[Interactive 3D View]` | `[Photo Gallery (N)]`.
    - **3D Viewer UX:**
      - Clean neutral studio backdrop (`#F1F5F9`), centered 3D model.
      - Progress bar + spinner during `.glb` download ("Loading 3D model... 64%").
      - Floating accessible control bar (bottom of viewport, `44px` buttons):
        - **Rotate / Drag hint** (desktop mouse + touch 1-finger rotate, 2-finger pinch zoom)
        - **Reset View** (`R` key or button)
        - **Auto-Rotate On/Off**
        - **Fullscreen Toggle**
      - Mandatory subtle caption directly beneath canvas: *"Interactive 3D model is for visual inspection only and does not represent a certified engineering drawing or manufacturing specification unless verified by [YOUR COMPANY NAME]."*
      - **Automatic Fallback:** If `.glb` is unavailable or fails to load, displays Photo Gallery automatically (with non-intrusive notice if WebGL failed).
  - **Right Column (Summary & Quote Action):**
    - Breadcrumb (`Home > Products > Valves > Needle Valve`)
    - Title, SKU, Availability badge
    - Short description & key highlights
    - Quick Option Selectors (preferred Material / Connection / Size if applicable) + Quantity stepper
    - Primary button: **Add to Quote** (Amber) + Secondary: **Download Datasheet** (if available)
- **Lower Tabbed / Stacked Sections:**
  1. **Technical Specifications Table:** Grouped rows; verified values in crisp monospace; unverified rows clearly show `Pending Verification`.
  2. **Downloads & Compliance:** Product-linked datasheets, CAD/manuals, certificates.
  3. **Related Products:** Up to 4 complementary products (e.g., matching fittings/tubing).

### 3.4 WhatsApp Quote Builder (`/quote` + Slide-Over Drawer)
```mermaid
flowchart LR
    Step1["1. Review Items & Specs"] --> Step2["2. Contact Details"] --> Step3["3. Review & Send"]
    Step3 -->|Primary| WA["Open WhatsApp (wa.me link)"]
    Step3 -->|Fallback| Form["Submit Web Quote Form (DB)"]
```
- **Clear Progress Stepper:** `1. Items & Specs` -> `2. Your Details` -> `3. Review & Send`.
- **Step 1:** List of added products; edit quantity, preferred material/connection/size, per-item notes, overall application description, and optional local file selector for reference drawings/datasheets (shows attached filename & size).
- **Step 2:** Minimal required fields only:
  - Full Name *
  - Company Name *
  - Email or Phone Number *
  - Country / City (optional or required for shipping context)
- **Step 3 (Review & Send):**
  - Full read-only preview of the exact formatted WhatsApp message before opening WhatsApp.
  - Prominent button: **Send quote request on WhatsApp** (opens `wa.me/<digits>?text=...` in a new tab/app).
  - **Mandatory Post-Click & Pre-Click Guidance Box:**
    1. *"Clicking above opens WhatsApp with your quote pre-filled. You must press **Send** inside WhatsApp to submit your enquiry."*
    2. (Shown when attachments were chosen): *"Note: WhatsApp links cannot transfer files automatically. Please attach your selected drawing/datasheet directly inside the WhatsApp chat window."*
  - **Fallback Option:** Clearly visible **"WhatsApp unavailable? Submit via Web Enquiry Form"** button that saves the quote (and optional uploaded file) directly to `[YOUR COMPANY NAME]`'s backend and displays a tracking reference number.

### 3.5 Industries, About, Resources, Distributors, Contact
- **Industries (`/industries`, `/industries/[slug]`):** Clean cards -> dedicated detail page explaining real applications and linking directly to filtered products for that industry.
- **About & Manufacturing (`/about`):** Structured timeline/story, manufacturing facility highlights, quality assurance process, leadership/engineering team cards (owner-verified photos & text only).
- **Resources (`/resources`):** Search bar + category tabs (`All`, `Catalogues`, `Datasheets`, `Certificates`, `Technical Guides`, `FAQs`). Accordion UI for FAQs; direct file size/type badge + Download button for documents.
- **Distributor Enquiries (`/distributors`):** Partnership criteria, support overview, and clean application form (Company, Region, Years in Industrial Distribution, Product Interest, Contact Info).
- **Contact (`/contact`):** Verified phone (`tel:`), verified email (`mailto:`), WhatsApp direct link, office cards, optional map embed (shown only if owner supplies coordinates/embed URL), and validated contact form.

### 3.6 Admin Dashboard (`/admin`)
- Clean utility layout (left navigation rail on desktop, collapsible menu on mobile):
  - **Overview:** Counts of published products, pending enquiries, resources, and sample-data status warning if active.
  - **Products & Categories:** Searchable table, status filter (`Published`, `Draft`, `Archived`), quick Publish/Archive toggles, rich Product Editor (details, dynamic spec rows with `Verified` toggle, photo uploader, `.glb` 3D model uploader + preview, linked resources).
  - **Enquiries:** Search, filter by type/status, view quote line items & attachments, assign to staff member, update status (`NEW`, `IN_REVIEW`, `QUOTED`, `CLOSED`, `ARCHIVED`), internal notes, and **Export CSV** button.
  - **Resources & Content:** Upload/replace PDFs, edit FAQs, manage Industries & About copy.
  - **Settings:** Edit `[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]` (with real-time digits-only validation & `wa.me` preview), contact email/phone, office addresses, and toggle sample-data notice.

---

## 4. Accessibility & Usability Checklist
- Semantic landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), single `<h1>` per page.
- Visible `:focus-visible` outlines (`2px solid #0F4C81`, `2px` offset) on every interactive element.
- Full keyboard support for product filters, modals/drawers (`Escape` closes, focus trapped inside drawer), FAQ accordions, and 3D viewer controls.
- Descriptive `alt` text stored in DB (`ProductMedia.altText`) and enforced in Admin forms.
- Touch targets `>= 44x44px` on mobile; no horizontal scroll at `320px`–`375px` viewports.
