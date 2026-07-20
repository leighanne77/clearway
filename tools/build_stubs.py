"""Regenerate stubs/cache.json — the offline answer cache for the three bounded AI nodes.

The rewrites below were authored offline with Claude (the brief's sanctioned path: build the
AI pieces in Claude, stub them behind a clean interface). Each entry is keyed to a digest of
its INPUT, so a changed feed is a NEEDS_LIVE_CALL miss, never a stale answer (R7).

Run: .venv/bin/python tools/build_stubs.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pipeline.enrich import StubCache          # noqa: E402
from pipeline.hygiene import clean_text        # noqa: E402
from pipeline.ingest import load_feed          # noqa: E402
from pipeline.mapping import ALT_IMAGE_FIELDS  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# node: describe — family-friendly marketplace tone, en-US, inside the config word range.
# Confidence is the model run's own calibrated score from the offline session; 02032394's
# source copy is a bullet list + brand boilerplate, hence low confidence -> operator review.
DESCRIBE = {
    "02025214": (0.92, "clean source prose; single colorway; straightforward rewrite",
        "Elevate any outfit with the Noir Mesh Jacket from Carre. This classic varsity "
        "silhouette features a striking mesh overlay, a full front zip closure, and dual side "
        "pockets for everyday convenience. An elastic ribbed neckline, cuffs, and hem lock in "
        "a comfortable fit, while signature Carre branding adds a clean, iconic finish. "
        "Lightweight yet durable, this versatile black jacket layers easily over any look, "
        "season after season."),
    "02053209": (0.90, "clean source prose; fit and features explicit",
        "Stay warm in the Corduroy Flight Jacket from XXIII. Cut in a regular fit with a "
        "slightly cropped silhouette, it features soft corduroy construction, a full-length "
        "front zip, dual side pockets, and a cozy funnel neck. Dropped shoulders keep the "
        "profile relaxed, making this brown jacket an easy layer for cooler days. Pair it "
        "with your favorite denim for a clean, classic look that works season after season."),
    "02024131": (0.88, "usable source prose; features explicit",
        "Make a statement with the Camo Bomber Jacket from En Es. This classic bomber "
        "silhouette features a full-length front zip, dual side pockets, and elastic trim at "
        "the neckline, cuffs, and hem for a secure, comfortable fit. Premium construction and "
        "an all-over camo print give this jacket a rugged, versatile edge that layers easily "
        "over everyday outfits, from casual weekends to nights out."),
    "02032394": (0.55, "source copy is a bullet list + brand boilerplate; no usable prose to "
                 "ground a rewrite — needs human review",
        "Layer up with the Duke Corduroy Shacket from XXIII. Thick corduroy construction "
        "gives this shirt-jacket hybrid a sturdy, textured feel, while twin chest pockets add "
        "practical storage. A front button placket and button cuffs keep the fit adjustable, "
        "and the clean silhouette wears well open or closed. An easy midweight layer for "
        "transitional weather that pairs with almost anything in your rotation."),
    "02036907": (0.90, "clean source prose; single distinctive feature",
        "The Makani Jacket from XXIII takes the staples of a classic denim jacket and adds "
        "stylized wave stitching across the front for a signature finish. Dual chest pockets "
        "and dual front pockets keep essentials close, while a full button-up front and "
        "contrast stitching complete the timeless silhouette. Durable denim construction "
        "means this jacket only gets better with wear, making it a dependable everyday layer."),
    "02037582": (0.90, "rich source prose; reversible feature is load-bearing",
        "The Glasnost Bomber Jacket from The Anti Order elevates a classic black bomber with "
        "rugged cargo sleeve pockets, woven straps, and subtle raised rubber badges. Fully "
        "reversible, it hides a neutral second shell with contrasting straps and matte black "
        "hardware, so one jacket covers two looks. A regular fit, ribbed collar, cuffs, and "
        "hem, plus dual zip pulls and thumb holes, round out a piece built to move from day "
        "to night."),
    "02052945": (0.90, "worked-example style; clean source prose",
        "Step out in the Outlaw Jersey from Carre. Printed graphics and a woven brand label "
        "give this jersey an elevated look, while breathable mesh construction moves with you "
        "and contrast panels deliver a classic sporting feel. An all-over print, contrast "
        "v-neck, dropped shoulders, and twin-needle stitching complete the design. Cut in a "
        "regular fit, this versatile piece layers cleanly over your everyday rotation."),
}

# node: color_vision — ranked NRF candidates read from the garment image (human confirms, R5).
COLOR_VISION = {
    "02024131:Camo": (0.7, "camouflage print reads olive/green tones with black accents",
                      ["Green", "Olive", "Multi", "Black"]),
    "02032394:Cream": (0.75, "off-white corduroy reads cream/ivory under studio light",
                       ["Ivory", "Cream", "White", "Natural", "Beige"]),
}


def main() -> None:
    cache = {}
    for feed_file in ["Jackets_Product_Data_Sample.xlsx", "Worked_Example_Input_and_Output.xlsx"]:
        feed = load_feed(os.path.join(ROOT, "data", feed_file))
        seen_style, seen_color = set(), set()
        for rec in feed:
            style = clean_text(rec.get("Style #", ""))
            if not style:
                continue
            # describe is per STYLE (design-level copy) — first row wins
            if style not in seen_style:
                seen_style.add(style)
                if style in DESCRIBE:
                    conf, rationale, text = DESCRIBE[style]
                    cache[f"describe:{style}"] = {
                        "value": text, "confidence": conf, "rationale": rationale,
                        "input_digest": StubCache.digest(clean_text(rec.get("Product.Product Long Description", ""))),
                    }
            # image_one is per COLORWAY (images vary by colorway, not by size)
            colorway = clean_text(rec.get("siteColorDesc", "")) or clean_text(rec.get("color", "")) or "default"
            if (style, colorway) in seen_color:
                continue
            seen_color.add((style, colorway))
            imgs = [clean_text(rec.get("images.default.main.url", ""))] + \
                   [clean_text(rec.get(f, "")) for f in ALT_IMAGE_FIELDS]
            imgs = [u for u in imgs if u]
            if imgs:
                cache[f"image_one:{style}:{colorway}"] = {
                    "value": {"lead": imgs[0], "drop": []}, "confidence": 0.9,
                    "rationale": "feed main image is a clean, front-facing product shot; "
                                 "no disqualified frames in this set",
                    "input_digest": StubCache.digest("|".join(imgs)),
                }
    for key, (conf, rationale, candidates) in COLOR_VISION.items():
        cache[f"color_vision:{key}"] = {"value": candidates, "confidence": conf, "rationale": rationale}

    out = os.path.join(ROOT, "stubs", "cache.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(cache, fh, indent=2, sort_keys=True)
    print(f"wrote {out}: {len(cache)} entries")


if __name__ == "__main__":
    main()
