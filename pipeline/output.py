"""Output adapter (System/World seam): rows -> one workbook, THREE tabs (R-APP2) —
Template (pack's exact layout) · Exceptions Ledger (both streams via the `stream`
column) · Validation Report. Flagged required cells ship blank + highlighted (R2),
color-coded by severity: 🔴 P0 · 🟡 P1 · 🟢 P2.
"""
from typing import List

import openpyxl
from openpyxl.styles import Font, PatternFill

from .compliance import SEVERITY
from .model import RunResult
from .pack import Pack

_HDR_FONT = Font(bold=True)
_SEV_FILL = {
    "P0": PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"),  # red
    "P1": PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"),  # yellow
    "P2": PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"),  # green
}
_SEV_RANK = {"P0": 0, "P1": 1, "P2": 2}


def _worst_severity(flags: List[str]) -> str:
    sevs = [SEVERITY.get(f, "P2") for f in flags]
    return min(sevs, key=lambda s: _SEV_RANK.get(s, 9)) if sevs else "P2"


def write_workbook(result: RunResult, pack: Pack, path: str) -> None:
    wb = openpyxl.Workbook()

    ws = wb.active
    ws.title = "Template"
    ws.append(pack.template_columns)
    for c in ws[1]:
        c.font = _HDR_FONT
    for row in result.rows:
        ws.append([row.cells[col].value if row.cells.get(col) else "" for col in pack.template_columns])
        for j, col in enumerate(pack.template_columns, start=1):
            cell = row.cells.get(col)
            if cell and cell.flags:                       # flagged cells ship blank + severity-colored
                ws.cell(row=ws.max_row, column=j).fill = _SEV_FILL[_worst_severity(cell.flags)]

    led = wb.create_sheet("Exceptions Ledger")
    led.append(["stream", "severity", "reason", "scope", "key", "question",
                "candidates (operator PICKS)", "suggestion", "affected_cells"])
    for c in led[1]:
        c.font = _HDR_FONT
    for d in result.decisions + result.compliance:
        led.append([d.stream, d.severity, d.reason, d.scope, d.key, d.question,
                    " | ".join(d.candidates), "", len(d.cells)])
        led.cell(row=led.max_row, column=2).fill = _SEV_FILL.get(d.severity, _SEV_FILL["P2"])

    rep = wb.create_sheet("Validation Report")
    rep.append(["check", "result"])
    for c in rep[1]:
        c.font = _HDR_FONT
    v = result.validation
    rows_out = [
        ["validation", "PASS" if v.passed else "FAIL"],
        ["feed rows", result.feed_rows],
        ["set-aside", len(result.set_asides)],
        ["sellable rows", result.sellable_rows],
        ["parents", result.parents],
        ["variants", result.variants],
        ["output rows", len(result.rows)],
        ["operator decisions", len(result.decisions)],
        ["compliance items", len(result.compliance)],
        ["P0 count", result.p0_count],
        ["recurring_per_sku", result.recurring_per_sku],
        ["needs_live_call", ", ".join(result.needs_live_call) or "none"],
        ["pack_hash", result.pack_hash[:16]],
    ]
    for label, items in [("invented_values", v.invented_values),
                         ("missing_required_unflagged", v.missing_required_unflagged),
                         ("type_errors", v.type_errors),
                         ("word_count_errors", v.word_count_errors)]:
        rows_out.append([label, "; ".join(items) if items else "[]"])
    for sa in result.set_asides:
        rows_out.append([f"set-aside {sa.sku}", f"{sa.reason}: {sa.detail}"])
    for r in rows_out:
        rep.append(r)

    rep.append([])
    rep.append(["severity legend", ""])
    rep.cell(row=rep.max_row, column=1).font = _HDR_FONT
    for sev, meaning in [("P0", "RED — blocks: illegal value / legal breach (0 on this run)"),
                         ("P1", "YELLOW — ships but must be ratified (labeling law, wrong-but-valid, pricing, IP)"),
                         ("P2", "GREEN — operational, reversible, self-corrects via the returns/bounce loop")]:
        rep.append([sev, meaning])
        rep.cell(row=rep.max_row, column=1).fill = _SEV_FILL[sev]

    wb.save(path)
