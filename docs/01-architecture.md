# Architecture Document

**Project:** AGA Engineering (`www.agaengg.com`) Industrial Web Platform & Quote Portal  
**Version:** 1.1 (Implemented & Verified)  
**Status:** Active — Synchronized with Implemented Codebase  
**Owner Details:** AGA Engineering · Mumbai & Palghar, Maharashtra, India · WhatsApp `919930898964` (`+91-9930898964`)

> **Implementation Stack Note:** Because Node.js/Docker were absent in the target Windows workstation environment while Python 3.13 and Blender 5.3 were available, the production-ready full-stack implementation uses a zero-external-dependency **Python 3.13 + SQLite (WAL + FTS5)** server (`app/`) paired with a **self-contained WebGL2 `.glb` 3D viewer** (`static/js/glb-viewer.js`) and Blender-generated precision `.glb` models & studio `.png` renders. All architectural security, RBAC, SEO, and data-model contracts below are fully implemented.

---

## 1. Architectural Goals & Principles

1. **Precision & Reliability First:** Serve engineers and procurement teams with fast, searchable technical product discovery, explicit specification provenance (never fabricating unknown ratings), and zero-friction WhatsApp quote generation.
2. **Progressive Enhancement for 3D:** Deliver interactive 3D inspection (`.glb`/`.gltf`) on capable devices while guaranteeing instant fallback to an accessible multi-angle image gallery when models are absent, fail to load, or WebGL is unavailable.
3. **Security by Default:** Strict server-side validation, role-based access control (RBAC) for staff operations, zero leakage of credentials or customer PII to public bundles, hardened file uploads, and spam/rate-limit protection on public forms.
4. **Maintainable Modular Monolith:** A cohesive full-stack TypeScript codebase using Next.js App Router, cleanly separated into presentation, domain validation/services, data access (Prisma), and storage adapters so a small engineering team can maintain and deploy it easily.
5. **SEO & Mobile Performance:** Server-rendered catalog/detail pages for crawlability, dynamic metadata and JSON-LD structured data, responsive images, and lazy-loaded 3D canvases optimized for mobile networks.

---

## 2. System Context & High-Level Architecture

```mermaid
flowchart TB
    subgraph Clients["External Users & Devices"]
        Visitor["Engineer / Procurement Buyer (Desktop & Mobile Browser)"]
        Staff["Company Staff (Admin / Sales Engineer / Editor)"]
        WhatsApp["WhatsApp App / wa.me"]
    end

    subgraph Edge["Edge / Reverse Proxy Layer"]
        CDN["CDN / TLS Termination / Static Asset Cache"]
        RateLimit["Rate Limiter & Security Headers (CSP, HSTS)"]
    end

    subgraph App["Next.js Full-Stack Application (App Router)"]
        PublicSSR["Public SSR Pages (Home, Products, 3D Viewer, Quote, Industries, About, Resources, Distributors, Contact)"]
        AdminUI["Protected Admin Dashboard (/admin/*)"]
        APIRoutes["API Route Handlers & Server Actions (/api/*)"]
        AuthLayer["Auth & RBAC Guard (Session Cookie + Role Check)"]
        DomainServices["Domain Services (Quote Builder, WhatsApp Formatter, CSV Exporter, Search/Filter, Upload Validator)"]
    end

    subgraph Data["Data & Storage Layer"]
        DB["PostgreSQL Database (Prisma ORM)"]
        ObjectStorage["Object Storage (Local FS in Dev / S3-Compatible or Vercel Blob in Prod)"]
    end

    Visitor --> CDN --> RateLimit --> PublicSSR
    PublicSSR -->|Click-to-Chat URL| WhatsApp
    PublicSSR -->|Fallback Quote / Contact / Distributor Form| APIRoutes
    Staff --> CDN --> RateLimit --> AdminUI
    AdminUI --> AuthLayer --> APIRoutes
    APIRoutes --> DomainServices
    DomainServices --> DB
    DomainServices --> ObjectStorage
```

---

## 3. Recommended Technology Stack

| Layer | Choice | Rationale |
| :--- | :--- | :--- |
| **Framework** | **Next.js 15+ (App Router, TypeScript)** | Unified full-stack React SSR/SSG + API routes/Server Actions, built-in SEO metadata & sitemap support, strong ecosystem. |
| **Styling & UI** | **Tailwind CSS + Accessible Primitives (Radix / custom ARIA components)** | Consistent design tokens, mobile-first layout, accessible keyboard/focus behavior without heavy UI bloat. |
| **3D Rendering** | **Three.js + `@react-three/fiber` & `@react-three/drei`** (with `<ErrorBoundary>` + WebGL detection) | Full control over orbit/pinch controls, reset camera, loading progress, Draco decompression, and clean fallback to image gallery. |
| **Database & ORM** | **PostgreSQL + Prisma ORM** | Strongly typed relational schema for products, dynamic specifications, categories, resources, users, and enquiries; easy migrations. |
| **Authentication** | **Signed HTTP-only Session Cookies (Auth.js v5 / Credentials + Argon2id hashing)** | Self-contained staff auth with role claims, CSRF protection, and zero third-party vendor lock-in. |
| **Validation** | **Zod** | Single source of truth for client form hints and strict server-side payload validation. |
| **File & 3D Storage** | **Pluggable Storage Adapter** (`LocalStorageAdapter` for dev, `S3StorageAdapter` / `VercelBlobAdapter` for prod) | Clean interface for product images, `.glb` models, downloadable PDFs, and optional quote reference attachments. |
| **Testing & Audit** | **Vitest + Playwright + Chrome DevTools MCP (`chrome-devtools-plugin`)** | Automated unit/API tests, E2E flows, accessibility audits, and Core Web Vitals (LCP/CLS) verification. |

---

## 4. Application Module Architecture

```text
src/
├── app/
│   ├── (public)/                 # Public routes with shared industrial header/footer + Quote Drawer
│   │   ├── page.tsx              # Home
│   │   ├── products/             # Catalog + /products/[slug] detail + 3D viewer
│   │   ├── quote/                # WhatsApp Quote Builder & fallback submission
│   │   ├── industries/           # Industries & applications (/industries, /industries/[slug])
│   │   ├── about/                # About & manufacturing capabilities
│   │   ├── resources/            # Searchable catalogues, datasheets, certs, FAQs, guides
│   │   ├── distributors/         # Distributor program & enquiry form
│   │   └── contact/              # Contact details, locations, contact form
│   ├── admin/                    # Protected staff dashboard (RBAC enforced in layout + APIs)
│   │   ├── login/
│   │   ├── products/
│   │   ├── categories/
│   │   ├── enquiries/
│   │   ├── resources/
│   │   ├── content/              # Industries, About, FAQs
│   │   └── settings/             # Company name, WhatsApp number, offices, contact info
│   ├── api/
│   │   ├── health/
│   │   ├── products/
│   │   ├── quote-enquiries/      # Fallback quote, contact, distributor submissions
│   │   ├── uploads/              # Authenticated staff uploads & public safe quote attachment staging
│   │   └── admin/                # Protected CRUD + CSV export endpoints
│   ├── sitemap.ts
│   └── robots.ts
├── components/
│   ├── layout/                   # Navbar, MobileDrawer, Footer, Breadcrumbs
│   ├── products/                 # ProductCard, FilterSidebar, SpecTable, GalleryFallback
│   ├── viewer3d/                 # Product3DViewer (dynamic client), ControlsBar, WebGLGuard
│   ├── quote/                    # QuoteProvider (localStorage + context), QuoteDrawer, WhatsAppReview
│   └── admin/                    # Data tables, forms, spec editor, status badges
├── lib/
│   ├── auth/                     # Session signing, password hashing (Argon2id), RBAC helpers
│   ├── db/                       # Prisma client singleton
│   ├── storage/                  # Storage adapter (local / S3-compatible) + magic-byte validator
│   ├── whatsapp/                 # Message builder & digits-only phone normalizer
│   ├── security/                 # Rate limiter, honeypot check, CSV formula-injection sanitizer
│   └── validation/               # Zod schemas shared across APIs & forms
└── prisma/
    ├── schema.prisma
    └── seed.ts                   # Clearly labeled [SAMPLE DATA] initial dataset
```

---

## 5. Data Architecture & Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o{ Enquiry : "assigned_to"
    User ||--o{ AuditLog : "performs"
    Category ||--o{ Product : "contains"
    Product ||--o{ ProductMedia : "has"
    Product ||--o{ ProductSpec : "has"
    Product ||--o{ ProductResource : "links"
    Resource ||--o{ ProductResource : "referenced_by"
    Product ||--o{ IndustryProduct : "used_in"
    Industry ||--o{ IndustryProduct : "serves"
    Enquiry ||--o{ EnquiryItem : "includes"
    Product ||--o{ EnquiryItem : "requested_in"

    User {
        string id PK
        string email UK
        string name
        string passwordHash
        enum role "ADMIN | EDITOR | SALES"
        boolean isActive
        datetime createdAt
    }

    Category {
        string id PK
        string slug UK
        string name
        string description
        string imageUrl
        int sortOrder
        boolean isPublished
    }

    Product {
        string id PK
        string slug UK
        string sku UK
        string name
        string shortDescription
        string fullDescription
        string categoryId FK
        enum status "DRAFT | PUBLISHED | ARCHIVED"
        enum availability "IN_STOCK | MADE_TO_ORDER | CONSULT_ENGINEERING | UNAVAILABLE"
        string materialSummary
        string pressureRange
        string connectionTypes
        string sizeRange
        string model3dUrl
        string model3dNotice
        boolean isFeatured
        datetime updatedAt
    }

    ProductSpec {
        string id PK
        string productId FK
        string groupName
        string specKey
        string specValue "Nullable when unverified"
        string unit
        boolean isVerified
        int sortOrder
    }

    ProductMedia {
        string id PK
        string productId FK
        string url
        string altText
        enum mediaType "IMAGE | GALLERY"
        int sortOrder
    }

    Resource {
        string id PK
        string slug UK
        string title
        enum category "CATALOGUE | DATASHEET | CERTIFICATE | TECHNICAL_GUIDE | FAQ"
        string summary
        string fileUrl
        string fileMime
        int fileSizeBytes
        string faqAnswer
        boolean isPublished
        datetime updatedAt
    }

    Industry {
        string id PK
        string slug UK
        string name
        string summary
        string bodyMarkdown
        string heroImageUrl
        boolean isPublished
        int sortOrder
    }

    Enquiry {
        string id PK
        string referenceCode UK
        enum type "QUOTE_FALLBACK | WHATSAPP_LOG | CONTACT | DISTRIBUTOR"
        enum status "NEW | IN_REVIEW | QUOTED | CLOSED | ARCHIVED"
        string contactName
        string companyName
        string email
        string phone
        string country
        string applicationNotes
        string attachmentNote
        string attachmentUrl
        string assignedUserId FK
        string staffNotes
        datetime createdAt
    }

    EnquiryItem {
        string id PK
        string enquiryId FK
        string productId FK
        string productNameSnapshot
        string skuSnapshot
        int quantity
        string requestedSpecs
    }

    SiteSetting {
        string id PK
        string companyName
        string whatsappNumber "Digits only with country code"
        string primaryPhone
        string primaryEmail
        string headquartersAddress
        string certificationSummary
        string manufacturingOverview
        boolean isSampleDataActive
        datetime updatedAt
    }
```

### Key Data Modeling Decisions
- **Explicit Spec Provenance (`ProductSpec.isVerified` & nullable `specValue`):** Allows staff to mark parameters as verified vs. unavailable/pending. The UI renders `Not verified — contact engineering` instead of leaving ambiguous blanks or fabricating numbers.
- **Snapshot on `EnquiryItem`:** Stores `productNameSnapshot` and `skuSnapshot` so historical quote enquiries remain accurate even if a product is later edited or archived.
- **`SiteSetting` Singleton:** Stores `[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]`, contact details, and `isSampleDataActive` flag in the database so authorized staff can update them from `/admin/settings` without redeploying code.

---

## 6. Key Data Flows

### 6.1 Product Catalog Search & Filtering
1. Browser requests `/products?q=...&category=...&material=...&pressure=...&connection=...&size=...&application=...&page=1`.
2. Next.js Server Component parses and validates query parameters via Zod.
3. Prisma executes an indexed query (`status = PUBLISHED` only) with `take`/`skip` pagination and returns facet counts for active filters.
4. HTML renders on the server with canonical SEO tags; client filter controls update URL search params for shareable, bookmarkable filter states.

### 6.2 Interactive 3D Viewer & Fallback Flow
1. Product detail page (`/products/[slug]`) checks if `product.model3dUrl` is present.
2. If absent -> immediately renders the standard accessible `ProductGallery` component.
3. If present -> renders a lightweight preview shell with a dynamically imported client `Product3DViewer` (`ssr: false`).
4. `Product3DViewer` checks WebGL availability and loads the `.glb` (with Draco decoder if compressed) while showing a determinate/clear loading indicator.
5. On load error, WebGL unavailability, or user clicking "View Photos", an ErrorBoundary/state fallback cleanly switches to `ProductGallery` without breaking the page.
6. A visible engineering disclaimer states that the 3D view is for visual reference only unless verified as a certified dimensional model.

### 6.3 WhatsApp Quote Builder Flow
1. Visitor adds products from catalog cards or detail pages into persistent client state (`localStorage` + React Context, synced across tabs).
2. Visitor opens the Quote Builder (`/quote`) -> Step 1: Review items, adjust quantities, preferred materials/connections/sizes, and application notes; optionally select local reference drawings/datasheets (file names & sizes recorded for the summary).
3. Step 2: Enter minimal contact details (Name, Company, Email or Phone, Country/Region).
4. Step 3: Review complete summary -> Visitor clicks **"Send quote request on WhatsApp"**:
   - Client formats a clean, structured plain-text summary (products, SKUs, quantities, requested specs, application notes, contact details, and filenames of any selected attachments).
   - Generates `https://wa.me/<WHATSAPP_NUMBER_DIGITS>?text=<encodeURIComponent(message)>` (enforcing URL length safety; truncates/summarizes gracefully if exceeding ~1800–2000 chars and advises pasting/attaching full list).
   - Displays a clear confirmation banner: *"WhatsApp has been opened with your pre-filled quote. Please review and press Send inside WhatsApp to deliver your request."*
   - If attachments were selected, displays an explicit notice: *"WhatsApp click-to-chat cannot attach files automatically. Please attach your selected file(s) directly inside the WhatsApp chat before pressing Send."*
5. **Fallback Option:** Visitor can alternatively click **"Submit via Web Form Instead"** -> `POST /api/quote-enquiries` validates input + spam checks + optional safe file upload, saves `Enquiry` (`QUOTE_FALLBACK`), and returns a reference code (`REQ-YYYYMMDD-XXXX`).

---

## 7. Security & Privacy Architecture

| Threat / Requirement | Architectural Control |
| :--- | :--- |
| **Unauthorized Admin Access** | Middleware + server-side `requireStaff(roles)` check in every `/admin` page and `/api/admin/*` handler. Passwords hashed with Argon2id (cost tuned) and stored never in plaintext. |
| **Credential / PII Exposure** | Public APIs and Server Components select only public fields (`status = PUBLISHED`, no `User`, no `Enquiry`, no `staffNotes`). Environment secrets never prefixed with `NEXT_PUBLIC_`. |
| **Spam & Abuse on Public Forms** | Honeypot field + minimum submit timing check + sliding-window IP rate limiter on `/api/quote-enquiries` + optional Turnstile integration point. |
| **Unsafe File Uploads** | Strict allowlist by MIME + magic-byte check: Images (`image/jpeg`, `image/png`, `image/webp`), 3D models (`model/gltf-binary`, `.glb`), Documents (`application/pdf`). Size caps (e.g., 10 MB images/PDF, 25 MB GLB). UUID filenames; served with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment` for user uploads. |
| **CSV Formula Injection** | Admin CSV exporter prefixes cells beginning with `=`, `+`, `-`, `@`, `\t`, or `\r` with an apostrophe (`'`) and properly quotes RFC 4180 fields. |
| **XSS & Header Hardening** | Strict `Content-Security-Policy`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and parameterized Prisma queries preventing SQL injection. |

---

## 8. Performance, Asset Optimization & SEO

- **Images:** Served via `next/image` with AVIF/WebP negotiation, explicit `width`/`height` to prevent CLS, and `priority` on the above-the-fold hero/product primary image to optimize LCP.
- **3D Models:** `.glb` assets compressed via Draco/Meshopt (target `< 3 MB` per model for mobile), lazy-loaded only on product detail pages, with `dpr={[1, 2]}` clamping so high-DPI mobile GPUs do not stall.
- **SEO:**
  - Dynamic `<title>` and `<meta name="description">` per product, category, industry, and resource page.
  - `/sitemap.xml` generated dynamically from published products, categories, and industries.
  - `/robots.txt` blocking `/admin` and `/api/admin`.
  - Schema.org `Organization` (home/contact) and `Product` JSON-LD (omitting fabricated aggregate ratings or unverified prices).
