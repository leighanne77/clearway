"""Golden-set scoring (definition of done: score >= 0.95, every worked_example-tier case
passes) + pack-drift detection (R17): pack_hash pinning, encoding-layer DELTA report.

Run: python -m golden.score
"""
import json
import os
import sys
from typing import List, Tuple

import yaml

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline import grouping                          # noqa: E402
from pipeline.corroborate import corroborate           # noqa: E402
from pipeline.enrich import StubCache                  # noqa: E402
from pipeline.hygiene import coerce_number, prose_clean  # noqa: E402
from pipeline.mapping import _extract_fit, _extract_material  # noqa: E402
from pipeline.pack import load_pack                    # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GOLDEN_SET = os.path.join(ROOT, "golden", "golden_set.jsonl")
PACK = os.path.join(ROOT, "data", "Macys_Template_Jackets.xlsx")
CONFIG = os.path.join(ROOT, "config", "macys_jackets.yaml")
SIZE_CANON = os.path.join(ROOT, "config", "size_canon.yaml")

# 0.95 is a DRIFT TRIPWIRE, not a quality bar: a drop from the golden baseline means a rule
# moved — investigate. The real quality gate is 100%/pass-fail in pipeline/validate.py.
ACCEPTANCE_BAR = 0.95


def _load(path: str):
    with open(path) as fh:
        return yaml.safe_load(fh)


def evaluate_case(case: dict, pack, cfg, canon, cache) -> Tuple[bool, str]:
    kind = case["kind"]
    if kind == "size_map":
        got = canon.get(case["input"], "")
    elif kind == "color_map":
        witnesses = []
        for w in case["input"]:
            for token in [w] + w.replace("/", " ").split():
                if token and token not in witnesses:
                    witnesses.append(token)
        got, _conf, _err = corroborate(witnesses, pack.vocab("NRF Color Code"))
        got = got or ""
    elif kind == "material":
        got, _kw = _extract_material(case["input"].lower(), cfg["material_keywords"])
    elif kind == "fit":
        got, _conf = _extract_fit(case["input"], case.get("fnbs", []), pack.vocab("Type of Fit"))
    elif kind == "default_field":
        got = cfg["defaults"].get(case["input"], "")
        group = case.get("vocab_group")
        if group and got and got not in pack.vocab(group):
            got = f"NOT-IN-PACK:{got}"
    elif kind == "price_policy":
        got = coerce_number(case["input"])
    elif kind == "parent_name":
        got = grouping.parent_name(prose_clean(case["input"]))
    elif kind == "describe_range":
        value, conf, _r, _s = cache.call("describe", case["input"])
        lo, hi = cfg["description_word_range"]
        got = bool(value) and lo <= len(str(value).split()) <= hi
    else:
        return False, f"unknown kind {kind!r}"
    ok = got == case["expected"]
    return ok, f"{kind}:{case['id']} expected={case['expected']!r} got={got!r}"


def drift_report(meta: dict, pack) -> List[str]:
    """Pack drift is detected, not absorbed (R17)."""
    lines = []
    if meta.get("pack_hash") and meta["pack_hash"] != pack.pack_hash:
        lines.append(f"WARN_PACK_DRIFT: pack_hash {meta['pack_hash'][:12]} -> {pack.pack_hash[:12]}")
        stored = meta.get("allowed_counts", {})
        for group, values in pack.allowed.items():
            before = stored.get(group)
            if before is not None and before != len(values):
                lines.append(f"  DELTA {group}: {before} -> {len(values)} allowed values")
        for group, before in stored.items():
            if group not in pack.allowed:
                lines.append(f"  DELTA {group}: group removed")
    return lines


def main() -> int:
    pack = load_pack(PACK)
    cfg = _load(CONFIG)
    canon = _load(SIZE_CANON)
    cache = StubCache()
    cases, meta = [], {}
    with open(GOLDEN_SET) as fh:
        for line in fh:
            entry = json.loads(line)
            if entry.get("kind") == "meta":
                meta = entry
            else:
                cases.append(entry)

    passed, failed, worked_failed = 0, [], []
    for case in cases:
        ok, detail = evaluate_case(case, pack, cfg, canon, cache)
        if ok:
            passed += 1
        else:
            failed.append(detail)
            if case.get("tier") == "worked_example":
                worked_failed.append(detail)
    score = passed / len(cases) if cases else 0.0

    print(f"golden score: {score:.3f} ({passed}/{len(cases)})  bar: {ACCEPTANCE_BAR}")
    for d in failed:
        print(f"  FAIL {d}")
    for line in drift_report(meta, pack):
        print(line)
    ok = score >= ACCEPTANCE_BAR and not worked_failed
    print("worked_example tier:", "ALL PASS" if not worked_failed else f"{len(worked_failed)} FAILING")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
