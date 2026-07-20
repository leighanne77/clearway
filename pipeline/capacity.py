"""Capacity model (R12): every exception keys to value/style/brand_category — never a SKU.
`recurring_per_sku == 0` is the invariant; the missing-dims batch decision is the proof.
"""
from typing import List

from .compliance import SEVERITY
from .model import Decision, SetAside

_SEV_ORDER = {"P0": 0, "P1": 1, "P2": 2}


def finalize_decisions(mapped: List[Decision], set_asides: List[SetAside]) -> List[Decision]:
    """Attach severities, add the style-scoped IP decisions from the set-aside stream."""
    decisions = list(mapped)
    ip_styles = {}
    for sa in set_asides:
        if sa.reason == "ERR_IP_RESTRICTED":
            ip_styles.setdefault(sa.style, []).append(sa)
    for style, sas in ip_styles.items():
        decisions.append(Decision(
            reason="ERR_IP_RESTRICTED", scope="style", key=style,
            question=(f"Style {style} is licensed IP ({sas[0].detail}) and cannot be sold on "
                      f"third-party marketplaces. Confirm set-aside ({len(sas)} SKUs)."),
            candidates=["Confirm set-aside", "Escalate to licensing"],
        ))
    for sa in set_asides:
        if sa.reason != "ERR_IP_RESTRICTED":
            key = (sa.style, sa.rule)
            if not any(d.reason == sa.reason and d.key == sa.style for d in decisions):
                decisions.append(Decision(
                    reason=sa.reason, scope="style", key=sa.style,
                    question=f"Style {sa.style} set aside ({sa.detail}). Confirm.",
                    candidates=["Confirm set-aside"],
                ))
    for d in decisions:
        d.severity = SEVERITY.get(d.reason, "P2")
    decisions.sort(key=lambda d: (_SEV_ORDER.get(d.severity, 9), d.reason, d.key))
    return decisions
