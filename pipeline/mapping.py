"""Deterministic mapping + gated AI enrich (R5, R6, R12, R20, R21, R2's flag economy).

Fills every cell it can prove; flags everything else. Never invents, never nearest-guesses.
Material is deterministic keyword lookup by design (§5); unknown fails toward a human.
"""
import difflib
from typing import Dict, List, Tuple

from .corroborate import corroborate
from .enrich import StubCache, qualify_images
from .grouping import parent_name
from .hygiene import clean_text, coerce_number, contains_forbidden, is_populated, prose_clean
from .model import Cell, Decision, Row
from .pack import Pack

ALT_IMAGE_FIELDS = [f"images.default.{i}.alternate.url" for i in range(1, 11)]
DIM_FIELDS = ["fields.package_length.value", "fields.package_width.value",
              "fields.package_height.value", "fields.package_weight.value"]
FEED_DIMS = ["Product.Shipping Length", "Product.Shipping Width",
             "Product.Shipping Height", "Product.Shipping Weight"]

_QUESTIONS = {
    "ERR_UNMAPPED_COLOR": "Feed color {key!r} maps to no Macy's NRF color. Pick the correct NRF value.",
    "ERR_UNMAPPED_SIZE": "Feed size {key!r} is outside the size canon. Pick the correct NRF size.",
    "ERR_LENGTH_UNKNOWN": "Approx. garment length (inches) for style {key} is not in the feed. Pick from the size chart.",
    "ERR_MISSING_DIMS": "Package dims missing across the batch. Confirm the {key} category default (one decision).",
    "ERR_LOW_CONFIDENCE_FIT": "No fit phrase found for some styles. Confirm the {key} default fit.",
    "ERR_LOW_CONFIDENCE_ATTR": "Material for style {key} could not be derived from the feed. Pick the fiber.",
    "ERR_LOW_CONFIDENCE_TEXT": "Source copy for style {key} is inadequate; the rewrite needs review. Approve or edit.",
    "ERR_SOURCE_CONFLICT": "Feed color witnesses disagree for {key!r}. Pick the correct NRF value.",
    "ERR_MISSING_PRICE": "msrp missing for style {key}. Supply pricing before listing.",
    "ERR_NO_QUALIFYING_IMAGE": "No image qualifies as a clean front-facing lead for style {key}.",
    "ERR_MISSING_BULLET": "No usable feature bullet found for style {key}.",
    "NEEDS_LIVE_CALL": "AI node has no cached answer for {key}; wire the live call or answer manually.",
}


class _Exceptions:
    """Accumulates flags into grouped decisions keyed (reason, scope, key) — R12."""

    def __init__(self):
        self._by_key: Dict[Tuple[str, str, str], Decision] = {}

    def flag(self, cell: Cell, reason: str, scope: str, key: str, sku: str, field: str,
             candidates: List[str] = None, suggestion: str = "") -> None:
        if reason not in cell.flags:
            cell.flags.append(reason)
        if suggestion:
            cell.suggestion = suggestion
        d = self._by_key.get((reason, scope, key))
        if d is None:
            d = Decision(reason=reason, scope=scope, key=key,
                         question=_QUESTIONS.get(reason, reason).format(key=key),
                         candidates=candidates or [])
            self._by_key[(reason, scope, key)] = d
        if candidates and not d.candidates:
            d.candidates = candidates
        d.cells.append((sku, field))

    def decisions(self) -> List[Decision]:
        return list(self._by_key.values())


def ranked_color_candidates(raw: str, allowed: List[str], vision: List[str]) -> List[str]:
    """Vision suggestions first (validated against the pack), then string-similar NRF values."""
    out = [v for v in vision if v in allowed]
    for m in difflib.get_close_matches(raw, allowed, n=6, cutoff=0.55):
        if m not in out:
            out.append(m)
    for token in raw.replace("/", " ").split():
        for m in difflib.get_close_matches(token, allowed, n=3, cutoff=0.7):
            if m not in out:
                out.append(m)
    return out[:6]


def _bullet_pool(fnbs: List[str], fit_vocab: List[str]) -> List[str]:
    pool = []
    fits = {f.lower() for f in fit_vocab}
    for f in fnbs:
        t = clean_text(f)
        if not t or t.lower() in fits:
            continue
        if t.lower().startswith(("colour:", "color:", "style:")) or "<b>" in t or "\n" in t:
            continue
        pool.append(prose_clean(t))
    return pool


def _extract_fit(desc: str, fnbs: List[str], fit_vocab: List[str]) -> Tuple[str, float]:
    low = desc.lower()
    for fit in fit_vocab:
        witnesses = 0
        if fit.lower() in low:
            witnesses += 1
        if any(clean_text(f).lower() == fit.lower() for f in fnbs):
            witnesses += 1
        if witnesses:
            return fit, (0.95 if witnesses >= 2 else 0.85)
    return "", 0.0


def _extract_material(text_low: str, keywords: List[dict]) -> Tuple[str, str]:
    for entry in keywords:
        kw, material = entry["keyword"], entry["material"]
        if kw in text_low:
            return material, kw
    return "", ""


def _extract_neckline(text_low: str, vocab: List[str]) -> str:
    """Conservative two-witness rule; optional field — blank beats a guess."""
    if "funnel neck" in text_low and "zip" in text_low:
        v = "Stand Up Collar / Zip Front Closure"
        return v if v in vocab else ""
    return ""


def build_rows(styles: Dict[str, List[Dict[str, str]]], pack: Pack, cfg: dict,
               size_canon: Dict[str, str], color_map: Dict[str, str],
               cache: StubCache) -> Tuple[List[Row], List[Decision], List[str]]:
    exc = _Exceptions()
    needs_live: List[str] = []
    rows: List[Row] = []
    category = cfg["category_key"]
    threshold = float(cfg.get("confidence_threshold", 0.8))
    wr_lo, wr_hi = cfg["description_word_range"]
    fit_vocab = pack.vocab("Type of Fit")
    color_vocab = pack.vocab("NRF Color Code")
    neck_vocab = pack.vocab("Neckline / Collar / Closure")

    for canon_target in size_canon.values():
        if canon_target not in pack.vocab("NRF Size Code"):
            raise ValueError(f"size canon target {canon_target!r} is not a pack NRF size value")

    for style, recs in styles.items():
        r0 = recs[0]
        brand = prose_clean(r0.get("Product.Brand Name", ""))
        desc_source = clean_text(r0.get("Product.Product Long Description", ""))
        fnbs = [r0.get(f"fnb{i}", "") for i in range(1, 13) if is_populated(r0.get(f"fnb{i}", ""))]
        text_low = (desc_source + " " + " ".join(fnbs)).lower()
        variant_names = [prose_clean(r.get("Style Color Name Size", "")) for r in recs]
        pname = parent_name(variant_names[0]) if variant_names[0] else f"{brand} {prose_clean(r0.get('productName',''))}".strip()

        # ---- style-level derivations -------------------------------------------------
        fit_value, fit_conf = _extract_fit(desc_source, fnbs, fit_vocab)
        material, mat_kw = _extract_material(text_low, cfg["material_keywords"])
        pool = _bullet_pool(fnbs, fit_vocab)
        bullet_4 = _extract_neckline(text_low, neck_vocab)

        desc_value, desc_conf, desc_rat, desc_src = cache.call("describe", style, desc_source)
        desc_ok = desc_value is not None and desc_conf >= threshold
        desc_reason = "ERR_LOW_CONFIDENCE_TEXT"
        if desc_ok:
            desc_out = prose_clean(desc_value)                      # en-US re-applied AFTER the model (R21)
            if not (wr_lo <= len(desc_out.split()) <= wr_hi):       # model never counts its own words (R2)
                desc_ok, desc_rat = False, f"rewrite outside {wr_lo}-{wr_hi} word range"
            else:                                                   # deterministic content safety net (R2 flag economy)
                _forbidden = contains_forbidden(desc_out, cfg.get("description_forbidden_phrases", []))
                if _forbidden:
                    desc_ok, desc_rat = False, f"forbidden phrase(s) survived the rewrite: {_forbidden}"
                    desc_reason = "ERR_FORBIDDEN_PHRASE"

        # ---- per-colorway image sources (R16): images vary by colorway, not by size ---
        rec_by_sku = {clean_text(rec.get("Sku", "")): rec for rec in recs}
        first_by_color: Dict[str, dict] = {}
        for rec in recs:
            cw = clean_text(rec.get("siteColorDesc", "")) or clean_text(rec.get("color", "")) or "default"
            first_by_color.setdefault(cw, rec)
        lead_color = clean_text(r0.get("siteColorDesc", "")) or clean_text(r0.get("color", "")) or "default"

        parent = Row(role="product", style=style, sku=style, cells={})
        style_rows = [parent]

        # ---- variants ----------------------------------------------------------------
        for rec, vname in zip(recs, variant_names):
            sku = clean_text(rec.get("Sku", ""))
            v = Row(role="variant", style=style, sku=sku, cells={})
            v.cells["sku"] = Cell(value=sku, source="feed:Sku")
            v.cells["group_skus.0"] = Cell(value=style, source="derived:parent-style")
            v.cells["group"] = Cell(value="variant", source="derived:role")
            v.cells["name"] = Cell(value=vname, source="feed:Style Color Name Size")
            v.cells["fields.macys_variant_group_code"] = Cell(value=style, source="feed:Style #")
            v.cells["upc"] = Cell(value=clean_text(rec.get("Product.UPC", "")), source="feed:Product.UPC")
            v.cells["fields.brand"] = Cell(value=brand, source="feed:Product.Brand Name")

            msrp = coerce_number(rec.get("msrp", ""))
            price_cell = Cell(value=msrp, source="policy:price_from_msrp",
                              rationale="price := msrp (R20, clearance context)")
            msrp_cell = Cell(value=msrp, source="feed:msrp")
            v.cells["pricing_item.price.amount"] = price_cell
            v.cells["pricing_item.msrp.amount"] = msrp_cell
            if not msrp:
                exc.flag(price_cell, "ERR_MISSING_PRICE", "style", style, sku, "pricing_item.price.amount")
                exc.flag(msrp_cell, "ERR_MISSING_PRICE", "style", style, sku, "pricing_item.msrp.amount")

            # size (R6): 7-entry canon pins the joined-word family
            raw_size = clean_text(rec.get("Product.NRF Size Code", ""))
            size_cell = Cell(source="derived:size_canon")
            if raw_size in size_canon:
                size_cell.value = size_canon[raw_size]
                size_cell.rationale = f"canon: {raw_size} -> {size_canon[raw_size]}"
            else:
                exc.flag(size_cell, "ERR_UNMAPPED_SIZE", "value", raw_size, sku, "fields.nrf_size_code",
                         candidates=difflib.get_close_matches(raw_size, pack.vocab("NRF Size Code"), n=5, cutoff=0.4))
            v.cells["fields.nrf_size_code"] = size_cell

            # color (R5/R8): witnesses = color field + siteColorDesc (+ its tokens)
            c_field = clean_text(rec.get("color", ""))
            c_site = clean_text(rec.get("siteColorDesc", ""))
            witnesses = []
            for w in [c_field, c_site] + c_site.replace("/", " ").split():
                w = color_map.get(w, w)
                if w and w not in witnesses:
                    witnesses.append(w)
            color_cell = Cell(source="derived:color_witnesses")
            value, conf, err = corroborate(witnesses, color_vocab)
            if value:
                color_cell.value, color_cell.confidence = value, conf
                color_cell.rationale = f"witnesses {witnesses} -> {value}"
            elif err == "ERR_SOURCE_CONFLICT":
                exc.flag(color_cell, "ERR_SOURCE_CONFLICT", "value", c_site or c_field, sku,
                         "fields.nrf_color_code", candidates=[w for w in witnesses if w in color_vocab])
            else:
                vision, _vc, _vr, _vs = cache.call("color_vision", f"{style}:{c_site or c_field}")
                cands = ranked_color_candidates(c_site or c_field, color_vocab, vision or [])
                exc.flag(color_cell, "ERR_UNMAPPED_COLOR", "value", c_site or c_field, sku,
                         "fields.nrf_color_code", candidates=cands)
            v.cells["fields.nrf_color_code"] = color_cell

            # dims (R12): one brand_category batch decision, never 52 per-row questions
            dims = [coerce_number(rec.get(f, "")) for f in FEED_DIMS]
            complete = all(dims)
            for field, dim in zip(DIM_FIELDS, dims):
                cell = Cell(value=dim if complete else dim, source="feed:shipping")
                if not dim:
                    exc.flag(cell, "ERR_MISSING_DIMS", "brand_category", category, sku, field,
                             candidates=[cfg.get("dims_default_display", "confirm category default")])
                v.cells[field] = cell

            style_rows.append(v)

        # ---- style-level cells written onto parent + variants ------------------------
        for row in style_rows:
            is_parent = row.role == "product"
            sku = row.sku

            desc_cell = Cell(source=desc_src, confidence=desc_conf, rationale=desc_rat)
            if desc_value is None:
                exc.flag(desc_cell, "NEEDS_LIVE_CALL", "style", f"{style}:describe", sku, "fields.description")
                if f"{style}:describe" not in needs_live:
                    needs_live.append(f"{style}:describe")
            elif desc_ok:
                desc_cell.value = desc_out
            else:
                exc.flag(desc_cell, desc_reason, "style", style, sku,
                         "fields.description", suggestion=prose_clean(desc_value))
            row.cells["fields.description"] = desc_cell

            b1 = Cell(source="feed:fnb")
            if pool:
                b1.value = pool[0]
            else:
                exc.flag(b1, "ERR_MISSING_BULLET", "style", style, sku, "fields.bullet_1")
            row.cells["fields.bullet_1"] = b1
            row.cells["fields.bullet_5"] = Cell(value=pool[1] if len(pool) > 1 else "", source="feed:fnb")

            b2 = Cell(source="derived:fit", confidence=fit_conf)
            if fit_value and fit_conf >= threshold:
                b2.value = fit_value
                b2.rationale = "fit phrase witnessed in source copy"
            else:
                _fd = cfg.get("fit_default", "")
                fit_cands = [_fd] + [f for f in fit_vocab if f != _fd] if _fd in fit_vocab else list(fit_vocab)
                exc.flag(b2, "ERR_LOW_CONFIDENCE_FIT", "brand_category", category, sku,
                         "fields.bullet_2", candidates=fit_cands, suggestion=_fd)
            row.cells["fields.bullet_2"] = b2

            b3 = Cell(source="derived:length")
            length_cands = [str(n) for n in cfg.get("length_candidates_inches", [])]
            name_low = (pname + " " + desc_source).lower()
            hint = next((v for kw, v in cfg.get("length_hints", {}).items() if kw in name_low), None)
            default = hint or str(cfg.get("length_default", ""))   # style hint, else the category norm
            if default:                                # the confirm-once default is ordered first; human confirms
                length_cands = [default] + [c for c in length_cands if c != default]
            exc.flag(b3, "ERR_LENGTH_UNKNOWN", "style", style, sku, "fields.bullet_3",
                     candidates=length_cands)
            row.cells["fields.bullet_3"] = b3

            row.cells["fields.bullet_4"] = Cell(value=bullet_4, source="derived:neckline" if bullet_4 else "")

            mat = Cell(source=f"derived:material_keyword:{mat_kw}" if material else "derived:material",
                       confidence=0.9 if material else 0.0)
            if material:
                mat.value = material
                mat.rationale = f"keyword {mat_kw!r} in source copy"
            else:
                exc.flag(mat, "ERR_LOW_CONFIDENCE_ATTR", "style", style, sku, "fields.material",
                         candidates=cfg.get("material_candidates", []))
            row.cells["fields.material"] = mat

            for field, key in [("fields.macys_warranty", "macys_warranty"),
                               ("fields.macys_legal_warnings", "macys_legal_warnings"),
                               ("fields.country_of_origin", "country_of_origin"),
                               ("fields.tax_code_men", "tax_code_men"),
                               ("fields.care_instruction", "care_instruction")]:
                row.cells[field] = Cell(value=cfg["defaults"][key], source=f"default:{key}",
                                        rationale="category default (worked-example guidance); compliance sign-off applies")

            charts = cfg.get("size_chart_images", {})
            chart = charts.get(brand, charts.get("default", ""))
            row.cells["fields.size_chart_image"] = Cell(value=chart, source="config:size_chart_images")

            # images: sourced from THIS row's colorway (parent uses the lead colorway),
            # qualified per colorway so a Cream variant never ships the Black photo.
            src = rec_by_sku.get(sku, r0)
            colorway = clean_text(src.get("siteColorDesc", "")) or clean_text(src.get("color", "")) or lead_color
            img_rec = first_by_color.get(colorway, r0)
            own = [clean_text(img_rec.get("images.default.main.url", ""))] + \
                  [clean_text(img_rec.get(f, "")) for f in ALT_IMAGE_FIELDS]
            own = [u for u in own if u]
            verdict, img_conf, img_rat, img_src = qualify_images(cache, f"{style}:{colorway}", own)
            main_cell = Cell(source=img_src, confidence=img_conf, rationale=img_rat)
            alts = []
            if verdict is not None and img_conf >= threshold and verdict.get("lead"):
                drops = verdict.get("drop", [])
                main_cell.value = verdict["lead"]
                alts = [u for u in own if u != verdict["lead"] and u not in drops]
            elif verdict is not None and img_conf >= threshold:
                exc.flag(main_cell, "ERR_NO_QUALIFYING_IMAGE", "style", style, sku, "images.default.main.url")
            else:
                main_cell.value = own[0] if own else ""
                alts = own[1:]
                miss = f"{style}:{colorway}:image_one"
                exc.flag(main_cell, "NEEDS_LIVE_CALL", "style", miss, sku, "images.default.main.url")
                if miss not in needs_live:
                    needs_live.append(miss)
            row.cells["images.default.main.url"] = main_cell
            row.cells["images.default.swatch.url"] = Cell(value="", source="pack:leave-blank")
            for i, field in enumerate(ALT_IMAGE_FIELDS):
                row.cells[field] = Cell(value=alts[i] if i < len(alts) else "", source="feed:images")

        # parent role: sku/name/group + variant-level fields blank by exemption (R2/R4)
        parent.cells["sku"] = Cell(value=style, source="feed:Style #")
        parent.cells["group"] = Cell(value="product", source="derived:role")
        parent.cells["name"] = Cell(value=pname, source="derived:parent-name")
        for f in ["group_skus.0", "pricing_item.price.amount", "pricing_item.msrp.amount",
                  "fields.macys_variant_group_code", "upc", "fields.macys_warranty",
                  "fields.macys_legal_warnings", "fields.country_of_origin",
                  "fields.nrf_size_code", "fields.nrf_color_code"] + DIM_FIELDS:
            parent.cells[f] = Cell(value="", source="role:parent-exempt")
        parent.cells["fields.brand"] = Cell(value=brand, source="feed:Product.Brand Name")

        rows.extend(style_rows)

    return rows, exc.decisions(), needs_live
