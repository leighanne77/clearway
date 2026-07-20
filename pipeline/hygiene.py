"""Text hygiene: real-file defenses (R19) and the language layer (R21).

`is_populated` is a synthetic defensive rule (R3): this feed's empty licensor cells are
true nulls; the guard exists for exports that serialize empties as text.
"""
import re
import unicodedata
from typing import Optional

ZERO_WIDTH = "​‌‍﻿"
_EMPTY_TOKENS = {"", "none", "nan", "null", "n/a"}

# en-GB -> en-US wordlist: deterministic, case-preserving, word-boundary-safe (R21).
# PROSE-ONLY: never applied to vocabulary-mapped fields ("Grey" is a legal NRF value).
BRITISH_TO_AMERICAN = {
    "colour": "color", "colours": "colors", "coloured": "colored", "colourway": "colorway",
    "colourways": "colorways", "favourite": "favorite", "favourites": "favorites",
    "grey": "gray", "greys": "grays", "cosy": "cozy", "fibre": "fiber", "fibres": "fibers",
    "centre": "center", "litre": "liter", "metre": "meter", "aluminium": "aluminum",
    "jewellery": "jewelry", "mould": "mold", "moulded": "molded", "organise": "organize",
    "organised": "organized", "customise": "customize", "customised": "customized",
    "recognise": "recognize", "authorised": "authorized", "programme": "program",
    "utilise": "utilize", "utilised": "utilized", "practise": "practice",
}

# Audit regex is deliberately BROADER than the fix-list — the drift guard (R21).
AMERICAN_AUDIT_RE = re.compile(
    r"\b(?:\w*colour\w*|\w*flavour\w*|\w*armour\w*|\w*behaviour\w*|grey\w*|cosy|fibre\w*|"
    r"jewellery|aluminium|programme|\w+(?:ise|ised|ising|isation))\b",
    re.IGNORECASE,
)
# Legitimate -ise words that are also en-US (avoid false audit hits).
_AUDIT_ALLOW = {"merchandise", "premise", "promise", "wise", "otherwise", "likewise", "raise", "rise", "franchise", "expertise", "concise", "precise", "paradise", "surprise", "exercise", "advise", "advertise", "devise", "revise", "comprise", "cruise", "denise", "noise", "poise"}


def clean_text(v: Optional[object]) -> str:
    """Strip zero-width chars (U+200B et al.), NBSP, and edge whitespace. Read-as-text safe."""
    if v is None:
        return ""
    s = str(v).replace("\r\n", "\n").replace("\r", "\n")   # CRLF-vs-LF must not change
    for ch in ZERO_WIDTH:                                  # semantics or stub digests (R19)
        s = s.replace(ch, "")
    s = s.replace(" ", " ")
    return s.strip()


def is_populated(v: Optional[object]) -> bool:
    """None / "" / whitespace / "none" / "nan" -> unpopulated. Synthetic defensive rule (R3)."""
    return clean_text(v).lower() not in _EMPTY_TOKENS


def fold_accents(s: str) -> str:
    """Deliberate (R19): Carré -> Carre, per the worked example's own output."""
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _match_case(src: str, repl: str) -> str:
    if src.isupper():
        return repl.upper()
    if src[:1].isupper():
        return repl[:1].upper() + repl[1:]
    return repl


def to_american(text: str) -> str:
    """Deterministic en-GB -> en-US pass, re-applied AFTER the model (R21)."""
    def sub(m: "re.Match[str]") -> str:
        w = m.group(0)
        repl = BRITISH_TO_AMERICAN.get(w.lower())
        return _match_case(w, repl) if repl else w

    pattern = re.compile(r"\b(" + "|".join(BRITISH_TO_AMERICAN) + r")\b", re.IGNORECASE)
    return pattern.sub(sub, text)


def audit_british(text: str) -> list:
    """Return suspicious en-GB tokens the fix-list may not cover (drift guard, R21)."""
    hits = []
    for m in AMERICAN_AUDIT_RE.finditer(text):
        w = m.group(0).lower()
        if w in _AUDIT_ALLOW or any(w.endswith(a) or a in w for a in _AUDIT_ALLOW):
            continue
        hits.append(m.group(0))
    return hits


def contains_forbidden(text: str, phrases: list) -> list:
    """Return the forbidden phrases present in text (case-insensitive). A deterministic content
    safety net around the AI rewrite (R2 flag-economy): the model is asked to strip streetwear /
    own-site copy; this VERIFIES it did, and never trusts the model to police itself."""
    low = str(text).lower()
    return [p for p in phrases if str(p).lower() in low]


def coerce_number(v: str) -> str:
    """msrp/dims arrive as text; emit a canonical decimal string ('48', '71.99')."""
    s = clean_text(v)
    if not s:
        return ""
    try:
        f = float(s)
    except ValueError:
        return s
    return str(int(f)) if f == int(f) else str(f)


def prose_clean(v: object) -> str:
    """Full prose hygiene: clean -> fold accents -> en-US."""
    return to_american(fold_accents(clean_text(v)))
