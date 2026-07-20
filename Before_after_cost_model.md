# Before/After Cost Model — MY market-data estimate of AKA's clearance stream (v2: anchored to AKA's public filings)

**Attribution (critical, two layers):** the category model (`AKA_Brands_Inventory_Misses_Analysis_v2_1.xlsx`) is **my own estimate, built from market data** — volumes, miss rates, markdown depths modeled from public/industry sources. It is **not** AKA internal data and must never be presented as such. **v2 adds a second layer that IS AKA's data — their public filings** (net sales, gross margin, AOV, orders, inventory, the Q1 2026 write-off), used as top-down anchors to validate the bottom-up model. Keep the two layers distinct in every conversation: *"my model, reconciled against your public numbers."* Feeds PRD §2.1 (self-funding test) and §6.5/§6.6.

## Public anchors & reconciliation (workbook v2, 'Public Anchors' + 'Reconciliation' tabs)
From AKA's own press releases (verified July 2026): **FY2025 net sales $600.2M · gross margin 57.3% · AOV $77 · 7.77M orders (TTM) · 4.18M active customers · inventory $86.2M year-end → $67.7M Q1 · FY2026 guidance $625–635M.**

**The model passes the top-down checks [COMPUTED]:**
- Orders × AOV = 7.77M × $77 = **$598.3M ≈ reported $600.2M** (±0.3%) — the filing is internally consistent, so it can anchor.
- At ~2 units/order [ASSUMPTION], implied unit economics = **~$38.6/unit** — my $40 blended ASP is within 4% of filing-implied.
- Modeled misses (2.68M units/yr) ≈ **~17% of implied units sold** and **~18% of annual COGS** at cost — aggressive but defensible for a test-heavy model; now *shown*, not asserted.

**The decisive new anchor — the do-nothing cost is public:** AKA's Q1 2026 filing reports a **$12.0M streetwear inventory write-off** — miss value destroyed at **100% loss, in one quarter, in exactly the categories this rollout starts with** (Culture Kings / mnml). Clearing at ~50–60% markdown instead of writing off at 100% is the prize: recovering even a third of one quarter's write-off value exceeds the entire annual labor case below. This turns the "slow-to-list opportunity cost" from a modeled line into a reported one.

## The 7-step methodology
1. **Validate the model internally AND externally.** Internally: subcategory misses sum to **51,630/wk** (the ~52k headline); volume × rate = misses row-by-row; the modeled 68–94% miss rates reflect the *test-model* economics (make 100, scale winners — clearance is the designed channel). Externally: the reconciliation checks above (workbook v2 'Reconciliation' tab).
2. **Units → listing workload.** Costs scale with *styles listed*, not pieces. 51,630 ÷ **[ASSUMPTION: ~60 units/missed style]** ≈ **860 styles/wk** ≈ 6,900 SKUs/wk (~8 SKUs/style). *Units-per-style is the #1 number to get from AKA.*
3. **BEFORE labor.** 860 × 15 min × $35/hr = 215 hrs/wk = **5.4 FTE ≈ $391k/yr**. (Converges with the independent 3–5-FTE estimate made before the model existed — two estimation paths, same answer.)
4. **AFTER run-rate.** 6,900 SKUs/wk × $47/1,000 cold review ≈ $324/wk *decaying*; + platform $100–300/mo + $450 one-time AI → **year-1 worst case ~$21k/yr; steady state ~$5–10k/yr.** Capacity honesty: cold start = **368 exceptions/day > the 200/operator ceiling** → two operators in week one; decays fast — but note the clicking itself is only ~2.6 hrs/day total (368 × 25 sec), so "two operators" means two people *in the loop*, not two full-time reviewing jobs.
5. **Labor delta (defensible floor — stated two ways).**
   - **Expected case:** ~$390k − ~$60–80k (part-time review + platform) ≈ **~$300–330k/yr** — the PRD §2.1 number.
   - **Conservative bound (the "5 FTEs → 2 people" headline):** hold **two people in the loop permanently** — a floor **by design**, not a staffing leftover: (a) K=2 consensus certifies ground truth (`K_DISTINCT_OPERATORS=2` in the build — one click is never truth); (b) cold start exceeds one operator's ceiling; (c) each rollout wave (ladder below) restarts a review cycle; (d) one operator recreates the key-person risk named as a hidden BEFORE cost. Priced as 2 full reviewer FTEs (loaded ~$25/hr ≈ $104k/yr): delta ≈ **~$260k/yr**.
   - **Either bound clears the role's loaded cost (~$250–300k).** Quote the conservative bound when pressed; the expected case is what the decay mechanics deliver. *Floor is committed logic; the level scales with AKA's actual volumes.*
6. **Markdown-margin lever (the upside — now with a public floor).** Modeled weighted-avg markdown on marketplace-eligible misses (excl. 8,500/wk GWP accessories at 100%): **52.7%**. On ~1.12M marketplace-routed units/yr **[ASSUMPTIONS: 50% routing share, $40 ASP]**: **1 pt of depth recovered ≈ $449k/yr · 2 pts ≈ $897k · 5 pts ≈ $2.24M.** The 1-pt case alone exceeds the labor floor. **And the write-off anchor bounds the do-nothing path from their own filings: $12.0M destroyed in one quarter** — the lever is real even if every modeled assumption is halved.
7. **Sequence by margin-at-risk × complexity × feed adjacency — the full ladder below.** Margin-at-risk = weekly misses × markdown-depth midpoint. Tees lead on raw volume (17,250/wk); **denim leads on money.** Headline rollout after jackets: **men's denim → cargo → graphic tees**; the full 14-row ranking (including why hats and dresses sit where they do, and the honest denim-vs-tees near-tie) is below. The *method* transfers directly to AKA's actuals even if the ranking shifts.

## The full rollout ladder — every sub-category, ranked [COMPUTED from the model]
Margin-at-risk = misses/wk × depth midpoint (depth-weighted units/wk). Sequencing is **not** a pure sort — it weights **complexity** (High-complexity categories are where automation recovers the most) and **adjacency** (feed and template-family reuse ≈ near-zero onboarding cost). Where that reorders the pure sort, it's said so. *(Workbook v2 additionally computes an **addressable $ margin-at-risk** = units × depth × per-category ASP × 3P-routing share — all yellow-flagged assumptions — under which denim's lead over tees widens from ~3% to ~12×, and midi/maxi + heavy coats rise; illustrative until AKA's routing/ASP actuals arrive.)*

| Rank | Sub-category | Misses/wk | Depth mid | Margin-at-risk | Complexity | Brand driver |
|---|---|---|---|---|---|---|
| 1 | **Denim (Men's/Women's)** | 6,160 | 60% | **3,696** | High | mnml, Princess Polly |
| 2 | Graphic Tees | 8,000 | 45% | 3,600 | Low | Culture Kings |
| 3 | Crop Tops | 5,600 | 40% | 2,240 | Low | Princess Polly |
| 4 | Cargo Pants | 3,600 | 60% | 2,160 | High | mnml, Culture Kings |
| 5 | Mini Dresses | 4,080 | 50% | 2,040 | Medium | Princess Polly |
| 6 | Midi/Maxi (Occasion) | 2,800 | 67.5% | 1,890 | High | Petal & Pup |
| 7 | Hoodies/Sweaters | 3,650 | 50% | 1,825 | Low | CK, mnml |
| 8 | Skirts/Shorts | 2,550 | 50% | 1,275 | Medium | PP, P&P |
| 9 | Two-Piece Sets | 2,220 | 55% | 1,221 | Medium | PP, P&P |
| 10 | Trousers/Tailored | 1,770 | 65% | 1,151 | High | Princess Polly |
| 11 | Light Jackets/Shackets | 1,760 | 55% | 968 | Medium | PP, mnml |
| 12 | Heavy Coats | 940 | 70% | 658 | High | mnml |
| — | Hats (Fitted/Snapbacks) | 5,950 | GWP/100% | **0** | Low | Culture Kings |
| — | Jewelry/Sunglasses | 2,550 | GWP/100% | **0** | Low | All brands |

### Denim vs tees — a near-tie on units; three things break it toward denim (say this before Blake asks)
[COMPUTED] All-denim margin-at-risk (3,696) vs tees (3,600) is a **2.7% gap — a tie within the model's noise**. And restricted to **men's denim only** (assume ~50% of the row [ASSUMPTION — the workbook has no gender split]), it's ~1,850 — **tees lead ~2× on depth-weighted units.** So the unit math alone does NOT pick men's denim. What does:
1. **Routing — the model's own clearance-strategy column.** Tees clear via "BOGO Sales, Bundle deals" and crop tops via flash sales — *own-site* mechanisms; denim clears via "dedicated clearance tabs, **off-price retail**" — the third-party path Clearway automates. The addressable number is *marketplace-routed* misses, and that subset is denim-heavy and tee-light: a tee that clears in a BOGO never needs a Macy's listing.
2. **Dollars per unit [GUESS — verify with per-category ASP; not in the model].** Streetwear denim retails ≈ 2× a graphic tee; margin-at-risk in $ (units × depth × ASP) plausibly favors denim even men's-only. Goes on the discovery list, not in the headline.
3. **Labor leverage.** High complexity = more manual minutes per style displaced per listing; broken size runs (the workbook's own note on why bottoms are hardest to liquidate) are exactly what the full-size-run canon + wide marketplace reach solve. And the brand-equity logic that created off-price channels holds regardless of current routing: deep markdowns on high-ASP product are cleared off-site precisely because 70%-off on the brand's own site damages full-price perception.

**How I know the routing claim — and how I don't [epistemic status].** It is two inference layers deep: the strategy column is my market-data characterization (not observed AKA operations), and the channel reading of its text is mine on top of that. Explicit third-party language exists in exactly **two** rows — denim ("off-price retail") and heavy coats ("3rd party bulk"); tees and hats are explicitly own-site; every other row (including cargo, whose 50% share is therefore closer to a [GUESS]) specifies **no channel at all**. And there is counter-evidence in plain sight: **the take-home itself routes Culture Kings jackets through Macy's even though my outerwear rows mention no marketplace** — proof the strategy column under-specifies real 3P routing. If it missed jackets, it can miss tees. That is why the routing claim is presented as provisional and the decider is a data request, not my inference.

**If jackets are indicative — the all-routes scenario.** The case study's own framing ("when it stops selling... it's listed on third-party marketplaces to clear the units") describes 3P as the *general* clearance path, not a jackets exception. If routing is effectively universal:
- **The ladder reverts toward the unit ranking and graphic tees become the legitimate Wave 2 pick** — biggest volume, Low complexity, and — the honest adjacency correction — **tees ride the pilot's own Culture Kings feed, while men's denim is mnml, a *different* brand feed.** Denim's adjacency to the pilot is the men's-Macy's *template family* (pack, size canon, category rules transfer), not the feed. Under equal routing, tees win volume AND feed adjacency AND fastest-visible-win — the change-management-optimal order — while denim keeps only the margin-per-unit and complexity-leverage arguments.
- **The total prize GROWS.** Universal routing makes the 50% routing assumption conservative: the addressable stream rises toward the full 43,130 marketplace-eligible units/wk, scaling every ROI line up.
- **Net: either discovery outcome improves the case; only the *order* is at stake.** The walkthrough line: "my model says men's denim; your own brief's framing hints everything routes, in which case tees jump to first — one number from you decides it, and either answer makes the opportunity bigger than I modeled."

**The decider is discovery question #2 — routing share BY CATEGORY.** If AKA's actuals route tees to 3P at volume, tees move to #1 and the ladder recomputes — that's the method working, not failing. Tees at Wave 4 is also a cheap option held open: the Culture Kings feed is onboarded at Wave 1, so tees can be pulled forward any week at near-zero onboarding cost. The scarce early resource is proof-of-margin, not coverage.

**Wave plan (the rule applied):**
- **Wave 1 — jackets (this pilot):** Culture Kings men's, Macy's — done; the config + memory it builds is the seed for everything below.
- **Wave 2 — men's denim (mnml):** #1 on addressable margin-at-risk (routing-adjusted), High complexity, and **men's-Macy's template-family adjacency** to the pilot (the pack, size canon, and category rules transfer). Honesty note: the *feed* is mnml — a different brand file than the pilot's Culture Kings feed — so feed onboarding is Wave 2's one real cost, and on pure feed adjacency **tees** hold the advantage (see the all-routes scenario above). **"Denim" in the headline means men's denim first** — the workbook row spans both genders, but women's denim is a Princess Polly feed and a women's template pack, so it belongs to Wave 5, not Wave 2.
- **Wave 3 — cargo + heavy coats (mnml/CK):** honesty note — pure margin-at-risk rank puts crop tops (2,240) a hair above cargo (2,160), but cargo is High-complexity **and** rides the Wave 2 mnml feed and men's-bottoms pack, so its incremental onboarding cost is ~zero. Heavy coats ride the same mnml feed (small volume, deep depth, 3rd-party-bulk routing). Complexity-leverage + adjacency, not the raw sort, is what promotes them.
- **Wave 4 — graphic tees + hoodies (Culture Kings):** the volume play — Low complexity means less margin recovered per unit but very fast coverage on the pilot's own brand feed; **pull forward to Wave 2 the moment the routing data says tees route to marketplaces at volume.**
- **Wave 5 — Princess Polly onboarding:** women's denim, crop tops, mini dresses — one new brand feed + women's template packs unlocks three sub-categories at once (2,240 + 2,040 + women's share of denim).
- **Wave 6 — Petal & Pup onboarding:** occasion midi/maxi (the deepest markdowns, 60–75% — most perishable, so time-to-list bites hardest; also #2 on the addressable-$ ladder) + two-piece sets.
- **Excluded while the strategy holds — hats & jewelry:** the model's own clearance-strategy column routes them to **GWP/mystery boxes at 100% markdown** — they are never marketplace-listed, so there is no markdown depth for faster listing to recover and no listing labor to save. (They are exactly the 8,500/wk excluded from the 43,130 marketplace-eligible figure.) *Discovery question: if AKA does route any headwear to marketplaces, they enter the ladder — cheap to add (one-size, no size runs) but low leverage.*

## Key figures
| Quantity | Value | Basis |
|---|---|---|
| **FY2025 net sales / GM / AOV / orders** | **$600.2M / 57.3% / $77 / 7.77M** | **AKA public filings** |
| **Q1 2026 streetwear write-off** | **$12.0M — miss value destroyed at 100%** | **AKA public filing (the do-nothing cost)** |
| Weekly misses (all) | 51,630 units | my market-data model (reconciles: ~17% of implied units, ~18% of COGS) |
| Marketplace-eligible (excl. GWP accessories) | 43,130 units/wk | model |
| Weighted avg markdown (eligible) | **52.7%** | model midpoints |
| Styles / SKUs per week | ~860 / ~6,900 | [ASSUMPTION 60 u/style, 8 SKU/style] |
| BEFORE labor | **~$391k/yr (5.4 FTE)** | 15 min/style, $35/hr |
| AFTER year-1 (zero-decay worst case) | **~$21k/yr** | §6.5 rates |
| Labor delta — expected / conservative 2-FTE bound | **~$300–330k / ~$260k /yr** | step 5 |
| Markdown recovery @1 / 2 / 5 pts | **$449k / $897k / $2.24M /yr** | [ASSUMPTIONS: 50% routing, $40 ASP] |

## Inputs to request from AKA (the recalibration list, priority order)
1. Units per missed style (drives the whole workload conversion). 2. **Share of misses routed to 3P marketplaces vs own-site flash/BOGO/GWP — BY CATEGORY** (decides denim-vs-tees and tests the all-routes scenario; also settles whether hats ever enter the ladder). 3. Blended **and per-category** ASP at full price (the denim-vs-tees $ tiebreaker). 4. Actual pts of markdown depth saved per week of earlier listing (measure post-pilot — turns the upside into a committed number). 5. Current operator count/hours on item setup. 6. Actual weekly miss volumes by category (replaces my modeled table wholesale). 7. Men's/women's split of the denim row. 8. **Composition of the Q1 2026 $12.0M streetwear write-off** (categories, ages, routing history — the most direct calibration of the do-nothing cost).

## The §2.1 tie-in
Modeled labor floor (~$260–330k depending on bound) ≈ 1.0–1.3× loaded role cost; the markdown lever at even 1–2 pts adds $0.45–0.9M — and the **$12.0M single-quarter write-off from their own filings bounds the do-nothing path independently of my model**. On the model, this single workflow pays for the role 2.5–4× over, before the rest of the automation portfolio. Committed floor logic + discovery-gated upside; the anchors are public, the model is mine, and the two are never conflated.

*Public sources: a.k.a. Brands Q4/FY2025 and Q1 2026 results press releases (aka-brands.com, verified July 2026).*