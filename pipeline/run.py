"""The static DAG (§5): ingest -> set-aside filters -> grouping -> deterministic mapping +
GATED AI enrich -> human triage -> correction overlay -> validate -> 3-tab workbook out.
Same nodes, same order, every run. With the stub-cache the whole DAG is deterministic.
"""
import os
import sys
from typing import Optional

import yaml

from . import capacity, compliance, filters, grouping, ingest, mapping, telemetry, validate
from .enrich import StubCache
from .model import RunResult
from .overlay import Memory, apply_overlay
from .pack import load_pack

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_FEED = os.path.join(ROOT, "data", "Jackets_Product_Data_Sample.xlsx")
DEFAULT_PACK = os.path.join(ROOT, "data", "Macys_Template_Jackets.xlsx")
DEFAULT_CONFIG_DIR = os.path.join(ROOT, "config")
DEFAULT_MEMORY_DIR = os.path.join(ROOT, "memory")
DEFAULT_LOG = os.path.join(ROOT, "runs", "decision_log.jsonl")


def _load_yaml(path: str):
    with open(path) as fh:
        return yaml.safe_load(fh)


def run(feed_path: str = DEFAULT_FEED, pack_path: str = DEFAULT_PACK,
        config_dir: str = DEFAULT_CONFIG_DIR, memory_dir: str = DEFAULT_MEMORY_DIR,
        stub_path: Optional[str] = None, log_path: Optional[str] = DEFAULT_LOG) -> RunResult:
    pack = load_pack(pack_path)
    cfg = _load_yaml(os.path.join(config_dir, "macys_jackets.yaml"))
    rules = filters.load_rules(os.path.join(config_dir, "filters.yaml"))
    size_canon = _load_yaml(os.path.join(config_dir, "size_canon.yaml"))
    color_map = _load_yaml(os.path.join(config_dir, "color_map.yaml")) or {}
    cache = StubCache(stub_path)
    memory = Memory(os.path.join(memory_dir, "mappings.csv"),
                    os.path.join(memory_dir, "overrides.csv"))

    feed = ingest.load_feed(feed_path)
    sellable, set_asides = filters.apply_filters(feed, rules)
    styles = grouping.group_styles(sellable)
    rows, exceptions, needs_live = mapping.build_rows(styles, pack, cfg, size_canon, color_map, cache)
    decisions = capacity.finalize_decisions(exceptions, set_asides)
    comp = compliance.build_compliance(rows, cfg) + compliance.ip_recall_net(sellable, cfg.get("ip_watchlist", []))

    # Correction overlay: applied LAST (R9) — taught answers write cells + suppress questions.
    decisions, patch = apply_overlay(rows, decisions, memory)

    result = RunResult(
        feed_rows=len(feed), set_asides=set_asides, sellable_rows=len(sellable),
        rows=rows, decisions=decisions, compliance=comp,
        memory_patch=patch, needs_live_call=needs_live, pack_hash=pack.pack_hash,
    )
    # The hard gate runs on the FINAL artifact (post-overlay).
    result.validation = validate.validate(rows, pack, cfg)
    if log_path:
        telemetry.log_run(result, log_path)
    return result


def summarize(result: RunResult) -> str:
    lines = [
        f"feed rows            : {result.feed_rows}",
        f"set-aside            : {len(result.set_asides)}",
        f"sellable             : {result.sellable_rows}",
        f"parents + variants   : {result.parents} + {result.variants} = {len(result.rows)} output rows",
        f"operator decisions   : {len(result.decisions)}",
        f"compliance items     : {len(result.compliance)}",
        f"P0                   : {result.p0_count}",
        f"validation           : {'PASS' if result.validation.passed else 'FAIL'}",
        f"recurring_per_sku    : {result.recurring_per_sku}",
        f"memory patch         : {len(result.memory_patch)} cells",
        f"needs_live_call      : {len(result.needs_live_call)}",
    ]
    lines.append("decisions:")
    for d in result.decisions:
        lines.append(f"  [{d.severity}] {d.reason} ({d.scope}={d.key}) cells={len(d.cells)}")
    for d in result.compliance:
        lines.append(f"  [{d.severity}] {d.reason} (compliance, {d.scope}={d.key}) cells={len(d.cells)}")
    if not result.validation.passed:
        v = result.validation
        for label, items in [("invented", v.invented_values), ("missing", v.missing_required_unflagged),
                             ("types", v.type_errors), ("words", v.word_count_errors)]:
            for it in items[:12]:
                lines.append(f"  {label}: {it}")
    return "\n".join(lines)


def main() -> int:
    feed = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FEED
    pack = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PACK
    result = run(feed, pack)
    print(summarize(result))
    out = os.path.join(ROOT, "out", "macys_jackets_output.xlsx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    from .output import write_workbook
    write_workbook(result, load_pack(pack), out)
    print(f"workbook             : {out}")
    return 0 if result.validation.passed else 1


if __name__ == "__main__":
    sys.exit(main())
