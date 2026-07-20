"""Calibration (R13): honest on thin data. No threshold move below
MIN_SAMPLES_PER_BUCKET; proposals only — never auto-activated (§6).
"""
import json
import os
from typing import Dict, List

MIN_SAMPLES_PER_BUCKET = 30


def propose_thresholds(decision_log_path: str) -> List[dict]:
    """Read agreement telemetry per AI node; propose (status='proposed') threshold moves
    only for buckets with >= MIN_SAMPLES_PER_BUCKET observations."""
    if not os.path.exists(decision_log_path):
        return []
    buckets: Dict[str, List[dict]] = {}
    with open(decision_log_path) as fh:
        for line in fh:
            entry = json.loads(line)
            if entry.get("stream") == "calibration":
                buckets.setdefault(entry["node"], []).append(entry)
    proposals = []
    for node, obs in buckets.items():
        if len(obs) < MIN_SAMPLES_PER_BUCKET:
            continue          # acts only at volume
        agree = sum(1 for o in obs if o.get("human_agreed")) / len(obs)
        if agree >= 0.98:
            proposals.append({"status": "proposed", "node": node, "n": len(obs),
                              "agreement": round(agree, 3), "action": "lower_threshold_by_0.05"})
        elif agree < 0.9:
            proposals.append({"status": "proposed", "node": node, "n": len(obs),
                              "agreement": round(agree, 3), "action": "raise_threshold_by_0.05"})
    return proposals
