"""Generate Part_B_Deck.pptx — the Clearway Part B deck (dark identity, 16:9)."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Part_B_Deck.pptx")
LIVE_URL = "https://h8jsylyxhwwdmmwjfg3lzl.streamlit.app/"
REPO_URL = "https://github.com/leighanne77/clearway"

BG = RGBColor(0x0E, 0x11, 0x16); SURF = RGBColor(0x18, 0x1E, 0x27); INK = RGBColor(0xE9, 0xED, 0xF3)
MUT = RGBColor(0x9A, 0xA6, 0xB6); ACC = RGBColor(0x4C, 0x8B, 0xF5); WARM = RGBColor(0xFF, 0x87, 0x4C)
GOOD = RGBColor(0x3E, 0xCF, 0x8E); RAT = RGBColor(0xF2, 0xC1, 0x4E); BAD = RGBColor(0xFF, 0x5D, 0x5D)
LINE = RGBColor(0x2A, 0x33, 0x40); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"
FONTL = "Calibri Light"

prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
MX = 0.92  # left margin


def slide():
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = BG; r.line.fill.background(); r.shadow.inherit = False
    sp = r._element; sp.getparent().remove(sp); s.shapes._spTree.insert(2, sp)
    return s


def _set(p, text, size, color, bold=False, font=FONT, upper=False, tracking=None, spacing=1.0, align=None):
    p.text = text.upper() if upper else text
    p.line_spacing = spacing
    if align is not None:
        p.alignment = align
    for r in p.runs:
        r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = bold; r.font.name = font
        if tracking is not None:
            r._r.get_or_add_rPr().set("spc", str(int(tracking * 100)))
    return p


def text(s, l, t, w, h, lines, anchor=MSO_ANCHOR.TOP):
    """lines: list of dicts {text,size,color,bold,upper,tracking,spacing,space_after,align,font}"""
    box = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        _set(p, ln["text"], ln.get("size", 16), ln.get("color", INK), ln.get("bold", False),
             ln.get("font", FONT), ln.get("upper", False), ln.get("tracking"),
             ln.get("spacing", 1.05), ln.get("align"))
        if "space_after" in ln:
            p.space_after = Pt(ln["space_after"])
        if "space_before" in ln:
            p.space_before = Pt(ln["space_before"])
    return box


def eyebrow(s, txt):
    text(s, MX, 0.62, 11, 0.4, [{"text": txt, "size": 12, "color": ACC, "bold": True,
                                 "upper": True, "tracking": 2.4}])


def title(s, txt, size=34, top=1.02, color=INK):
    text(s, MX, top, 11.5, 1.6, [{"text": txt, "size": size, "color": color, "bold": True, "spacing": 1.0}])


def card(s, l, t, w, h, head, body, hc=INK, accent=None):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = SURF
    box.line.color.rgb = accent or LINE; box.line.width = Pt(1.25 if accent else 1)
    box.shadow.inherit = False
    try:
        box.adjustments[0] = 0.055
    except Exception:
        pass
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
    tf.margin_top = Inches(0.15); tf.margin_bottom = Inches(0.14)
    _set(tf.paragraphs[0], head, 13.5, hc, bold=True, spacing=1.05).space_after = Pt(5)
    if isinstance(body, str):
        body = [body]
    for b in body:
        _set(tf.add_paragraph(), b, 10.8, MUT, spacing=1.14).space_after = Pt(3)
    return box


def pill(s, l, t, w, h, big, small, color):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = color; box.line.fill.background(); box.shadow.inherit = False
    try:
        box.adjustments[0] = 0.14
    except Exception:
        pass
    tf = box.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.12); tf.margin_right = Inches(0.12); tf.margin_top = 0; tf.margin_bottom = 0
    _set(tf.paragraphs[0], big, 20, WHITE, bold=True, align=PP_ALIGN.CENTER, spacing=1.0).space_after = Pt(1)
    _set(tf.add_paragraph(), small, 9, WHITE, align=PP_ALIGN.CENTER, spacing=1.0)


def flowbox(s, l, t, w, h, tlabel, val, kind="n"):
    fill = {"n": SURF, "hi": RGBColor(0x1B, 0x2A, 0x45), "warm": RGBColor(0x36, 0x24, 0x18),
            "good": RGBColor(0x16, 0x2C, 0x24)}[kind]
    edge = {"n": LINE, "hi": ACC, "warm": WARM, "good": GOOD}[kind]
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = fill; box.line.color.rgb = edge; box.line.width = Pt(1.25)
    box.shadow.inherit = False
    try:
        box.adjustments[0] = 0.12
    except Exception:
        pass
    tf = box.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.1); tf.margin_right = Inches(0.1); tf.margin_top = 0; tf.margin_bottom = 0
    _set(tf.paragraphs[0], tlabel, 8.5, MUT, upper=True, tracking=0.6, align=PP_ALIGN.CENTER).space_after = Pt(1)
    _set(tf.add_paragraph(), val, 12.5, INK, bold=True, align=PP_ALIGN.CENTER, spacing=1.0)


def arrow(s, l, t, ch="→", color=ACC, size=20):
    text(s, l, t, 0.5, 0.4, [{"text": ch, "size": size, "color": color, "bold": True, "align": PP_ALIGN.CENTER}])


def stat(s, l, t, n, lab, w=2.5, ncolor=INK):
    text(s, l, t, w, 1.2, [
        {"text": n, "size": 40, "color": ncolor, "bold": True, "spacing": 0.95, "space_after": 2},
        {"text": lab, "size": 10.5, "color": MUT, "upper": True, "tracking": 0.4, "spacing": 1.05}])


def snum(s, txt):
    text(s, 10.7, 0.42, 1.7, 0.3, [{"text": txt, "size": 10, "color": MUT, "tracking": 1.2,
                                    "align": PP_ALIGN.RIGHT}])


def bullets(s, l, t, w, h, items, size=11):
    box = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    for i, (txt, col) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        _set(p, "•  " + txt, size, INK, spacing=1.16)
        p.runs[0].font.color.rgb = INK
        p.space_after = Pt(5)
        # color the bullet dot
        p.runs[0].font.color.rgb = INK


# ============ 1 · title ============
s = slide(); snum(s, "01 · CLEARWAY")
eyebrow(s, "Marketplace item setup · a.k.a. Brands")
text(s, MX, 1.15, 11.5, 1.5, [{"text": "Clearway", "size": 66, "color": INK, "bold": True}])
text(s, MX, 2.55, 9.6, 1.6, [{"text": "A raw brand feed and a marketplace template pack go in; a valid, "
     "submittable listing template comes out — with only the genuinely-uncertain cells routed to a "
     "human, and zero invented values.", "size": 17, "color": MUT, "spacing": 1.2}])
fy = 4.35; bw = 1.85; bh = 0.95; gap = 0.28; x = MX
flowbox(s, x, fy, bw, bh, "RAW FEED", ".xlsx"); arrow(s, x + bw + 0.02, fy + 0.28, "+", MUT, 22)
x += bw + gap + 0.2
flowbox(s, x, fy, bw, bh, "TEMPLATE PACK", ".xlsx"); arrow(s, x + bw + 0.02, fy + 0.28, "→")
x += bw + gap + 0.2
flowbox(s, x, fy, bw, bh, "CLEARWAY", "DAG + gated AI", "hi"); arrow(s, x + bw + 0.02, fy + 0.28, "→")
x += bw + gap + 0.2
flowbox(s, x, fy, bw, bh, "VALID TEMPLATE", "→ Acenda = done", "good")
text(s, MX, 5.85, 11, 0.4, [{"text": "Part B  ·  architecture · the AI calls · scaling · evals · governance · ROI",
     "size": 11, "color": MUT, "tracking": 0.8}])
# author byline + live link (bottom band)
text(s, MX, 6.5, 7.4, 0.9, [
    {"text": "Leigh Anne Miller", "size": 14, "color": INK, "bold": True, "space_after": 2},
    {"text": "Forward Deployed Engineer   ·   leighmillerengineering@gmail.com   ·   github.com/leighanne77",
     "size": 10, "color": MUT, "spacing": 1.1}])
_lk = text(s, 8.5, 6.5, 3.92, 0.9, [
    {"text": "▶  Live app", "size": 12.5, "color": ACC, "bold": True, "align": PP_ALIGN.RIGHT, "space_after": 2},
    {"text": "h8jsylyxhwwdmmwjfg3lzl.streamlit.app", "size": 10, "color": ACC, "align": PP_ALIGN.RIGHT}])
_lk.text_frame.paragraphs[0].runs[0].hyperlink.address = LIVE_URL
_lk.text_frame.paragraphs[1].runs[0].hyperlink.address = LIVE_URL

# ============ 2 · bottleneck ============
s = slide(); snum(s, "02 · THE PROBLEM")
eyebrow(s, "The problem")
title(s, "Item setup lives in a chat session, and it doesn't scale.")
text(s, MX, 1.95, 10.6, 1.5, [{"text": "Today one operator turns product data into listings, one "
     "category at a time — partly by hand, partly by running data through Claude with a rules file. It "
     "works. But every marketplace, category, and brand has its own template, required fields, and "
     "allowed values, and the process can't keep up.", "size": 15.5, "color": MUT, "spacing": 1.22}])
stat(s, MX, 3.85, "5", "marketplaces to feed"); stat(s, 3.6, 3.85, "4", "brands, eventually")
stat(s, 6.3, 3.85, "~52k", "missed units / wk*"); stat(s, 9.4, 3.85, "44", "columns · Macy's jackets")
text(s, MX, 5.55, 11, 0.6, [{"text": "*Candidate-built market-data estimate, reconciled against "
     "a.k.a.'s public filings — every assumption flagged. Figures are modeled, not internal data.",
     "size": 10.5, "color": MUT, "spacing": 1.15}])

# ============ 3 · architecture ============
s = slide(); snum(s, "03 · ARCHITECTURE")
eyebrow(s, "What I built")
title(s, "A static DAG — not an agent.")
text(s, MX, 1.9, 11, 1.3, [{"text": "Same nodes, same order, every run — auditable and testable. "
     "Stochastic output is confined to three bounded AI nodes, each behind a deterministic validator "
     "gate. The AI fills a value at a node the graph already chose to visit; it never chooses the path.",
     "size": 14.5, "color": MUT, "spacing": 1.2}])
nodes = ["ingest", "set-aside", "grouping", "map + AI", "validate", "triage", "overlay", "workbook"]
kinds = ["n", "n", "n", "hi", "n", "warm", "n", "good"]
nx = MX; nw = 1.28; ny = 3.5
for i, (n, k) in enumerate(zip(nodes, kinds)):
    flowbox(s, nx, ny, nw, 0.7, "", n, k)
    if i < len(nodes) - 1:
        arrow(s, nx + nw - 0.03, ny + 0.16, "→", ACC, 15)
    nx += nw + 0.19
cy = 4.7; cw = 3.72; cg = 0.24
card(s, MX, cy, cw, 1.9, "No API, no spend", "The transformation — grouping, mapping, validation — runs "
     "live with no model call and no cost. Reliable, repeatable, cheap to run every week.")
card(s, MX + cw + cg, cy, cw, 1.9, "The cell is the grain", "Every cell carries value, confidence, "
     "rationale, and source — a record model built for provenance and audit.")
card(s, MX + 2 * (cw + cg), cy, cw, 1.9, "Deterministic in CI", "With cached real Claude outputs the whole "
     "DAG is deterministic — 32 tests green, golden score 1.00.")

# ============ 4 · result ============
s = slide(); snum(s, "04 · THE RESULT")
eyebrow(s, "One run on the real batch")
title(s, "59 rows in → a valid 51-row template out.")
fy = 2.15; fw = 2.5; fh = 1.15; x = MX
pill(s, x, fy, fw, fh, "59", "feed rows", MUT); arrow(s, x + fw - 0.05, fy + 0.35, "→")
x += fw + 0.45
pill(s, x, fy, fw, fh, "14", "set aside (licensed)", WARM); arrow(s, x + fw - 0.05, fy + 0.35, "→")
x += fw + 0.45
pill(s, x, fy, fw, fh, "45", "sellable", ACC); arrow(s, x + fw - 0.05, fy + 0.35, "→")
x += fw + 0.45
pill(s, x, fy, fw, fh, "51", "6 parents + 45 variants", GOOD)
stat(s, MX, 4.0, "14", "operator decisions"); stat(s, 3.6, 4.0, "3", "compliance sign-offs")
stat(s, 6.3, 4.0, "0", "P0 · validation PASS", ncolor=GOOD); stat(s, 9.4, 4.0, "0", "invented values", ncolor=GOOD)
text(s, MX, 5.7, 11, 0.6, [{"text": "Every number is pinned by a test — a change that breaks an invariant "
     "is wrong even if the tests pass. recurring_per_sku == 0: no exception scales per-SKU.",
     "size": 11, "color": MUT, "spacing": 1.15}])

# ============ 5 · deterministic vs AI ============
s = slide(); snum(s, "05 · DETERMINISTIC vs AI")
eyebrow(s, "Where a model earns its place")
title(s, "Three AI calls — and the ones I argued down.")
cy = 2.0; cw = 5.7; cg = 0.35; ch = 1.5
card(s, MX, cy, cw, ch, "AI · description rewrite", "Streetwear copy → family-friendly marketplace tone, "
     "inside a business-set word range. Tone is the model's job; counting words and checking membership "
     "never are.", hc=ACC)
card(s, MX + cw + cg, cy, cw, ch, "AI · colour from photo", "Ranked NRF candidates read from the garment "
     "image when the marketing name maps to none (Camo, Cream) — machine-suggests, human-confirms.", hc=ACC)
card(s, MX, cy + ch + 0.25, cw, ch, "AI · lead image", "Pick the clean front-facing shot, drop what "
     "shouldn't be submitted; if none qualifies, flag it — never a bad lead image.", hc=ACC)
card(s, MX + cw + cg, cy + ch + 0.25, cw, ch + 0.15, "Argued down → deterministic", "Spelling (en-GB→en-US), "
     "material (keyword lookup), size & colour (membership). And garment length is not an AI field at all — "
     "a model would invent a plausible, valid, wrong number.", hc=WARM)
text(s, MX, 5.85, 11.5, 0.6, [{"text": "Stubbed today behind a clean interface (real Claude outputs, cached); "
     "a live call is one edit at the ACI seam — the (value, confidence, rationale, source) adapter — at scale, "
     "Snowflake Cortex running Claude.", "size": 10.3, "color": MUT, "spacing": 1.14}])

# ============ 6 · thesis / length ============
s = slide(); snum(s, "06 · THE THESIS")
eyebrow(s, "Zero invented values")
title(s, "Every value that ships is proven — or it's flagged.")
text(s, MX, 1.9, 11, 0.9, [{"text": "The vocabulary is the marketplace's, not ours. We map each source "
     "value to a legal one; if it maps to nothing, we flag it — never the nearest look-alike. A hard "
     "validator gates every cell, exact case, pass/fail.", "size": 14, "color": MUT, "spacing": 1.2}])
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MX), Inches(3.1), Inches(11.5), Inches(3.55))
box.fill.solid(); box.fill.fore_color.rgb = SURF; box.line.color.rgb = WARM; box.line.width = Pt(1.4)
box.shadow.inherit = False; box.adjustments[0] = 0.03
tf = box.text_frame; tf.word_wrap = True
tf.margin_left = Inches(0.28); tf.margin_right = Inches(0.28); tf.margin_top = Inches(0.2)
_set(tf.paragraphs[0], "The sharpest case: garment length", 15, WARM, bold=True).space_after = Pt(5)
_set(tf.add_paragraph(), "A Required field the feed structurally never carries — and even the size chart "
     "is a generic tops chart (chest/waist, no length). Not a one-off trap; a permanent human-in-the-loop "
     "class. Resolved at three grains, confirmed once:", 12, INK, spacing=1.18).space_after = Pt(8)
for t, c in [("Category default — a men's-jacket norm, prefilled, confirmed once, applied to every future jacket.", ACC),
             ("Per-style override — cropped bomber vs. longline coat; memory applies it to all that style's SKUs.", WARM),
             ("Per-SKU override — the rare exception.", GOOD)]:
    p = tf.add_paragraph(); _set(p, "•  " + t, 11.5, INK, spacing=1.16); p.space_after = Pt(4)
_set(tf.add_paragraph(), "Confirm once at the right grain, and the question doesn't return. The trap and the "
     "real-world gap are the same shape — engineered for the gap.", 10.5, MUT, spacing=1.15).space_before = Pt(6)

# ============ 7 · human in loop ============
s = slide(); snum(s, "07 · HUMAN-IN-THE-LOOP")
eyebrow(s, "Where a person stays, day to day")
title(s, "The operator picks — never types into the template.")
text(s, MX, 1.95, 11, 1.1, [{"text": "Below-threshold cells become reason-coded flags, grouped into "
     "decisions keyed to value / style / category — never a SKU. The operator picks from pack-legal "
     "candidates, and what they teach is remembered, so the same question doesn't come back next week.",
     "size": 14.5, "color": MUT, "spacing": 1.2}])
fy = 3.8; fw = 3.0
flowbox(s, MX, fy, fw, 0.95, "RUN 1", "14 decisions", "warm")
arrow(s, MX + fw + 0.05, fy + 0.3, "→", ACC, 16)
text(s, MX + fw + 0.05, fy + 0.62, 1.9, 0.3, [{"text": "teach 2 colours", "size": 9, "color": MUT, "align": PP_ALIGN.CENTER}])
flowbox(s, MX + fw + 1.9, fy, fw, 0.95, "RUN 2", "12 decisions", "good")
arrow(s, MX + 2 * fw + 1.95, fy + 0.3, "→", ACC, 16)
text(s, MX + 2 * fw + 1.9, fy + 0.62, 1.9, 0.3, [{"text": "over weeks", "size": 9, "color": MUT, "align": PP_ALIGN.CENTER}])
flowbox(s, MX + 2 * fw + 3.8, fy, fw + 0.2, 0.95, "TREND", "touches ↓ / 1,000 SKUs", "hi")
text(s, MX, 5.4, 11, 0.6, [{"text": "Correction memory is an append-only overlay applied last: idempotent, "
     "re-runnable, a free audit trail. Calibration only moves a threshold at volume (≥30 samples).",
     "size": 11, "color": MUT, "spacing": 1.15}])

# ============ 8 · evals ============
s = slide(); snum(s, "08 · EVALS")
eyebrow(s, "The acceptance bar")
title(s, 'Not "95%". An automation frontier — two numbers.')
text(s, MX, 1.95, 11, 0.9, [{"text": "95% as one aggregate is the wrong shape of instrument. \"Never "
     "invent\" is a 100% gate, not a target. The bar that licenses automation is a pair moving in "
     "opposite directions:", "size": 14, "color": MUT, "spacing": 1.2}])
card(s, MX, 3.15, 5.65, 1.75, "● Human touches / 1,000 SKUs — trend DOWN",
     "Memory and calibration expand the frontier. You pay one touch per novel value, not per SKU.", hc=GOOD)
card(s, MX + 6.0, 3.15, 5.5, 1.75, "● Safety — held flat, two-part",
     "Marketplace bounce rate ≈ 0 (the external oracle) AND a sampled misrepresentation rate ≈ 0 — a "
     "wrong-but-legal colour passes validation and never bounces.", hc=BAD)
text(s, MX, 5.32, 11.5, 1.0, [{"text": "The metric that licenses automation is precision on the auto-pass "
     "path + recall on flags — not aggregate accuracy. Golden set = the drift tripwire (a drop from baseline "
     "means a rule moved — investigate); the real gate is invented_values == [] in validate.py. Growth is "
     "promotion-gated: K=2 operators / N=3 runs / sign-off.", "size": 10.4, "color": MUT, "spacing": 1.14}])

# ============ 9 · the four seams ============
s = slide(); snum(s, "09 · THE SEAMS")
eyebrow(s, "Built to flex, not hardcoded")
title(s, "Four seams — change behaviour without touching the pipeline.")
text(s, MX, 1.92, 11.4, 0.9, [{"text": "A seam (Feathers): a place where you can alter behaviour without "
     "editing in that place. Four of them absorb the variation the brief warns about — so the next "
     "category, marketplace, brand, or AI backend is a swap, not a rebuild.",
     "size": 13.5, "color": MUT, "spacing": 1.18}])


def seamcard(l, t, name, contract, swap):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(5.6), Inches(1.6))
    b.fill.solid(); b.fill.fore_color.rgb = SURF; b.line.color.rgb = LINE; b.shadow.inherit = False
    b.adjustments[0] = 0.05
    tf = b.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2); tf.margin_top = Inches(0.13)
    _set(tf.paragraphs[0], name, 13, INK, bold=True).space_after = Pt(3)
    _set(tf.add_paragraph(), contract, 10.3, MUT, spacing=1.12).space_after = Pt(4)
    _set(tf.add_paragraph(), "→ " + swap, 10.3, ACC, bold=True, spacing=1.12)


sy = 3.15; sg = 0.3
seamcard(MX, sy, "Config / Code", "The pack is parsed at runtime; config/ holds only what the pack "
         "doesn't declare.", "New pack + config file = new marketplace or brand. Zero code.")
seamcard(MX + 5.6 + sg, sy, "Deterministic / AI", "The ACI signature (value, confidence, rationale, "
         "source); the validator gates every AI output.", "stub-cache → Claude API → Cortex → local VLM = "
         "one edit in enrich.py.")
seamcard(MX, sy + 1.85, "Human / Machine", "Below-threshold cell → reason-coded flag → grouped decision → "
         "operator picks.", "Correction memory + calibration move the boundary on evidence.")
seamcard(MX + 5.6 + sg, sy + 1.85, "System / World", "Typed input adapter (feed→rows) + output adapter "
         "(rows→workbook).", "Files today; Snowflake in / Acenda out later — pipeline indifferent.")
text(s, MX, 6.85, 11, 0.4, [{"text": "“Spend your hours on the design and the seams, not the "
     "surface.”  — the brief", "size": 10.5, "color": MUT}])

# ============ 10 · scaling ============
s = slide(); snum(s, "10 · SCALING")
eyebrow(s, "Categories · marketplaces · brands")
title(s, "Next pack + config file = new marketplace. Zero code.")
text(s, MX, 1.95, 11, 0.95, [{"text": "The template pack is the input, parsed at runtime — Field Guide = "
     "schema, Template = shape, Allowed Values = vocabulary. Culture Kings → Princess Polly, Petal & Pup, "
     "mnml is a rollout, not four projects.", "size": 14.5, "color": MUT, "spacing": 1.2}])
b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MX), Inches(3.35), Inches(5.65), Inches(2.7))
b.fill.solid(); b.fill.fore_color.rgb = SURF; b.line.color.rgb = LINE; b.shadow.inherit = False; b.adjustments[0] = 0.04
tf = b.text_frame; tf.word_wrap = True; tf.margin_left = Inches(0.2); tf.margin_top = Inches(0.16); tf.margin_right = Inches(0.2)
_set(tf.paragraphs[0], "What breaks first, in order", 13.5, INK, bold=True).space_after = Pt(6)
for t in ["Config sprawl at 4 brands × 5 marketplaces → a config registry + ownership",
          "Context-window growth as allowed-value corpora scale → where RAG earns its place",
          "Rate limits at peak drops → Batch API + prompt caching",
          "Allowed-list version skew → pack_hash drift alarm"]:
    p = tf.add_paragraph(); _set(p, "•  " + t, 10.8, MUT, spacing=1.14); p.space_after = Pt(4)
card(s, MX + 6.0, 3.35, 5.5, 2.7, "A frontier that closes", "Garment length is a per-style human estimate "
     "today. OCR each brand's size chart once into a size→length table, and length auto-fills per size — "
     "the decision disappears entirely. A per-style pick becomes a once-per-brand chart ingestion.", hc=ACC)

# ============ 10 · systems ============
s = slide(); snum(s, "11 · SYSTEMS")
eyebrow(s, "Snowflake in · Acenda out")
title(s, "Every module boundary is a migration seam.")
rows = [("ingest", "Snowflake Stream on the product table — no person copies or drags files"),
        ("transform", "Dynamic Tables (set-based) + Snowpark Python — the same record modules, in-warehouse"),
        ("overlay", "append-only OVERRIDES table joined last — idempotency preserved"),
        ("enrichment", "Cortex AI_COMPLETE with Claude — same prompt files"),
        ("memory", "MAPPINGS + OVERRIDES tables, native RBAC + audit")]
ty = 2.0
for k, v in rows:
    text(s, MX, ty, 1.9, 0.4, [{"text": k, "size": 11.5, "color": ACC, "bold": True, "font": FONT}])
    text(s, MX + 2.0, ty, 9.4, 0.4, [{"text": v, "size": 12, "color": INK, "spacing": 1.1}])
    ty += 0.5
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MX), Inches(4.75), Inches(11.5), Inches(1.9))
box.fill.solid(); box.fill.fore_color.rgb = SURF; box.line.color.rgb = WARM; box.line.width = Pt(1.3)
box.shadow.inherit = False; box.adjustments[0] = 0.05
tf = box.text_frame; tf.word_wrap = True; tf.margin_left = Inches(0.24); tf.margin_top = Inches(0.16); tf.margin_right = Inches(0.24)
_set(tf.paragraphs[0], "The Acenda last mile — accept, then shrink", 13.5, WARM, bold=True).space_after = Pt(5)
_set(tf.add_paragraph(), "No upload API; MFA in the web UI. Accept the boundary and get a clean, "
     "pre-validated file to its edge. A robustness-ranked ladder: vendor API / SFTP first → shrink the "
     "manual steps → operator-run local browser automation that pauses for the live MFA code → never "
     "unattended MFA circumvention. Reach for the vendor before the scraper; keep the human on the second "
     "factor.", 11.5, INK, spacing=1.18)

# ============ 11 · governance ============
s = slide(); snum(s, "12 · GOVERNANCE")
eyebrow(s, "Safer is cheaper")
title(s, "Severity ranks legal exposure, not dollar size.")
cw = 3.72; cg = 0.24; cy = 2.05
card(s, MX, cy, cw, 1.7, "● P0 · blocks", "An illegal value or a hard validation failure. Zero on the "
     "sample, by design.", hc=BAD)
card(s, MX + cw + cg, cy, cw, 1.7, "● P1 · ratify", "Ships but must be signed off — labeling law "
     "(Prop 65, FTC care), wrong-but-valid, reference price, IP. A separate compliance stream.", hc=RAT)
card(s, MX + 2 * (cw + cg), cy, cw, 1.7, "● P2 · self-heals", "Operational, reversible — returns / "
     "shipping leakage the KPI loop catches and calibration heals.", hc=GOOD)
card(s, MX, cy + 1.9, 5.65, 1.75, "Self-certification impossible at 3 scales", "Code — models never validate "
     "themselves. Data — one operator click is provisional; the promotion gate certifies. Org — no one "
     "person spans propose → approve → activate.")
card(s, MX + 6.0, cy + 1.9, 5.5, 1.75, "Maps to the standards", "NIST AI RMF + ISO/IEC 42001: golden set + "
     "calibration = MEASURE; governed door + RBAC = GOVERN; flag-economy + fail-toward-human = MANAGE. "
     "We name the org-level gap honestly.")
text(s, MX, 5.88, 11.5, 0.6, [{"text": "Every governance dial is a policy knob with a named owner; the "
     "promotion gate is OR (consensus / durability / sign-off), not AND; separation of duties in the pilot "
     "becomes literal Snowflake RBAC at production.", "size": 10.3, "color": MUT, "spacing": 1.14}])

# ============ 12 · ROI ============
s = slide(); snum(s, "13 · ROI")
eyebrow(s, "Modeled · every assumption flagged · swap in actuals")
title(s, "Sequence by margin-at-risk — men's denim first.")
ladder = [("Denim (M/W)", 1.0, "High"), ("Graphic tees", 0.97, "Low"), ("Crop tops", 0.61, "Low"),
          ("Cargo pants", 0.58, "High"), ("Mini dresses", 0.55, "Med")]
ly = 2.0; maxw = 6.6
for name, frac, comp in ladder:
    text(s, MX, ly, 1.7, 0.3, [{"text": name, "size": 11, "color": INK}])
    bar = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MX + 1.8), Inches(ly + 0.02), Inches(maxw * frac), Inches(0.22))
    bar.fill.solid(); bar.fill.fore_color.rgb = ACC; bar.line.fill.background(); bar.shadow.inherit = False; bar.adjustments[0] = 0.5
    text(s, MX + 1.8 + maxw + 0.15, ly, 1.2, 0.3, [{"text": comp, "size": 10, "color": MUT}])
    ly += 0.5
stat(s, MX, 4.85, "≈$449k", "per markdown-depth pt / yr*", w=3.3, ncolor=GOOD)
stat(s, 4.5, 4.85, "5 → 2", "FTEs at modeled scale*", ncolor=ACC)
stat(s, 8.2, 4.85, "$12.0M", "Q1'26 write-off (public)", w=3.3, ncolor=WARM)
text(s, MX, 6.25, 11.4, 0.7, [{"text": "*Candidate-built market model, anchored to a.k.a.'s public filings "
     "— not internal data, never conflated. Denim leads on money (deep markdowns × real volume × "
     "third-party routing); tees lead on volume. The method transfers directly to a.k.a. actuals.",
     "size": 10, "color": MUT, "spacing": 1.14}])

# ============ 13 · close ============
s = slide(); snum(s, "14 · CLOSE")
eyebrow(s, "The one-line version")
title(s, "A repeatable system, not a one-off pass.")
text(s, MX, 1.95, 10.8, 1.2, [{"text": "The rules file becomes config, the chat session becomes the app, "
     "and the judgment stays human exactly where it always was — on a boundary that memory and "
     "calibration move on evidence, never by guessing.", "size": 15, "color": MUT, "spacing": 1.22}])
cw = 3.72; cg = 0.24; cy = 3.7
card(s, MX, cy, cw, 1.7, "Live app", "File in → completed 3-tab template out. The full deterministic "
     "backbone runs on every upload — no API, no spend.")
card(s, MX + cw + cg, cy, cw, 1.7, "Documented repo", "Re-runnable next week on new data: install → 32 "
     "tests green → run. Zero proprietary dependencies.")
card(s, MX + 2 * (cw + cg), cy, cw, 1.7, "With more time", "Live Cortex wiring, the OCR size-chart table, a "
     "bounce-back triage agent — each proposed, gated, never on the data path unreviewed.")
_lk2 = text(s, MX, 5.6, 11.5, 0.5, [{"text": "See it live   →   https://h8jsylyxhwwdmmwjfg3lzl.streamlit.app/",
     "size": 15, "color": ACC, "bold": True, "spacing": 1.0}])
_lk2.text_frame.paragraphs[0].runs[0].hyperlink.address = LIVE_URL
text(s, MX, 6.32, 11.6, 0.9, [
    {"text": "Leigh Anne Miller   ·   Forward Deployed Engineer", "size": 12.5, "color": INK, "bold": True,
     "space_after": 2},
    {"text": "leighmillerengineering@gmail.com   ·   linkedin.com/in/leighannemillerengineering   ·   "
     "github.com/leighanne77/clearway   ·   built with Claude Code", "size": 9.5, "color": MUT, "spacing": 1.12}])

prs.save(OUT)
print("wrote", OUT, "·", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
