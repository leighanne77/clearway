"""Clearway — marketplace item setup. Streamlit surface (R-APP1..4).

The FULL deterministic backbone runs live on every upload — no API, no spend, never
precomputed results. UI is deliberately minimal (§6): counts, an Exceptions Ledger with
per-colorway thumbnails + PICK/APPROVE/CONFIRM actions, a compliance sign-off queue, and —
only once every approval is resolved — the 3-tab workbook download.
"""
import os
import tempfile
import urllib.parse

import streamlit as st
import yaml

from golden.promote import record_confirmation
from pipeline.output import write_workbook
from pipeline.overlay import Memory
from pipeline.pack import load_pack
from pipeline.run import (DEFAULT_CONFIG_DIR, DEFAULT_FEED, DEFAULT_MEMORY_DIR,
                          DEFAULT_PACK, run)

st.set_page_config(page_title="Clearway — marketplace item setup: For A.K.A. Brands",
                   page_icon="🧥", layout="wide")

st.markdown("""<style>
@keyframes clearwayPulse {
  0%   { box-shadow: 0 0 0 0 rgba(76,139,245,0.5); }
  70%  { box-shadow: 0 0 0 9px rgba(76,139,245,0); }
  100% { box-shadow: 0 0 0 0 rgba(76,139,245,0); }
}
/* pulse ONLY the in-card action buttons, so the page stays calm */
div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stButton"] button[kind="primary"] {
  animation: clearwayPulse 1.8s infinite;
}
/* welcoming sample button: orange OUTLINE, not filled */
.st-key-samplebtn button {
  border: 2px solid #ff7a3c !important; color: #ff7a3c !important;
  background: transparent !important; font-weight: 700;
  font-size: 1.18em !important; padding: 0.7em 1em !important;
}
.st-key-samplebtn button:hover {
  border-color: #ff9a5c !important; color: #ff9a5c !important;
  background: rgba(255,122,60,0.07) !important;
}
/* file-uploader labels in the same muted gray as the "— or —" line */
div[data-testid="stFileUploader"] label, div[data-testid="stFileUploader"] label p { color: gray !important; }
/* the big "Apply all answers & re-run" submit — larger + pulsing so it's the obvious next step */
div[data-testid="stFormSubmitButton"] button {
  font-size: 1.18em !important; padding: 0.6em 1.3em !important; font-weight: 700;
  animation: clearwayPulse 1.8s infinite;
}
</style>""", unsafe_allow_html=True)

SEV_EMOJI = {"P0": "🔴", "P1": "🟡", "P2": "🟢"}

REASON_HELP = {
    "ERR_IP_RESTRICTED": "Licensed / collaboration IP — cannot be sold on third-party marketplaces.",
    "ERR_WRONG_AUDIENCE": "Not a men's product (defaultGender ≠ mens) — outside this run's audience.",
    "ERR_WRONG_CATEGORY": "Not a jacket (subcategory) — outside this category run.",
    "ERR_UNMAPPED_COLOR": "This marketing color maps to no Macy's NRF color — pick the closest legal value.",
    "ERR_UNMAPPED_SIZE": "Size is outside the size canon — pick the correct NRF size.",
    "ERR_LOW_CONFIDENCE_ATTR": "Material isn't stated in the feed text — pick the fiber (or read it from the photo).",
    "ERR_LOW_CONFIDENCE_FIT": "No fit phrase was found in the copy — confirm the fit.",
    "ERR_LOW_CONFIDENCE_TEXT": "Source copy was too thin to rewrite safely — approve the draft or edit it.",
    "ERR_LENGTH_UNKNOWN": "Garment length (inches) isn't in the feed — pick from the size chart.",
    "ERR_MISSING_DIMS": "Package dimensions are missing — confirm the category default (one decision covers the batch).",
    "ERR_MISSING_PRICE": "Price is missing — supply it before listing.",
    "ERR_NO_QUALIFYING_IMAGE": "No image qualifies as a clean front-facing lead.",
    "ERR_SOURCE_CONFLICT": "Two source fields disagree — pick the correct value.",
    "ERR_MISSING_BULLET": "No usable feature bullet was found for this style.",
    "NEEDS_LIVE_CALL": "An AI step has no cached answer for this input — answer manually or wire the live call.",
    "ERR_FORBIDDEN_PHRASE": "The rewrite still contains streetwear/own-site copy that can't appear on Macy's — edit it out and approve.",
}

# Suggestion status: (badge, what makes a good answer). Answers the brief's "how confident,
# when a human should confirm" directly on the card.
DECISION_STATUS = {
    "ERR_MISSING_DIMS": ("✅ Recommended default", "The category default is ready — confirm it applies (a wrong dim is only shipping-fee noise)."),
    "ERR_LOW_CONFIDENCE_FIT": ("💡 Usual answer, confirm from photo", "‘Regular fit’ is the usual answer — review the photo, then confirm."),
    "ERR_LOW_CONFIDENCE_TEXT": ("✅ Draft ready, needs approval", "A compliant draft is written (55–100 words · family-friendly · US English) — review, then approve or edit."),
    "ERR_FORBIDDEN_PHRASE": ("✍️ Draft needs an edit", "The draft still contains streetwear/own-site copy that can't appear on Macy's — edit it out, then approve."),
    "ERR_UNMAPPED_COLOR": ("✍️ Pick — no safe default", "Review the photo and pick the Macy's NRF color; this marketing name “{key}” maps to none."),
    "ERR_UNMAPPED_SIZE": ("✍️ Pick", "Pick the correct NRF size."),
    "ERR_LOW_CONFIDENCE_ATTR": ("✍️ Your input needed", "Material isn't in the feed — read the photo / see batch examples, then pick the fiber."),
    "ERR_LENGTH_UNKNOWN": ("💡 Pick a length (men's M ≈ 27–29″)",
                           "**How to pick the length:**\n"
                           "- Typical men's-medium jacket body length is **27–29″**\n"
                           "- Shorter styles (bomber, shacket) → **27″**\n"
                           "- Longer styles (overcoat, peacoat) → **29″**\n"
                           "- Not sure → **28″**\n"
                           "- You pick the **men's-Medium** value; the app **extrapolates every size** (~1.5″/size) — approximate estimates (the provided size chart has chest/waist only, **no length**).\n"
                           "- The **style-suggested value is listed first** — or write in your own below."),
    "ERR_MISSING_PRICE": ("✍️ Your input needed", "Price is missing — supply it before listing."),
    "ERR_NO_QUALIFYING_IMAGE": ("✍️ Your input needed", "No image qualifies as a clean lead — supply or approve one."),
    "ERR_SOURCE_CONFLICT": ("✍️ Pick", "Two source fields disagree — pick the correct value."),
}

COMPLIANCE_ROUTING = {
    "WARN_CARE_UNVERIFIED": "Product / Compliance — FTC Care Labeling Rule",
    "WARN_LEGAL_WARNING_UNVERIFIED": "Legal — CA Prop 65 / applicable warnings",
    "WARN_REFERENCE_PRICE": "Legal / Finance — reference-price (former-price) policy",
    "WARN_UNTAGGED_IP": "Legal / Brand — verify licensing status",
}
COMPLIANCE_COST = {
    "WARN_REFERENCE_PRICE": "Deceptive former-price claims → class-action exposure (retail cases settle in the millions). "
                            "**Sign off BEFORE listing** — a one-time per-brand policy confirmation, not a per-batch chore.",
    "WARN_LEGAL_WARNING_UNVERIFIED": "A missing CA Prop 65 warning → private-enforcement suits ($10k–$100k+ settlements). "
                                     "Confirm no warning applies **before or immediately at listing.**",
    "WARN_CARE_UNVERIFIED": "Wrong care label → FTC Care Labeling exposure + garment-damage returns. Confirm fiber-appropriate "
                            "care; lower urgency, **ratify at listing.**",
}

with open(os.path.join(DEFAULT_CONFIG_DIR, "macys_jackets.yaml")) as _fh:
    CFG = yaml.safe_load(_fh)

st.title("Clearway — marketplace item setup: For A.K.A. Brands")
st.markdown("""
<div style="display:flex;align-items:center;justify-content:center;gap:8px;flex-wrap:wrap;margin:4px 0 2px 0;font-size:.8em">
  <div style="border:1px solid #bbb;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2">
    📄 <b>Raw brand feed</b><br><span style="font-size:.8em;color:gray">.xlsx</span></div>
  <div style="font-size:1.3em">＋</div>
  <div style="border:1px solid #bbb;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2">
    📋 <b>Marketplace template pack</b><br><span style="font-size:.8em;color:gray">.xlsx</span></div>
  <div style="font-size:1.6em;color:#ff7a3c">➜</div>
  <div style="border:2px solid #ff7a3c;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2;background:rgba(255,122,60,.08)">
    ⚙️ <b>Clearway</b><br><span style="font-size:.8em;color:gray">deterministic backbone + gated AI</span></div>
  <div style="font-size:1.6em;color:#2e9e5b">➜</div>
  <div style="border:2px solid #2e9e5b;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2;background:rgba(46,158,91,.08)">
    ✅ <b>Valid, submittable<br>listing template</b></div>
  <div style="font-size:1.6em;color:#2e9e5b">➜</div>
  <div style="border:2px solid #6c8ebf;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2;background:rgba(108,142,191,.12)">
    ⬆️ <b>Upload to<br>Acenda</b></div>
  <div style="font-size:1.4em">＝</div>
  <div style="border:2px solid #4c8bf5;border-radius:10px;padding:4px 8px;text-align:center;line-height:1.2;background:rgba(76,139,245,.14)">
    🎉 <b>Done</b></div>
</div>
""", unsafe_allow_html=True)

st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
_pc1, _pc2 = st.columns(2)
with _pc1.popover("🛡️  Never invents a value — here's how", use_container_width=True):
    st.markdown("""
**Every value that ships is proven, or it's flagged — never guessed.**

- **The vocabulary is the marketplace's, not ours.** Color, size, fit, care and the rest must be an *exact*
  value from the pack's Allowed Values list. We map each source value to a legal one; if it maps to nothing,
  we **flag it for you** — we never pick the nearest look-alike.
- **A hard validator gates every cell.** Before the file is called valid, every populated attribute is checked
  against the pack's list, exact case. *Zero invented values* is pass/fail, not a target.
- **The AI can fill, but never decide.** The three AI steps (description rewrite, color-from-photo, lead image)
  each return a value **+ a confidence**, and the same validator checks them — the model never validates itself
  and never invents a category value.
- **Uncertain → blank + highlighted + reason-coded**, routed here for your pick. A confident flag beats a wrong value.
""")
with _pc2.popover("🎯  Only what remains uncertain to the system is routed to you — here's how", use_container_width=True):
    st.markdown("""
**The machine does everything it can prove; only the genuinely-uncertain reaches a person.**

- **Provable cells fill with no human touch** — exact vocabulary maps (size, color), the grouping into
  parent + variants, the category defaults, the pricing policy. Most of the ~40 fields never ask you anything.
- **Each AI step carries a confidence.** Above the bar it fills; below it, it flags. A clean color or a clear
  photo sails through, while an unmappable color (Camo, Cream) or a missing measurement stops for you.
- **You only see the hard cases** — an out-of-vocabulary value, a measurement that isn't in the feed, source
  copy too thin to rewrite safely. On the sample that's ~14 grouped decisions across the whole batch.
- **What you teach is remembered**, so the same question doesn't come back next week — the set shrinks over time.
""")

st.session_state.setdefault("confirmed", set())
st.session_state.setdefault("signoff_sent", False)
DUMMY_SIGNOFF = "compliance-signoff@aka-brands.example"


def _persist_upload(up, fallback: str) -> str:
    if up is None:
        return fallback
    tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    tmp.write(up.getvalue())
    tmp.close()
    return tmp.name


def _session_memory_dir() -> str:
    """Per-SESSION memory so concurrent reviewers never pollute each other's demo.
    Seeded from the committed seeds (empty today); lives only for this session."""
    if "memory_dir" not in st.session_state:
        d = tempfile.mkdtemp(prefix="clearway_mem_")
        for name, header in (("mappings.csv", "scope,key,field,value,operator,ts\n"),
                             ("overrides.csv", "sku,field,value,operator,ts\n")):
            src = os.path.join(DEFAULT_MEMORY_DIR, name)
            with open(os.path.join(d, name), "w") as out:
                out.write(open(src).read() if os.path.exists(src) else header)
        st.session_state["memory_dir"] = d
    return st.session_state["memory_dir"]


def _memory() -> Memory:
    d = _session_memory_dir()
    return Memory(os.path.join(d, "mappings.csv"), os.path.join(d, "overrides.csv"))


def _execute(feed_path: str, pack_path: str) -> None:
    try:
        st.session_state["result"] = run(feed_path=feed_path, pack_path=pack_path,
                                         memory_dir=_session_memory_dir())
        st.session_state["paths"] = (feed_path, pack_path)
    except Exception as exc:  # unfamiliar feeds degrade gracefully — flags, not crashes
        st.session_state.pop("result", None)
        st.error(f"Could not process this file: {exc}")


def _render_uploads():
    st.caption("Use this to process a **real batch** (your own product data instead of the sample), or to "
               "target a **different category or marketplace** by dropping its template pack on the right.")
    c1, c2 = st.columns(2)
    fu = c1.file_uploader("Raw product feed (.xlsx) — required", type="xlsx")
    pu = c2.file_uploader("Template pack (.xlsx) — optional (Macy's jackets preloaded)", type="xlsx")
    rc = c1.button("▶ Process my uploaded feed", disabled=fu is None,
                   help="Runs Clearway's full deterministic backbone LIVE on your file — grouping, mapping, "
                        "validation. No API, no spend.")
    return fu, pu, rc


@st.dialog("📧 Compliance sign-off email")
def _signoff_dialog(subject, body):
    st.caption("Demo mailbox — this goes nowhere. Review the pre-filled email, then approve to log the sign-off.")
    st.text_input("To", value=DUMMY_SIGNOFF, disabled=True)
    st.text_input("Subject", value=subject, disabled=True)
    st.markdown("**Body** — use the copy icon (top-right of the box):")
    st.code(body)
    if st.button("✅ Approve & send", type="primary"):
        st.session_state["signoff_sent"] = True
        st.rerun()


# ---- input: sample first (big); the upload UI hides once a batch is loaded ----
result = st.session_state.get("result")
sample_clicked = st.button("▶  Load sample batch  (Culture Kings → Macy's jackets)",
                           key="samplebtn", use_container_width=True,
                           help="Runs the real 59-row Culture Kings men's-jackets batch against the "
                                "Macy's pack — no upload needed. Best way to see it work.")
if result is None:
    st.markdown("<div style='text-align:center;color:gray;margin:8px 0'>— or — drop your own "
                "raw product feed (.xlsx) on the left and an optional template pack (.xlsx) on the right</div>",
                unsafe_allow_html=True)
    feed_up, pack_up, run_clicked = _render_uploads()
else:
    with st.expander("⬆ Process a different file"):
        feed_up, pack_up, run_clicked = _render_uploads()

if sample_clicked:
    _execute(DEFAULT_FEED, DEFAULT_PACK)
    st.rerun()
elif run_clicked and feed_up is not None:
    _execute(_persist_upload(feed_up, DEFAULT_FEED), _persist_upload(pack_up, DEFAULT_PACK))
    st.rerun()

result = st.session_state.get("result")
if result is None:
    st.stop()

v = result.validation
feed_path, pack_path = st.session_state["paths"]
confirmed = st.session_state["confirmed"]
memory = _memory()

open_review = [d for d in result.decisions if (d.reason, d.scope, d.key) not in confirmed]
op_decisions = [d for d in result.decisions if d.reason != "ERR_IP_RESTRICTED"]
ip_decisions = [d for d in result.decisions if d.reason == "ERR_IP_RESTRICTED"]

batch_seen: dict = {}
for r in result.rows:
    for field in ("fields.material", "fields.nrf_color_code", "fields.bullet_2"):
        cell = r.cells.get(field)
        if cell and cell.value and not cell.flags:
            batch_seen.setdefault(field, {}).setdefault(cell.value, set()).add(r.style)

size_by_sku = {r.sku: (r.cells["fields.nrf_size_code"].value if r.cells.get("fields.nrf_size_code") else "")
               for r in result.rows if r.role == "variant"}


def style_of(d) -> str:
    if d.scope == "style":
        return d.key
    if d.cells:
        for r in result.rows:
            if r.sku == d.cells[0][0]:
                return r.style
    return ""


def decision_images(d) -> list:
    """The image of the SPECIFIC SKU in the decision (correct colorway), not the style lead."""
    target = d.cells[0][0] if d.cells else None
    for r in result.rows:
        if r.sku == target or (not target and r.role == "product" and r.style == style_of(d)):
            fields = ["images.default.main.url"] + [f"images.default.{i}.alternate.url" for i in range(1, 6)]
            urls = [r.cells[f].value for f in fields if r.cells.get(f) and r.cells[f].value]
            if urls:
                return urls
    for r in result.rows:                       # fall back to the style parent
        if r.role == "product" and r.style == style_of(d):
            fields = ["images.default.main.url"] + [f"images.default.{i}.alternate.url" for i in range(1, 6)]
            return [r.cells[f].value for f in fields if r.cells.get(f) and r.cells[f].value]
    return []


def decision_field(d) -> str:
    return d.cells[0][1] if d.cells else ""


def decision_suggestion(d) -> str:
    for sku, field in d.cells:
        for r in result.rows:
            if r.sku == sku and r.cells.get(field) and r.cells[field].suggestion:
                return r.cells[field].suggestion
    return ""


def render_thumb(col, d) -> None:
    imgs = decision_images(d)
    if imgs:
        col.image(imgs[0], width=104)
        col.markdown(f"[🔍 enlarge]({imgs[0]})")   # opens the full-size image in a new tab
    else:
        col.markdown("### 🧥")


# ============================ status header ============================
m = st.columns(7)
m[0].metric("Feed rows", result.feed_rows)
m[1].metric("Set aside", len(result.set_asides))
m[2].metric("Sellable", result.sellable_rows)
m[3].metric("Output rows", f"{result.parents}+{result.variants}={len(result.rows)}")
m[4].metric("To approve", len(open_review))
m[5].metric("Sign-offs", len(result.compliance))
if not v.passed:
    _submit = "FAIL"
elif open_review or (result.compliance and not st.session_state.get("signoff_sent")):
    _submit = "TO DO"
else:
    _submit = "READY"
m[6].metric("Submittable", _submit)

if v.passed:
    st.info("""**Instructions for you, as the operator:**

1. **Work the approvals below.**
2. To **finish the template.**
3. Then **download it** (at the bottom).
4. And then **send that to Acenda** to upload to Macy's.""")
else:
    st.error("❌ **Validation FAIL** — see the Validation Report tab in the download.")

# ============================ set-aside (incl. IP confirm — de-duplicated) ============================
if result.set_asides:
    st.header("1. Set Asides")
    groups: dict = {}
    for sa in result.set_asides:
        groups.setdefault((sa.style, sa.reason, sa.detail), []).append(sa.sku)
    with st.expander(f"⛔ {len(result.set_asides)} rows set aside — NOT listed, and why", expanded=True):
        st.caption("Removed before listing per the 3 set-aside rules (defaultGender ≠ mens · subcategory "
                   "not a jacket · licensor populated). Not in the output template — compliance-by-design.")
        for (style, reason, detail), skus in groups.items():
            st.markdown(
                f"- **Style {style}** · {len(skus)} SKUs — "
                f"<span style='color:#ff7a3c;font-weight:600'>{REASON_HELP.get(reason, reason)}</span>  "
                f"<br/><span style='color:gray;font-size:0.85em'>rule fired on: {detail}</span>",
                unsafe_allow_html=True)
        if ip_decisions:
            open_ips = [d for d in ip_decisions if (d.reason, d.scope, d.key) not in confirmed]
            if open_ips:
                _sp, _rcol = st.columns([2, 1])
                if _rcol.button(f"✓ Confirm {len(open_ips)} set-aside(s) for the audit trail", type="primary"):
                    for d in open_ips:
                        confirmed.add((d.reason, d.scope, d.key))
                    st.rerun()
            else:
                st.success("✓ Set-asides confirmed.")

# ============================ Exceptions Ledger — Approvals Required ============================
st.header("2. Exceptions Ledger - Approvals Required")
st.caption("Everything here writes to the **Exceptions Ledger** tab of your download. "
           "The operator PICKS or APPROVES — never types into the template.")

op_open = [d for d in op_decisions if (d.reason, d.scope, d.key) not in confirmed]
if op_decisions:
    st.subheader(f"Operator approvals — {len(op_open)} open")
    st.markdown("<div style='font-size:1.15em;color:#ffffff;margin:-2px 0 6px 0'>"
                "🔴 blocks · 🟡 ratify / pick · 🟢 low-risk, reversible</div>", unsafe_allow_html=True)
    st.caption("Make **all** your picks below, then press **Apply all** once at the bottom — no need to submit "
               "each card. Anything you leave on “— skip —” stays open.")
    with st.form("approvals", border=False):
        pending = []
        for d in op_decisions:
            field = decision_field(d)
            wk = f"w_{d.reason}_{d.scope}_{d.key}"
            ak = f"a_{d.reason}_{d.scope}_{d.key}"
            badge, howto = DECISION_STATUS.get(d.reason, ("", d.question))
            howto = howto.replace("{key}", str(d.key))   # e.g. name the actual color (Camo / Cream)
            with st.container(border=True):
                thumb, body, act = st.columns([1, 6, 3])
                render_thumb(thumb, d)
                body.markdown(f"{SEV_EMOJI.get(d.severity, '⚪')} **[{d.severity}] {d.reason}** · "
                              f"`{d.scope}={d.key}` · {len(d.cells)} cell(s)")
                if badge:
                    body.markdown(f"**{badge}**")
                    body.markdown(howto)
                else:
                    body.write(REASON_HELP.get(d.reason, d.question))
                if field in batch_seen and batch_seen[field]:
                    body.caption("Already resolved elsewhere in this batch (pick if it applies): " +
                                 " · ".join(f"**{val}** ({len(s)} style{'s' if len(s) > 1 else ''})"
                                            for val, s in batch_seen[field].items()))
                if d.reason == "ERR_MISSING_DIMS":
                    act.caption(CFG.get("dims_default_display", "category default"))
                    act.checkbox("Apply this default", key=wk)
                    pending.append((d, field, "dims", wk, ak))
                elif d.reason in ("ERR_LOW_CONFIDENCE_TEXT", "ERR_FORBIDDEN_PHRASE"):
                    act.text_area("Draft (edit if needed)", value=decision_suggestion(d), key=wk, height=120)
                    act.checkbox("Approve this draft", key=ak)
                    pending.append((d, field, "text", wk, ak))
                elif d.reason == "ERR_LENGTH_UNKNOWN":
                    chart = next((r.cells["fields.size_chart_image"].value for r in result.rows
                                  if r.style == d.key and r.cells.get("fields.size_chart_image")
                                  and r.cells["fields.size_chart_image"].value), "")
                    if chart:
                        act.markdown(f"[📏 Size chart]({chart}) — heads-up: it's a generic tops chart "
                                     "(chest/waist), **no length** — estimate from product knowledge")
                    act.selectbox("Length (inches) — confirm the default or change", d.candidates, key=wk, index=0)
                    act.text_input("…or write in", key=ak, placeholder="e.g. 31")
                    pending.append((d, field, "length", wk, ak))
                else:
                    extra = [x for x in batch_seen.get(field, {}) if x not in d.candidates]
                    act.selectbox("Answer", ["— skip —"] + d.candidates + extra, key=wk)
                    pending.append((d, field, "pick", wk, ak))
        _spc, _subcol = st.columns([2, 1])
        submitted = _subcol.form_submit_button("✓  Apply all answers & re-run", type="primary")

    if submitted:
        changed = False
        for d, field, kind, wk, ak in pending:
            val = st.session_state.get(wk)
            if kind == "pick" and val and val != "— skip —":
                memory.teach_mapping(d.scope, d.key, field, val, operator="app-operator")
                changed = True
            elif kind == "dims" and val:
                for fld, dv in CFG.get("dims_default", {}).items():
                    memory.teach_mapping(d.scope, d.key, fld, str(dv), operator="app-operator")
                changed = True
            elif kind == "text" and st.session_state.get(ak) and (val or "").strip():
                memory.teach_mapping(d.scope, d.key, field, val.strip(), operator="app-operator")
                changed = True
            elif kind == "length":
                written = (st.session_state.get(ak) or "").strip()
                use = written or (val if val and val != "— skip —" else "")
                if use:
                    # the pick is the men's-Medium reference; suppress the decision, then extrapolate per size
                    memory.teach_mapping(d.scope, d.key, field, use, operator="app-operator")
                    try:
                        base_len = float(use)
                        offsets = CFG.get("size_length_offsets", {})
                        for sku, fld in d.cells:
                            off = offsets.get(size_by_sku.get(sku, "")) if fld == "fields.bullet_3" else None
                            if off is not None:
                                lv = base_len + off
                                memory.teach_override(sku, fld, str(int(lv)) if lv == int(lv) else str(lv),
                                                      operator="app-operator")
                    except ValueError:
                        pass   # non-numeric write-in → one value for all sizes
                    try:   # confirmation also enters the golden set as a PROVISIONAL candidate (R10 growth path)
                        record_confirmation(
                            {"id": f"length:{d.key}", "kind": "length", "input": d.key, "expected": use},
                            operator="app-operator", run_id="app-session",
                            candidates_path=os.path.join(_session_memory_dir(), "candidates.jsonl"))
                    except Exception:
                        pass
                    changed = True
        if changed:
            _execute(feed_path, pack_path)
        st.rerun()
elif result.compliance and not st.session_state.get("signoff_sent"):
    st.subheader("Operator approvals — 0 open choices · last to do: send the compliance sign-off emails ↓")
    st.caption("All your picks are applied. **Your last task as operator** is to send the compliance sign-off "
               "emails below — it's your responsibility; nothing sends automatically. Then download.")
else:
    st.subheader("Operator approvals — 0 open · ✓ all done")
    st.caption("All picks applied and compliance routed — download the finished template below.")

# ============================ compliance sign-offs ============================
st.header("3. Compliance Sign Offs")
st.caption(f"{len(result.compliance)} items — send these to legal / compliance (not blocking — just communications required).")
st.markdown(
    "**These do not block the file** — the workbook is structurally valid without them. They are **required "
    "communications**: three fields shipped from a *safe default*, and each carries real legal exposure, so the "
    "owning team must be told and must ratify. **Why send rather than block?** Blocking every listing on a legal "
    "sign-off would defeat *list-fast* — and the defaults are almost always right — so we **ship on the default "
    "and notify**, on the audit trail. The owner then catches the rare case where the default is wrong (a garment "
    "that *does* need a Prop 65 warning, or an MSRP that was never a genuine former price)."
)
if result.compliance:
    if st.session_state.get("signoff_sent"):
        st.success(f"✓ Sign-off email approved & sent to **{DUMMY_SIGNOFF}** (demo — goes nowhere). "
                   f"The {len(result.compliance)} compliance items are logged to the audit trail — "
                   "download is unlocked below.")
    else:
        lines = []
        for d in result.compliance:
            owner = COMPLIANCE_ROUTING.get(d.reason, "Compliance")
            st.markdown(f"{SEV_EMOJI.get(d.severity, '⚪')} **[{d.severity}] {d.reason}** · "
                        f"{len(d.cells)} cells · **→ {owner}**")
            st.markdown(f"<span style='color:#e06666'>Why it matters: {COMPLIANCE_COST.get(d.reason, '')}</span>",
                        unsafe_allow_html=True)
            lines.append(f"[{d.severity}] {d.reason} ({len(d.cells)} cells) — {owner}\n"
                         f"  {d.question}\n  Why it matters: {COMPLIANCE_COST.get(d.reason, '')}")
        subject = "Clearway compliance sign-offs — Culture Kings / Macy's Men's Jackets"
        body_txt = ("The following listing fields shipped from category defaults and need ratification "
                    "before/at listing on Macy's:\n\n" + "\n\n".join(lines) +
                    "\n\n(Generated by Clearway — separate compliance stream.)")
        st.markdown(f"""<div style="border:1px solid #bbb;border-radius:10px;padding:10px 14px;margin:8px 0;
          display:flex;align-items:center;gap:12px">
          <div style="font-size:1.9em">📧</div>
          <div><b>Sign-off request</b> &nbsp;→&nbsp; <code>{DUMMY_SIGNOFF}</code><br>
          <span style="font-size:.85em;color:gray">Demo address — goes nowhere. In production this routes
          automatically to the owning role via the governance workflow (see the writeup).</span></div>
        </div>""", unsafe_allow_html=True)
        _spc, _bcol = st.columns([1, 2])
        if _bcol.button(f"📋 Click to copy & send the sign-off email to {DUMMY_SIGNOFF}", type="primary"):
            _signoff_dialog(subject, body_txt)

if result.memory_patch:
    st.info(f"🧠 Correction memory wrote {len(result.memory_patch)} cells this run — taught answers "
            "suppress their questions on the next run (the “fewer questions next week” contract).")
if result.needs_live_call:
    st.warning(f"NEEDS_LIVE_CALL: {', '.join(result.needs_live_call)} — no cached AI answer; the "
               "deterministic backbone completed and flagged instead of guessing.")

# ============================ finish & download (gated, last) ============================
st.divider()
st.header("4. Finish and Download")
if open_review:
    st.info(f"⏳ **{len(open_review)} approval(s) still open above.** Resolve them so the finished "
            "template has no blanks, then the download unlocks here.")
    st.button("⬇ Download completed template", disabled=True)
else:
    if result.compliance and not st.session_state.get("signoff_sent"):
        st.info("📧 Send the compliance sign-off request above (**Mark as sent**) to enable download.")
        st.button("⬇ Download completed template", disabled=True)
    else:
        out_tmp = os.path.join(tempfile.mkdtemp(), "completed_template.xlsx")
        write_workbook(result, load_pack(pack_path), out_tmp)
        with open(out_tmp, "rb") as fh:
            st.download_button(
                "⬇ Download completed template (Template · Exceptions Ledger · Validation Report)",
                fh.read(), file_name="macys_jackets_completed_template.xlsx", type="primary")

with st.expander("⚙ Demo controls"):
    st.caption("Your answers are remembered **only within your own session** — every reviewer gets an "
               "independent, clean demo (nobody sees anybody else's teaching). Reset to start this "
               "session over from the clean 14 approvals.")
    if st.button("↺ Reset this session (fresh demo)"):
        for name, header in [("mappings.csv", "scope,key,field,value,operator,ts\n"),
                             ("overrides.csv", "sku,field,value,operator,ts\n")]:
            with open(os.path.join(_session_memory_dir(), name), "w") as fh:
                fh.write(header)
        st.session_state["confirmed"] = set()
        st.session_state["signoff_sent"] = False
        _execute(feed_path, pack_path)
        st.rerun()
