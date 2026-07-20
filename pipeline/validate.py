"""The hard gate (R2): zero invented values, exact case; required coverage PER ROW ROLE,
filled-or-FLAGGED. A flagged required cell ships blank + reason-coded and passes.

Do NOT "fix" this to flag parent rows for variant-level fields — the exemption is the
worked example's own parent-row contract.
"""
from typing import List

from .model import Row, ValidationReport
from .pack import Pack

# 14 fields, worked-example precedent: a parent row legitimately carries none of these.
_PARENT_EXEMPT = frozenset({
    "group_skus.0",
    "pricing_item.price.amount",
    "pricing_item.msrp.amount",
    "fields.macys_variant_group_code",
    "upc",
    "fields.macys_warranty",
    "fields.macys_legal_warnings",
    "fields.country_of_origin",
    "fields.nrf_size_code",
    "fields.nrf_color_code",
    "fields.package_length.value",
    "fields.package_width.value",
    "fields.package_height.value",
    "fields.package_weight.value",
})
_VARIANT_EXEMPT = frozenset()   # deliberately EMPTY — variants carry everything.


def _type_ok(spec_type: str, value: str) -> bool:
    if spec_type == "Decimal":
        try:
            float(value)
            return True
        except ValueError:
            return False
    if spec_type == "URL":
        return value.startswith("http")
    return True


def validate(rows: List[Row], pack: Pack, cfg: dict) -> ValidationReport:
    rep = ValidationReport()
    wr_lo, wr_hi = cfg["description_word_range"]
    exempt = {"product": _PARENT_EXEMPT, "variant": _VARIANT_EXEMPT}

    for row in rows:
        role_exempt = exempt.get(row.role, frozenset())
        for spec in pack.fields:
            cell = row.cells.get(spec.name)
            value = cell.value if cell else ""
            flagged = bool(cell and cell.flags)
            where = f"{row.sku}:{spec.name}"

            if value:
                if spec.vocab_group:
                    vocab = pack.vocab(spec.vocab_group)
                    parts = value.split("|") if spec.vocab_group == "Legal Warnings" else [value]
                    for part in parts:
                        if part not in vocab:                     # exact case (R2)
                            rep.invented_values.append(f"{where}={part!r}")
                elif not _type_ok(spec.type, value):
                    rep.type_errors.append(f"{where}={value!r} not {spec.type}")
                if spec.name == "fields.description":
                    n = len(value.split())
                    if not (wr_lo <= n <= wr_hi):
                        rep.word_count_errors.append(f"{where}: {n} words outside {wr_lo}-{wr_hi}")
            elif spec.required and spec.name not in role_exempt and not flagged:
                rep.missing_required_unflagged.append(where)

    rep.checks = [
        f"invented_values == [] : {not rep.invented_values}",
        f"missing_required_unflagged == [] : {not rep.missing_required_unflagged}",
        f"type_errors == [] : {not rep.type_errors}",
        f"word_count_errors == [] : {not rep.word_count_errors}",
    ]
    rep.passed = not (rep.invented_values or rep.missing_required_unflagged
                      or rep.type_errors or rep.word_count_errors)
    return rep
