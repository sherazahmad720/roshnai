"""Tiny stroke engine: skeleton path + elliptical pen -> closed outlines.

Skeletons are lists of knots joined by Hobby splines (the METAFONT curve), or by
straight lines where a "--" sits between two knots. The number and type of output
points depends only on the skeleton, never on the pen, so every master produced
from the same skeleton is guaranteed to be interpolation-compatible.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, hypot, pi, radians, sin, sqrt, tan

LINE = "--"


@dataclass
class K:
    """Knot. d = tangent direction in degrees (None = let the spline decide)."""

    x: float
    y: float
    d: float | None = None
    w: float = 1.0  # local pen-width factor, for tapers


@dataclass
class Pen:
    """An elliptical nib: `a` = long axis, `c` = short axis, `phi` = angle of the edge.

    phi = 90 is an upright pen (a = horizontal strokes, c = stems), used for the Latin.
    phi near 60 is a reed cut for Nastaliq: thick going down-right, thin going up-right.
    """

    a: float
    c: float
    phi: float = 90.0

    def support(self, angle: float) -> tuple[float, float]:
        """Vector from the centre line to the left edge for a stroke heading `angle`."""
        n = (-sin(angle), cos(angle))
        f = radians(self.phi)
        u, v = (cos(f), sin(f)), (-sin(f), cos(f))
        nu, nv = n[0] * u[0] + n[1] * u[1], n[0] * v[0] + n[1] * v[1]
        A, C = (self.a / 2) ** 2 * nu, (self.c / 2) ** 2 * nv
        d = sqrt(A * nu + C * nv)
        return (A * u[0] + C * v[0]) / d, (A * u[1] + C * v[1]) / d

    def at(self, angle: float) -> float:
        """Stroke thickness measured across a stroke heading `angle`."""
        s = self.support(angle)
        return 2 * (-sin(angle) * s[0] + cos(angle) * s[1])


def _wrap(a: float) -> float:
    return (a + pi) % (2 * pi) - pi


def _solve(m: list[list[float]], r: list[float]) -> list[float]:
    n = len(r)
    m = [row[:] + [r[i]] for i, row in enumerate(m)]
    for i in range(n):
        piv = max(range(i, n), key=lambda j: abs(m[j][i]))
        m[i], m[piv] = m[piv], m[i]
        for j in range(i + 1, n):
            f = m[j][i] / m[i][i]
            for c in range(i, n + 1):
                m[j][c] -= f * m[i][c]
    out = [0.0] * n
    for i in reversed(range(n)):
        out[i] = (m[i][n] - sum(m[i][c] * out[c] for c in range(i + 1, n))) / m[i][i]
    return out


def _rho(a: float, b: float) -> float:
    s5 = sqrt(5)
    num = 2 + sqrt(2) * (sin(a) - sin(b) / 16) * (sin(b) - sin(a) / 16) * (cos(a) - cos(b))
    return num / (3 * (1 + (s5 - 1) / 2 * cos(a) + (3 - s5) / 2 * cos(b)))


def _hobby(pts: list[tuple[float, float]], d0: float | None, d1: float | None):
    """Cubic segments through pts; d0/d1 are end tangents in radians or None."""
    n = len(pts) - 1
    ch = [atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]) for i in range(n)]
    ln = [hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(n)]
    psi = [0.0] + [_wrap(ch[i] - ch[i - 1]) for i in range(1, n)] + [0.0]
    m = [[0.0] * (n + 1) for _ in range(n + 1)]
    r = [0.0] * (n + 1)
    m[0][0] = 1
    if d0 is None:
        m[0][1], r[0] = 1, -psi[1]
        if n == 1 and d1 is None:
            m[0][1], r[0] = 0, 0
    else:
        r[0] = _wrap(d0 - ch[0])
    for k in range(1, n):
        a, b = 1 / ln[k - 1], 1 / ln[k]
        m[k][k - 1], m[k][k], m[k][k + 1] = a, 2 * a + 2 * b, b
        r[k] = -2 * psi[k] * a - psi[k + 1] * b
    m[n][n] = 1
    if d1 is None:
        m[n][n - 1] = 1
    else:
        r[n] = _wrap(d1 - ch[n - 1])
    th = _solve(m, r)
    out = []
    for k in range(n):
        t, f = th[k], -psi[k + 1] - th[k + 1]
        a0, a1 = ch[k] + t, ch[k] - f
        l0, l1 = ln[k] * _rho(t, f), ln[k] * _rho(f, t)
        p0, p1 = pts[k], pts[k + 1]
        out.append((
            p0,
            (p0[0] + l0 * cos(a0), p0[1] + l0 * sin(a0)),
            (p1[0] - l1 * cos(a1), p1[1] - l1 * sin(a1)),
            p1,
        ))
    return out


def _segments(path: list, closed: bool):
    """-> [(kind, cubic, w0, w1)]"""
    knots: list[K] = []
    line_after: set[int] = set()
    for it in path:
        if it == LINE:
            line_after.add(len(knots) - 1)
        else:
            knots.append(it)
    if closed:
        assert knots[0].d is not None, "closed skeletons need a direction on knot 0"
        knots.append(knots[0])
    n = len(knots)
    ang = lambda a, b: atan2(b.y - a.y, b.x - a.x)
    segs = []
    i = 0
    while i < n - 1:
        if i in line_after:
            a, b = knots[i], knots[i + 1]
            lerp = lambda t: (a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)
            segs.append(("line", (lerp(0), lerp(1 / 3), lerp(2 / 3), lerp(1)), a.w, b.w))
            i += 1
            continue
        j = i + 1
        while j < n - 1 and knots[j].d is None and j not in line_after:
            j += 1
        d0 = radians(knots[i].d) if knots[i].d is not None else (
            ang(knots[i - 1], knots[i]) if i - 1 in line_after else None)
        d1 = radians(knots[j].d) if knots[j].d is not None else (
            ang(knots[j], knots[j + 1]) if j in line_after else None)
        for k, c in enumerate(_hobby([(q.x, q.y) for q in knots[i:j + 1]], d0, d1)):
            w0, w1 = knots[i + k].w, knots[i + k + 1].w
            segs.append(("curve", c, w0, w1))
        i = j
    return segs


def _tan(c, end: bool) -> float:
    a, b = (c[2], c[3]) if end else (c[0], c[1])
    if hypot(b[0] - a[0], b[1] - a[1]) < 1e-6:
        a, b = c[0], c[3]
    return atan2(b[1] - a[1], b[0] - a[0])


def _cap(spec, ang: float) -> float:
    """Cap spec -> shear. None: perpendicular, "h"/"v": cut flat, number: raw shear."""
    if spec is None:
        return 0.0
    if spec == "h":
        return -1 / tan(ang)
    if spec == "v":
        return tan(ang)
    return float(spec)


def _bez(c, t):
    m = 1 - t
    q = lambda i: m**3 * c[0][i] + 3 * m * m * t * c[1][i] + 3 * m * t * t * c[2][i] + t**3 * c[3][i]
    d = lambda i: 3 * (m * m * (c[1][i] - c[0][i]) + 2 * m * t * (c[2][i] - c[1][i]) + t * t * (c[3][i] - c[2][i]))
    return (q(0), q(1)), (d(0), d(1))


def _width_slopes(segs, closed):
    """dw/ds at every knot, so tapers swell and thin without a visible hinge."""
    L = [sum(hypot(*_bez(c, (i + .5) / 8)[1]) / 8 for i in range(8)) for _, c, *_ in segs]
    g = [(w1 - w0) / max(l, 1e-6) for (_, _, w0, w1), l in zip(segs, L)]
    n, out = len(segs), []
    for i in range(n + 1):
        a = g[i - 1] if i else (g[-1] if closed else None)
        b = g[i] if i < n else (g[0] if closed else None)
        out.append(b if a is None else a if b is None else 0.0 if a * b <= 0 else 2 * a * b / (a + b))
    return out, L


def _explicit_turns(path):
    """Per knot: does it carry its own direction? Next to a line, that can make a corner."""
    return [k.d is not None for k in path if k != LINE] + [True]


def stroke(path: list, pen: Pen, closed=False, cap0=None, cap1=None, parts=3) -> list[list]:
    """-> contours; a contour is [(x, y), seg, seg...], seg = ("line", p) | ("curve", a, b, p)

    Each spline piece is cut into `parts` and offset by the nib. A cap of None leaves the
    nib's own slanted cut; "h" / "v" cut flat; a number shears.
    """
    segs = _segments(path, closed)
    slopes, lens = _width_slopes(segs, closed)
    # A corner is a skeleton property (never a pen property), which keeps masters compatible.
    turns = _explicit_turns(path)
    sides, corners = [], set()
    for sign in (1, -1):
        pieces = []
        for i, (kind, c, w0, w1) in enumerate(segs):
            Ls = lens[i]
            m0, m1 = slopes[i] * Ls, slopes[i + 1] * Ls

            def width(t):
                return ((2 * t**3 - 3 * t * t + 1) * w0 + (t**3 - 2 * t * t + t) * m0
                        + (3 * t * t - 2 * t**3) * w1 + (t**3 - t * t) * m1)

            def edge(t):
                p, d = _bez(c, t)
                if hypot(*d) < 1e-6:
                    d = (c[3][0] - c[0][0], c[3][1] - c[0][1])
                sx, sy = pen.support(atan2(d[1], d[0]))
                w = width(t) * sign
                return p[0] + sx * w, p[1] + sy * w

            if i and "line" in (kind, segs[i - 1][0]) and (kind == segs[i - 1][0] or turns[i]):
                corners.add(len(pieces))
            straight = kind == "line" and abs(w0 - w1) < 1e-9 and not (m0 or m1)
            n = 1 if kind == "line" else parts
            for q in range(n):
                t0, t1 = q / n, (q + 1) / n
                a, b = edge(t0), edge(t1)
                if straight:
                    pieces.append((a, None, None, b))
                    continue
                e = 1e-4
                da = [(y - x) / e * (t1 - t0) / 3 for x, y in zip(edge(t0), edge(t0 + e))]
                db = [(y - x) / e * (t1 - t0) / 3 for x, y in zip(edge(t1 - e), edge(t1))]
                pieces.append((a, (a[0] + da[0], a[1] + da[1]), (b[0] - db[0], b[1] - db[1]), b))
        sides.append(pieces)
    L, R = sides
    if not closed:
        for end, spec in ((0, cap0), (1, cap1)):
            if spec is None:
                continue
            ang = _tan(segs[-1][1] if end else segs[0][1], bool(end))
            half = pen.at(ang) * (segs[-1][3] if end else segs[0][2]) / 2
            k = _cap(spec, ang) * half
            p = segs[-1][1][3] if end else segs[0][1][0]
            for side, sg in ((L, 1), (R, -1)):  # square the nib cut, then shear it
                q = (p[0] + sg * (-sin(ang) * half + cos(ang) * k), p[1] + sg * (cos(ang) * half + sin(ang) * k))
                i = -1 if end else 0
                a, h1, h2, b = side[i]
                side[i] = (a, h1, h2, q) if end else (q, h1, h2, b)

    fwd = lambda ss: [("line", s[3]) if s[1] is None else ("curve", s[1], s[2], s[3]) for s in ss]
    rev = lambda ss: [("line", s[0]) if s[1] is None else ("curve", s[2], s[1], s[0]) for s in reversed(ss)]
    if closed:
        return [[R[0][0], *_bridge(R, corners, fwd)], [L[-1][3], *_bridge(L, corners, rev, True)]]
    return [[R[0][0], *_bridge(R, corners, fwd), ("line", L[-1][3]), *_bridge(L, corners, rev, True)]]


def _bridge(side, corners, emit, backwards=False):
    """Emit pieces in order, joining the open side of each corner with a short line."""
    out = []
    order = range(len(side) - 1, -1, -1) if backwards else range(len(side))
    for n, i in enumerate(order):
        if n and (i + 1 if backwards else i) in corners:
            out.append(("line", side[i][3] if backwards else side[i][0]))
        out += emit([side[i]])
    return out


def polygon(pts: list[tuple[float, float]]) -> list[list]:
    """Counter-clockwise straight-sided contour."""
    return [[pts[0], *[("line", p) for p in pts[1:]]]]


def draw(contours: list[list], pen, dx: float = 0.0) -> None:
    """Send contours to a segment pen, shifted right by dx."""
    r = lambda p: (round(p[0] + dx), round(p[1]))
    for start, *segs in contours:
        pen.moveTo(r(start))
        for s in segs:
            if s[0] == "line":
                pen.lineTo(r(s[1]))
            else:
                pen.curveTo(*[r(q) for q in s[1:]])
        pen.closePath()
