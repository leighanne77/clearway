"""Feed ingest (R19): header by CONTENT scan, junk preamble tolerated, cells read as text
so UPCs never suffer scientific-notation damage and leading zeros survive.
"""
from typing import Dict, List

import openpyxl

from .hygiene import clean_text

FeedRow = Dict[str, str]

_HEADER_MARKERS = ("Sku", "Style #")


def _sheet_rows(ws) -> List[List[str]]:
    out = []
    for r in ws.iter_rows(values_only=True):
        out.append([("" if c is None else str(c)) for c in r])
    width = max((len(r) for r in out), default=0)
    return [r + [""] * (width - len(r)) for r in out]


def load_feed(path: str) -> List[FeedRow]:
    """Return one dict per SKU row, values cleaned text. Raises if no header is found."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    best: List[FeedRow] = []
    for name in wb.sheetnames:
        rows = _sheet_rows(wb[name])
        hdr_i = None
        for i, row in enumerate(rows):
            if all(m in row for m in _HEADER_MARKERS):
                hdr_i = i
                break
        if hdr_i is None:
            continue
        header = [clean_text(c) for c in rows[hdr_i]]
        records: List[FeedRow] = []
        for row in rows[hdr_i + 1:]:
            rec = {h: clean_text(row[j]) for j, h in enumerate(header) if h}
            if rec.get("Sku"):
                records.append(rec)
        if len(records) > len(best):
            best = records
    wb.close()
    if not best:
        raise ValueError("No sheet with a recognizable feed header (needs 'Sku' and 'Style #').")
    return best
