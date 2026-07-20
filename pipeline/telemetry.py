"""Decision-log telemetry (R14): persisted per run, feeds calibration."""
import json
import os
import time
from typing import Optional

from .model import RunResult


def log_run(result: RunResult, path: str, run_id: Optional[str] = None) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    run_id = run_id or f"run-{int(time.time())}"
    with open(path, "a") as fh:
        for d in result.decisions + result.compliance:
            fh.write(json.dumps({
                "run_id": run_id, "ts": time.time(), "stream": d.stream,
                "reason": d.reason, "scope": d.scope, "key": d.key,
                "severity": d.severity, "cells": len(d.cells),
            }) + "\n")
        fh.write(json.dumps({
            "run_id": run_id, "ts": time.time(), "stream": "summary",
            "feed_rows": result.feed_rows, "set_aside": len(result.set_asides),
            "sellable": result.sellable_rows, "parents": result.parents,
            "variants": result.variants, "decisions": len(result.decisions),
            "compliance": len(result.compliance), "p0": result.p0_count,
            "validation_pass": result.validation.passed,
            "recurring_per_sku": result.recurring_per_sku,
            "pack_hash": result.pack_hash,
        }) + "\n")
    return run_id
