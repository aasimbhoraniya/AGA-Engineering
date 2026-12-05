"""Idempotent database seed with verified AGA Engineering catalog & company details."""

import json
import os
import time
from typing import Any, Dict, List, Optional

from .auth import hash_password
from .config import settings
from .db import db_session, get_site_settings, new_id, rebuild_product_fts, set_site_setting


def _model_size(slug: str) -> int:
    p = settings.STATIC_DIR / "models" / f"{slug}.glb"
    return p.stat().st_size if p.exists() else 0


def _catalog_pdf_size() -> int:
    p = settings.STATIC_DIR / "resources" / "aga-engineering-catalog.pdf"
    return p.stat().st_size if p.exists() else 0


def seed_database(force: bool = False) -> None:
    with db_session() as conn:
        now = int(time.time())

        # 1. Seed initial Admin / Staff accounts if users table is empty
        user_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if user_count == 0:
            if len(settings.SEED_ADMIN_PASSWORD) < 12:
                raise RuntimeError("Set SEED_ADMIN_PASSWORD to at least 12 characters before initial setup.")
            admin_id = new_id()
            conn.execute(
                """
                INSERT INTO users(id, email, name, password_hash, role, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'SUPER_ADMIN', 1, ?, ?)
                """,
                (
                    admin_id,
                    settings.SEED_ADMIN_EMAIL.lower(),
                    "Saad Sunasara (Super Admin)",
                    hash_password(settings.SEED_ADMIN_PASSWORD),
                    now,
                    now,
                ),
            )

        # 2. Seed Site Settings (verified from AGA Engineering Visiting Card & Catalog)
        existing_settings = get_site_settings(conn)
        if not existing_settings or force:
            defaults: Dict[str, Any] = {
                "company_name": "AGA Engineering",
                "tagline": "Where Innovation Meets Quality",
                "hero_headline": "Precision Instrumentation Valves, Tube Fittings & Manifolds Engineered for Critical Service",
                "hero_intro": (
                    "Manufacturer, supplier, and exporter of instrumentation tube fittings, precision pipe fittings, "
                    "needle & ball valves, multi-way manifolds, hydraulic/pneumatic fittings, and accessories — manufactured "
                    "across two equipped units in India under ISO 9001:2015, ISO 14001:2015, ISO 45001:2018, and CE PED/2014/68/EU."
                ),
                "whatsapp_number": "919930898964",
                "whatsapp_greeting": "Hello AGA Engineering team, I would like technical assistance / a quotation.",
                "primary_contact_name": "Saad Sunasara (Sales & Marketing Head)",
                "phones": ["+91-9930898964", "+91-7304440745", "+91-9819158111"],
                "emails": ["sales@agaengg.com", "info@agaengg.com", "saad@agaengg.com"],
                "website_url": "https://www.agaengg.com",
                "offices": [
                    {
                        "label": "Registered Office & Factory (Palghar)",
                        "address": "A/2, Plot No: 34 & 35, Survey No 352/K, Sagar Viva Industrial Estate, Opposite National Highway 8, Pelhar, Nallasopara (East), Palghar - 401208, Mumbai, Maharashtra, India.",
                    },
                    {
                        "label": "Registered Office (Mumbai)",
                        "address": "B/601, Mukarrama, Momin Nagar, Patel Estate Road, Jogeshwari (W), Mumbai - 102, Maharashtra, India.",
                    },
                    {
                        "label": "Factory Unit (Jogeshwari)",
                        "address": "C/61, Rahat Compound, Raghvendra Mandir Road, Near Ajit Glass, Jogeshwari (W), Mumbai - 102, Maharashtra, India.",
                    },
                ],
                "map_embed_url": "",
                "certifications": [
                    {
                        "code": "ISO 9001:2015",
                        "title": "Quality Management Systems",
                        "issuer": "Royal Impact Certification Ltd.",
                        "cert_no": "221IUQ50",
                        "scope": "Design, R&D, manufacture & export of instrumentation valves, manifolds, compression tube fittings & pipe fittings.",
                    },
                    {
                        "code": "ISO 14001:2015",
                        "title": "Environmental Management Systems",
                        "issuer": "Royal Impact Certification Ltd.",
                        "cert_no": "21IUE61B",
                        "scope": "Environmental management across manufacturing and operations.",
                    },
                    {
                        "code": "ISO 45001:2018",
                        "title": "Occupational Health & Safety Management Systems",
                        "issuer": "Royal Impact Certification Ltd.",
                        "cert_no": "21IUD96AC",
                        "scope": "Occupational health and safety management across shop-floor and testing operations.",
                    },
                    {
                        "code": "CE – PED/2014/68/EU",
                        "title": "Pressure Equipment Directive",
                        "issuer": "Royal Stancert B.V.",
                        "cert_no": "CE-10-110-001",
                        "scope": "Pressure accessories conformity assessment under PED 2014/68/EU.",
                    },
                ],
                "warranty_statement": (
                    "All AGA Engineering products carry a 12-month warranty from the date of shipment against defects "
                    "in material or workmanship (replacement of determined defective parts only)."
                ),
                "about_story": (
                    "AGA Engineering is an Indian manufacturer, supplier, and exporter with more than 10 years of "
                    "experience designing, developing, and producing instrumentation tube fittings, precision pipe fittings, "
                    "instrumentation valves, manifolds, and customized engineering solutions for domestic and international markets."
                ),
                "manufacturing_overview": (
                    "Operating across two manufacturing units in India, AGA Engineering produces precision components using "
                    "CNC lathes, single-spindle auto screw machines, capstan lathes, thread rolling, and drilling machinery. "
                    "Every production batch undergoes staged inspection, ultrasonic/controlled cleaning & drying, hygienic assembly, "
                    "in-house pressure testing under HSE guidelines, and thread-capped protective export packaging."
                ),
                "quality_process_steps": [
                    {"step": "1. Material Traceability & Design R&D", "detail": "Certified material test reports (EN 10204 3.1 / heat traceability where specified) and CAD-driven dimensional engineering."},
                    {"step": "2. Precision CNC Machining", "detail": "CNC lathes, single-spindle auto screw machines, capstan lathes, and thread rolling held to stringent tolerances."},
                    {"step": "3. Cleaning & Drying", "detail": "Controlled cleaning and drying equipment to remove machining residues prior to valve/fitting assembly."},
                    {"step": "4. Hygienic Assembly & 100% Testing", "detail": "In-house pressure testing rigs operated strictly under HSE operator safety guidelines."},
                    {"step": "5. Protective Export Packaging", "detail": "Plastic thread-protection caps, sealed clear polyethylene bags, labeled cartons, and export wooden crates."},
                ],
                "distributor_criteria": (
                    "We partner with established regional industrial suppliers, instrumentation stockists, and EPC procurement "
                    "partners serving Oil & Gas, Petrochemical, Chemical, Pharmaceutical, Power, Hydraulic, and Pneumatic sectors."
                ),
                "distributor_steps": [
                    "Submit your company profile, target territory, and product focus using the form below.",
                    "Our sales & export leadership reviews regional coverage and technical support capability.",
                    "Aligned partners receive catalog documentation, price schedules, and stocking onboarding support.",
                ],
                "show_sample_banner": False,
            }
            for k, v in defaults.items():
                set_site_setting(conn, k, v, "seed")

        # Skip catalog/content seed if already populated unless forced
        cat_count = conn.execute("SELECT COUNT(*) AS c FROM categories").fetchone()["c"]
        if cat_count > 0 and not force:
            return

        # 3. Categories
        categories_data = [
            ("tube-fittings", "Tube Fittings", "Single ferrule, double ferrule, 37-degree flare, DIN 2353, and stainless steel push-in tube fittings.", "/static/images/products/double-ferrule-fitting.png", 1),
            ("pipe-fittings", "Pipe Fittings & Couplings", "Precision instrumentation pipe fittings, adaptors, and stainless steel quick connect couplings.", "/static/images/products/single-ferrule-fitting.png", 2),
            ("instrumentation-valves", "Instrumentation Valves", "Bar stock & forged needle valves, ball valves, gauge root, check, relief, toggle, bleed, and purge valves.", "/static/images/products/needle-valve.png", 3),
            ("manifolds", "Manifolds & Block Valves", "2-way, 3-way, and 5-way instrumentation manifolds, monoflange valves, and integrated block & bleed valves.", "/static/images/products/manifold-valve-5way.png", 4),
            ("accessories-tubing", "Accessories & Tubing", "Air headers, condensate pots, syphons, snubbers, and seamless instrumentation tubing.", "/static/images/products/condensate-pot.png", 5),
            ("gauges-transmitters", "Gauges & Transmitters", "Pressure gauges and process transmitters — supplied to project specification.", "/static/images/products/pressure-gauge.png", 6),
        ]
        cat_ids: Dict[str, str] = {}
        for slug, name, desc, img, order in categories_data:
            cid = new_id()
            cat_ids[slug] = cid
            conn.execute(
                """
                INSERT INTO categories(id, slug, name, description, image_url, sort_order, status, seo_title, seo_description)
                VALUES (?, ?, ?, ?, ?, ?, 'PUBLISHED', ?, ?)
                """,
                (cid, slug, name, desc, img, order, f"{name} | AGA Engineering", desc),
            )

        # 4. Products (25 verified catalog products + 2 consult-engineering items for tubing & transmitters)
        # Tuple format: (slug, sku, name, category_slug, summary, description, availability, materials, connections, sizes, apps, industries, p_min, p_max, p_disp, temp, featured, is_sample, model_slug, img_slug, specs, options)
        products_spec_list: List[Dict[str, Any]] = [
            {
                "slug": "double-ferrule-tube-fittings",
                "sku": "AGA-DFT",
                "name": "Double Ferrule Tube Fittings",
                "category": "tube-fittings",
                "summary": "4:1 safety factor twin-ferrule compression tube fittings with silver-plated nuts and case-hardened back ferrules.",
                "description": (
                    "AGA Engineering Double Ferrule Compression Tube Fittings are engineered with a 4:1 safety factor and "
                    "manufactured to tight tolerances for leak-free performance under vibration, high pressure, high temperature, "
                    "and deep vacuum. Bodies and nuts in SS316 are traceable to certified material test reports; nuts are internally "
                    "silver-plated to reduce torque and prevent galling."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 304", "Alloy 400", "Brass", "Carbon Steel"],
                "connections": ["NPT", "BSP", "BSPT", "Compression Tube"],
                "sizes": ['1/8" to 1"', "3mm to 38mm OD"],
                "applications": ["Instrumentation", "Gas Service", "Hydraulic", "Chemical & Fertilizer", "Pneumatic"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "chemical-fertilizers", "power-generation"],
                "p_min": 0.0,
                "p_max": 689.0,
                "p_disp": "Up to 10,000 psig (size dependent)",
                "temp": "Up to 428°C",
                "featured": 1,
                "is_sample": 0,
                "model": "double-ferrule-fitting",
                "img": "double-ferrule-fitting",
                "specs": [
                    ("Design", "Safety Factor", "4:1", "", 1),
                    ("Design", "Body Construction", "Forged Body or Bar Stock Body", "", 1),
                    ("Design", "Interchangeability", "Functionally interchangeable with major twin-ferrule brands", "", 1),
                    ("Ratings", "Max Working Pressure", "Up to 10,000 (depending on size)", "psig", 1),
                    ("Ratings", "Max Temperature Rating", "Up to 428", "°C", 1),
                    ("Compliance", "Certifications", "ISO 9001:2015, ISO 14001:2015, ISO 45001:2018, PED 2014/68/EU", "", 1),
                    ("Dimensions", "Tube OD Range (Fractional / Metric)", '1/8" to 1" / 3mm to 38mm', "", 1),
                    ("Dimensions", "Overall Length (By Configuration)", None, "mm", 0),
                ],
                "options": [
                    ("MATERIAL", "Material", "SS 316"),
                    ("MATERIAL", "Material", "Alloy 400"),
                    ("MATERIAL", "Material", "Brass"),
                    ("CONNECTION", "End Connection", "NPT"),
                    ("CONNECTION", "End Connection", "BSP / BSPT"),
                    ("SIZE", "Tube OD", '1/4" (6mm)'),
                    ("SIZE", "Tube OD", '1/2" (12mm)'),
                ],
            },
            {
                "slug": "single-ferrule-tube-fittings",
                "sku": "AGA-SFT",
                "name": "Single Ferrule Tube Fittings",
                "category": "tube-fittings",
                "summary": "Precision single-ferrule compression fittings with tapered pipe threads for positive leak-free sealing.",
                "description": (
                    "Crafted to precise tolerances for control systems, process instrumentation, chemical, power generation, "
                    "petroleum, and pulp & paper plants. Taper pipe threads are machined to maximum tolerances for maximum thread engagement."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 304", "Alloy 400", "Brass", "Carbon Steel"],
                "connections": ["NPT", "BSP", "BSPT", "Compression Tube"],
                "sizes": ['1/8" to 1/2"', "3mm to 38mm OD"],
                "applications": ["Instrumentation", "Gas Service", "Hydraulic", "Chemical & Fertilizer", "Pneumatic"],
                "industries": ["chemical-fertilizers", "power-generation", "industrial-oem-marine"],
                "p_min": 0.0,
                "p_max": 689.0,
                "p_disp": "Up to 10,000 psig (size dependent)",
                "temp": "Up to 428°C",
                "featured": 0,
                "is_sample": 0,
                "model": "single-ferrule-fitting",
                "img": "single-ferrule-fitting",
                "specs": [
                    ("Design", "Body Type", "Forged Body or Bar Stock Body", "", 1),
                    ("Ratings", "Max Working Pressure", "Up to 10,000 (depending on size)", "psig", 1),
                    ("Ratings", "Max Temperature Rating", "Up to 428", "°C", 1),
                    ("Dimensions", "Size Range", '1/8" to 1/2" / 3mm to 38mm Tube OD', "", 1),
                ],
                "options": [
                    ("MATERIAL", "Material", "SS 316"),
                    ("MATERIAL", "Material", "Brass"),
                    ("CONNECTION", "End Connection", "NPT"),
                    ("SIZE", "Size", '1/4" OD'),
                ],
            },
            {
                "slug": "din-2353-tube-fittings",
                "sku": "AGA-DIN2353",
                "name": "DIN 2353 Hydraulic Tube Fittings",
                "category": "tube-fittings",
                "summary": "L-Series (light) and S-Series (heavy) DIN 2353 bite-type hydraulic tube fittings rated up to 630 bar.",
                "description": (
                    "Manufactured to provide leak-proof connections in high-pressure hydraulic and process tubing systems. "
                    "Available in L-Series (6mm to 42mm ODT) and S-Series (6mm to 38mm ODT) with NPT, BSP/BSPT, ISO Metric, and SAE/MS thread options."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Carbon Steel", "Alloy Steel", "Nickel Alloy", "Brass"],
                "connections": ["NPT", "BSP", "BSPT", "ISO Metric", "SAE/MS"],
                "sizes": ["6mm to 42mm OD (L-Series)", "6mm to 38mm OD (S-Series)"],
                "applications": ["Hydraulic", "Instrumentation"],
                "industries": ["hydraulic-pneumatic", "industrial-oem-marine"],
                "p_min": 0.0,
                "p_max": 630.0,
                "p_disp": "Up to 630 bar (9,137 psi)",
                "temp": "Up to 428°C",
                "featured": 1,
                "is_sample": 0,
                "model": "double-ferrule-fitting",
                "img": "double-ferrule-fitting",
                "specs": [
                    ("Ratings", "Max Working Pressure", "Up to 630 (series & size dependent)", "bar", 1),
                    ("Ratings", "Max Temperature Rating", "Up to 428", "°C", 1),
                    ("Dimensions", "L-Series Tube OD", "6mm to 42mm", "mm", 1),
                    ("Dimensions", "S-Series Tube OD", "6mm to 38mm", "mm", 1),
                ],
                "options": [
                    ("MATERIAL", "Material", "SS 316"),
                    ("MATERIAL", "Material", "Carbon Steel"),
                    ("SIZE", "Series", "L-Series (Light)"),
                    ("SIZE", "Series", "S-Series (Heavy)"),
                ],
            },
            {
                "slug": "37-degree-flare-tube-fittings",
                "sku": "AGA-37F",
                "name": "37° Flare Tube Fittings",
                "category": "tube-fittings",
                "summary": "Three-piece Body, Sleeve, and Nut 37° JIC flare fittings engineered for severe vibration and thermal shock.",
                "description": (
                    "Compact three-precision-component assembly ensuring zero leaks and full flow in hydraulic and fluid-power systems. "
                    "Maintains leak-free integrity after disassembly and reassembly."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Brass"],
                "connections": ["37° JIC Flare", "NPT"],
                "sizes": ['1/8" to 1"', "6mm to 25mm OD"],
                "applications": ["Hydraulic", "Motion Control & Automation"],
                "industries": ["hydraulic-pneumatic", "industrial-oem-marine"],
                "p_min": 0.0,
                "p_max": 345.0,
                "p_disp": "Up to 5,000 psig (345 bar)",
                "temp": "Up to 428°C",
                "featured": 0,
                "is_sample": 0,
                "model": "single-ferrule-fitting",
                "img": "single-ferrule-fitting",
                "specs": [
                    ("Ratings", "Max Working Pressure", "Up to 5,000 (size dependent)", "psig", 1),
                    ("Ratings", "Max Temperature", "Up to 428", "°C", 1),
                    ("Dimensions", "Size Range", '1/8"–1" / 6mm–25mm OD', "", 1),
                ],
                "options": [("MATERIAL", "Material", "Stainless Steel"), ("MATERIAL", "Material", "Brass")],
            },
            {
                "slug": "stainless-steel-push-in-fittings",
                "sku": "AGA-PIF",
                "name": "Stainless Steel Push-In Fittings",
                "category": "tube-fittings",
                "summary": "Tool-free SS316L pneumatic push-in fittings with SS303 gripping collet and Viton O-ring seal.",
                "description": (
                    "Six-precision-component pneumatic push-in fitting (SS316L body, guide ring, releasing sleeve & lock ring; "
                    "SS303 gripping collet; Viton O-ring, EPDM on request). Designed for aggressive and corrosive chemical, food, and packaging environments."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316L", "SS 303", "Viton"],
                "connections": ["Push-In Tube", "NPT", "BSPT", "BSPP", "SAE Straight"],
                "sizes": ["4mm to 16mm OD", '3/16" to 5/8" OD'],
                "applications": ["Pneumatic", "Food & Packaging", "Laboratories"],
                "industries": ["hydraulic-pneumatic", "pharmaceuticals-dairy", "industrial-oem-marine"],
                "p_min": 0.0,
                "p_max": 15.5,
                "p_disp": "Up to 225 psi (15.5 bar)",
                "temp": "Up to 150°C",
                "featured": 1,
                "is_sample": 0,
                "model": "push-in-fitting",
                "img": "push-in-fitting",
                "specs": [
                    ("Materials", "Body / Sleeve / Guide & Lock Ring", "SS 316L", "", 1),
                    ("Materials", "Gripping Collet / O-Ring", "SS 303 / Viton (EPDM optional)", "", 1),
                    ("Ratings", "Max Pressure Rating", "Up to 225 at CWP", "psi", 1),
                    ("Ratings", "Max Temperature", "Up to 150", "°C", 1),
                    ("Compatibility", "Compatible Tubing", "Nylon, PU, LDPE, FEP-140, grooved SS/Copper", "", 1),
                ],
                "options": [
                    ("CONNECTION", "Thread", "NPT"),
                    ("CONNECTION", "Thread", "BSPT / BSPP"),
                    ("SIZE", "Tube OD", "6mm"),
                    ("SIZE", "Tube OD", "10mm"),
                ],
            },
            {
                "slug": "precision-pipe-fittings",
                "sku": "AGA-PPF",
                "name": "Precision Pipe Fittings & Adaptors",
                "category": "pipe-fittings",
                "summary": "Heavy-duty instrumentation pipe nipples, tees, elbows, couplings, and adaptors up to 10,000 psig.",
                "description": (
                    "Compact, reliable pipe fittings engineered for leak-free fluid and gas instrumentation systems. "
                    "Offered in SS316 as well as specialty corrosion-resistant alloys including Inconel, Monel, and Duplex."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Inconel", "Monel", "Duplex"],
                "connections": ["NPT", "BSP", "BSPT"],
                "sizes": ['1/8" to 1" Pipe Thread'],
                "applications": ["Instrumentation", "Gas Service", "Hydraulic", "Chemical & Fertilizer", "Pneumatic"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "chemical-fertilizers"],
                "p_min": 0.0,
                "p_max": 689.0,
                "p_disp": "Up to 10,000 psig (size dependent)",
                "temp": "Up to 428°C",
                "featured": 0,
                "is_sample": 0,
                "model": "single-ferrule-fitting",
                "img": "single-ferrule-fitting",
                "specs": [
                    ("Materials", "Available Alloys", "SS316, Inconel, Monel, Duplex", "", 1),
                    ("Ratings", "Pressure Rating", "Up to 10,000 (size dependent)", "psig", 1),
                    ("Ratings", "Temperature Rating", "Up to 428", "°C", 1),
                    ("Dimensions", "Thread Sizes", '1/8" to 1" Pipe Thread', "", 1),
                ],
                "options": [
                    ("MATERIAL", "Material", "SS 316"),
                    ("MATERIAL", "Material", "Monel / Inconel / Duplex"),
                    ("CONNECTION", "Thread", "NPT"),
                    ("CONNECTION", "Thread", "BSP / BSPT"),
                ],
            },
            {
                "slug": "quick-connect-couplings",
                "sku": "AGA-QRC",
                "name": "Quick Connect Couplings (QRC)",
                "category": "pipe-fittings",
                "summary": "SS316 ball-locking quick connect couplings with captive Viton valve seal and PTFE back-up rings.",
                "description": (
                    "High-flow SS316 quick connect couplings featuring a positive valve stop, captive seal to prevent washout "
                    "under high fluid velocity, PTFE back-up rings, and ball-locking sleeve mechanism."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Viton", "PTFE"],
                "connections": ["NPT", "BSP", "ISO Metric"],
                "sizes": ['1/8" to 1" Pipe Thread'],
                "applications": ["Chemical & Pharmaceutical", "Oil Refineries", "Machine Tools", "Offshore", "Steel Mills"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "pharmaceuticals-dairy", "industrial-oem-marine"],
                "p_min": None,
                "p_max": None,
                "p_disp": "Consult Engineering (size & seal dependent)",
                "temp": "Viton / PTFE rated — consult engineering",
                "featured": 0,
                "is_sample": 0,
                "model": "check-valve",
                "img": "check-valve",
                "specs": [
                    ("Materials", "Body & Seal", "SS316 with Viton O-Ring & PTFE back-up rings", "", 1),
                    ("Dimensions", "Size Range", '1/8" to 1" Pipe Thread', "", 1),
                    ("Ratings", "Max Working Pressure", None, "bar / psig", 0),
                ],
                "options": [("CONNECTION", "End Connection", "NPT"), ("CONNECTION", "End Connection", "BSP / ISO")],
            },
            {
                "slug": "instrumentation-needle-valves",
                "sku": "AGA-NV",
                "name": "Instrumentation Needle Valves",
                "category": "instrumentation-valves",
                "summary": "Bar-stock straight & angle needle valves rated up to 6,000 psig (408 bar) with rolled stem threads.",
                "description": (
                    "Precision bar-stock needle valves featuring rolled & plated stem threads, packing below threads to prevent "
                    "lubricant washout, double lock-pin handle fastening, and choice of PTFE or elastomeric O-ring stem seals."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE"],
                "connections": ["NPT", "BSPT", "BSPP", "Compression Tube"],
                "sizes": ['1/4" to 1"', "6mm to 25mm OD"],
                "applications": ["Instrumentation", "Hydraulic", "Pneumatic", "Instrument Isolation", "Venting"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation", "hydraulic-pneumatic"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar) at CWP",
                "temp": "-54°C to 649°C (seat dependent)",
                "featured": 1,
                "is_sample": 0,
                "model": "needle-valve",
                "img": "needle-valve",
                "specs": [
                    ("Design", "Body Pattern", "Bar Stock Straight & Angle Patterns", "", 1),
                    ("Materials", "Body Material", "SS 316", "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-54 to 649 (according to seat/packing type)", "°C", 1),
                    ("Connections", "End Configurations", "Male-Female, Female-Female, Male-Male", "", 1),
                    ("Dimensions", "Orifice / Cv", None, "", 0),
                ],
                "options": [
                    ("CONNECTION", "Thread", "NPT"),
                    ("CONNECTION", "Thread", "BSPT / BSPP"),
                    ("SIZE", "Size", '1/4"'),
                    ("SIZE", "Size", '1/2"'),
                ],
            },
            {
                "slug": "instrumentation-ball-valves",
                "sku": "AGA-BV",
                "name": "Instrumentation Ball Valves",
                "category": "instrumentation-valves",
                "summary": "1-piece, 2-piece & 3-piece SS316 ball valves with blow-out proof stem and spring-loaded PEEK/PTFE seats.",
                "description": (
                    "Compact instrumentation ball valves engineered for hazardous and corrosive media. Features micro-finished ball, "
                    "bearing support for low operating torque, directional handle for 2-way/3-way panel mounting, and full operating pressure at any port."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE", "PEEK"],
                "connections": ["NPT", "BSPT", "Compression Tube"],
                "sizes": ['1/4" to 1"', "6mm to 18mm OD"],
                "applications": ["CNG & Gas", "Instrument Air", "High Pressure Instrumentation"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "chemical-fertilizers"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar) at CWP",
                "temp": "-45°C to 232°C (PTFE/PEEK)",
                "featured": 1,
                "is_sample": 0,
                "model": "ball-valve",
                "img": "ball-valve",
                "specs": [
                    ("Design", "Body Configurations", "Round / Hexagonal / Square — 1-Pc, 2-Pc, 3-Pc, Panel Mounted", "", 1),
                    ("Design", "Safety", "Blow-out proof stem, certified material test report traceability", "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-45 to 232 (PTFE packing & PEEK seat)", "°C", 1),
                ],
                "options": [
                    ("SIZE", "Size", '1/4"'),
                    ("SIZE", "Size", '1/2"'),
                    ("CONNECTION", "Connection", "NPT Female-Female"),
                    ("CONNECTION", "Connection", "Tube OD Compression"),
                ],
            },
            {
                "slug": "gauge-root-valves",
                "sku": "AGA-GRV",
                "name": "Gauge / Root Valves",
                "category": "instrumentation-valves",
                "summary": "NACE MR01-75 compliant SS316 straight bar-stock gauge & root isolation valves rated to 6,000 psig.",
                "description": (
                    "Designed for primary pressure gauge mounting, venting, and isolation. All wetted parts comply with NACE MR01-75 "
                    "and feature non-rotating self-centering stem tips and packing below the rolled stem threads."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE", "Graphite"],
                "connections": ["NPT", "BSPT", "BSPP", "Compression Tube"],
                "sizes": ['1/4" to 1"', "6mm to 25mm OD"],
                "applications": ["Instrument Isolation", "Pressure Measurement", "Venting"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar)",
                "temp": "-54°C to 232°C (PTFE) / 428°C (Graphite)",
                "featured": 0,
                "is_sample": 0,
                "model": "needle-valve",
                "img": "needle-valve",
                "specs": [
                    ("Compliance", "Sour Service", "All wetted parts per NACE MR01-75", "", 1),
                    ("Connections", "Standard Gauge Ports", '1/2" & 3/4" Male to Female, 1/2" Female Gauge Port', "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-54 to 232 (PTFE) / up to 428 (Graphite)", "°C", 1),
                ],
                "options": [("SIZE", "Inlet Size", '1/2" Male NPT'), ("SIZE", "Inlet Size", '3/4" Male NPT')],
            },
            {
                "slug": "check-valves",
                "sku": "AGA-CV",
                "name": "Non-Return / Check Valves",
                "category": "instrumentation-valves",
                "summary": "100% factory crack & reseal tested inline check valves up to 3,000 psig (205 bar).",
                "description": (
                    "Precision-machined check valves providing instant upstream shut-off in corrosive fluid and gas lines. "
                    "Every valve is 100% factory tested for cracking and reseal integrity with complete heat traceability."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Brass", "Viton"],
                "connections": ["NPT", "BSP", "BSPT", "ISO", "DIN", "JIS"],
                "sizes": ["Orifice 2.0mm to 16.7mm"],
                "applications": ["Backflow Prevention", "Gas & Fluid Control"],
                "industries": ["chemical-fertilizers", "oil-and-gas", "hydraulic-pneumatic"],
                "p_min": 0.0,
                "p_max": 205.0,
                "p_disp": "Up to 3,000 psig (205 bar)",
                "temp": "Up to 198°C (Viton O-ring)",
                "featured": 0,
                "is_sample": 0,
                "model": "check-valve",
                "img": "check-valve",
                "specs": [
                    ("Flow", "Orifice Size", "2.0 to 16.7 (0.078\" to 0.656\")", "mm", 1),
                    ("Flow", "Cv Factor", "0.18 to 6.56", "", 1),
                    ("Ratings", "Max Pressure", "Up to 3,000 psig (205 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Max Temperature", "Up to 198 (with Viton O-ring)", "°C", 1),
                ],
                "options": [("MATERIAL", "Body", "SS 316"), ("MATERIAL", "Body", "Brass")],
            },
            {
                "slug": "relief-valves-high-pressure",
                "sku": "AGA-RV-HP",
                "name": "Relief Valves – High Pressure Series",
                "category": "instrumentation-valves",
                "summary": "Externally adjustable proportional safety relief valves up to 8,000 psig (552 bar) max pressure.",
                "description": (
                    "High-pressure proportional relief valves with color-coded springs, external cracking pressure adjustment (50 to 6,000 psig), "
                    "lock-wire security feature, and certified material test report traceability."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Viton"],
                "connections": ["NPT", "BSPP", "BSPT", "Compression Tube"],
                "sizes": ['1/4"', "6mm to 8mm OD"],
                "applications": ["Overpressure Protection", "Hydraulic & Pneumatic", "Instrument Isolation"],
                "industries": ["oil-and-gas", "hydraulic-pneumatic", "power-generation"],
                "p_min": 3.4,
                "p_max": 552.0,
                "p_disp": "Cracking 50–6,000 psig | Max 8,000 psig (552 bar)",
                "temp": "-20°C to 200°C (Viton O-ring)",
                "featured": 0,
                "is_sample": 0,
                "model": "relief-valve",
                "img": "relief-valve",
                "specs": [
                    ("Ratings", "Adjustable Cracking Pressure", "50 to 6,000 (3.4 to 413 bar)", "psig", 1),
                    ("Ratings", "Maximum Pressure Rating", "8,000 (552 bar)", "psig", 1),
                    ("Flow", "Orifice Size", "4.8", "mm", 1),
                    ("Ratings", "Temperature Rating", "-20 to 200 (Viton O-ring)", "°C", 1),
                ],
                "options": [("PRESSURE_RATING", "Spring Range", "50–400 psig"), ("PRESSURE_RATING", "Spring Range", "Up to 6,000 psig")],
            },
            {
                "slug": "relief-valves-light-series",
                "sku": "AGA-RV-LT",
                "name": "Relief Valves – Light Series",
                "category": "instrumentation-valves",
                "summary": "Low-pressure adjustable proportional relief valves (50 to 400 psig cracking, 600 psig max).",
                "description": (
                    "Compact light-series relief valve for instrumentation manifolds, analyzer panels, and low-pressure process lines."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "Viton"],
                "connections": ["NPT", "BSPP", "BSPT", "Compression Tube"],
                "sizes": ['1/4"', "6mm to 8mm OD"],
                "applications": ["General Plant Service", "Pneumatic", "Pressure Measurement"],
                "industries": ["chemical-fertilizers", "pharmaceuticals-dairy", "hydraulic-pneumatic"],
                "p_min": 0.68,
                "p_max": 41.0,
                "p_disp": "Cracking 50–400 psig | Max 600 psig (41 bar)",
                "temp": "-20°C to 200°C (Viton)",
                "featured": 0,
                "is_sample": 0,
                "model": "relief-valve",
                "img": "relief-valve",
                "specs": [
                    ("Ratings", "Cracking Pressure", "50 to 400 (0.68 to 27 bar)", "psig", 1),
                    ("Ratings", "Maximum Pressure Rating", "600 (41 bar)", "psig", 1),
                    ("Flow", "Orifice Size", "4.8", "mm", 1),
                ],
                "options": [("CONNECTION", "Connection", '1/4" NPT')],
            },
            {
                "slug": "toggle-valves",
                "sku": "AGA-TV",
                "name": "Toggle Valves",
                "category": "instrumentation-valves",
                "summary": "Quick 90° lever on/off NACE MR01-75 toggle valves rated up to 3,000 psig (206 bar).",
                "description": (
                    "Compact normally-closed spring-return toggle valves for instant on/off shutoff in test benches and instrumentation panels."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316"],
                "connections": ["NPT", "BSPT", "Compression Tube"],
                "sizes": ['1/8" to 1/2"', "3mm to 12mm OD"],
                "applications": ["Quick Shutoff", "Test Benches", "Panel Mounting"],
                "industries": ["hydraulic-pneumatic", "pharmaceuticals-dairy"],
                "p_min": 0.0,
                "p_max": 206.0,
                "p_disp": "Up to 3,000 psig (206 bar)",
                "temp": "-28°C to 93°C",
                "featured": 0,
                "is_sample": 0,
                "model": "needle-valve",
                "img": "needle-valve",
                "specs": [
                    ("Flow", "Flow Coefficient (Cv)", "0.11 to 0.70", "", 1),
                    ("Flow", "Orifice Sizes", '0.080" (2mm), 0.125" (3.2mm), 0.250" (6.4mm)', "", 1),
                    ("Ratings", "Pressure Rating", "Up to 3,000 psig (206 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-28 to 93", "°C", 1),
                ],
                "options": [("SIZE", "Size", '1/4" Tube OD')],
            },
            {
                "slug": "bleed-valves",
                "sku": "AGA-BLV",
                "name": "High-Pressure Bleed Valves",
                "category": "instrumentation-valves",
                "summary": "Compact 10,000 psig (689 bar) stainless steel instrumentation bleed valves with optional vent tube.",
                "description": (
                    "Designed to safely vent trapped line pressure during instrument removal or calibration. Anti-removal stem design."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316"],
                "connections": ["NPT", "BSPT", "SAE"],
                "sizes": ['1/8" to 1/2" Pipe Thread'],
                "applications": ["Venting", "Instrument Calibration", "Instrument Isolation"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation"],
                "p_min": 0.0,
                "p_max": 689.0,
                "p_disp": "Up to 10,000 psig (689 bar) at CWP",
                "temp": "-54°C to 454°C",
                "featured": 0,
                "is_sample": 0,
                "model": "needle-valve",
                "img": "needle-valve",
                "specs": [
                    ("Flow", "Flow Coefficient (Cv)", "0.25", "", 1),
                    ("Flow", "Orifice Size", '0.125" (3.20mm)', "mm", 1),
                    ("Ratings", "Pressure Rating", "Up to 10,000 psig (689 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-54 to 454", "°C", 1),
                ],
                "options": [("CONNECTION", "Thread", '1/4" Male NPT'), ("CONNECTION", "Thread", '1/2" Male NPT')],
            },
            {
                "slug": "purge-valves",
                "sku": "AGA-PV",
                "name": "Purge Valves",
                "category": "instrumentation-valves",
                "summary": "Quarter-turn wrench-tightened purge & drain valves with crimped safety cap rated to 4,000 psig.",
                "description": (
                    "Compact bleed, purge, or drain valves featuring a permanently assembled crimped knurled cap and vent hole."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316"],
                "connections": ["NPT", "SAE"],
                "sizes": ['1/8" to 1/2"', "6mm to 10mm OD"],
                "applications": ["Purging", "Draining", "Sampling"],
                "industries": ["chemical-fertilizers", "oil-and-gas"],
                "p_min": 0.0,
                "p_max": 276.0,
                "p_disp": "Up to 4,000 psig (276 bar) at CWP",
                "temp": "-54°C to 232°C",
                "featured": 0,
                "is_sample": 0,
                "model": "check-valve",
                "img": "check-valve",
                "specs": [
                    ("Ratings", "Pressure Rating", "Up to 4,000 psig (276 bar) at CWP", "psig / bar", 1),
                    ("Ratings", "Temperature Rating", "-54 to 232", "°C", 1),
                ],
                "options": [("CONNECTION", "Connection", '1/4" Male NPT')],
            },
            {
                "slug": "manifold-valves-2-way",
                "sku": "AGA-MV2",
                "name": "Manifold Valves – 2 Way",
                "category": "manifolds",
                "summary": "One-piece barstock/forged 2-way isolation & calibration manifold valves rated up to 6,000 psig (408 bar).",
                "description": (
                    "Combines block/isolation and calibration/bleed functions in a compact single-body valve assembly. "
                    "Available in Pipe-to-Pipe, Pipe-to-Flange, Flange-to-Flange, Remote, and Direct mounting. API 607 fire-testable with graphite packing."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE", "Graphite"],
                "connections": ["NPT", "BSPP", "BSPT", "Flanged"],
                "sizes": ['1/2"'],
                "applications": ["Pressure Instrumentation", "Calibration & Isolation"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar) at CWP",
                "temp": "-54°C to 232°C (PTFE) / 428°C (Graphite)",
                "featured": 0,
                "is_sample": 0,
                "model": "manifold-valve-2way",
                "img": "manifold-valve-2way",
                "specs": [
                    ("Design", "Body", "One-Piece Barstock Forged Body with Bonnet Lock", "", 1),
                    ("Compliance", "Standards", "NACE certified on request; API 607 fire testing with Graphite packing", "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                ],
                "options": [("CONNECTION", "Mounting", "Direct Mount"), ("CONNECTION", "Mounting", "Remote Mount (Pipe-to-Pipe)")],
            },
            {
                "slug": "manifold-valves-3-way",
                "sku": "AGA-MV3",
                "name": "Manifold Valves – 3 Way",
                "category": "manifolds",
                "summary": "Differential pressure 3-way instrumentation manifolds with two isolation valves & one equalizing valve.",
                "description": (
                    "Designed for remote or direct mounting with differential pressure transmitters and gauges. Includes optional 1/4\" NPT drain connection."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE", "Graphite"],
                "connections": ["NPT", "BSPP", "BSPT", "Flanged"],
                "sizes": ['1/2"'],
                "applications": ["Differential Pressure Instrumentation"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "chemical-fertilizers"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar) at CWP",
                "temp": "-54°C to 232°C (PTFE) / 428°C (Graphite)",
                "featured": 0,
                "is_sample": 0,
                "model": "manifold-valve-3way",
                "img": "manifold-valve-3way",
                "specs": [
                    ("Design", "Configuration", "2 Isolation + 1 Equalizing Valve (54mm center compatible)", "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                ],
                "options": [("CONNECTION", "Configuration", "Pipe-to-Flange"), ("CONNECTION", "Configuration", "Flange-to-Flange")],
            },
            {
                "slug": "manifold-valves-5-way",
                "sku": "AGA-MV5",
                "name": "Manifold Valves – 5 Way",
                "category": "manifolds",
                "summary": "54mm center-distance 5-way DP manifold with 2 isolation, 1 equalizer & 2 drain/calibration valves.",
                "description": (
                    "Standard 1/2\" NPT Female process & instrument connections with 1/4\" NPT Female drain ports and blanking plugs. "
                    "Includes anti-blowout non-rotating stem tips and bonnet safety locks."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "PTFE", "Graphite"],
                "connections": ["NPT", "BSPP", "BSPT", "Flanged"],
                "sizes": ['1/2" (54mm center)'],
                "applications": ["Differential Pressure Transmitters", "Calibration & Drain"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation", "chemical-fertilizers"],
                "p_min": 0.0,
                "p_max": 408.0,
                "p_disp": "Up to 6,000 psig (408 bar) at CWP",
                "temp": "-54°C to 232°C (PTFE) / 428°C (Graphite)",
                "featured": 1,
                "is_sample": 0,
                "model": "manifold-valve-5way",
                "img": "manifold-valve-5way",
                "specs": [
                    ("Dimensions", "Instrument Center Distance", "54 (standard)", "mm", 1),
                    ("Connections", "Process / Drain Ports", '1/2" NPT F / 1/4" NPT F', "", 1),
                    ("Ratings", "Pressure Rating", "Up to 6,000 psig (408 bar) at CWP", "psig / bar", 1),
                ],
                "options": [("CONNECTION", "Mounting", "Direct Coplanar Flange"), ("CONNECTION", "Mounting", "Remote Pipe-to-Pipe")],
            },
            {
                "slug": "monoflange-valves",
                "sku": "AGA-MFV",
                "name": "Monoflange Valves",
                "category": "manifolds",
                "summary": "Compact ASME B16.5 Class 150–2500 Double Block & Bleed (DBB) monoflange valves with EN 10204 3.1.B traceability.",
                "description": (
                    "Close-coupled forged monoflange replacing multiple traditional valves to reduce weight, leak paths, and installation cost. "
                    "Standard 17-4 PH bubble-tight shut-off seats and fire-safe BS 6755 Part 2 / API 607 capability."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 316L", "Carbon Steel", "Duplex"],
                "connections": ["ASME B16.5 Flanged", "NPT"],
                "sizes": ['1/2" to 3"'],
                "applications": ["Double Block & Bleed", "Gauge Isolation", "Chemical Injection"],
                "industries": ["oil-and-gas", "petrochemical-refineries"],
                "p_min": 20.0,
                "p_max": 425.0,
                "p_disp": "ASME Class 150 to Class 2500",
                "temp": "Up to 204°C (PTFE) / 428°C (Graphite)",
                "featured": 1,
                "is_sample": 0,
                "model": "monoflange-valve",
                "img": "monoflange-valve",
                "specs": [
                    ("Compliance", "Flange & Fire Standard", "ASME B16.5 Class 150–2500 | BS 6755 Pt 2 / API 607 (on request)", "", 1),
                    ("Traceability", "Material Certification", "EN 10204 3.1.B (Body)", "", 1),
                    ("Connections", "Outlet / Vent", '1/2"-14 NPT F Outlet / 1/4"x18 NPT F Vent', "", 1),
                ],
                "options": [("PRESSURE_RATING", "Class", "Class 150 / 300"), ("PRESSURE_RATING", "Class", "Class 600 / 1500 / 2500")],
            },
            {
                "slug": "integrated-block-bleed-valves",
                "sku": "AGA-IBB",
                "name": "Integrated Block & Bleed (IBB) Valves",
                "category": "manifolds",
                "summary": "Single-piece ASME Class 150–2500 primary isolation DBB ball/needle assemblies (10mm & 15mm full bore).",
                "description": (
                    "Direct vessel or pipeline-mounted primary isolation assemblies combining dual block and bleed valves in one integral body."
                ),
                "availability": "MADE_TO_ORDER",
                "materials": ["SS 316", "SS 316L", "Carbon Steel", "Duplex"],
                "connections": ["ASME B16.5 Flanged", "API Flanged", "NPT"],
                "sizes": ['1/2" to 2" Flange (10mm / 15mm bore)'],
                "applications": ["Double Block & Bleed", "Gauge Isolation", "Chemical Seal Isolation"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "power-generation"],
                "p_min": 20.0,
                "p_max": 425.0,
                "p_disp": "ASME Class 150 to Class 2500",
                "temp": "Up to 204°C",
                "featured": 0,
                "is_sample": 0,
                "model": "ball-valve",
                "img": "ball-valve",
                "specs": [
                    ("Design", "Bore Sizes", "10mm and 15mm Full Bore", "", 1),
                    ("Ratings", "Pressure Class", "Class 150 to Class 2500 (ASME B16.5)", "", 1),
                    ("Ratings", "Max Temperature", "Up to 204 (PTFE/PEEK/Graphite options)", "°C", 1),
                ],
                "options": [("SIZE", "Flange Size", '1/2" Class 300'), ("SIZE", "Flange Size", '1" Class 600')],
            },
            {
                "slug": "air-header",
                "sku": "AGA-AH",
                "name": "Instrumentation Air Header",
                "category": "accessories-tubing",
                "summary": "Welded SS316/SS304/SS316L multi-port pneumatic air distribution manifold with PTFE-seated takeoff valves.",
                "description": (
                    "Consolidates multiple instrument air takeoff valves into a single welded header to reduce potential leak points "
                    "and tubing complexity. Supports flanged or screwed inlet and wall-mounting U-clamps."
                ),
                "availability": "MADE_TO_ORDER",
                "materials": ["SS 316", "SS 316L", "SS 304", "PTFE"],
                "connections": ["Flanged", "NPT"],
                "sizes": ["Custom multi-way takeoffs"],
                "applications": ["Pneumatic Actuation Air Distribution"],
                "industries": ["petrochemical-refineries", "power-generation", "chemical-fertilizers"],
                "p_min": 0.0,
                "p_max": 19.0,
                "p_disp": "275 psi (19 bar)",
                "temp": "-51°C to 193°C",
                "featured": 0,
                "is_sample": 0,
                "model": "air-header",
                "img": "air-header",
                "specs": [
                    ("Ratings", "Working Pressure", "275 (19 bar)", "psi", 1),
                    ("Ratings", "Temperature Rating", "-51 to 193", "°C", 1),
                    ("Materials", "Body & Trim", "SS316/316L/304 with PTFE seats", "", 1),
                ],
                "options": [("OTHER", "Takeoff Count", "4-Way / 6-Way / 8-Way / 12-Way")],
            },
            {
                "slug": "condensate-pots",
                "sku": "AGA-CP",
                "name": "Condensate Pots (Seal Pots)",
                "category": "accessories-tubing",
                "summary": "100% factory-tested ISA RP3 steam/vapor condensate pots rated to 6,000 psig (41.34 MPa).",
                "description": (
                    "Manufactured in seamless Schedule 40, 80, and 160 pipe to cool hot process vapors and maintain a constant liquid "
                    "head for differential pressure transmitters. Optional NACE MR01-75 sour gas valves available."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 321", "SS 304", "Carbon Steel ASTM A106 Gr B"],
                "connections": ["NPT", "Socket Weld (ANSI B16.11)", "Butt Weld (ANSI B16.9)"],
                "sizes": ['Pipe 2", 3", 4", 6"', 'Lengths 8", 10", 12"'],
                "applications": ["Steam & Vapor Flow Measurement", "Instrument Cooling"],
                "industries": ["power-generation", "petrochemical-refineries", "oil-and-gas"],
                "p_min": 0.0,
                "p_max": 413.4,
                "p_disp": "Up to 6,000 psig (41.34 MPa)",
                "temp": "Process dependent (consult engineering)",
                "featured": 1,
                "is_sample": 0,
                "model": "condensate-pot",
                "img": "condensate-pot",
                "specs": [
                    ("Compliance", "Design Standards", "ISA RP3 | ANSI B2.1 NPT | ANSI B16.11 SW | ANSI B16.9 BW", "", 1),
                    ("Ratings", "Working Pressure", "Up to 6,000 (41.34 MPa)", "psig", 1),
                    ("Design", "Pipe Schedules", "Sch 40, Sch 80, Sch 160 Seamless", "", 1),
                ],
                "options": [("SIZE", "Chamber Size", '2" x 10"'), ("SIZE", "Chamber Size", '4" x 12"')],
            },
            {
                "slug": "instrument-syphon",
                "sku": "AGA-SY",
                "name": "Pressure Gauge Syphons",
                "category": "accessories-tubing",
                "summary": "DIN 16282 pigtail & U-type syphons protecting gauges and transmitters from hot steam & pulsation.",
                "description": (
                    "Cooling and pulsation-damping syphon tubes mounted directly beneath pressure gauges, switches, and transmitters."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 304", "A105", "Monel", "Inconel"],
                "connections": ["NPT", "BSPP", "BSPT"],
                "sizes": ['1/4"', '3/8"', '1/2"'],
                "applications": ["Steam & Hot Vapor Isolation", "Pressure Gauges & Transmitters"],
                "industries": ["power-generation", "chemical-fertilizers", "pharmaceuticals-dairy"],
                "p_min": 0.0,
                "p_max": 413.0,
                "p_disp": "160 bar nominal / up to 6,000 psi",
                "temp": "Up to 400°C (design dependent)",
                "featured": 0,
                "is_sample": 0,
                "model": "syphon",
                "img": "syphon",
                "specs": [
                    ("Compliance", "Standard", "DIN 16282 / industrial standards", "", 1),
                    ("Ratings", "Nominal / Max Pressure", "160 bar nominal (up to 6,000 psi)", "", 1),
                    ("Ratings", "Permissible Temperature", "Up to 400 (medium dependent)", "°C", 1),
                ],
                "options": [("MATERIAL", "Material", "SS 316"), ("SIZE", "Thread Size", '1/2" NPT')],
            },
            {
                "slug": "pressure-snubbers",
                "sku": "AGA-SN",
                "name": "Pressure Gauge Snubbers",
                "category": "accessories-tubing",
                "summary": "Porous-element pressure snubbers dampening sudden hydraulic spikes up to 400 bar.",
                "description": (
                    "Protects sensitive pressure gauges and transmitters from sudden pressure surges and pulsations on compressors and hydraulic systems."
                ),
                "availability": "AVAILABLE",
                "materials": ["SS 316", "SS 316L", "SS 304", "Duplex", "Carbon Steel", "Brass"],
                "connections": ["NPT", "BSPP", "BSPT"],
                "sizes": ['1/4" to 1"'],
                "applications": ["Hydraulic Machines", "Compressors", "Process Plants"],
                "industries": ["hydraulic-pneumatic", "oil-and-gas", "petrochemical-refineries"],
                "p_min": 0.0,
                "p_max": 400.0,
                "p_disp": "Up to 400 bar (5,800 psi)",
                "temp": "Up to 120°C",
                "featured": 0,
                "is_sample": 0,
                "model": "snubber",
                "img": "snubber",
                "specs": [
                    ("Ratings", "Max Working Pressure", "Up to 400", "bar", 1),
                    ("Ratings", "Max Allowable Temperature", "120", "°C", 1),
                    ("Dimensions", "Size Range", '1/4" to 1"', "", 1),
                ],
                "options": [("MATERIAL", "Material", "SS 316"), ("MATERIAL", "Material", "Brass")],
            },
            {
                "slug": "seamless-instrumentation-tubing",
                "sku": "AGA-TUB",
                "name": "Seamless Instrumentation Tubing",
                "category": "accessories-tubing",
                "summary": "Stainless steel & alloy instrumentation process tubing compatible with AGA single & double ferrule fittings.",
                "description": (
                    "Supplied to project length and wall-thickness requirements for instrumentation impulse lines, hydraulic circuits, and pneumatic panels. "
                    "Exact wall thickness, hardness, and ASTM grade specs are confirmed per project enquiry."
                ),
                "availability": "ON_REQUEST",
                "materials": ["SS 316", "SS 316L", "SS 304"],
                "connections": ["Compression Tube"],
                "sizes": ['1/4" to 1"', "6mm to 25mm OD"],
                "applications": ["Instrumentation", "Hydraulic", "Pneumatic"],
                "industries": ["oil-and-gas", "petrochemical-refineries", "pharmaceuticals-dairy"],
                "p_min": None,
                "p_max": None,
                "p_disp": "Per ASTM standard & wall thickness",
                "temp": "",
                "featured": 0,
                "is_sample": 1,
                "model": None,
                "img": "double-ferrule-fitting",
                "specs": [
                    ("Materials", "Tube Grade", "SS 316 / 316L (project specified)", "", 1),
                    ("Ratings", "Working Pressure", None, "bar / psig", 0),
                    ("Dimensions", "Wall Thickness", None, "mm / SWG", 0),
                ],
                "options": [("SIZE", "Outer Diameter", "1/4\" OD"), ("SIZE", "Outer Diameter", "1/2\" OD")],
            },
            {
                "slug": "industrial-pressure-gauges-and-transmitters",
                "sku": "AGA-GT-REQ",
                "name": "Industrial Pressure Gauges & Transmitters",
                "category": "gauges-transmitters",
                "summary": "Bourdon pressure gauges and differential/gauge pressure transmitters paired with AGA manifolds, syphons & snubbers.",
                "description": (
                    "Complete hook-up assemblies combining pressure gauges or process transmitters with AGA Engineering's 2/3/5-way manifolds, "
                    "root valves, syphons, and snubbers. Exact dial range, accuracy class, and output signal are quoted per customer datasheet."
                ),
                "availability": "ON_REQUEST",
                "materials": ["SS 316"],
                "connections": ["NPT", "BSPP", "Flanged"],
                "sizes": ['1/4" to 1/2" Process Port'],
                "applications": ["Pressure Measurement", "Differential Pressure"],
                "industries": ["oil-and-gas", "power-generation", "chemical-fertilizers", "pharmaceuticals-dairy"],
                "p_min": None,
                "p_max": None,
                "p_disp": "Configured per project datasheet",
                "temp": "",
                "featured": 0,
                "is_sample": 1,
                "model": "pressure-gauge",
                "img": "pressure-gauge",
                "specs": [
                    ("Design", "Hook-Up Compatibility", "Direct or remote mount to AGA 2/3/5-Way Manifolds & Syphons", "", 1),
                    ("Ratings", "Scale Range / Accuracy Class", None, "", 0),
                    ("Electrical", "Transmitter Output Signal", None, "mA / HART", 0),
                ],
                "options": [("CONNECTION", "Process Connection", '1/2" NPT'), ("CONNECTION", "Process Connection", '1/4" NPT')],
            },
        ]

        product_ids_by_slug: Dict[str, str] = {}
        for p in products_spec_list:
            pid = new_id()
            product_ids_by_slug[p["slug"]] = pid
            conn.execute(
                """
                INSERT INTO products(
                    id, slug, sku, name, summary, description, category_id, status, availability,
                    materials_json, connections_json, sizes_json, applications_json, industries_json,
                    pressure_min_bar, pressure_max_bar, pressure_display, temp_range,
                    is_featured, is_sample, seo_title, seo_description, published_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'PUBLISHED', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    p["slug"],
                    p["sku"],
                    p["name"],
                    p["summary"],
                    p["description"],
                    cat_ids[p["category"]],
                    p["availability"],
                    json.dumps(p["materials"]),
                    json.dumps(p["connections"]),
                    json.dumps(p["sizes"]),
                    json.dumps(p["applications"]),
                    json.dumps(p["industries"]),
                    p["p_min"],
                    p["p_max"],
                    p["p_disp"],
                    p["temp"],
                    p["featured"],
                    p["is_sample"],
                    f"{p['name']} ({p['sku']}) | AGA Engineering",
                    p["summary"],
                    now,
                    now,
                    now,
                ),
            )
            for idx, (grp, lbl, val, unit, verified) in enumerate(p["specs"]):
                conn.execute(
                    """
                    INSERT INTO product_specs(id, product_id, group_name, label, value, unit, is_verified, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (new_id(), pid, grp, lbl, val, unit, verified, idx),
                )
            for kind, lbl, val in p["options"]:
                conn.execute(
                    "INSERT INTO product_options(id, product_id, kind, label, value) VALUES (?, ?, ?, ?, ?)",
                    (new_id(), pid, kind, lbl, val),
                )
            img_url = f"/static/images/products/{p['img']}.png"
            alt_img_url = f"/static/images/products/{p['img']}-alt.png"
            conn.execute(
                """
                INSERT INTO product_images(id, product_id, url, alt_text, sort_order, rights_note)
                VALUES (?, ?, ?, ?, 0, 'Studio render generated from AGA Engineering 3D asset')
                """,
                (new_id(), pid, img_url, f"{p['name']}, isometric product view"),
            )
            if (settings.STATIC_DIR / "images" / "products" / f"{p['img']}-alt.png").exists():
                conn.execute(
                    """
                    INSERT INTO product_images(id, product_id, url, alt_text, sort_order, rights_note)
                    VALUES (?, ?, ?, ?, 1, 'Alternate angle studio render generated from AGA Engineering 3D asset')
                    """,
                    (new_id(), pid, alt_img_url, f"{p['name']}, alternate side angle view"),
                )
            if p["model"]:
                conn.execute(
                    """
                    INSERT INTO product_models(id, product_id, glb_url, poster_url, size_bytes, verified, verified_note)
                    VALUES (?, ?, ?, ?, ?, 0, '')
                    """,
                    (new_id(), pid, f"/static/models/{p['model']}.glb", img_url, _model_size(p["model"])),
                )

        # Link related products thoughtfully
        relations = {
            "double-ferrule-tube-fittings": ["single-ferrule-tube-fittings", "instrumentation-needle-valves", "precision-pipe-fittings"],
            "instrumentation-needle-valves": ["double-ferrule-tube-fittings", "gauge-root-valves", "manifold-valves-2-way"],
            "manifold-valves-5-way": ["manifold-valves-3-way", "condensate-pots", "industrial-pressure-gauges-and-transmitters"],
            "condensate-pots": ["manifold-valves-5-way", "instrument-syphon", "gauge-root-valves"],
        }
        for src_slug, rel_slugs in relations.items():
            src_id = product_ids_by_slug.get(src_slug)
            rel_ids = [product_ids_by_slug[s] for s in rel_slugs if s in product_ids_by_slug]
            if src_id and rel_ids:
                conn.execute("UPDATE products SET related_ids_json = ? WHERE id = ?", (json.dumps(rel_ids), src_id))

        # 5. Industries (from Catalog Page 3)
        industries_data = [
            (
                "oil-and-gas",
                "Oil & Gas",
                "Sour-service NACE MR01-75 valves, double-ferrule fittings, monoflanges, and DBB manifolds for upstream and midstream instrumentation.",
                "AGA Engineering supplies high-integrity instrumentation valves, tube fittings, and primary isolation monoflanges engineered for offshore platforms, wellheads, gas compression skids, and pipeline metering stations.",
                ["Wellhead & Christmas tree gauge isolation (Monoflange & IBB valves)", "Gas analyzer & CNG lines (Double Ferrule Fittings & Ball Valves)", "Flow metering impulse tubing (5-Way Manifolds & Condensate Pots)"],
                ["manifolds", "instrumentation-valves", "tube-fittings"],
                1,
            ),
            (
                "petrochemical-refineries",
                "Petrochemical & Refineries",
                "High-temperature graphite-packed manifolds, DIN 2353 fittings, and precision pipe adaptors for refinery process units.",
                "Built to handle corrosive process fluids and elevated thermal cycling across distillation, cracking, and tank-farm instrumentation.",
                ["Differential pressure transmitter hook-ups (3-Way & 5-Way Manifolds)", "Steam & hydrocarbon sampling (Purge, Bleed & Check Valves)", "API 607 fire-safe optional manifold assemblies"],
                ["manifolds", "tube-fittings", "pipe-fittings"],
                2,
            ),
            (
                "chemical-fertilizers",
                "Chemical & Fertilizers",
                "SS 316, Monel, Inconel, and Duplex instrumentation fittings and check valves for aggressive chemical service.",
                "Corrosion-resistant fluid-control fittings and valves supporting chemical dosing skids, reactor instrumentation, and fertilizer plants.",
                ["Corrosive acid/alkali impulse lines (Precision Pipe Fittings in exotic alloys)", "Backflow prevention (100% crack-tested Check Valves)", "Pneumatic actuator distribution (Stainless Air Headers & Push-In Fittings)"],
                ["pipe-fittings", "instrumentation-valves", "accessories-tubing"],
                3,
            ),
            (
                "pharmaceuticals-dairy",
                "Pharmaceuticals & Dairy",
                "Clean-assembly stainless steel push-in fittings, quick-connect couplings, and syphons for hygienic utility skids.",
                "Hygienically cleaned, dried, and packaged SS316/SS316L pneumatic and instrumentation utility components for clean-room utilities and process skids.",
                ["Clean compressed air & nitrogen distribution (SS316L Push-In Fittings)", "Autoclave & steam sterilizer gauge protection (DIN 16282 Syphons)", "Quick tool-free line changeovers (Quick Connect Couplings)"],
                ["tube-fittings", "accessories-tubing"],
                4,
            ),
            (
                "power-generation",
                "Power Generation & Nuclear",
                "ISA RP3 condensate pots, 6,000 psig needle & root valves, and steam syphons for boiler and turbine instrumentation.",
                "Heavy-wall seamless condensate pots and high-temperature graphite-packed valves supporting steam headers, feedwater monitoring, and turbine lube-oil skids.",
                ["High-pressure steam DP flow measurement (Condensate Pots & 5-Way Manifolds)", "Boiler drum pressure gauge isolation (Gauge Root Valves & Syphons)", "Turbine hydraulic control lines (DIN 2353 & Double Ferrule Fittings)"],
                ["accessories-tubing", "manifolds", "instrumentation-valves"],
                5,
            ),
            (
                "hydraulic-pneumatic",
                "Hydraulic, Pneumatic & Automation",
                "DIN 2353, 37° flare fittings, relief valves, snubbers, and SS316L push-in fittings for fluid power systems.",
                "Vibration-resistant hydraulic and pneumatic fittings engineered for presses, CNC machine tools, compressors, and automated assembly lines.",
                ["High-pressure hydraulic power packs (DIN 2353 S-Series & 37° Flare)", "Gauge surge protection on compressors (Porous Snubbers & Relief Valves)", "Automated pneumatic panels (SS316L Push-In Fittings & Toggle Valves)"],
                ["tube-fittings", "instrumentation-valves", "accessories-tubing"],
                6,
            ),
            (
                "industrial-oem-marine",
                "Automobile, Marine, Pulp & Paper, Packaging & Textile",
                "Corrosion-resistant instrumentation and utility fittings for heavy manufacturing, marine environments, and OEM machinery.",
                "Reliable instrumentation, air-header, and tube-fitting solutions supporting plant utilities, marine corrosion resistance, and continuous-process OEMs.",
                ["Marine deck & engine-room instrumentation (SS 316 Tube & Pipe Fittings)", "Packaging & printing pneumatic lines (Stainless Push-In Fittings)", "Pulp & paper chemical utility control (Ball & Needle Valves)"],
                ["tube-fittings", "pipe-fittings", "instrumentation-valves"],
                7,
            ),
        ]
        for slug, name, summary, desc, uses, cat_slugs, order in industries_data:
            conn.execute(
                """
                INSERT INTO industries(id, slug, name, summary, description, typical_uses_json, category_slugs_json, status, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'PUBLISHED', ?)
                """,
                (new_id(), slug, name, summary, desc, json.dumps(uses), json.dumps(cat_slugs), order),
            )

        # 6. Resources (Real Catalog PDF, Certifications Summary, Guides, FAQs)
        pdf_size = _catalog_pdf_size()
        resources_data = [
            (
                "aga-engineering-complete-product-catalog",
                "AGA Engineering Complete Product Catalog (25 Pages)",
                "CATALOGUE",
                "Product Catalogues",
                "Official AGA Engineering technical product catalogue covering Instrumentation, Hydraulic & Pneumatic fittings, valves, manifolds, accessories, certifications, and manufacturing overview.",
                "/static/resources/aga-engineering-catalog.pdf",
                "application/pdf",
                pdf_size,
                "2026.1",
                "",
                0,
            ),
            (
                "iso-9001-14001-45001-ce-ped-compliance-dossier",
                "ISO 9001:2015, ISO 14001:2015, ISO 45001:2018 & CE PED/2014/68/EU Overview",
                "CERTIFICATE",
                "Quality & Compliance",
                "Summary of AGA Engineering management system registrations (Cert Nos. 221IUQ50, 21IUE61B, 21IUD96AC) and CE Pressure Equipment Directive conformity (CE-10-110-001). Full certificate copies included in the Complete Catalog (Page 4) or available on request.",
                "/static/resources/aga-engineering-catalog.pdf",
                "application/pdf",
                pdf_size,
                "2026.1",
                "",
                0,
            ),
            (
                "twin-ferrule-installation-and-traceability-guide",
                "Twin Ferrule Tube Fittings — Features, Traceability & Interchangeability Guide",
                "GUIDE",
                "Technical Guides",
                "Engineering overview of silver-plated nuts, case-hardened back ferrules, sizing angle socket taper, and EN/MTR material traceability (Catalog Page 11).",
                "/static/resources/aga-engineering-catalog.pdf",
                "application/pdf",
                pdf_size,
                "1.0",
                "",
                0,
            ),
            (
                "faq-certifications-and-traceability",
                "What quality certifications and material test reports does AGA Engineering provide?",
                "FAQ",
                "Quality & Compliance",
                "Quality certification & MTR policy",
                "",
                "",
                0,
                "1.0",
                "AGA Engineering operates under ISO 9001:2015 (221IUQ50), ISO 14001:2015 (21IUE61B), ISO 45001:2018 (21IUD96AC), and CE PED/2014/68/EU (CE-10-110-001). SS 316 twin-ferrule bodies and nuts are traceable to certified material test reports, and Monoflange/IBB bodies support EN 10204 3.1.B traceability.",
                0,
            ),
            (
                "faq-nace-sour-gas-and-fire-safe",
                "Are NACE MR01-75 sour-service and API 607 fire-safe options available?",
                "FAQ",
                "Specifications",
                "Sour gas & fire-tested valve availability",
                "",
                "",
                0,
                "1.0",
                "Yes. Gauge Root Valves and Toggle Valves feature wetted parts compliant with NACE MR01-75, and 2-Way / 3-Way / 5-Way Manifolds, Monoflanges, and Condensate Pot valves are available NACE-certified on request. Optional Graphite packing supports high-temperature service up to 428°C and BS 6755 Part 2 / API 607 fire-testing.",
                0,
            ),
            (
                "faq-whatsapp-quote-and-drawings",
                "How do I send custom drawings or a multi-SKU quote request?",
                "FAQ",
                "Ordering & Quotes",
                "Quote submission and attachment guidance",
                "",
                "",
                0,
                "1.0",
                "Add the required products to your Quote list, enter quantities and preferred connection/material specs, and click 'Send quote request on WhatsApp' to open a pre-filled chat with our sales team (+91-9930898964). Remember to press Send inside WhatsApp and attach any drawing files manually, or use the Web Enquiry Form on the same page to upload up to 3 files directly.",
                0,
            ),
            (
                "faq-warranty-and-packaging",
                "What warranty and export packaging standards apply to AGA Engineering products?",
                "FAQ",
                "Ordering & Quotes",
                "12-month warranty and export packaging",
                "",
                "",
                0,
                "1.0",
                "All AGA Engineering products carry a 12-month warranty from the date of shipment against defects in material or workmanship (replacement of determined defective parts only). Threads are protected with plastic caps, assemblies are sealed in clear polyethylene bags, packed in labeled cartons, and crated for export transit.",
                0,
            ),
        ]
        for slug, title, rtype, cat, desc, furl, mime, sbytes, ver, faq_ans, is_samp in resources_data:
            rid = new_id()
            conn.execute(
                """
                INSERT INTO resources(id, slug, title, type, category, description, file_url, mime_type, size_bytes, version, faq_answer, status, is_sample, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PUBLISHED', ?, ?)
                """,
                (rid, slug, title, rtype, cat, desc, furl, mime, sbytes, ver, faq_ans, is_samp, now),
            )
            if rtype == "CATALOGUE":
                for pid in product_ids_by_slug.values():
                    conn.execute("INSERT INTO product_resources(product_id, resource_id) VALUES (?, ?) ON CONFLICT DO NOTHING", (pid, rid))

        rebuild_product_fts(conn)
