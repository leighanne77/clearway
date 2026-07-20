"""Grouping (R4): one parent per Style #, colorways as variants. Zero-preserving."""
from typing import Dict, List

from .hygiene import clean_text


def group_styles(sellable: List[Dict[str, str]]) -> "Dict[str, List[Dict[str, str]]]":
    styles: Dict[str, List[Dict[str, str]]] = {}
    for rec in sellable:
        styles.setdefault(clean_text(rec.get("Style #", "")), []).append(rec)
    return styles


def parent_name(variant_name: str) -> str:
    """'Brand Mens Product - Color Size' -> 'Brand Mens Product' (worked-example semantics)."""
    return variant_name.rsplit(" - ", 1)[0].strip() if " - " in variant_name else variant_name.strip()
