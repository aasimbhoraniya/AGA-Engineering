"""Export combined HTML, pure-Python multi-page PDF documentation, and runnable ZIP package."""

import html
import re
import textwrap
import zipfile
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
EXPORTS_DIR = ROOT / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

DOC_FILES = [
    ("1. Architecture Document", DOCS_DIR / "01-architecture.md"),
    ("2. UI/UX Design Document", DOCS_DIR / "02-ui-ux.md"),
    ("3. Development Document", DOCS_DIR / "03-development.md"),
    ("4. Software Requirements Specification (SRS)", DOCS_DIR / "04-srs.md"),
    ("5. Product Requirements Document (PRD)", DOCS_DIR / "05-prd.md"),
]


def md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out = []
    in_code = False
    in_ul = False
    in_ol = False
    in_table = False
    table_rows = []

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def inline_fmt(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
        return s

    def flush_table():
        nonlocal in_table, table_rows
        if not in_table:
            return
        html_tbl = ["<table>"]
        for idx, row in enumerate(table_rows):
            cells = [c.strip() for c in row.strip("|").split("|")]
            if idx == 1 and all(set(c) <= set("-: ") for c in cells):
                continue
            tag = "th" if idx == 0 else "td"
            html_tbl.append("<tr>" + "".join(f"<{tag}>{inline_fmt(c)}</{tag}>" for c in cells) + "</tr>")
        html_tbl.append("</table>")
        out.append("\n".join(html_tbl))
        in_table = False
        table_rows = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_table()
            close_lists()
            if not in_code:
                in_code = True
                out.append('<pre class="code-block"><code>')
            else:
                in_code = False
                out.append("</code></pre>")
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        if stripped.startswith("|") and "|" in stripped[1:]:
            close_lists()
            in_table = True
            table_rows.append(stripped)
            continue
        flush_table()
        if not stripped:
            close_lists()
            continue
        if stripped == "---":
            close_lists()
            out.append("<hr>")
        elif stripped.startswith("# "):
            close_lists()
            out.append(f"<h1>{inline_fmt(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            close_lists()
            out.append(f"<h2>{inline_fmt(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            close_lists()
            out.append(f"<h3>{inline_fmt(stripped[4:])}</h3>")
        elif stripped.startswith("> "):
            close_lists()
            out.append(f"<blockquote>{inline_fmt(stripped[2:])}</blockquote>")
        elif stripped.startswith("- ") or stripped.startswith("* "):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline_fmt(stripped[2:])}</li>")
        elif re.match(r"^\d+\.\s+", stripped):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{inline_fmt(re.sub(r'^\\d+\\.\\s+', '', stripped))}</li>")
        else:
            close_lists()
            out.append(f"<p>{inline_fmt(stripped)}</p>")

    flush_table()
    close_lists()
    return "\n".join(out)


def build_combined_html() -> Path:
    sections = []
    for _, path in DOC_FILES:
        sections.append(f'<section class="doc-section">{md_to_html(path.read_text(encoding="utf-8"))}</section>')
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>AGA Engineering — Complete Project Documentation</title>
  <style>
    @page {{ size: A4; margin: 18mm 16mm; }}
    body {{ font-family: "Segoe UI", Arial, sans-serif; color: #0F172A; line-height: 1.5; font-size: 10.5pt; max-width: 920px; margin: 0 auto; padding: 24px; }}
    .cover {{ padding: 40px 24px; border: 2px solid #0B2A4A; border-radius: 10px; background: #F4F6F8; margin-bottom: 24px; page-break-after: always; }}
    .cover h1 {{ color: #0B2A4A; font-size: 22pt; border: none; }}
    .doc-section {{ page-break-after: always; }}
    .doc-section:last-child {{ page-break-after: auto; }}
    h1 {{ color: #0B2A4A; font-size: 18pt; border-bottom: 2px solid #0B2A4A; padding-bottom: 4px; }}
    h2 {{ color: #0B2A4A; font-size: 13pt; margin-top: 18px; }}
    h3 {{ color: #3D5A73; font-size: 11pt; margin-top: 14px; }}
    table {{ width: 100%; border-collapse: collapse; margin: 10px 0 16px; font-size: 9.2pt; }}
    th, td {{ border: 1px solid #CBD5E1; padding: 6px 8px; text-align: left; vertical-align: top; }}
    th {{ background: #EFF3F7; color: #0B2A4A; }}
    code {{ font-family: Consolas, monospace; background: #F1F5F9; padding: 1px 4px; border-radius: 3px; font-size: 9pt; }}
    pre.code-block {{ background: #F8FAFC; border: 1px solid #CBD5E1; padding: 10px; border-radius: 6px; white-space: pre-wrap; font-size: 8.5pt; }}
    blockquote {{ border-left: 4px solid #F2A900; background: #FFFBEB; padding: 8px 12px; margin: 10px 0; }}
  </style>
</head>
<body>
  <div class="cover">
    <p style="color:#3D5A73;font-weight:700;">COMPLETE ENGINEERING DOCUMENTATION PACKAGE</p>
    <h1>AGA Engineering — Industrial Web Platform &amp; WhatsApp Quote Portal</h1>
    <p>Includes Architecture, UI/UX Specification, Development Guide, Software Requirements Specification (SRS), and Product Requirements Document (PRD).</p>
    <ul>
      <li><strong>Company:</strong> AGA Engineering (www.agaengg.com)</li>
      <li><strong>WhatsApp / Sales:</strong> +91-9930898964 | sales@agaengg.com</li>
      <li><strong>Local Launch:</strong> Double-click <code>run_local.bat</code> or run <code>python -m app.server</code> (http://127.0.0.1:8000)</li>
    </ul>
  </div>
  {''.join(sections)}
</body>
</html>"""
    html_path = EXPORTS_DIR / "AGA-Engineering-Complete-Documentation.html"
    html_path.write_text(full_html, encoding="utf-8")
    return html_path


def _pdf_escape(text: str) -> str:
    safe = (
        text.replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2192", "->")
        .replace("\u2264", "<=")
        .replace("\u2265", ">=")
        .replace("\u00b7", "*")
        .replace("\u00b0", " deg ")
    )
    safe = safe.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pure_python_pdf(pdf_path: Path) -> None:
    """Write a clean, multi-page, text-searchable PDF 1.4 containing all 5 docs + quick start."""
    styled_lines: List[Tuple[str, str]] = [
        ("H1", "AGA ENGINEERING -- COMPLETE PROJECT DOCUMENTATION"),
        ("BODY", "Website: www.agaengg.com | WhatsApp / Sales: +91-9930898964 | Email: sales@agaengg.com"),
        ("BODY", "Local Launch: Double-click run_local.bat or run `python -m app.server` -> http://127.0.0.1:8000"),
        ("BODY", ""),
    ]
    for title, path in DOC_FILES:
        styled_lines.append(("PAGEBREAK", ""))
        for raw in path.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if s.startswith("# "):
                styled_lines.append(("H1", s[2:]))
            elif s.startswith("## "):
                styled_lines.append(("H2", s[3:]))
            elif s.startswith("### "):
                styled_lines.append(("H3", s[4:]))
            elif s.startswith("```"):
                continue
            else:
                clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
                clean = re.sub(r"`([^`]+)`", r"\1", clean)
                if not clean:
                    styled_lines.append(("BODY", ""))
                else:
                    for wrapped in textwrap.wrap(clean, width=92):
                        styled_lines.append(("BODY", wrapped))

    # Paginate onto A4 (595 x 842 pt)
    pages_cmds: List[str] = []
    cur: List[str] = []
    y = 785

    def flush_page():
        nonlocal cur, y
        if cur:
            pnum = len(pages_cmds) + 1
            cur.append(f"BT /F1 8 Tf 50 28 Td (AGA Engineering Project Documentation -- Page {pnum}) Tj ET")
            pages_cmds.append("\n".join(cur))
        cur = []
        y = 785

    for kind, text in styled_lines:
        if kind == "PAGEBREAK":
            if cur:
                flush_page()
            continue
        if kind == "H1":
            step = 20
            font = "/F2 14 Tf"
        elif kind == "H2":
            step = 16
            font = "/F2 11.5 Tf"
        elif kind == "H3":
            step = 14
            font = "/F2 10.5 Tf"
        else:
            step = 12.5
            font = "/F1 9.5 Tf"

        if y - step < 48:
            flush_page()
        if text:
            cur.append(f"BT {font} 50 {y:.1f} Td ({_pdf_escape(text)}) Tj ET")
        y -= step
    if cur:
        flush_page()

    # Assemble PDF objects
    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    page_ids = []
    next_id = 5
    page_objs = []
    for cmds in pages_cmds:
        content_bytes = cmds.encode("latin-1")
        pid = next_id
        cid = next_id + 1
        next_id += 2
        page_ids.append(f"{pid} 0 R")
        page_objs.append(f"{pid} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {cid} 0 R >> endobj\n".encode("latin-1"))
        page_objs.append(f"{cid} 0 obj << /Length {len(content_bytes)} >> stream\n".encode("latin-1") + content_bytes + b"\nendstream endobj\n")

    kids = " ".join(page_ids).encode("latin-1")
    objects.append(b"2 0 obj << /Type /Pages /Kids [" + kids + b"] /Count " + str(len(page_ids)).encode("latin-1") + b" >> endobj\n")
    objects.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects.append(b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >> endobj\n")
    objects.extend(page_objs)

    pdf_out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_out))
        pdf_out.extend(obj)
    xref_start = len(pdf_out)
    pdf_out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        pdf_out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf_out.extend(f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode("latin-1"))
    pdf_path.write_bytes(bytes(pdf_out))


def build_zip() -> Path:
    zip_path = EXPORTS_DIR / "AGA-Engineering-Web-Project.zip"
    exclude_dirs = {"__pycache__", ".git", "exports", "data", "storage"}
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in ROOT.rglob("*"):
            if path.is_dir():
                continue
            rel = path.relative_to(ROOT)
            if any(part in exclude_dirs for part in rel.parts) or path.suffix == ".pyc":
                continue
            zf.write(path, arcname=f"aga-engineering-webapp/{rel.as_posix()}")
    return zip_path


def main():
    html_path = build_combined_html()
    pdf_path = EXPORTS_DIR / "AGA-Engineering-Complete-Documentation.pdf"
    build_pure_python_pdf(pdf_path)
    zip_path = build_zip()
    print("HTML:", html_path, html_path.stat().st_size)
    print("PDF:", pdf_path, pdf_path.stat().st_size)
    print("ZIP:", zip_path, zip_path.stat().st_size)


if __name__ == "__main__":
    main()
