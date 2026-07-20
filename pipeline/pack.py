"""Template-pack parser (R1). The pack is the input, parsed at runtime, values VERBATIM.

Field Guide = schema · Template = shape · Allowed Values = vocabulary + per-column TYPE.
Never copied into config. One deliberate exception (R1): the description word range is
config-encoded, not parsed from the Field Guide's prose note.
"""
import hashlib
import re
from typing import Dict, List, Optional

import openpyxl
from pydantic import BaseModel, Field


class FieldSpec(BaseModel):
    order: int
    name: str
    required: bool
    type: str = "String"
    allowable: str = ""
    notes: str = ""
    vocab_group: Optional[str] = None    # Allowed Values group this field is bound to


class Pack(BaseModel):
    fields: List[FieldSpec] = Field(default_factory=list)
    template_columns: List[str] = Field(default_factory=list)
    allowed: Dict[str, List[str]] = Field(default_factory=dict)
    source_field_notes: Dict[str, str] = Field(default_factory=dict)
    pack_hash: str = ""

    def spec(self, name: str) -> Optional[FieldSpec]:
        for f in self.fields:
            if f.name == name:
                return f
        return None

    def vocab(self, group: str) -> List[str]:
        return self.allowed.get(group, [])

    def is_allowed(self, group: str, value: str) -> bool:
        return value in self.allowed.get(group, [])         # exact case (R2)


_VOCAB_RE = re.compile(r"Allowed Values(?: tab)?:\s*([^)]+)")


def _bind_vocab(allowable: str, field_name: str, groups: List[str]) -> Optional[str]:
    m = _VOCAB_RE.search(allowable or "")
    if m:
        g = m.group(1).strip()
        return g if g in groups else None
    if field_name == "group" and "Group" in groups:          # "group, variant, or product"
        return "Group"
    return None


def _rows(ws) -> List[List[str]]:
    out = []
    for r in ws.iter_rows(values_only=True):
        out.append([("" if c is None else str(c).strip()) for c in r])
    width = max((len(r) for r in out), default=0) + 6
    return [r + [""] * (width - len(r)) for r in out]


def load_pack(path: str) -> Pack:
    with open(path, "rb") as fh:
        pack_hash = hashlib.sha256(fh.read()).hexdigest()
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)

    # Allowed Values: header row = group names, columns = verbatim values (str(v).strip()).
    av = _rows(wb["Allowed Values"])
    groups = [g for g in av[0] if g]
    allowed: Dict[str, List[str]] = {g: [] for g in groups}
    for row in av[1:]:
        for i, g in enumerate(groups):
            if i < len(row) and row[i] != "":
                allowed[g].append(row[i])

    # Field Guide: numbered rows are the schema; trailing rows document source-data fields.
    fg = _rows(wb["Field Guide"])
    fields: List[FieldSpec] = []
    source_notes: Dict[str, str] = {}
    for row in fg[1:]:
        num, name, required, ftype, allowable, notes = row[0], row[1], row[2], row[3], row[4], row[5]
        try:
            num = str(int(float(num)))       # '#' arrives as 1 / 1.0 / '1' depending on the writer
        except ValueError:
            pass
        if num.isdigit() and name:
            fields.append(FieldSpec(
                order=int(num), name=name, required=(required.lower() == "yes"),
                type=ftype or "String", allowable=allowable, notes=notes,
                vocab_group=_bind_vocab(allowable, name, groups),
            ))
        elif not num and name and notes and not required:
            source_notes[name] = notes

    # Template: header row located by content (it is not row 1), column order is the shape.
    tp = _rows(wb["Template"])
    template_columns: List[str] = []
    for row in tp:
        if row[0] == "sku" and "group" in row:
            template_columns = [c for c in row if c]
            break
    wb.close()
    return Pack(fields=fields, template_columns=template_columns, allowed=allowed,
                source_field_notes=source_notes, pack_hash=pack_hash)
