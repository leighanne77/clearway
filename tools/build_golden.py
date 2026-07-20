"""Seed golden/golden_set.jsonl from the worked example + verified batch mappings.
Growth beyond these seeds is promotion-gated (R10) — never append directly.

Run: .venv/bin/python tools/build_golden.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline.pack import load_pack  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

WE, BATCH = "worked_example", "batch"

CASES = [
    # Size canon (R6): the worked example pins the joined-word family for S/M/L.
    {"id": "size-S", "tier": WE, "kind": "size_map", "input": "S", "expected": "Small"},
    {"id": "size-M", "tier": WE, "kind": "size_map", "input": "M", "expected": "Medium"},
    {"id": "size-L", "tier": WE, "kind": "size_map", "input": "L", "expected": "Large"},
    {"id": "size-XS", "tier": BATCH, "kind": "size_map", "input": "XS", "expected": "XSmall"},
    {"id": "size-XL", "tier": BATCH, "kind": "size_map", "input": "XL", "expected": "XLarge"},
    {"id": "size-2XL", "tier": BATCH, "kind": "size_map", "input": "2XL", "expected": "XXLarge"},
    {"id": "size-3XL", "tier": BATCH, "kind": "size_map", "input": "3XL", "expected": "XXXLarge"},
    # Color witnesses (R5/R8)
    {"id": "color-black-realtree", "tier": WE, "kind": "color_map",
     "input": ["Black", "Black Real Tree"], "expected": "Black"},
    {"id": "color-black-bone", "tier": BATCH, "kind": "color_map",
     "input": ["Black", "Black/Bone"], "expected": "Black"},
    {"id": "color-blue", "tier": BATCH, "kind": "color_map", "input": ["Blue", "Blue"], "expected": "Blue"},
    {"id": "color-brown", "tier": BATCH, "kind": "color_map", "input": ["Brown", "Brown"], "expected": "Brown"},
    # Material keyword doctrine (§5)
    {"id": "material-mesh", "tier": WE, "kind": "material",
     "input": "mesh construction moves with you", "expected": "Polyester"},
    {"id": "material-corduroy", "tier": BATCH, "kind": "material",
     "input": "soft corduroy construction", "expected": "Cotton"},
    {"id": "material-denim", "tier": BATCH, "kind": "material",
     "input": "classic denim jacket", "expected": "Cotton"},
    # Fit extraction (witnessed phrase only, never a guess)
    {"id": "fit-regular", "tier": WE, "kind": "fit",
     "input": "Contrast panels - Regular fit - Colour: Black", "expected": "Regular fit"},
    {"id": "fit-none", "tier": BATCH, "kind": "fit",
     "input": "a classic bomber fit with premium construction", "expected": ""},
    # Defaults (worked-example "same on almost every row" guidance)
    {"id": "default-warranty", "tier": WE, "kind": "default_field", "input": "macys_warranty",
     "vocab_group": "Warranty", "expected": "N"},
    {"id": "default-legal", "tier": WE, "kind": "default_field", "input": "macys_legal_warnings",
     "vocab_group": "Legal Warnings", "expected": "None"},
    {"id": "default-coo", "tier": WE, "kind": "default_field", "input": "country_of_origin",
     "vocab_group": "Country of Origin", "expected": "Imported"},
    {"id": "default-tax", "tier": WE, "kind": "default_field", "input": "tax_code_men",
     "vocab_group": "Tax Code (Men)", "expected": "General Clothing"},
    {"id": "default-care", "tier": WE, "kind": "default_field", "input": "care_instruction",
     "vocab_group": "Care Instructions", "expected": "Machine washable"},
    # Pricing policy (R20)
    {"id": "price-msrp", "tier": WE, "kind": "price_policy", "input": "48", "expected": "48"},
    # Grouping semantics (R4)
    {"id": "parent-name", "tier": WE, "kind": "parent_name",
     "input": "Carré Mens Outlaw Jersey - Black Real Tree L", "expected": "Carre Mens Outlaw Jersey"},
    # Description gate (R2): stub rewrite for the worked style lands in the config range
    {"id": "describe-worked", "tier": WE, "kind": "describe_range", "input": "02052945", "expected": True},
]


def main() -> None:
    pack = load_pack(os.path.join(ROOT, "data", "Macys_Template_Jackets.xlsx"))
    out = os.path.join(ROOT, "golden", "golden_set.jsonl")
    with open(out, "w") as fh:
        fh.write(json.dumps({
            "kind": "meta", "pack_hash": pack.pack_hash,
            "allowed_counts": {g: len(v) for g, v in pack.allowed.items()},
        }) + "\n")
        for case in CASES:
            fh.write(json.dumps(case) + "\n")
    print(f"wrote {out}: {len(CASES)} cases + meta")


if __name__ == "__main__":
    main()
