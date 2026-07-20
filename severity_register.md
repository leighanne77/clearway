# Severity Register — P0 / P1 / P2, cost-of-failure, and how the build prevents each

Every failure mode carries a severity, defined once in `pipeline/compliance.py::SEVERITY` and
surfaced on every ledger decision and compliance item. **Severity ranks legal exposure +
irreversibility, NOT dollar magnitude** — a P2 can cost more in aggregate than a rare P1, but
it's reversible and caught by the feedback loop, whereas a P0/P1 does its damage on contact.

- **P0** — an **illegal value or a hard validation failure could reach a live listing.** Blocks:
  the run's validation must PASS before the workbook is trusted. *(Zero P0 on the sample — an invariant.)*
- **P1** — **ships but must be ratified/tracked.** Marketplace-legal, but wrong-but-valid,
  labeling-law, pricing, IP, or drift exposure — compliance/manager sign-off + on the audit trail.
- **P2** — **operational, reversible, self-correcting.** No legal or hard-bounce consequence — but
  not free: several carry real per-unit money (returns, shipping leakage) that the KPI loop catches.

Compliance items (labeling law, untagged IP, pricing) are a **separate stream** from operator
triage — they route to legal/manager sign-off and do not inflate the operator decision count
(14 operator decisions · 3 compliance items · 0 P0 on the sample).

## P0 — must not reach a live listing (blocks the run)
| Code | Failure | Cost if it fails | How the build prevents it |
|---|---|---|---|
| `ERR_INVENTED_VALUE` | an out-of-allowed-list value is populated | listing rejected (bounce); if it slipped, wrong data live + trust hit | hard validation gate — zero invented values is pass/fail (`pipeline/validate.py`, `test_validation_passes`) |
| `ERR_VALIDATION_FAIL` | the output fails the hard gate (invented value, required-unflagged, type/URL, or word-count) | not submittable — a bounce or a silent defect | the run's `validation.passed` must be true before the workbook is trusted; any violation flips it to FAIL |

*On the sample both are absent — validation PASSes with zero invented values and zero
missing-required-unflagged cells. P0 is the block tier by design.*

## P1 — ships, but must be ratified (labeling law, wrong-but-valid, pricing, IP, drift)
| Code | Failure | Cost if it fails | How the build prevents it |
|---|---|---|---|
| `ERR_IP_RESTRICTED` | licensed / collab product (populated `licensor`) would be listed | **license breach** — damages, license termination, brand-relationship loss | compliance-by-architecture: the licensor set-aside rule removes it pre-processing (14 licensed rows / 2 styles on the sample), never deleted. **P1, not P0**, precisely because set-aside means it *cannot* reach a live listing — the flag ratifies the exclusion |
| `WARN_UNTAGGED_IP` | licensed-*looking* product whose `licensor` field is **empty** | same license breach, but silent (no tag to catch it) | recall net (`ip_recall_net`): scans name + description for watchlist IP terms on untagged rows → compliance review before listing. **P1, not P0** — a caught untagged row is reviewed before it can list, so it never silently ships. **Residual (named, not eliminated):** the net fires only on a watchlist-term match, so an empty-`licensor` row with no keyword slips both nets — an accepted P1-class residual, mitigated by the `licensor` field as the primary control (it caught all 14 licensed rows on this batch) and a watchlist that grows as new collabs surface. Not a P0 we claim to have eliminated. |
| `WARN_LEGAL_WARNING_UNVERIFIED` | a required warning missing → **CA Prop 65** | Prop 65 private enforcement — settlements routinely **$10k–$100k+** plus fees | defaulted `legal_warnings` (incl. "None") surfaced on the compliance stream for sign-off — never silently asserts "no warning needed" |
| `WARN_REFERENCE_PRICE` | struck-through MSRP that was never a bona fide former price | deceptive-pricing class action — former-price cases settle in the **millions** | policy gate — surfaced for sign-off until `msrp_is_bona_fide_former_price` is set by legal (price := msrp is the triggering policy, R20) |
| `WARN_CARE_UNVERIFIED` | wrong care instruction → **FTC Care Labeling Rule** | garment-damage claims, returns, FTC exposure | default care surfaced for ratification; fiber-specific care beats a blanket default at scale |
| `ERR_UNMAPPED_COLOR` | a color that maps to no NRF value (Camo, Cream) | wrong-but-valid color misrepresents the product → returns | machine-suggests ranked candidates / human confirms; gated to the allowed list, never auto-shipped |
| `ERR_UNMAPPED_SIZE` | a size outside the 7-entry canon | wrong size → return, or an unbuyable variant → lost sale | flagged, never a wrong valid value (both `S` and `Small` are legal NRF values, so the canon — not membership — pins the family) |
| `ERR_SOURCE_CONFLICT` | two source fields give two *distinct* valid values | wrong value live → return | flagged by source corroboration, not silently resolved (a witness mapping to no valid value is not a conflict — the Black/Bone guard) |
| `ERR_NO_QUALIFYING_IMAGE` | no submittable front-facing lead image | conversion drag / returns | image-one qualification flags rather than shipping a bad lead |
| `ERR_MISSING_PRICE` | required price absent | bounce / mis-sale | flagged, never defaulted to a guess |
| `ERR_WRONG_AUDIENCE` / `ERR_WRONG_CATEGORY` | a ladies/kids row, or a non-jacket, would be listed in a men's-jackets run | wrong-catalog listing / marketplace policy issue | config-driven set-aside filters (`config/filters.yaml`); zero on this batch, but part of the 3-rule set |
| `WARN_PACK_DRIFT` | the marketplace quietly changed its template | silent mass mis-mapping | `pack_hash` pinning → golden re-score reports the encoding-layer delta |

## P2 — operational, reversible, self-correcting (real per-unit cost, but caught by the loop)
| Code | If it ships wrong | Who pays, and how | Cost (est., US apparel) | Why still P2 |
|---|---|---|---|---|
| `ERR_MISSING_DIMS` | dims/weight off | carrier reweighs and back-bills dim weight + surcharge | ~$1–5/unit + admin fee | reversible; shows up as carrier adjustments → feeds the loop |
| `ERR_LOW_CONFIDENCE_FIT` | "Regular" when slim | wrong fit ordered → return | ~$8–20/unit | shows up as a return spike → calibration |
| `ERR_LENGTH_UNKNOWN` | wrong garment length | expectation mismatch → return | ~$8–20/unit | observable + reversible; explicitly an *estimate*, never a shipped guess |
| `ERR_LOW_CONFIDENCE_ATTR` | material not derivable from source copy | wrong fiber if guessed — but it's flagged, operator picks | soft (flagged, not shipped) | material is keyword lookup; unknown fails toward a human, never a model |
| `ERR_LOW_CONFIDENCE_TEXT` | rewrite below confidence / out of word range | conversion drag → slower sell-through | soft, hard to attribute | cosmetic; suggestion surfaced, cells ship blank |
| `ERR_MISSING_BULLET` | no usable feature bullet | thin listing → mild conversion drag | soft | cosmetic |
| `ERR_FORBIDDEN_PHRASE` | streetwear / own-site copy survived the AI rewrite | wrong tone on a third-party listing — but caught, redone | soft (flagged, ships blank) | deterministic content filter *verifies* what the model was asked to strip (config deny-list); the description is redone, never shipped |
| `NEEDS_LIVE_CALL` | AI node cache miss (unseen SKU) | the field is flagged, backbone still completes | none directly | the seam working as designed — flag, never guess |

**The expensive corner of P2 is returns** (fit + length) — the second-largest cost line in
apparel after the garment. In aggregate a persistent fit-description error can exceed a rare P1
in dollars. It stays P2 because it's reversible and *observable*: **return rate on these
attributes should be a monitored KPI feeding calibration**, so an operationally-cheap-per-instance
error can't quietly become a large line at scale. (Wrong *size* is escalated to P1 — an unbuyable
or mis-sized variant is a harder failure than a fit-tone miss.)

## The one-line policy
**P0 blocks the run (damage is irreversible); P1 ships-and-ratifies on the audit trail (legal
exposure); P2 is monitored-and-self-heals through the returns/bounce loop.** Severity is on every
decision and compliance item, so a reviewer sorts the whole ledger by legal exposure in one pass —
and the labeling-law fields are held to *authoritative-source* trust, not just *allowed-list-legal*.

## With more time (design intent beyond today's build)
- **Duplicate-SKU guard** (`ERR_DUPLICATE_SKU`, idempotent keep-first) — the sample has no
  duplicate SKUs, so it isn't built; a cheap add as volume grows.
- **Material as a labeling-law compliance item** (`WARN_MATERIAL_UNVERIFIED`, Textile Fiber
  Products Identification Act) — today a derivable material ships at 0.9 confidence and a
  non-derivable one is a P2 operator pick; promoting it to the care/legal-style
  suggest-never-ship compliance stream (authoritative-source, sign-off) is the next step.
