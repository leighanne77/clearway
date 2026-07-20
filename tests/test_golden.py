"""Golden suite — 14 assertions pinning the canonical batch invariants (§3) and the
deterministic backbone (R1-R6, R9, R12, R19, R21, R2).
"""
import os
import shutil
import tempfile

from tests.conftest import BATCH_FEED, PACK_PATH, ROOT

from pipeline.hygiene import audit_british, contains_forbidden, is_populated, to_american
from pipeline.ingest import load_feed
from pipeline.mapping import build_rows
from pipeline.enrich import StubCache
from pipeline.overlay import Memory
from pipeline.run import run
from pipeline.validate import _PARENT_EXEMPT, _VARIANT_EXEMPT, validate

EXPECTED_DECISIONS = {
    ("ERR_LENGTH_UNKNOWN", "style", "02025214"),
    ("ERR_LENGTH_UNKNOWN", "style", "02053209"),
    ("ERR_LENGTH_UNKNOWN", "style", "02024131"),
    ("ERR_LENGTH_UNKNOWN", "style", "02032394"),
    ("ERR_LENGTH_UNKNOWN", "style", "02036907"),
    ("ERR_LENGTH_UNKNOWN", "style", "02037582"),
    ("ERR_MISSING_DIMS", "brand_category", "mens_jackets"),
    ("ERR_LOW_CONFIDENCE_FIT", "brand_category", "mens_jackets"),
    ("ERR_LOW_CONFIDENCE_ATTR", "style", "02024131"),
    ("ERR_LOW_CONFIDENCE_TEXT", "style", "02032394"),
    ("ERR_UNMAPPED_COLOR", "value", "Camo"),
    ("ERR_UNMAPPED_COLOR", "value", "Cream"),
    ("ERR_IP_RESTRICTED", "style", "02045297"),
    ("ERR_IP_RESTRICTED", "style", "02056081"),
}

FREE_TEXT_FIELDS = ["fields.description", "fields.bullet_1", "fields.bullet_5",
                    "name", "fields.material", "fields.brand"]


def test_invariant_counts(batch_result):
    r = batch_result
    assert r.feed_rows == 59
    assert len(r.set_asides) == 14
    assert r.sellable_rows == 45
    assert r.parents == 6
    assert r.variants == 45
    assert len(r.rows) == 51


def test_expected_decision_set(batch_result):
    got = {(d.reason, d.scope, d.key) for d in batch_result.decisions}
    assert got == EXPECTED_DECISIONS, f"diff: {got.symmetric_difference(EXPECTED_DECISIONS)}"
    by_key = {(d.reason, d.key): d for d in batch_result.decisions}
    assert len(by_key[("ERR_MISSING_DIMS", "mens_jackets")].cells) == 152
    assert len(by_key[("ERR_UNMAPPED_COLOR", "Camo")].cells) == 5
    assert len(by_key[("ERR_UNMAPPED_COLOR", "Cream")].cells) == 5
    assert len(by_key[("ERR_LOW_CONFIDENCE_FIT", "mens_jackets")].cells) == 36


def test_recurring_per_sku_zero(batch_result):
    assert batch_result.recurring_per_sku == 0
    for d in batch_result.decisions:
        assert d.scope in {"value", "style", "brand_category"}


def test_validation_passes(batch_result):
    v = batch_result.validation
    assert v.passed
    assert v.invented_values == []
    assert v.missing_required_unflagged == []
    assert v.type_errors == []
    assert v.word_count_errors == []


def test_zero_invented_values_gate(batch_result, pack, cfg):
    rows = [r.model_copy(deep=True) for r in batch_result.rows]
    cell = rows[1].cells["fields.bullet_2"]
    cell.value, cell.flags = "regular fit", []          # wrong case of a legal value
    rep = validate(rows, pack, cfg)
    assert not rep.passed
    assert any("regular fit" in x for x in rep.invented_values)


def test_size_canon_family(batch_result, pack, size_canon):
    assert size_canon == {"XS": "XSmall", "S": "Small", "M": "Medium", "L": "Large",
                          "XL": "XLarge", "2XL": "XXLarge", "3XL": "XXXLarge"}
    nrf = set(pack.vocab("NRF Size Code"))
    assert set(size_canon.values()) <= nrf              # canon targets are pack-legal
    assert "S" in nrf and "Small" in nrf                # both families legal -> canon pins it
    sizes = {r.cells["fields.nrf_size_code"].value for r in batch_result.rows if r.role == "variant"}
    assert sizes == set(size_canon.values())            # joined-word family shipped, never "S"


def test_unmapped_size_never_a_wrong_value(pack, cfg, size_canon):
    rec = {"Sku": "T1", "Style #": "T0001", "Style Color Name Size": "B Mens Test - Black XXL",
           "Product.Brand Name": "B", "msrp": "10", "Product.UPC": "1234567890123",
           "Product.NRF Size Code": "XXL", "color": "Black", "siteColorDesc": "Black",
           "Product.Product Long Description": "mesh regular fit", "fnb1": "Feature",
           "images.default.main.url": "http://x/i.jpg"}
    rows, decisions, _ = build_rows({"T0001": [rec]}, pack, cfg, size_canon, {}, StubCache("/nonexistent"))
    d = [d for d in decisions if d.reason == "ERR_UNMAPPED_SIZE"]
    assert len(d) == 1 and d[0].scope == "value" and d[0].key == "XXL"
    variant = [r for r in rows if r.role == "variant"][0]
    assert variant.cells["fields.nrf_size_code"].value == ""   # never a wrong valid value


def test_unmapped_color_flags_with_candidates(batch_result, pack):
    colors = {d.key: d for d in batch_result.decisions if d.reason == "ERR_UNMAPPED_COLOR"}
    assert set(colors) == {"Camo", "Cream"}
    vocab = set(pack.vocab("NRF Color Code"))
    for d in colors.values():
        assert d.candidates, "ranked candidate suggestions required (R5)"
        assert all(c in vocab for c in d.candidates)    # operator PICKS only pack-legal values
    for row in batch_result.rows:
        cell = row.cells.get("fields.nrf_color_code")
        if cell and "ERR_UNMAPPED_COLOR" in cell.flags:
            assert cell.value == ""                     # never auto-shipped, never nearest-guessed


def test_is_populated_synthetic():
    # Synthetic defensive rule (R3): do NOT hunt the feed for phantom "None" strings.
    for empty in [None, "", "   ", "None", "none", "nan", "​"]:
        assert not is_populated(empty)
    for real in ["WARNER BROTHERS", "0", "N"]:
        assert is_populated(real)


def test_run_twice_memory_patch():
    tmp = tempfile.mkdtemp()
    with open(os.path.join(tmp, "mappings.csv"), "w") as fh:
        fh.write("scope,key,field,value,operator,ts\n")           # hermetic: not the repo memory/
    with open(os.path.join(tmp, "overrides.csv"), "w") as fh:
        fh.write("sku,field,value,operator,ts\n")
    mem = Memory(os.path.join(tmp, "mappings.csv"), os.path.join(tmp, "overrides.csv"))
    mem.teach_mapping("value", "Camo", "fields.nrf_color_code", "Green", "op-a", "t1")
    mem.teach_mapping("value", "Cream", "fields.nrf_color_code", "White", "op-a", "t1")
    r2 = run(feed_path=BATCH_FEED, pack_path=PACK_PATH, memory_dir=tmp, log_path=None)
    assert len(r2.decisions) == 12                      # taught questions disappear
    assert not any(d.reason == "ERR_UNMAPPED_COLOR" for d in r2.decisions)
    assert len(r2.memory_patch) >= 10                   # §3 derivation: 5 cells x 2 colors
    assert r2.validation.passed
    taught = [row.cells["fields.nrf_color_code"].value for row in r2.rows
              if row.role == "variant" and row.style == "02024131"]
    assert taught == ["Green"] * 5
    r3 = run(feed_path=BATCH_FEED, pack_path=PACK_PATH, memory_dir=tmp, log_path=None)
    assert len(r3.decisions) == 12 and len(r3.memory_patch) == len(r2.memory_patch)  # idempotent


def test_run_twice_length():
    """Confirm-once → deterministic for length (the three-grain HITL class): teach a style's
    length, re-run, the length question is gone, its cells are filled, the decision count drops."""
    tmp = tempfile.mkdtemp()
    for name, header in [("mappings.csv", "scope,key,field,value,operator,ts\n"),
                         ("overrides.csv", "sku,field,value,operator,ts\n")]:
        with open(os.path.join(tmp, name), "w") as fh:
            fh.write(header)
    mem = Memory(os.path.join(tmp, "mappings.csv"), os.path.join(tmp, "overrides.csv"))
    baseline = run(feed_path=BATCH_FEED, pack_path=PACK_PATH, memory_dir=tmp, log_path=None)
    assert sum(1 for d in baseline.decisions if d.reason == "ERR_LENGTH_UNKNOWN") == 6
    mem.teach_mapping("style", "02024131", "fields.bullet_3", "28", "op", "t")
    r = run(feed_path=BATCH_FEED, pack_path=PACK_PATH, memory_dir=tmp, log_path=None)
    assert not any(d.reason == "ERR_LENGTH_UNKNOWN" and d.key == "02024131" for d in r.decisions)
    assert len(r.decisions) == len(baseline.decisions) - 1        # the question does not return
    lens = {row.cells["fields.bullet_3"].value for row in r.rows if row.style == "02024131"}
    assert lens == {"28"}                                         # every SKU of that style filled


def test_parent_variant_contract_matches_worked_example(batch_result):
    assert len(_PARENT_EXEMPT) == 14 and _VARIANT_EXEMPT == frozenset()
    for row in batch_result.rows:
        if row.role == "product":
            for field in _PARENT_EXEMPT:
                assert row.cells[field].value == "", f"parent {row.sku} must not carry {field}"
            for field in ["fields.tax_code_men", "fields.care_instruction", "fields.brand",
                          "fields.size_chart_image", "images.default.main.url", "name"]:
                assert row.cells[field].value, f"parent {row.sku} must carry {field}"
        else:
            for field in ["upc", "fields.macys_warranty", "fields.macys_legal_warnings",
                          "fields.country_of_origin", "pricing_item.price.amount"]:
                cell = row.cells[field]
                assert cell.value or cell.flags         # variants carry everything (or a flag)


def test_ingest_robustness():
    feed = load_feed(BATCH_FEED)                        # header on row 3, junk preamble above
    assert len(feed) == 59
    assert feed[0]["Style #"] == "02025214"             # leading zero survives (read as text)
    assert feed[0]["Product.UPC"].isdigit() and len(feed[0]["Product.UPC"]) == 13
    zwsp_rows = [r for r in feed if "​" in (r.get("fnb3", "") + r.get("Product.Product Long Description", ""))]
    assert zwsp_rows == []                              # U+200B stripped at ingest


def test_language_layer(batch_result, pack, cfg):
    assert to_american("Colour: Grey jumper") == "Color: Gray jumper"
    assert to_american("COLOUR") == "COLOR"             # case-preserving
    # PROSE-ONLY boundary: 'Grey' is a legal NRF color value; vocab cells are never respelled.
    assert "Grey" in pack.vocab("NRF Color Code") and "Gray" not in pack.vocab("NRF Color Code")
    rows = [r.model_copy(deep=True) for r in batch_result.rows]
    cell = rows[1].cells["fields.nrf_color_code"]
    cell.value, cell.flags = "Grey", []
    rep = validate(rows, pack, cfg)
    assert not any("Grey" in x for x in rep.invented_values)   # Grey passes untouched
    # End-to-end audit scan (drift guard, broader than the fix-list):
    for row in batch_result.rows:
        for field in FREE_TEXT_FIELDS:
            cell = row.cells.get(field)
            if cell and cell.value:
                assert audit_british(cell.value) == [], f"{row.sku}:{field}: {audit_british(cell.value)}"
    # Forbidden-phrase filter: streetwear/own-site copy never reaches a shipped description.
    assert contains_forbidden("Cop yours today at Culture Kings", ["cop yours", "culture kings"]) == \
        ["cop yours", "culture kings"]
    assert contains_forbidden("A clean marketplace description.", ["cop yours"]) == []
    for row in batch_result.rows:
        d = row.cells.get("fields.description")
        if d and d.value:
            assert contains_forbidden(d.value, cfg.get("description_forbidden_phrases", [])) == [], \
                f"{row.sku}: forbidden phrase in shipped description"


def test_defaults_and_price_policy(batch_result, cfg):
    lo, hi = cfg["description_word_range"]
    for row in batch_result.rows:
        if row.role == "variant":
            assert row.cells["fields.macys_warranty"].value == "N"
            assert row.cells["fields.macys_legal_warnings"].value == "None"
            assert row.cells["fields.country_of_origin"].value == "Imported"
            assert row.cells["fields.tax_code_men"].value == "General Clothing"
            assert row.cells["fields.care_instruction"].value == "Machine washable"
            assert row.cells["pricing_item.price.amount"].value == row.cells["pricing_item.msrp.amount"].value
        desc = row.cells["fields.description"]
        if desc.value:
            assert lo <= len(desc.value.split()) <= hi  # deterministic count, never the model's
