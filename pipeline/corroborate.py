"""Source-corroboration (R8). Independent witnesses mapping to the SAME valid value boost
confidence (base 0.9); two DISTINCT valid values -> ERR_SOURCE_CONFLICT. A witness that maps
to NO valid value is not a conflict — the Black/Bone guard.
"""
from typing import List, Optional, Tuple

BASE_CONFIDENCE = 0.9
BOOST_PER_WITNESS = 0.05
SINGLE_WITNESS_CONFIDENCE = 0.85


def corroborate(witnesses: List[str], allowed: List[str]) -> Tuple[Optional[str], float, str]:
    """witnesses: candidate raw values (already normalized). Returns (value, confidence, err)."""
    valid = [w for w in witnesses if w in allowed]
    distinct = sorted(set(valid))
    if not distinct:
        return None, 0.0, "ERR_NO_VALID_WITNESS"
    if len(distinct) > 1:
        return None, 0.0, "ERR_SOURCE_CONFLICT"
    value = distinct[0]
    if len(valid) >= 2:
        conf = min(0.99, BASE_CONFIDENCE + BOOST_PER_WITNESS * (len(valid) - 1))
    else:
        conf = SINGLE_WITNESS_CONFIDENCE
    return value, conf, ""
