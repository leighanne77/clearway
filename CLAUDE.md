# CLAUDE.md — working contract (Clearway / marketplace item setup)

Precedence: this file + the tests are the working contract and the canonical numbers.
Requirement IDs (R-numbers) are stable labels used in comments — never renumber.

## Commands
```bash
source .venv/bin/activate                  # or: python3 -m venv .venv && pip install -r requirements.txt
python -m pytest tests/ -q                 # 4 suites: 14 golden + 9 frontier + 7 compliance + round-trip
python -m pipeline.run                     # run the sample batch; prints invariants; writes out/*.xlsx
python -m golden.score                     # golden score (bar 0.95) + pack-drift report
streamlit run app.py                       # the web app (full backbone runs live per upload)
python tools/build_stubs.py                # regenerate stubs/cache.json (offline AI answers)
python tools/build_golden.py               # regenerate golden seed set (pins current pack_hash)
```

## Definition of done (any change)
All 4 suites green + round-trip PASS + `python -m golden.score` ≥ 0.95 (every worked_example
tier passing) + the canonical invariants unchanged:
**59 → 14 set-aside → 45 sellable → 6 parents + 45 variants = 51 rows · 14 operator decisions
(exact set = `EXPECTED_DECISIONS` in `tests/test_golden.py`) · 3 compliance items · 0 P0 ·
validation PASS · `recurring_per_sku == 0` · run-twice patch ≥ 10.**
A change that breaks an invariant is wrong even if tests pass — fix the change, not the test.

## Hard DO / DON'T
- DO read all pack values verbatim at runtime (`pipeline/pack.py`); `"None"` is a legal Legal
  Warnings value. DON'T copy pack data into config (one exception: `description_word_range`).
- DON'T hardcode marketplace rules in Python — they live in the pack or `config/*.yaml`.
- DON'T "fix" validation to flag parent rows for variant-level fields — `_PARENT_EXEMPT`
  (14 fields) is the worked example's own contract (R2/R4).
- DON'T hunt the feed for literal `"None"` licensor strings — the feed's empties are true
  nulls; `is_populated` is a synthetic defensive rule proven by a unit test (R3).
- DON'T let a model validate itself, count its own words, or pick vocabulary membership —
  the ACI + deterministic gates do that (R7, R2).
- DON'T append to `golden/golden_set.jsonl` from any code path — promotion only via
  `golden/promote.py` (K=2 operators, N=3 runs, sign-off) (R10).
- DON'T auto-activate a rule/mapping/threshold — machine output is `status='proposed'` at most.
- DON'T import pandas/Polars or anything network/LLM inside `pipeline/` (R18, grep-provable).
- DON'T build auth, a database, multi-user, or visual design (scope guard). Live API/Cortex
  wiring, Acenda automation, rule induction: propose-only.
- DON'T put the author's modeled business figures into code, config, tests, or README.
- DON'T reproduce the team's worked-example defects — round-trip is semantic, modulo the
  `WAIVERS` ledger in `tests/test_worked_example_roundtrip.py` (R15; stale waivers fail too).

## Load-bearing facts (verified against the binaries)
- Both `S` and `Small` are legal NRF sizes; `config/size_canon.yaml` pins the joined-word
  family. `Grey` is legal NRF, `Gray` is not — the en-US pass never touches vocab fields (R21).
- In the ORIGINAL worked example the team's UPCs are clean 13-digit text (equal to ours);
  only their parent-SKU leading zero is genuinely destroyed (`2052945`) — absorbed by
  normalization (`ABSORBED_BY_NORMALIZATION`). Any "numeric UPCs" waiver mention describes a
  re-saved copy, not the original; the tests win per precedence.
- Fixtures in `data/` are the pack + sample feed + worked example exactly as received —
  treat them as read-only runtime inputs; the pipeline parses the pack, never a hardcoded copy.
- Single sources of truth: severity → `pipeline/compliance.py::SEVERITY` · waivers →
  round-trip test · edge rationale + mapping doctrine → code comments in
  `pipeline/mapping.py` / `pipeline/hygiene.py` · deploy → `DEPLOY.md` · canonical numbers
  → `tests/`.

## Review passes
Report findings as a ranked list of proposals — no edits unless explicitly instructed after
review. For each: what · where (file:symbol) · why it matters · risk if skipped.
