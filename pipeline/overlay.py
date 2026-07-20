"""Human-correction overlay (R9): applied LAST, idempotent, append-only.

Two layers:
  memory/mappings.csv  — generalizing: scope,key,field,value,operator,ts
  memory/overrides.csv — row-specific: sku,field,value,operator,ts

A taught answer suppresses its question AND writes its cells (run-twice contract).
"""
import csv
import os
from typing import Dict, List, Optional, Tuple

from .model import Decision, Row

MAPPINGS_HEADER = ["scope", "key", "field", "value", "operator", "ts"]
OVERRIDES_HEADER = ["sku", "field", "value", "operator", "ts"]


class Memory:
    def __init__(self, mappings_path: str, overrides_path: str):
        self.mappings_path = mappings_path
        self.overrides_path = overrides_path
        self.mappings: Dict[Tuple[str, str, str], str] = {}
        self.overrides: Dict[Tuple[str, str], str] = {}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.mappings_path):
            with open(self.mappings_path, newline="") as fh:
                for rec in csv.DictReader(fh):
                    self.mappings[(rec["scope"], rec["key"], rec["field"])] = rec["value"]
        if os.path.exists(self.overrides_path):
            with open(self.overrides_path, newline="") as fh:
                for rec in csv.DictReader(fh):
                    self.overrides[(rec["sku"], rec["field"])] = rec["value"]

    def lookup(self, scope: str, key: str, field: str) -> Optional[str]:
        return self.mappings.get((scope, key, field))

    def teach_mapping(self, scope: str, key: str, field: str, value: str, operator: str = "op", ts: str = "") -> None:
        """Append-only; idempotent on identical rows."""
        new = not os.path.exists(self.mappings_path)
        with open(self.mappings_path, "a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(MAPPINGS_HEADER)
            w.writerow([scope, key, field, value, operator, ts])
        self.mappings[(scope, key, field)] = value

    def teach_override(self, sku: str, field: str, value: str, operator: str = "op", ts: str = "") -> None:
        new = not os.path.exists(self.overrides_path)
        with open(self.overrides_path, "a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(OVERRIDES_HEADER)
            w.writerow([sku, field, value, operator, ts])
        self.overrides[(sku, field)] = value


def apply_overlay(rows: List[Row], decisions: List[Decision], memory: Memory) -> Tuple[List[Decision], List[str]]:
    """Applied LAST in the DAG. Writes taught cells (source=memory) and suppresses their
    questions. Returns (remaining_decisions, patch). Idempotent: re-applying is a no-op.

    A decision may span several fields (e.g. the four dims); it is suppressed only when
    EVERY field it covers has a taught answer."""
    patch: List[str] = []
    remaining: List[Decision] = []
    for d in decisions:
        fields = sorted({field for _sku, field in d.cells})
        taught_by_field = {f: memory.lookup(d.scope, d.key, f) for f in fields}
        for sku, field in d.cells:
            taught = taught_by_field.get(field)
            if taught is None:
                continue
            for row in rows:
                if row.sku == sku:
                    cell = row.cell(field)
                    if cell.value != taught:
                        cell.value = taught
                        cell.source = "memory:mappings"
                        cell.confidence = 1.0
                        cell.rationale = f"taught: {d.scope}:{d.key} -> {taught}"
                        cell.flags = []
                        patch.append(f"{sku}:{field}={taught}")
        if not fields or any(taught_by_field.get(f) is None for f in fields):
            remaining.append(d)
            continue
    # Row-specific overrides win over everything (applied last of all).
    for (sku, field), value in memory.overrides.items():
        for row in rows:
            if row.sku == sku:
                cell = row.cell(field)
                if cell.value != value:
                    cell.value = value
                    cell.source = "memory:overrides"
                    cell.confidence = 1.0
                    cell.flags = []
                    patch.append(f"{sku}:{field}={value}")
    return remaining, patch
