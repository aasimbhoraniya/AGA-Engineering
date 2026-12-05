# AGA Engineering — Industrial Web Platform & WhatsApp Quote Portal

A full-stack industrial engineering catalog, interactive 3D product viewer, WhatsApp quote builder, and role-based staff admin portal built for **AGA Engineering** (`www.agaengg.com`).
A website for a mechanical engineering warehouse and manufacturer of industrial products.

## Features Implemented

- **Public Website (9+ Routes):**
  - **Home (`/`)**: Headline, `Browse Products` / `Request a Quote` / `Talk to an Engineer` CTAs, featured categories, featured products, verified ISO 9001:2015 / ISO 14001:2015 / ISO 45001:2018 / CE PED/2014/68/EU certifications, manufacturing overview, industries served, and technical resources.
  - **Product Directory (`/products`, `/products/<category>`)**: Full-text SQLite FTS5 search locally (substring search on Vercel PostgreSQL), faceted filters (category, material, connection, pressure range with `bar`/`psi` toggle, size, application), sorting, pagination, side-by-side **Product Compare (`/compare`)**, and persistent `Add to Quote`.
  - **Interactive 3D Product Viewer (`/products/<category>/<slug>`)**: Self-contained WebGL2 `.glb` viewer supporting desktop/touch rotate & zoom, keyboard orbit/zoom, Reset View, Wireframe, Auto-rotate, Fullscreen, loading progress, non-engineering-drawing disclaimer, and automatic fallback to the Photo Gallery if unavailable or on error.
  - **WhatsApp Quote Builder (`/quote` + Slide-Over Drawer)**: Persistent multi-SKU quote cart, 4-step review flow, `https://wa.me/919930898964?text=...` generator with URL-length budget management, explicit *"Press Send in WhatsApp"* & manual-attachment notices, Copy Message button, and a **Web Enquiry Fallback Form** supporting up to 3 file attachments.
  - **Industries (`/industries`, `/industries/<slug>`)**, **About & Manufacturing (`/about`)**, **Resources & FAQs (`/resources`)** (including AGA Engineering's downloadable 25-page PDF catalog), **Distributors (`/distributors`)**, **Contact (`/contact`)**, and **Privacy/Terms**.
- **Protected Staff Admin Portal (`/admin`):**
  - Session-cookie authentication (`scrypt` password hashing, CSRF protection, idle & absolute timeouts, login rate limiting) and 5-role RBAC (`VIEWER`, `SALES`, `EDITOR`, `ADMIN`, `SUPER_ADMIN`).
  - Products & Categories CRUD with dynamic spec verification flags, magic-byte-checked image & `.glb` uploads, Enquiries inbox with assignment/notes/status workflow & formula-safe CSV export, Resources manager, Site/WhatsApp settings, Staff User management, and Audit Log.

## Running Locally

Prerequisites: **Python 3.11+** (verified on Python 3.13; no external pip dependencies required). Optional: **Blender 5.x** to regenerate 3D `.glb` assets and studio `.png` renders.

1. Copy `.env.example` to `.env.local`. Set `SEED_ADMIN_PASSWORD` to a unique password of at least 12 characters. In production, also set unique random `AUTH_SECRET` and `IP_HASH_SALT` values of at least 32 characters each. Development uses randomly generated session secrets when these are unset.
2. Start the server:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m app.server
   ```
3. Open `http://127.0.0.1:8000` (Public site) or `http://127.0.0.1:8000/admin/login` (Staff portal).
   - The initial Super Admin email defaults to `admin@agaengg.com`; its password is the `SEED_ADMIN_PASSWORD` value from `.env.local`.

## Running Automated Tests

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m unittest discover -s tests -v
```

## Deploying to Vercel

The project uses the Python WSGI entrypoint in `index.py`, PostgreSQL for persistent application data, and a private Vercel Blob store for uploads. Connect both resources to the Vercel project before its first request. The app creates its schema and initial catalog only when the connected database has no tables; it refuses to initialize an unrelated or partially populated schema.

Set these project environment variables for Production in Vercel:

- `APP_ENV=production`
- `AUTH_SECRET` and `IP_HASH_SALT`: independent random values, each at least 32 characters.
- `SEED_ADMIN_PASSWORD`: a unique password of at least 12 characters for the initial Super Admin account. Remove it after the first successful initialization.
- `PUBLIC_SITE_URL=https://agaengineering.vercel.app` (or the final custom domain).

Vercel supplies `POSTGRES_URL` and `BLOB_STORE_ID` when the connected resources are configured. Never commit database credentials or application secrets.

## Regenerating 3D Assets (Optional)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python scripts/generate_3d_assets.py
```
