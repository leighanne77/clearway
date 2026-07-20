"""The ACI — AI containment interface (R7). Every AI output returns
(value, confidence, rationale, source); the validator gates it; models never self-validate.

The stub-cache IS the swap point (§5): stub-cache -> Claude API -> Cortex -> local VLM is
one edit here. No network imports anywhere in pipeline/ (R18). Cache miss -> NEEDS_LIVE_CALL;
the deterministic backbone still completes.
"""
import hashlib
import json
import os
from typing import Any, List, Optional, Tuple

ACIResult = Tuple[Any, float, str, str]   # (value, confidence, rationale, source)

_DEFAULT_CACHE = os.path.join(os.path.dirname(__file__), "..", "stubs", "cache.json")


class StubCache:
    """Offline answer cache for the three bounded AI nodes:
    describe (rewrite), color_vision (ranked candidates), image_one (qualification)."""

    def __init__(self, path: Optional[str] = None):
        self.path = path or os.path.abspath(_DEFAULT_CACHE)
        self._cache = {}
        if os.path.exists(self.path):
            with open(self.path) as fh:
                self._cache = json.load(fh)

    @staticmethod
    def digest(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    def call(self, node: str, key: str, input_text: str = "") -> ACIResult:
        """Look up (node, key). A stale entry (input drifted) is a miss, not a wrong answer."""
        entry = self._cache.get(f"{node}:{key}")
        if entry is None:
            return None, 0.0, "no cached answer for this input", "stub:miss"
        if input_text and entry.get("input_digest") and entry["input_digest"] != self.digest(input_text):
            return None, 0.0, "cached answer is stale for this input", "stub:stale"
        return entry["value"], float(entry["confidence"]), entry.get("rationale", ""), f"stub:{node}"


def qualify_images(cache: StubCache, style: str, image_urls: List[str]) -> ACIResult:
    """Image-one qualification (R16): structured verdict {lead, drop}. Never a bad lead image."""
    value, conf, rationale, source = cache.call("image_one", style, "|".join(image_urls))
    if value is not None and not value.get("lead"):
        return value, conf, rationale or "no image qualifies as a clean front-facing lead", source
    return value, conf, rationale, source
