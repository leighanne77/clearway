"""Round-trip (R15): semantic equivalence against the team's own worked-example output on
the blank Template's 40 columns, MODULO the WAIVERS ledger — not byte reproduction.

Two-sided contract: a NEW divergence fails; a STALE waiver (one that stops diverging)
also fails. WAIVERS is the single source of truth for round-trip deviations (§7).
"""
import os
from collections import defaultdict

import openpyxl

from tests.conftest import PACK_PATH, ROOT

from pipeline.hygiene import clean_text

# Each waiver: fields it covers (+ optional role restriction), tied to a stated assumption.
WAIVERS = {
    "ai_rewrite": {
        "fields": {"fields.description"},
        "why": "description is AI-dependent; ours obeys the 55-100 word config range, theirs is 39 words"},
    "bullet2_case": {
        "fields": {"fields.bullet_2"},
        "why": "their 'Regular Fit' violates the pack's exact-case 'Regular fit' (R2)"},
    "bullet3_neckline_vs_inches": {
        "fields": {"fields.bullet_3"},
        "why": "Field Guide demands length in inches; their output holds neckline text; ours flags ERR_LENGTH_UNKNOWN"},
    "bullet4_freetext_vs_vocab": {
        "fields": {"fields.bullet_4"},
        "why": "their bullet_4 is a free-text feature; the pack binds it to the Neckline/Collar/Closure vocabulary"},
    "bullet5_selection": {
        "fields": {"fields.bullet_5"},
        "why": "bullet_5 is free text; our deterministic pool selection differs from their hand-pick"},
    "images_enriched_beyond_feed": {
        "fields": {f"images.default.{i}.alternate.url" for i in range(1, 11)},
        "why": "their output carries images enriched beyond the raw feed slice; ours ships only feed-derivable images"},
    "extra_columns": {
        "fields": set(),
        "why": "their layout carries 3 shirts-template fields the blank Template lacks"},
}

# Divergences absorbed by SEMANTIC normalization, not waivers. In the ORIGINAL workbook the
# team's parent SKU / group refs are the text '2052945' — the leading zero is genuinely gone
# (their damage, not a display artifact) — while ours preserve '02052945'; _norm makes them
# compare equal. The raw strings must STILL differ, so a changed team file re-surfaces here
# instead of silently passing. (Their UPCs are clean 13-digit text in the original and compare
# equal outright — no absorption entry needed.)
ABSORBED_BY_NORMALIZATION = {
    "leading_zero_refs": {"sku", "group_skus.0", "fields.macys_variant_group_code"},
}


def _norm(v) -> str:
    s = clean_text(v)
    try:
        f = float(s)
        return str(int(f)) if f == int(f) else str(f)
    except (ValueError, TypeError):
        return s


def _team_rows():
    wb = openpyxl.load_workbook(os.path.join(ROOT, "data", "Worked_Example_Input_and_Output.xlsx"),
                                read_only=True, data_only=True)
    ws = wb["Example Populated Template"]
    grid = [[("" if c is None else str(c)) for c in row] for row in ws.iter_rows(values_only=True)]
    width = max(len(r) for r in grid)
    grid = [r + [""] * (width - len(r)) for r in grid]
    hdr_i = next(i for i, r in enumerate(grid) if r and clean_text(r[0]) == "sku")
    header = [clean_text(h) for h in grid[hdr_i]]
    rows = []
    for r in grid[hdr_i + 1:]:
        if not any(clean_text(c) for c in r):
            continue
        rec = {}
        for j, h in enumerate(header):
            if h and h not in rec:                       # their sheet repeats two image headers
                rec[h] = r[j]
        rows.append(rec)
    wb.close()
    return header, rows


def test_roundtrip_semantic_equivalence_modulo_waivers(worked_result, pack):
    assert worked_result.validation.passed
    assert worked_result.parents == 1 and worked_result.variants == 6

    header, team_rows = _team_rows()
    ours_by_sku = {r.sku: r for r in worked_result.rows}

    field_to_waiver = {}
    for name, w in WAIVERS.items():
        for f in w["fields"]:
            field_to_waiver[f] = name
    hits = defaultdict(int)
    divergences = []

    extra = [h for h in header if h and h not in pack.template_columns]
    assert len(set(extra)) >= 3                          # the 3 shirts-template fields
    hits["extra_columns"] = len(set(extra))

    for team in team_rows:
        team_sku = _norm(team.get("sku", ""))            # theirs may be a numeric cell
        ours = ours_by_sku.get(team_sku) or ours_by_sku.get(team_sku.zfill(8))
        assert ours is not None, f"no matching output row for team sku {team_sku!r}"
        for field in pack.template_columns:
            if field not in team:
                continue
            ours_cell = ours.cells[field].value if field in ours.cells else ""
            theirs_v, ours_v = _norm(team[field]), _norm(ours_cell)
            if field in ("fields.bullet_2",):            # case matters for the waiver to register
                theirs_v, ours_v = clean_text(team[field]), clean_text(ours_cell)
            for name, fields in ABSORBED_BY_NORMALIZATION.items():
                if field in fields and clean_text(team[field]) != clean_text(ours_cell):
                    hits[name] += 1                      # raw damage still present, semantically equal
            if theirs_v == ours_v:
                continue
            waiver = field_to_waiver.get(field)
            if waiver:
                hits[waiver] += 1
            else:
                divergences.append(f"{team_sku}:{field} theirs={theirs_v!r} ours={ours_v!r}")

    assert divergences == [], f"NEW divergences (unwaived): {divergences}"
    stale = [name for name in list(WAIVERS) + list(ABSORBED_BY_NORMALIZATION) if hits[name] == 0]
    assert stale == [], f"STALE waivers (no longer diverging — remove them): {stale}"
