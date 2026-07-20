"""Golden-set growth is promotion-gated (R10).

Confirmations enter candidates.jsonl as provisional. Promotion into golden_set.jsonl
requires ANY ONE of the paths priced in PRD (human) SS7.2 — the policies are alternatives
chosen per stakes, not a conjunction: consensus (K distinct operators, the default gate) OR
durability (N distinct runs, no override — low-stakes codes) OR an explicit expert sign-off
(high-blast-radius mappings). The path that promoted a case is RECORDED on the case
("promoted_via"), so its trust level travels with it. NOTHING in pipeline/ writes
golden_set.jsonl — this module is the only writer, and only through promote().
"""
import json
import os
from typing import List, Optional

K_CONSENSUS_OPERATORS = 2
N_DURABILITY_RUNS = 3

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CANDIDATES = os.path.join(ROOT, "golden", "candidates.jsonl")
GOLDEN_SET = os.path.join(ROOT, "golden", "golden_set.jsonl")


class PromotionBlocked(Exception):
    pass


def record_confirmation(case: dict, operator: str, run_id: str,
                        candidates_path: str = CANDIDATES) -> None:
    """An operator confirmation lands as PROVISIONAL — never directly golden."""
    with open(candidates_path, "a") as fh:
        fh.write(json.dumps({**case, "operator": operator, "run_id": run_id,
                             "status": "provisional"}) + "\n")


def _confirmations(case_id: str, candidates_path: str) -> List[dict]:
    if not os.path.exists(candidates_path):
        return []
    out = []
    with open(candidates_path) as fh:
        for line in fh:
            entry = json.loads(line)
            if entry.get("id") == case_id:
                out.append(entry)
    return out


def promote(case_id: str, signoff_by: Optional[str] = None,
            candidates_path: str = CANDIDATES, golden_path: str = GOLDEN_SET) -> dict:
    """The ONLY path into golden_set.jsonl. Promotes when ANY ONE gate holds (R10 / SS7.2):
    consensus OR durability OR sign-off. Raises PromotionBlocked when none does. The
    satisfied path is recorded on the case as promoted_via."""
    confs = _confirmations(case_id, candidates_path)
    if not confs:
        raise PromotionBlocked(f"no provisional confirmations recorded for {case_id!r}")
    operators = {c["operator"] for c in confs}
    runs = {c["run_id"] for c in confs}
    if signoff_by:
        via = f"signoff:{signoff_by}"
    elif len(operators) >= K_CONSENSUS_OPERATORS:
        via = f"consensus:{len(operators)} distinct operators"
    elif len(runs) >= N_DURABILITY_RUNS:
        via = f"durability:{len(runs)} distinct runs, no override"
    else:
        raise PromotionBlocked(
            f"provisional: {len(operators)}/{K_CONSENSUS_OPERATORS} operators, "
            f"{len(runs)}/{N_DURABILITY_RUNS} runs, no sign-off - needs any ONE path "
            f"(consensus / durability / sign-off)")
    case = {k: v for k, v in confs[0].items() if k not in ("operator", "run_id", "status")}
    case["tier"] = case.get("tier", "promoted")
    case["promoted_via"] = via
    case["signoff_by"] = signoff_by
    with open(golden_path, "a") as fh:
        fh.write(json.dumps(case) + "\n")
    return case
