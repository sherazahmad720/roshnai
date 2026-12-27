"""Roshnai Surkhi: headlines for thumbnails, posters and animated video.

Alexandria's heaviest drawing, pushed further, squeezed narrow and drawn tall, so a few words
fill a small picture. Three axes, all meant to be animated:

  wght  400-900   weight; 900 is the default
  KSHD  0-100     kashida: every joining stroke grows, so a word stretches without breaking.
                  (Letter spacing cannot do this: browsers ignore it for Urdu, and other
                  apps pull the joined letters apart.)
  slnt  -12-0     slant
"""

from __future__ import annotations

import math
from pathlib import Path

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from ufo2ft import compileVariableTTF
from ufoLib2 import Font

import adapt
from soften import diamonds

CUT = 22  # a joining stroke runs flat across the left edge; everything right of this moves


def _points(ufo: Font):
    for g in ufo:
        for c in g:
            yield from c.points


def _push(light: Font, bold: Font, t: float) -> None:
    """Move the bold master beyond itself: t = 1 leaves it, 1.15 is 15% heavier again."""
    f = lambda heavy, thin: thin + (heavy - thin) * t
    for g in bold:
        o = light[g.name]
        for c, d in zip(g, o):
            for p, q in zip(c.points, d.points):
                p.x, p.y = f(p.x, q.x), f(p.y, q.y)
        for c, d in zip(g.components, o.components):
            c.transformation = tuple(f(u, v) for u, v in zip(c.transformation, d.transformation))
        anchors = {a.name: a for a in o.anchors}
        for a in g.anchors:
            if a.name in anchors:
                a.x, a.y = f(a.x, anchors[a.name].x), f(a.y, anchors[a.name].y)
        g.width = f(g.width, o.width)


def _shape(ufo: Font, squeeze: float, tall: float) -> None:
    for p in _points(ufo):
        p.x, p.y = p.x * squeeze, p.y * tall
    for g in ufo:
        for c in g.components:
            m = list(c.transformation)
            c.transformation = (*m[:4], m[4] * squeeze, m[5] * tall)
        for a in g.anchors:
            a.x, a.y = a.x * squeeze, a.y * tall
        g.width = round(g.width * squeeze)
    for pair in list(ufo.kerning):
        ufo.kerning[pair] = round(ufo.kerning[pair] * squeeze)


def _joins_left(name: str) -> bool:
    return name == "connection_l" or ".init" in name or ".medi" in name


def _stretch(ufo: Font, by: float) -> None:
    """Lengthen the joining stroke on the left of every letter that has one."""
    for g in ufo:
        if 0x20 in g.unicodes:  # words move apart a little too, so they stay separate
            g.width += round(by * 0.3)
        if not _joins_left(g.name):
            continue
        for c in g:
            for p in c.points:
                if p.x > CUT:
                    p.x += by
        for c in g.components:
            m = list(c.transformation)
            if not (_joins_left(c.baseGlyph) and m[4] <= CUT):  # those parts stretch by themselves
                c.transformation = (*m[:4], m[4] + by, m[5])
        for a in g.anchors:
            a.x += by
        if g.width:
            g.width += by


def _slant(ufo: Font, degrees: float) -> None:
    k = math.tan(math.radians(degrees))
    for p in _points(ufo):
        p.x += p.y * k
    for g in ufo:
        for c in g.components:
            m = list(c.transformation)
            c.transformation = (*m[:4], m[4] + m[5] * k, m[5])
        for a in g.anchors:
            a.x += a.y * k


def _narrow_latin(ufo: Font, k: float) -> None:
    for g in ufo:
        if g.name.startswith("inter."):
            for c in g:
                for p in c.points:
                    p.x *= k
            g.width = round(g.width * k)


def compile_surkhi(designspace: Path, cfg: dict, style: dict) -> TTFont:
    cfg = {**cfg, **{k: style[k] for k in ("size", "metrics", "instances")},
           "names": {**cfg["names"], "designer": style["designer"], "copyright": style["copyright"]}}
    source = DesignSpaceDocument.fromfile(designspace)

    def drawn() -> tuple[Font, Font]:
        """-> (weight 900, weight 400), before stretch and slant"""
        thin, heavy = (Font.open(source.sources[i].path) for i in (1, 2))
        for u in (thin, heavy):
            adapt._untwist_gaf(u)
        _push(thin, heavy, style["push"])
        for u in (thin, heavy):
            adapt._urdu_numbers(u), adapt._urdu_full_stop(u), adapt._choti_he_hook(u, least=0.5)
            _shape(u, style["squeeze"], style["tall"])
        diamonds([thin, heavy], style["nuqta"])
        adapt._add_inter([heavy, thin], style["inter_weights"], cfg, replace=True)
        for u in (thin, heavy):
            _narrow_latin(u, style["latin_squeeze"])
        return heavy, thin

    heavy, thin = drawn()
    wide, lean = drawn()[0], drawn()[0]
    _stretch(wide, style["kashida"])
    _slant(lean, 12)

    ds = DesignSpaceDocument()
    for tag, name, lo, default, hi in (("wght", "Weight", 400, 900, 900), ("KSHD", "Kashida", 0, 0, 100), ("slnt", "Slant", -12, 0, 0)):
        ds.addAxis(AxisDescriptor(tag=tag, name=name, minimum=lo, default=default, maximum=hi))
    for ufo, at in ((heavy, (900, 0, 0)), (thin, (400, 0, 0)), (wide, (900, 100, 0)), (lean, (900, 0, -12))):
        adapt._info(ufo, cfg, style)
        ufo.info.openTypeOS2WeightClass = at[0]
        ds.addSource(SourceDescriptor(font=ufo, name=str(at), location=dict(zip(("Weight", "Kashida", "Slant"), at)), familyName=style["family"], styleName=str(at)))
    ds.sources[0].copyInfo = True
    vf = compileVariableTTF(ds, useProductionNames=False, flattenComponents=True, optimizeGvar=True)
    cut = Subsetter(Options(layout_features=adapt.KEEP, name_IDs=["*"], notdef_outline=True, glyph_names=True, legacy_kern=False))
    cut.populate(unicodes=[u for u, n in vf.getBestCmap().items() if n.startswith("inter.") or any(a <= u <= b for a, b in adapt.SCRIPT)])
    cut.subset(vf)
    adapt._finish(vf, cfg)
    adapt._alias_arabic(vf)
    return vf
