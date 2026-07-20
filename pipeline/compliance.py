"""Compliance layer (R11): suggest-never-ship + authoritative-source fields, untagged-IP
recall net, reference-price gate (R20). Separate stream from operator triage; in the
workbook the separation is the `stream` COLUMN on the Exceptions Ledger, not a fourth tab.

SEVERITY is the single source of truth for reason-code severity (§7).
"""
from typing import Dict, List

from .hygiene import is_populated
from .model import Decision, Row

SEVERITY: Dict[str, str] = {
    "ERR_INVENTED_VALUE": "P0",
    "ERR_VALIDATION_FAIL": "P0",
    "ERR_IP_RESTRICTED": "P1",
    "ERR_UNMAPPED_COLOR": "P1",
    "ERR_UNMAPPED_SIZE": "P1",
    "ERR_SOURCE_CONFLICT": "P1",
    "ERR_MISSING_PRICE": "P1",
    "ERR_NO_QUALIFYING_IMAGE": "P1",
    "ERR_WRONG_AUDIENCE": "P1",
    "ERR_WRONG_CATEGORY": "P1",
    "WARN_LEGAL_WARNING_UNVERIFIED": "P1",
    "WARN_REFERENCE_PRICE": "P1",
    "WARN_UNTAGGED_IP": "P1",
    "WARN_PACK_DRIFT": "P1",
    "ERR_LOW_CONFIDENCE_TEXT": "P2",
    "ERR_LOW_CONFIDENCE_FIT": "P2",
    "ERR_LOW_CONFIDENCE_ATTR": "P2",
    "ERR_LENGTH_UNKNOWN": "P2",
    "ERR_MISSING_DIMS": "P2",
    "ERR_MISSING_BULLET": "P2",
    "ERR_FORBIDDEN_PHRASE": "P2",  # streetwear/own-site copy survived the rewrite -> redo (caught, never ships)
    "WARN_CARE_UNVERIFIED": "P1",  # FTC Care Labeling Rule -> labeling law, ships-but-ratified (SS8.1)
    "NEEDS_LIVE_CALL": "P2",
}


def build_compliance(rows: List[Row], cfg: dict) -> List[Decision]:
    """The batch's compliance stream. Defaults DO fill (speed) AND surface here for
    sign-off — filled-but-never-silently-asserted (R11)."""
    items: List[Decision] = []
    category = cfg["category_key"]

    care_cells = [(r.sku, "fields.care_instruction") for r in rows
                  if r.cells.get("fields.care_instruction") and r.cells["fields.care_instruction"].source.startswith("default:")]
    if care_cells:
        items.append(Decision(
            reason="WARN_CARE_UNVERIFIED", scope="brand_category", key=category, stream="compliance",
            question=("Care instruction shipped from the category default. FTC Care Labeling Rule "
                      "requires an authoritative source — confirm against garment care labels."),
            cells=care_cells,
        ))

    legal_cells = [(r.sku, "fields.macys_legal_warnings") for r in rows
                   if r.cells.get("fields.macys_legal_warnings") and r.cells["fields.macys_legal_warnings"].source.startswith("default:")]
    if legal_cells:
        items.append(Decision(
            reason="WARN_LEGAL_WARNING_UNVERIFIED", scope="brand_category", key=category, stream="compliance",
            question=("Legal warnings shipped as 'None' from the category default. Confirm no "
                      "CA Prop 65 or other applicable warning is required for these garments."),
            cells=legal_cells,
        ))

    price_cells = [(r.sku, "pricing_item.price.amount") for r in rows
                   if r.cells.get("pricing_item.price.amount") and r.cells["pricing_item.price.amount"].source == "policy:price_from_msrp" and r.cells["pricing_item.price.amount"].value]
    if price_cells:
        items.append(Decision(
            reason="WARN_REFERENCE_PRICE", scope="brand_category", key=category, stream="compliance",
            question=("price := msrp policy in effect (R20). Legal must confirm msrp is a bona fide "
                      "former price (msrp_is_bona_fide_former_price) before reference-price display."),
            cells=price_cells,
        ))

    for d in items:
        d.severity = SEVERITY.get(d.reason, "P2")
    return items


def ip_recall_net(sellable: List[Dict[str, str]], watchlist: List[str]) -> List[Decision]:
    """Untagged-IP recall net: licensed-looking product whose licensor field is EMPTY."""
    hits: Dict[str, List[str]] = {}
    for rec in sellable:
        if is_populated(rec.get("licensor", "")):
            continue
        text = " ".join([rec.get("productName", ""), rec.get("Product.Product Long Description", "")]).lower()
        for term in watchlist:
            if term.lower() in text:
                hits.setdefault(rec.get("Style #", ""), []).append(term)
                break
    items = []
    for style, terms in hits.items():
        items.append(Decision(
            reason="WARN_UNTAGGED_IP", scope="style", key=style, stream="compliance",
            severity=SEVERITY["WARN_UNTAGGED_IP"],
            question=f"Style {style} mentions {sorted(set(terms))} but carries no licensor tag. Verify IP status.",
        ))
    return items
