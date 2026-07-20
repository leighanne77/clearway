"""Record model. The Pydantic Cell is the grain of the whole pipeline (R18)."""
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class Cell(BaseModel):
    value: str = ""                      # what ships into the template ("" = blank)
    source: str = ""                     # provenance: feed:<col> | default:<key> | derived:<rule> | stub:<node> | memory:<layer> | policy:<name>
    confidence: float = 1.0
    rationale: str = ""
    flags: List[str] = Field(default_factory=list)   # reason codes; a flagged required cell ships blank + highlighted (R2)
    suggestion: str = ""                 # suggest-never-ship value shown to the operator, never written to the template

    @property
    def flagged(self) -> bool:
        return bool(self.flags)


class Row(BaseModel):
    role: str                            # "product" | "variant"
    style: str
    sku: str
    cells: Dict[str, Cell] = Field(default_factory=dict)

    def cell(self, field: str) -> Cell:
        return self.cells.setdefault(field, Cell())


class Decision(BaseModel):
    """One grouped operator question. Keyed to value/style/brand_category — never a SKU (R12)."""
    reason: str
    scope: str                           # "value" | "style" | "brand_category"
    key: str
    stream: str = "operator"             # "operator" | "compliance"
    severity: str = "P2"
    question: str = ""
    candidates: List[str] = Field(default_factory=list)   # operator PICKS, never types
    cells: List[Tuple[str, str]] = Field(default_factory=list)  # (sku, field) pairs the answer writes

    @property
    def decision_key(self) -> Tuple[str, str, str]:
        return (self.reason, self.scope, self.key)


class SetAside(BaseModel):
    sku: str
    style: str
    rule: str
    reason: str
    detail: str = ""


class ValidationReport(BaseModel):
    passed: bool = False
    invented_values: List[str] = Field(default_factory=list)
    missing_required_unflagged: List[str] = Field(default_factory=list)
    type_errors: List[str] = Field(default_factory=list)
    word_count_errors: List[str] = Field(default_factory=list)
    checks: List[str] = Field(default_factory=list)


class RunResult(BaseModel):
    feed_rows: int = 0
    set_asides: List[SetAside] = Field(default_factory=list)
    sellable_rows: int = 0
    rows: List[Row] = Field(default_factory=list)          # ordered: parent then its variants
    decisions: List[Decision] = Field(default_factory=list)
    compliance: List[Decision] = Field(default_factory=list)
    validation: ValidationReport = Field(default_factory=ValidationReport)
    memory_patch: List[str] = Field(default_factory=list)  # "sku:field=value" written by the overlay
    needs_live_call: List[str] = Field(default_factory=list)
    pack_hash: str = ""

    @property
    def parents(self) -> int:
        return sum(1 for r in self.rows if r.role == "product")

    @property
    def variants(self) -> int:
        return sum(1 for r in self.rows if r.role == "variant")

    @property
    def recurring_per_sku(self) -> int:
        return sum(1 for d in self.decisions if d.scope == "sku")

    @property
    def p0_count(self) -> int:
        return sum(1 for d in self.decisions + self.compliance if d.severity == "P0")
