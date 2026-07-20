"""Frontier suite — 9 assertions on the AI seam (R7, R8, R16), promotion gating (R10),
calibration honesty (R13), and telemetry (R14).
"""
import json
import os
import subprocess
import tempfile

import pytest

from tests.conftest import BATCH_FEED, PACK_PATH, ROOT

from golden.promote import PromotionBlocked, promote, record_confirmation
from pipeline.calibrate import MIN_SAMPLES_PER_BUCKET, propose_thresholds
from pipeline.corroborate import corroborate
from pipeline.enrich import StubCache, qualify_images
from pipeline.mapping import build_rows
from pipeline.run import run


def test_aci_signature():
    cache = StubCache()
    value, confidence, rationale, source = cache.call("describe", "02025214")
    assert isinstance(value, str) and value
    assert isinstance(confidence, float) and 0.0 <= confidence <= 1.0
    assert isinstance(rationale, str) and isinstance(source, str)
    assert source == "stub:describe"


def test_cache_miss_and_stale_are_needs_live_call(clean_memory):
    cache = StubCache()
    value, conf, _r, source = cache.call("describe", "NO-SUCH-STYLE")
    assert value is None and conf == 0.0 and source == "stub:miss"
    value, conf, _r, source = cache.call("describe", "02025214", "a different input entirely")
    assert value is None and source == "stub:stale"     # stale stub is a miss, not a wrong answer
    # Deterministic backbone still completes with NO cache at all (R7):
    r = run(feed_path=BATCH_FEED, pack_path=PACK_PATH, stub_path="/nonexistent-cache.json",
            memory_dir=clean_memory, log_path=None)
    assert r.needs_live_call and len(r.rows) == 51
    assert r.validation.passed                          # flagged, never guessed


def test_corroborate_same_value_boost():
    value, conf, err = corroborate(["Black", "Black"], ["Black", "Navy"])
    assert value == "Black" and conf >= 0.9 and err == ""
    value, conf, err = corroborate(["Black"], ["Black", "Navy"])
    assert value == "Black" and conf < 0.9              # single witness, no boost


def test_corroborate_distinct_valid_values_conflict():
    value, _conf, err = corroborate(["Black", "Navy"], ["Black", "Navy"])
    assert value is None and err == "ERR_SOURCE_CONFLICT"


def test_black_bone_guard():
    # A witness mapping to NO valid value is not a conflict (R8).
    value, conf, err = corroborate(["Black", "Black/Bone", "Bone"], ["Black", "Navy"])
    assert value == "Black" and err == "" and conf < 0.9


def test_image_one_qualification(pack, cfg, size_canon):
    cache = StubCache()
    verdict, conf, _r, _s = qualify_images(cache, "02025214", [])
    assert verdict is None or "lead" in verdict
    # None-qualify path: structured verdict with no lead -> flag, never a bad lead image (R16).
    tmp = tempfile.mkdtemp()
    cache_path = os.path.join(tmp, "cache.json")
    with open(cache_path, "w") as fh:
        json.dump({"image_one:T0001:Black": {"value": {"lead": "", "drop": ["http://x/bad.jpg"]},
                                             "confidence": 0.9, "rationale": "all frames disqualified"}}, fh)
    rec = {"Sku": "T1", "Style #": "T0001", "Style Color Name Size": "B Mens Test - Black S",
           "Product.Brand Name": "B", "msrp": "10", "Product.UPC": "1234567890123",
           "Product.NRF Size Code": "S", "color": "Black", "siteColorDesc": "Black",
           "Product.Product Long Description": "mesh regular fit", "fnb1": "Feature",
           "images.default.main.url": "http://x/bad.jpg"}
    rows, decisions, _ = build_rows({"T0001": [rec]}, pack, cfg, size_canon, {}, StubCache(cache_path))
    assert any(d.reason == "ERR_NO_QUALIFYING_IMAGE" for d in decisions)
    variant = [r for r in rows if r.role == "variant"][0]
    assert variant.cells["images.default.main.url"].value == ""


def test_promotion_gated():
    # R10 / SS7.2: promotion needs ANY ONE path (consensus OR durability OR sign-off);
    # one click alone is NEVER ground truth; the satisfied path is recorded on the case.
    tmp = tempfile.mkdtemp()
    cands = os.path.join(tmp, "candidates.jsonl")
    golden = os.path.join(tmp, "golden_set.jsonl")
    case = {"id": "color-camo", "kind": "color_map", "input": ["Camo"], "expected": "Green"}
    record_confirmation(case, operator="op-a", run_id="r1", candidates_path=cands)
    with pytest.raises(PromotionBlocked):               # one click, no sign-off -> provisional
        promote("color-camo", None, candidates_path=cands, golden_path=golden)
    # PATH 1 - consensus alone (K=2 distinct operators), no sign-off needed:
    record_confirmation(case, operator="op-b", run_id="r2", candidates_path=cands)
    promoted = promote("color-camo", None, candidates_path=cands, golden_path=golden)
    assert promoted["promoted_via"].startswith("consensus") and os.path.exists(golden)
    # PATH 2 - durability alone (N=3 distinct runs, same single operator):
    case2 = {"id": "color-cream", "kind": "color_map", "input": ["Cream"], "expected": "Natural"}
    for rid in ("r1", "r2", "r3"):
        record_confirmation(case2, operator="op-a", run_id=rid, candidates_path=cands)
    promoted2 = promote("color-cream", None, candidates_path=cands, golden_path=golden)
    assert promoted2["promoted_via"].startswith("durability")
    # PATH 3 - expert sign-off alone (one click + sign-off):
    case3 = {"id": "color-bone", "kind": "color_map", "input": ["Bone"], "expected": "Ivory"}
    record_confirmation(case3, operator="op-a", run_id="r1", candidates_path=cands)
    promoted3 = promote("color-bone", "lead", candidates_path=cands, golden_path=golden)
    assert promoted3["promoted_via"] == "signoff:lead" and promoted3["signoff_by"] == "lead"
    # NEVER append directly to golden_set.jsonl in code paths (R10) — grep-provable:
    grep = subprocess.run(["grep", "-r", "golden_set", os.path.join(ROOT, "pipeline")],
                          capture_output=True, text=True)
    assert grep.returncode == 1 and grep.stdout == ""


def test_calibration_honest_on_thin_data():
    tmp = tempfile.mkdtemp()
    log = os.path.join(tmp, "decision_log.jsonl")
    with open(log, "w") as fh:
        for i in range(MIN_SAMPLES_PER_BUCKET - 1):
            fh.write(json.dumps({"stream": "calibration", "node": "describe", "human_agreed": True}) + "\n")
    assert propose_thresholds(log) == []                # no move below MIN_SAMPLES_PER_BUCKET
    with open(log, "a") as fh:
        for i in range(2):
            fh.write(json.dumps({"stream": "calibration", "node": "describe", "human_agreed": True}) + "\n")
    proposals = propose_thresholds(log)
    assert proposals and all(p["status"] == "proposed" for p in proposals)  # never auto-activated


def test_telemetry_persisted_per_run(clean_memory):
    tmp = tempfile.mkdtemp()
    log = os.path.join(tmp, "decision_log.jsonl")
    run(feed_path=BATCH_FEED, pack_path=PACK_PATH, log_path=log, memory_dir=clean_memory)
    entries = [json.loads(line) for line in open(log)]
    summary = [e for e in entries if e["stream"] == "summary"]
    assert len(summary) == 1 and summary[0]["feed_rows"] == 59
    assert summary[0]["decisions"] == 14 and summary[0]["validation_pass"] is True
    assert sum(1 for e in entries if e["stream"] == "operator") == 14
