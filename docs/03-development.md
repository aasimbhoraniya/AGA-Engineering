# Development Document

**Project:** AGA Engineering (`www.agaengg.com`) Industrial Web Platform & Quote Portal  
**Version:** 1.1 (Implemented & Verified)  
**Audience:** Full-stack developers, DevOps engineers, and QA engineers maintaining and deploying the application.

---

## 1. Development Environment Prerequisites

### 1.1 Implemented Runtime (Zero-Dependency Local Run)
| Tool | Version Verified | Notes |
| :--- | :--- | :--- |
| **Python** | `3.13.13` (stdlib `sqlite3`, `http.server`, `hashlib.scrypt`, `unittest`) | Runs immediately with zero third-party pip packages. |
| **Blender** (optional) | `5.3.0` | Used via `scripts/generate_3d_assets.py` to generate `.glb` 3D models and 4:3 `.png` studio renders. |
| **Node.js / PostgreSQL** (optional future scale-out) | `Node 20+ LTS` / `PostgreSQL 16+` | Supported target if migrating to Next.js/Postgres later. |

---

## 2. Repository Structure & Coding Standards

```text
industrial-engineering-webapp/
├── docs/                       # Architecture, UI/UX, Development, SRS, PRD documents
├── prisma/
│   ├── schema.prisma           # Database models & enums
│   ├── migrations/             # Versioned Prisma SQL migrations
│   └── seed.ts                 # Idempotent seed script ([SAMPLE DATA] clearly marked)
├── public/
│   ├── brand/                  # Original vector logo & favicon
│   ├── sample-media/           # Sample product photos & sample optimized .glb models
│   └── draco/                  # Self-hosted Draco WASM decoders for offline/fast 3D loading
├── src/
│   ├── app/                    # Next.js App Router pages, layouts, metadata, API routes
│   ├── components/             # Modular UI components grouped by domain
│   ├── lib/                    # Auth, DB, storage, validation, WhatsApp formatter, security
│   └── types/                  # Shared TypeScript interfaces
├── tests/
│   ├── unit/                   # Vitest unit tests (WhatsApp builder, Zod, CSV escaping)
│   └── e2e/                    # Playwright E2E tests (catalog, 3D fallback, quote, admin)
├── .env.example                # Documented environment variable template
├── docker-compose.yml          # Local PostgreSQL service
└── next.config.ts              # Image optimization, security headers, CSP
```

### 2.1 Coding Conventions
- **TypeScript Strict Mode:** `"strict": true` enabled in `tsconfig.json`; avoid `any`.
- **Single Source of Validation:** Define Zod schemas in `src/lib/validation/` and reuse them in both client form feedback and API/Server Action validation.
- **No Unverified Claims in Code or Seeds:** Every seeded record that is illustrative must carry `[SAMPLE DATA]` labeling or `isSampleDataActive = true` in `SiteSetting`. Unknown technical specifications must store `specValue: null, isVerified: false`.
- **Separation of Public vs. Admin Queries:** Never reuse admin Prisma projections in public Server Components or `/api/products` endpoints. Explicitly use `select` on public queries to exclude internal fields (`staffNotes`, user emails/hashes, unpublished products).

---

## 3. Environment Variables (`.env.example`)

Create `.env.local` for local development (never commit `.env` or `.env.local` to Git):

```dotenv
# Application
NODE_ENV="development"
NEXT_PUBLIC_APP_URL="http://localhost:3000"

# Database (PostgreSQL)
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/industrial_catalog?schema=public"

# Authentication (generate with: openssl rand -base64 32)
AUTH_SECRET="replace-with-32-byte-random-secret"
SESSION_MAX_AGE_SECONDS="28800"

# Initial Admin Bootstrap (used ONLY by prisma/seed.ts in dev/setup; change immediately)
SEED_ADMIN_EMAIL="admin@example-company.local"
SEED_ADMIN_PASSWORD="ChangeMeImmediately!2026"

# Default Company Placeholders (overridden dynamically by SiteSetting table in /admin/settings)
DEFAULT_COMPANY_NAME="[YOUR COMPANY NAME]"
DEFAULT_WHATSAPP_NUMBER="[WHATSAPP NUMBER]"

# Storage Configuration ("local" | "s3")
STORAGE_DRIVER="local"
LOCAL_UPLOAD_DIR="./storage/uploads"
MAX_UPLOAD_IMAGE_MB="10"
MAX_UPLOAD_DOC_MB="15"
MAX_UPLOAD_3D_MB="25"

# Optional S3-Compatible Storage (Production)
S3_BUCKET=""
S3_REGION=""
S3_ENDPOINT=""
S3_ACCESS_KEY_ID=""
S3_SECRET_ACCESS_KEY=""
S3_PUBLIC_BASE_URL=""

# Optional Spam Protection (Cloudflare Turnstile)
TURNSTILE_SITE_KEY=""
TURNSTILE_SECRET_KEY=""
```

---

## 4. Local Setup & Runbook

1. **Clone / Enter Workspace & Install Dependencies:**
   ```bash
   cd industrial-engineering-webapp
   npm install
   ```
2. **Configure Environment:**
   ```bash
   cp .env.example .env.local
   # Edit DATABASE_URL and AUTH_SECRET
   ```
3. **Start PostgreSQL (if using Docker):**
   ```bash
   docker compose up -d db
   ```
4. **Apply Database Schema & Seed Sample Data:**
   ```bash
   npx prisma migrate dev
   npx prisma db seed
   ```
5. **Run Development Server:**
   ```bash
   npm run dev
   ```
   Open `http://localhost:3000` for the public site and `http://localhost:3000/admin` for the staff dashboard.

---

## 5. Key Implementation Details & Guardrails

### 5.1 WhatsApp Number & Message Builder (`src/lib/whatsapp/`)
- **Digits-Only Sanitization:** Strip `+`, spaces, hyphens, and parentheses when generating `wa.me` links (`whatsappNumber.replace(/\D/g, "")`). Validate that the configured number is 8–15 digits before enabling live WhatsApp links; if still set to `[WHATSAPP NUMBER]`, display a clear setup/configuration warning rather than generating a broken `wa.me` link.
- **Message Structure:**
  ```text
  *Quote Request — [YOUR COMPANY NAME]*
  *Contact:* Jane Doe | Acme Process Ltd
  *Email/Phone:* jane@acme.example | +1-555-0100
  *Country:* UAE

  *Requested Items:*
  1. High-Pressure Needle Valve (SKU: NV-SS316-6000)
     - Qty: 10
     - Specs: 1/4" NPT, SS 316, 6000 PSI
     - Notes: Sour gas service

  *Application Notes:* Skid manifold assembly
  *Attachments Selected (to attach manually in chat):* manifold-sketch.pdf
  ```
- **URL Length Safety:** Keep `encodeURIComponent(message)` safely under ~1,900 characters for cross-browser/mobile deep-link reliability; if a quote contains many items, include SKU + Qty summary and suggest submitting the full line-item breakdown via the fallback web form or attaching the PDF.

### 5.2 3D Model Pipeline & Optimization
- **Supported Format:** Binary glTF (`.glb`) only for runtime rendering (single HTTP request, textures embedded).
- **Compression:** Use Draco mesh compression with self-hosted decoder files in `public/draco/` so the viewer does not depend on external CDNs.
- **Asset Budget:** Target `< 3 MB` per `.glb`, `< 50,000` triangles, `1024x1024` max PBR textures.
- **Resilient Rendering:** Wrap `<Canvas>` in a React `ErrorBoundary` + `webglcontextlost` listener. If loading fails or WebGL is unsupported, automatically transition to `ProductGallery` and log a non-blocking warning.

### 5.3 Safe File Uploads (`src/lib/storage/`)
- Inspect file **magic bytes** (`file-type` or custom header check) in addition to `Content-Type` and extension:
  - `.jpg/.jpeg`: `FF D8 FF`
  - `.png`: `89 50 4E 47`
  - `.webp`: `RIFF....WEBP`
  - `.pdf`: `%PDF-`
  - `.glb`: `glTF` (`67 6C 74 66` little-endian header)
- Rename files to `crypto.randomUUID() + ext` to eliminate path traversal (`../`) and filename injection.
- Serve user-submitted quote attachments from an authenticated admin download endpoint with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff` (never publicly list or expose customer attachments).

### 5.4 CSV Export Security (`src/lib/security/csv.ts`)
- Before exporting enquiry fields (`contactName`, `companyName`, `applicationNotes`, etc.), neutralize spreadsheet formulas:
  ```ts
  export function sanitizeCsvCell(value: string | null | undefined): string {
    const raw = (value ?? "").replace(/\r?\n/g, " ");
    const safe = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
    return `"${safe.replace(/"/g, '""')}"`;
  }
  ```

---

## 6. Testing, Verification & Chrome DevTools Audit Plan

| Test Layer | Command | Scope |
| :--- | :--- | :--- |
| **Typecheck & Lint** | `npm run typecheck && npm run lint` | Strict TypeScript, ESLint, Next.js rules |
| **Unit Tests** | `npm run test` (Vitest) | WhatsApp URL formatter, digits sanitizer, Zod schemas, CSV formula escaping, magic-byte validator |
| **Build Check** | `npm run build` | Production SSR/SSG compilation, route generation, sitemap verification |
| **E2E Tests** | `npm run test:e2e` (Playwright) | Product search & filters, 3D viewer controls & fallback, multi-step quote & WhatsApp link generation, fallback form submission, Admin login/CRUD/CSV export, mobile viewports (`375x812`) |
| **Chrome DevTools Audit** | `chrome-devtools` MCP | Console error check (0 errors), network 4xx/5xx audit, LCP/CLS inspection, accessibility snapshot & contrast verification |

---

## 7. Production Deployment Guide

1. **Provision Infrastructure:**
   - Managed PostgreSQL database (TLS enabled).
   - Object storage bucket (S3 / Cloudflare R2 / Vercel Blob) for uploaded product images, `.glb` models, and PDF resources.
   - Node.js / Docker host (Vercel, Railway, Fly.io, or AWS ECS).
2. **Run Migrations & Initial Admin Setup:**
   ```bash
   npx prisma migrate deploy
   ```
   Create the initial verified `ADMIN` user and configure `[YOUR COMPANY NAME]`, `[WHATSAPP NUMBER]`, and verified contact details in `/admin/settings`.
3. **Verify Pre-Launch Checklist:**
   - Confirm `isSampleDataActive` is switched off once real products & certifications are entered.
   - Verify `/sitemap.xml` and `/robots.txt` return expected routes and disallow `/admin`.
   - Confirm HTTPS, `AUTH_SECRET`, CSP headers, and rate limiting are active.
