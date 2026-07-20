"""Set-aside filtering (R3): config-driven, 3 rules. Only licensor fires on this batch."""
from typing import Dict, List, Tuple

import yaml

from .hygiene import is_populated, clean_text
from .model import SetAside


def load_rules(path: str) -> List[dict]:
    with open(path) as fh:
        return yaml.safe_load(fh)["rules"]


def apply_filters(feed: List[Dict[str, str]], rules: List[dict]) -> Tuple[List[Dict[str, str]], List[SetAside]]:
    sellable, set_asides = [], []
    for rec in feed:
        hit = None
        for rule in rules:
            v = rec.get(rule["field"], "")
            kind = rule["type"]
            if kind == "populated" and is_populated(v):
                hit = (rule, v)
            elif kind == "not_equals" and is_populated(v) and clean_text(v) != rule["value"]:
                hit = (rule, v)
            elif kind == "not_in" and is_populated(v) and clean_text(v) not in rule["values"]:
                hit = (rule, v)
            if hit:
                break
        if hit:
            rule, v = hit
            set_asides.append(SetAside(
                sku=rec.get("Sku", ""), style=rec.get("Style #", ""),
                rule=rule["field"], reason=rule["reason"],
                detail=f"{rule['field']}={clean_text(v)!r}",
            ))
        else:
            sellable.append(rec)
    return sellable, set_asides
