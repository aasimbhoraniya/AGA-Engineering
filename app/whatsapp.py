"""WhatsApp digits normalizer and pre-filled quote message builder."""

import datetime
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

from .security import clean_text

MAX_WA_URL_LENGTH = 1900


def normalize_whatsapp_number(raw: str) -> Optional[str]:
    """Strip non-digits and leading zeros; enforce 8..15 digits with country code."""
    digits = re.sub(r"\D", "", raw or "").lstrip("0")
    if 8 <= len(digits) <= 15:
        return digits
    return None


def generate_quote_reference() -> str:
    today = datetime.datetime.now().strftime("%Y%m%d")
    suffix = datetime.datetime.now().strftime("%H%M")
    return f"Q-{today}-{suffix}"


def format_whatsapp_quote_message(
    company_name: str,
    quote_ref: str,
    items: List[Dict[str, Any]],
    project: Dict[str, str],
    contact: Dict[str, str],
    file_names: List[str],
    greeting_prefix: str = "",
) -> Tuple[str, int]:
    """
    Build formatted plain-text WhatsApp message respecting SRS 4.2 & 4.3 rules.
    Returns (message_text, omitted_item_count).
    """
    header = greeting_prefix.strip() or f"Hello {company_name} team, I would like a quotation for the following items."
    lines_head = [header, f"Quote ref: {quote_ref}", ""]

    item_blocks: List[str] = []
    for idx, item in enumerate(items, start=1):
        name = clean_text(str(item.get("name", "Product")), 140)
        sku = clean_text(str(item.get("sku", "")), 64) or "part code not listed"
        qty = max(1, min(999999, int(item.get("quantity", 1) or 1)))
        block = [f"{idx}. {name} ({sku})", f"   Qty: {qty}"]
        if item.get("options"):
            block.append(f"   Options: {clean_text(str(item['options']), 200)}")
        if item.get("specs"):
            block.append(f"   Preferred specs: {clean_text(str(item['specs']), 500)}")
        if item.get("notes"):
            block.append(f"   Notes: {clean_text(str(item['notes']), 300)}")
        item_blocks.append("\n".join(block))

    tail_lines: List[str] = [""]
    if project.get("application"):
        tail_lines.append(f"Application / industry: {clean_text(project['application'], 300)}")
    if project.get("needed_by"):
        tail_lines.append(f"Needed by: {clean_text(project['needed_by'], 40)}")
    if project.get("delivery_location"):
        tail_lines.append(f"Delivery location: {clean_text(project['delivery_location'], 120)}")
    if any(project.values()):
        tail_lines.append("")

    if contact.get("name"):
        tail_lines.append(f"Name: {clean_text(contact['name'], 80)}")
    if contact.get("company"):
        tail_lines.append(f"Company: {clean_text(contact['company'], 120)}")
    if contact.get("email"):
        tail_lines.append(f"Email: {clean_text(contact['email'], 254)}")
    if contact.get("phone"):
        tail_lines.append(f"Phone: {clean_text(contact['phone'], 30)}")
    if file_names:
        safe_files = ", ".join(clean_text(f, 80) for f in file_names[:5])
        tail_lines.append(f"Files to attach manually: {safe_files}")

    full_text = "\n".join(lines_head + item_blocks + tail_lines).strip()
    return full_text, 0


def build_whatsapp_url(
    raw_number: str,
    company_name: str,
    quote_ref: str,
    items: List[Dict[str, Any]],
    project: Dict[str, str],
    contact: Dict[str, str],
    file_names: List[str],
) -> Dict[str, Any]:
    digits = normalize_whatsapp_number(raw_number)
    full_msg, _ = format_whatsapp_quote_message(company_name, quote_ref, items, project, contact, file_names)
    if not digits:
        return {"url": None, "message": full_msg, "truncated": False, "omitted_count": 0}

    # Fit within URL budget by dropping trailing items if necessary
    included = list(items)
    omitted = 0
    while included:
        msg_try, _ = format_whatsapp_quote_message(company_name, quote_ref, included, project, contact, file_names)
        if omitted > 0:
            msg_try += f"\n\n(+{omitted} more items; full list available via web form or on request)"
        url = f"https://wa.me/{digits}?text={quote(msg_try, safe='')}"
        if len(url) <= MAX_WA_URL_LENGTH or len(included) == 1:
            return {
                "url": url,
                "message": full_msg,
                "sent_message": msg_try,
                "truncated": omitted > 0,
                "omitted_count": omitted,
            }
        included.pop()
        omitted += 1

    url = f"https://wa.me/{digits}?text={quote(full_msg, safe='')}"
    return {"url": url, "message": full_msg, "sent_message": full_msg, "truncated": False, "omitted_count": 0}
