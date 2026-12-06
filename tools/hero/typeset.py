"""Tiny typesetter used by the profile-asset generators.

* Face     – turns an OpenType font into <path> glyph defs + <use> text runs, so the
             SVGs render identically everywhere (no dependence on installed fonts).
* plot_text – single-stroke (Hershey) lettering as plottable polylines.
"""
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from HersheyFonts import HersheyFonts


def n(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Face:
    def __init__(self, path: str, tag: str):
        self.font = TTFont(path)
        self.tag = tag
        self.gs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]
        self.ids: dict[str, str] = {}
        self.paths: dict[str, str] = {}

    # --- metrics -------------------------------------------------------------
    def adv(self, ch: str) -> int:
        g = self.cmap.get(ord(ch))
        return self.hmtx[g][0] if g else 0

    def width(self, s: str, size: float, tracking: float = 0.0) -> float:
        return sum(self.adv(c) for c in s) * size / self.upm + tracking * max(0, len(s) - 1)

    # --- output --------------------------------------------------------------
    def _id(self, g: str) -> str:
        if g not in self.ids:
            pen = SVGPathPen(self.gs, ntos=lambda v: str(int(round(v))))
            self.gs[g].draw(pen)
            self.ids[g] = f"{self.tag}{len(self.ids)}"
            self.paths[g] = pen.getCommands()
        return self.ids[g]

    def text(self, s: str, x: float, y: float, size: float, fill: str, *,
             tracking: float = 0.0, anchor: str = "start", rot: float = 0.0,
             extra: str = "") -> str:
        k = size / self.upm
        w = self.width(s, size, tracking)
        ax = {"start": 0.0, "middle": -w / 2, "end": -w}[anchor]
        uses, cx = [], 0.0
        for c in s:
            g = self.cmap.get(ord(c))
            if g and c != " ":
                uses.append(f'<use xlink:href="#{self._id(g)}" x="{n(cx)}"/>')
            cx += self.adv(c) + tracking / k
        rotate = f" rotate({n(rot)})" if rot else ""
        return (f'<g transform="translate({n(x)} {n(y)}){rotate} translate({n(ax)} 0) '
                f'scale({k:.5f} {-k:.5f})" fill="{fill}" {extra}>{"".join(uses)}</g>')

    def defs(self) -> str:
        return "".join(f'<path id="{self.ids[g]}" d="{d}"/>' for g, d in self.paths.items())


def plot_text(text: str, x: float, baseline: float, cap_height: float, font: str = "futuram"):
    """Single-stroke lettering. Returns (strokes, width); strokes are lists of (x, y) in SVG coords."""
    hf = HersheyFonts()
    hf.load_default_font(font)
    hf.normalize_rendering(100)
    raw = list(hf.strokes_for_text(text))
    xs = [p[0] for s in raw for p in s]
    k = cap_height / 75.0  # at size 100, caps are 75 units tall and sit on y=25
    minx = min(xs)
    strokes = [[(x + (px - minx) * k, baseline - (py - 25.0) * k) for px, py in s] for s in raw]
    return strokes, (max(xs) - minx) * k


def stroke_len(pts) -> float:
    from math import hypot
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
