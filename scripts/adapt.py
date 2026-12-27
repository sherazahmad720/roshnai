"""Adapt the vendored sources: Noto Nastaliq Urdu for Roshnai, Alexandria for Roshnai Jadeed.

Both get Inter for English and numbers.

Works on the source masters, not the finished font, so size, Inter's outlines and its
kerning all interpolate along the weight axis like everything else.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

import uharfbuzz as hb
from fontTools.designspaceLib import DesignSpaceDocument, InstanceDescriptor
from fontTools.otlLib.builder import buildStatTable
from fontTools.subset import Options, Subsetter
from fontTools.pens.recordingPen import DecomposingRecordingPointPen
from fontTools.pens.transformPen import TransformPointPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, flagOverlapSimple
from fontTools.varLib import instancer
from ufo2ft import compileVariableTTF
from ufoLib2 import Font

from soften import DOTS, ZEROS, diamonds, soften
from stroke import LINE, K, Pen, draw, stroke

INTER = Path(__file__).resolve().parents[1] / "sources" / "vendor" / "inter" / "InterVariable.ttf"

# ASCII always comes from Inter. Beyond it, Noto's own punctuation wins where it exists.
ASCII = range(0x20, 0x7F)
EXTRA = [*range(0xA0, 0x100), 0x2010, 0x2011, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2039, 0x203A, 0x20A8, 0x20AC, 0x20B9, 0x2022, 0x2122, 0x2190, 0x2192, 0x2713, 0x2032, 0x2033, 0x2044, 0x2212]
# Text typed on an Arabic keyboard should still look like Urdu.
URDU_ALIASES = {0x0643: 0x06A9, 0x064A: 0x06CC, 0x0647: 0x06C1, **{0x0660 + i: 0x06F0 + i for i in range(10)}}


def _inter_at(wght: float) -> TTFont:
    return instancer.instantiateVariableFont(TTFont(INTER), {"opsz": 14, "wght": wght})


def _kerning(font: TTFont, wght: float, scale: float, names: dict[int, str]) -> dict[tuple[int, int], int]:
    """Read Inter's kerning by shaping every pair of ASCII characters."""
    f = hb.Font(hb.Face(hb.Blob.from_file_path(str(INTER))))
    f.set_variations({"opsz": 14, "wght": wght})
    out = {}
    chars = [c for c in ASCII if c in names and c != 0x20 and not 0x30 <= c <= 0x39]
    for a in chars:
        for b in chars:
            buf = hb.Buffer()
            buf.add_codepoints([a, b])
            buf.guess_segment_properties()
            hb.shape(f, buf, {"calt": False, "liga": False, "ccmp": False})
            if len(buf.glyph_infos) != 2:
                continue
            k = buf.glyph_positions[0].x_advance - f.get_glyph_h_advance(buf.glyph_infos[0].codepoint)
            out[a, b] = round(k * scale)
    return out


def _add_inter(ufos: list[Font], weights: list[float], cfg: dict, replace: bool = False) -> None:
    """replace=False redraws existing ASCII glyphs in place, so rules that mention them still
    work, and leaves other punctuation alone. replace=True retires all of the base font's Latin."""
    upm = cfg["size"]["units_per_em"]
    scale = upm / 2048 * cfg["size"]["latin_scale"]
    if replace:
        for ufo in ufos:
            for g in ufo:
                g.unicodes = [u for u in g.unicodes if u not in ASCII and u not in EXTRA and not 0x100 <= u < 0x300 and not 0x1E00 <= u < 0x2000]
    base = {u: g.name for g in ufos[0] for u in g.unicodes}
    wanted = [*ASCII, *[c for c in EXTRA if c not in base]]
    names: dict[int, str] = {}
    kerns = []
    for ufo, wght in zip(ufos, weights):
        inter = _inter_at(wght)
        cmap, glyphs = inter.getBestCmap(), inter.getGlyphSet()
        for u in wanted:
            if u not in cmap:
                continue
            # Tabular digits: amounts and codes line up, and do not jitter as they change.
            src = f"{cmap[u]}.tf" if 0x30 <= u <= 0x39 and f"{cmap[u]}.tf" in glyphs else cmap[u]
            name = names.setdefault(u, base.get(u) or f"inter.{cmap[u]}")
            if name not in ufo:
                ufo.newGlyph(name).unicodes = [u]
                ufo.lib["public.glyphOrder"].append(name)
            g = ufo[name]
            g.clearContours(), g.clearComponents(), g.clearAnchors()
            rec = DecomposingRecordingPointPen(glyphs)
            glyphs[src].drawPoints(rec)
            rec.replay(TransformPointPen(g.getPointPen(), (scale, 0, 0, scale, 0, 0)))
            g.width = round(glyphs[src].width * scale)
            ufo.lib.setdefault("public.openTypeCategories", {}).setdefault(name, "base")
            skip = ufo.lib.get("public.skipExportGlyphs", [])
            if name in skip:
                skip.remove(name)
        # Noto's source runs outline filters (such as erasing open corners) made for its own
        # drawings; on Inter they would change one master and not the other.
        for flt in ufo.lib.get("com.github.googlei18n.ufo2ft.filters", []):
            flt["exclude"] = [*flt.get("exclude", []), *names.values()]
        kerns.append(_kerning(inter, wght, scale, names))
    # Letters that kern identically in every master share a group: small table, same result.
    chars = sorted({a for a, _ in kerns[0]})
    row, col = defaultdict(list), defaultdict(list)
    for c in chars:
        row[tuple(k.get((c, b), 0) for k in kerns for b in chars)].append(c)
        col[tuple(k.get((a, c), 0) for k in kerns for a in chars)].append(c)
    for ufo, k in zip(ufos, kerns):
        for side, table in ((1, row), (2, col)):
            for cs in table.values():
                ufo.groups[f"public.kern{side}.inter{cs[0]:X}"] = [names[c] for c in cs]
        for ls in row.values():
            for rs in col.values():
                if any(q.get((ls[0], rs[0]), 0) for q in kerns):
                    ufo.kerning[f"public.kern1.inter{ls[0]:X}", f"public.kern2.inter{rs[0]:X}"] = k.get((ls[0], rs[0]), 0)


def _tabular_urdu_digits(ufos: list[Font], fixed: int | None = None) -> None:
    """Give all ten Urdu digits one width, so amounts line up and do not jitter."""
    for ufo in ufos:
        digits = [g for g in ufo if any(0x06F0 <= u <= 0x06F9 for u in g.unicodes)]
        # Just wide enough for the widest digit, or a pair like ۱۲ falls apart.
        boxes = {g.name: g.getBounds(ufo) for g in digits}
        width = fixed or round(max(b.xMax - b.xMin for b in boxes.values()) + 56)
        for g in digits:
            b = boxes[g.name]
            dx = round((width - g.width) / 2 if fixed else (width - b.xMax - b.xMin) / 2)
            g.move((dx, 0))
            g.width = width


def _even_word_gaps(ufo: Font) -> None:
    """Noto widens kaf and gaf when they start a piece of text, to protect the long stroke.

    Android lays text out one word at a time, so there every such word gets the extra
    space and lines look full of holes. Drop it.
    """
    text = ufo.features.text
    start, end = text.index("lookup KafMarginKerning {"), text.index("} KafMarginKerning;")
    ufo.features.text = text[:start] + re.sub(r"' \d+;", "' 0;", text[start:end]) + text[end:]


def _info(ufo: Font, cfg: dict, style: dict) -> None:
    n, m, i = cfg["names"], cfg["metrics"], ufo.info
    major, minor = n["version"].split(".")
    i.familyName, i.styleName = style["family"], "Regular"
    i.styleMapFamilyName, i.styleMapStyleName = style["family"], "regular"
    i.postscriptFontName, i.postscriptFullName = f"{style['file_stem']}-Regular", f"{style['family']} Regular"
    i.versionMajor, i.versionMinor = int(major), int(minor)
    i.copyright, i.trademark = n["copyright"], None
    i.openTypeNameDesigner, i.openTypeNameLicense, i.openTypeNameLicenseURL = n["designer"], n["license"], n["license_url"]
    i.openTypeNameManufacturer = i.openTypeNameDesignerURL = None
    i.openTypeNameManufacturerURL = n["project_url"]
    i.openTypeHeadCreated = f"{n['build_date']:%Y/%m/%d} 00:00:00"
    i.openTypeNameDescription = i.openTypeNameVersion = i.openTypeNameUniqueID = None
    i.openTypeNameRecords = []
    i.openTypeOS2VendorID, i.openTypeOS2Type = n["vendor_id"], []
    i.openTypeOS2Selection = [7]  # USE_TYPO_METRICS
    i.openTypeOS2WeightClass = 400
    i.openTypeOS2Panose = None
    em = cfg["size"]["units_per_em"]
    i.unitsPerEm = em
    i.ascender, i.descender = m["ascender"], m["descender"]
    i.openTypeHheaAscender = i.openTypeOS2TypoAscender = m["ascender"]
    i.openTypeHheaDescender = i.openTypeOS2TypoDescender = m["descender"]
    i.openTypeHheaLineGap = i.openTypeOS2TypoLineGap = 0
    i.openTypeOS2WinAscent, i.openTypeOS2WinDescent = m["win_ascent"], m["win_descent"]
    k = em / 2048 * cfg["size"]["latin_scale"]
    i.capHeight, i.xHeight = round(1490 * k), round(1118 * k)


def _alias_arabic(font: TTFont) -> None:
    for t in font["cmap"].tables:
        if t.isUnicode():
            for alias, real in URDU_ALIASES.items():
                if real in t.cmap:
                    t.cmap[alias] = t.cmap[real]


def _finish(vf: TTFont, cfg: dict) -> None:
    from fontTools.ttLib.tables._f_v_a_r import NamedInstance
    others = {ax.axisTag: ax.defaultValue for ax in vf["fvar"].axes if ax.axisTag != "wght"}
    vf["fvar"].instances = []
    values = []
    for name, x in cfg["instances"].items():
        inst = NamedInstance()
        inst.subfamilyNameID = vf["name"].addMultilingualName({"en": name}, ttFont=vf)
        inst.coordinates = {"wght": x, **others}
        vf["fvar"].instances.append(inst)
        values.append({"name": name, "value": x, **({"flags": 2, "linkedValue": 700} if name == "Regular" else {})})
    axes = [{"tag": "wght", "name": "Weight", "ordering": 0, "values": values}]
    if others:
        axes += [{"tag": "KSHD", "name": "Kashida", "ordering": 1, "values": [{"name": "Normal", "value": 0, "flags": 2}, {"name": "Stretched", "value": 100}]},
                 {"tag": "slnt", "name": "Slant", "ordering": 2, "values": [{"name": "Upright", "value": 0, "flags": 2}, {"name": "Slanted", "value": -12}]}]
    buildStatTable(vf, axes, elidedFallbackName=2)
    glyf = vf["glyf"]
    for n in vf.getGlyphOrder():  # overlapping strokes: stop CoreText from cutting holes
        g = glyf[n]
        if g.isComposite():
            g.components[0].flags |= OVERLAP_COMPOUND
        elif g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
    gasp = newTable("gasp")
    gasp.version, gasp.gaspRange = 1, {0xFFFF: 0x000F}
    vf["gasp"] = gasp
    vf["head"].flags |= 1 << 3


def rename(font: TTFont, style: dict, cut: str, bold: bool) -> None:
    """Name a static Regular or Bold as its own family."""
    names = {1: style["family"], 2: cut, 3: f"{style['file_stem']}-{cut}", 4: f"{style['family']} {cut}", 6: f"{style['file_stem']}-{cut}"}
    table = font["name"]
    for i in (16, 17, 25):
        table.removeNames(nameID=i)
    for i, text in names.items():
        table.removeNames(nameID=i)
        table.setName(text, i, 3, 1, 0x409)
    if "STAT" in font:
        del font["STAT"]
    font["OS/2"].usWeightClass = 700 if bold else 400
    font["OS/2"].fsSelection = (1 << 7) | ((1 << 5) if bold else (1 << 6))
    font["head"].macStyle = int(bold)


def compile_app(designspace: Path, cfg: dict, style: dict) -> TTFont:
    ds = DesignSpaceDocument.fromfile(designspace)
    ufos = [Font.open(s.path) for s in ds.sources]
    lo, hi = cfg["weight"]["minimum"], cfg["weight"]["maximum"]
    s = cfg["weight"]["strengthen"]
    # Noto's light master sits below the new Regular, so give it a lighter Inter to match.
    _add_inter(ufos, [lo - (hi - lo) * s / (1 - s), hi], cfg)
    _tabular_urdu_digits(ufos, 590)
    for src, ufo in zip(ds.sources, ufos):
        _even_word_gaps(ufo)
        _info(ufo, cfg, style)
        src.font = ufo
    ds.instances = [InstanceDescriptor(name="Regular", styleName="Regular", location={"Weight": ds.sources[0].location["Weight"]})]
    vf = compileVariableTTF(ds, useProductionNames=False, flattenComponents=True, optimizeGvar=True)
    start = 400 + 300 * s
    vf = instancer.instantiateVariableFont(vf, {"wght": (start, start, 700)})
    axis = vf["fvar"].axes[0]
    axis.minValue, axis.defaultValue, axis.maxValue = lo, lo, hi
    if "avar" in vf:
        del vf["avar"]
    _finish(vf, cfg)
    _alias_arabic(vf)
    return vf


# --- Roshnai Jadeed -----------------------------------------------------------------------
def _urdu_numbers(ufo: Font) -> None:
    """Alexandria hides the Urdu shapes behind a language tag most apps never send."""
    for code, name in {0x06F4: "four-persian.urdu", 0x06F6: "six-ar", 0x06F7: "seven-persian.urdu"}.items():
        for g in ufo:
            if code in g.unicodes:
                g.unicodes = [u for u in g.unicodes if u != code]
        ufo[name].unicodes = [*ufo[name].unicodes, code]


def _band(ufo: Font) -> float:
    """Thickness of the stroke that joins letters: the natural weight for new parts."""
    ys = [p.y for c in ufo["connection_r"] for p in c]
    return max(ys) - min(ys)


def _urdu_full_stop(ufo: Font) -> None:
    """Urdu ends a sentence with a short dash on the baseline, not a dot."""
    g, t = ufo["fullstop-ar"], _band(ufo)
    g.clearComponents(), g.clearContours(), g.clearAnchors()
    pen, x0, x1 = g.getPen(), 95, 335 + t * 0.95  # longer when bolder, so it never becomes a dot
    for i, p in enumerate(((x0, 0), (x1, 0), (x1, t), (x0, t))):
        (pen.lineTo if i else pen.moveTo)(p)
    pen.closePath()
    g.width = round(x1 + 85)


def _choti_he_hook(ufo: Font, least: float = 0) -> None:
    """Replace the shrunken comma under initial choti he with a proper hanging hook."""
    g, t = ufo["hehgoal-ar.init"], _band(ufo)
    g.components = [c for c in g.components if c.baseGlyph != "comma-ar"]
    w = max(t * (0.96 - 0.0026 * t), t * least)  # thinner than the letter in heavy weights, to stay open
    top, x = -58, 112 - t * 0.22
    floor = top - 178 - t * 0.42
    path = [K(x + 14, top, 258), K(x - 14, (top + floor) / 2 + 12, 270), K(x + 42 + w * .2, floor + w / 2, 0),
            K(x + 98 + w * .55, floor + 62 + w * .35, 72)]
    draw(stroke(path, Pen(w, w), cap0="h"), g.getPen())
    for a in g.anchors:
        if a.name == "bottom":
            a.y = round(floor - 20)


def _untwist_gaf(ufo: Font) -> None:
    """Alexandria's Black master starts gaf's upper bar at a different corner than the others,
    which crumples the bar in every weight between Regular and Black. Start at the lower left."""
    pts = ufo["gaf-ar.init"].contours[0].points
    first = min(range(len(pts)), key=lambda i: (pts[i].x, pts[i].y))
    pts[:] = pts[first:] + pts[:first]


# Arabic blocks, spaces and invisible controls, the dotted circle
SCRIPT = [(0x0, 0x0), (0xD, 0xD), (0x0600, 0x08FF), (0x2000, 0x200F), (0x2028, 0x202F), (0x2060, 0x2069), (0x25CC, 0x25CC), (0xFB50, 0xFEFF)]
KEEP = ["ccmp", "locl", "init", "medi", "fina", "rlig", "liga", "rvrn", "curs", "kern", "mark", "mkmk"]


def compile_jadeed(designspace: Path, cfg: dict, style: dict) -> TTFont:
    cfg = {**cfg, **{k: style[k] for k in ("size", "metrics", "instances")},
           "names": {**cfg["names"], "designer": style["designer"], "copyright": style["copyright"]}}
    ds = DesignSpaceDocument.fromfile(designspace)
    ufos = [Font.open(s.path) for s in ds.sources]
    _add_inter(ufos, style["inter_weights"], cfg, replace=True)
    for src, ufo in zip(ds.sources, ufos):
        _untwist_gaf(ufo), _urdu_numbers(ufo), _urdu_full_stop(ufo), _choti_he_hook(ufo), _info(ufo, cfg, style)
        src.font = ufo
    _tabular_urdu_digits(ufos)
    diamonds(ufos)
    urdu = {n for n, u in ((g.name, g.unicodes) for g in ufos[0]) if "-ar" in n or "farsi" in n or "persian" in n or n.startswith("inter.")}
    soften(ufos, sorted(n for n in urdu if n not in DOTS | ZEROS and len(ufos[0][n])), style["corner"], reference=1)
    ds.instances = []
    vf = compileVariableTTF(ds, useProductionNames=False, flattenComponents=True, optimizeGvar=True)
    variations = getattr(vf["GSUB"].table, "FeatureVariations", None)
    for rec in variations.FeatureVariationRecord if variations else ():
        for sub in rec.FeatureTableSubstitution.SubstitutionRecord:
            sub.Feature.FeatureParams = None  # the subsetter expects the field to exist
    opts = Options(layout_features=KEEP, name_IDs=["*"], notdef_outline=True, glyph_names=True, legacy_kern=False)
    cut = Subsetter(opts)  # drop Alexandria's own Latin, which nothing can reach any more
    cut.populate(unicodes=[u for u, n in vf.getBestCmap().items() if n.startswith("inter.") or any(a <= u <= b for a, b in SCRIPT)])
    cut.subset(vf)
    _finish(vf, cfg)
    _alias_arabic(vf)
    return vf
