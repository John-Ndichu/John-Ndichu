#!/usr/bin/env python3
"""hero.svg – Sheet 1 of the profile drawing set.

Base state of every element is the *finished drawing*. The CSS animations only play
the plotting sequence once (using `backwards` fill), so if animations are blocked or
reduced-motion is on, the static sheet is already complete.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from typeset import Face, plot_text, stroke_len, n  # noqa: E402

import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
_ap = argparse.ArgumentParser(description="Render assets/hero.svg")
_ap.add_argument("--out", default=os.path.join(HERE, "..", "..", "assets", "hero.svg"))
OUT = os.path.abspath(_ap.parse_args().out)

# ---------------------------------------------------------------- content (edit me, then re-run)
CONFIG = {
    # Exactly two lines; the dimension line below carries the role.
    "name_lines": ["John Ndichu", "Kimani"],
    "role": "Fullstack Software Engineer",
    # Up to three short notes under the dimension line.
    "notes": [
        "Nairobi, Kenya",
        "BSc Applied Computer Science, First Class Honours",
        "Kubernetes and Cloud Native Associate (KCNA)",
    ],
    # (big text, small text), or None to leave the stamp off once you are employed.
    "stamp": ("OPEN TO WORK", "Available immediately"),
    # Exactly four, top to bottom. They are numbered 1-4 to match the bill of materials in the README.
    "layers": ["Interface", "Services", "Data", "Platform"],
    # Three cells: (label, value).
    "title_block": [("Drawn by", "J. N. Kimani"), ("Scale", "1:1"), ("Sheet", "1 of 2")],
}

W, H = 1000, 540
CY, INK, PLATE, PLATE2 = "#0b2c5f", "#071d3d", "#12417f", "#1b55a6"
CHALK, DRAFT, RED, GREEN = "#eaf2ff", "#7fb2ff", "#ff5a4f", "#38c986"

med = Face(os.path.join(FONT_DIR, "BarlowSemiCondensed-Medium.ttf"), "m")
semi = Face(os.path.join(FONT_DIR, "BarlowSemiCondensed-SemiBold.ttf"), "s")


# ---------------------------------------------------------------- helpers
def pts_d(pts, close=False):
    d = "M" + " L".join(f"{n(x)} {n(y)}" for x, y in pts)
    return d + (" Z" if close else "")


def pl(d, t=0.0, dur=0.6, stroke=CHALK, sw=1.4, extra=""):
    """A plotted stroke (draws itself)."""
    return (f'<path class="pl" pathLength="1" d="{d}" '
            f'style="--t:{t:.2f}s;--d:{dur:.2f}s;stroke:{stroke};stroke-width:{sw}" {extra}/>')


def dl(d, t=0.0, stroke=DRAFT, sw=1.0, dash="4 3"):
    """A dashed construction line (fades in; no pathLength, so the dash pattern keeps its real size)."""
    return (f'<path class="fd" d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-dasharray="{dash}" style="--t:{t:.2f}s"/>')


def fl(d, fill, t=0.0, extra=""):
    """A filled face that fades in after the outline is drawn."""
    return f'<path class="fl" d="{d}" fill="{fill}" style="--t:{t:.2f}s" {extra}/>'


def fd(inner, t=0.0):
    return f'<g class="fd" style="--t:{t:.2f}s">{inner}</g>'


# ---------------------------------------------------------------- projection
A = math.radians(20)
CA, SA = math.cos(A), math.sin(A)
L, T = 96.0, 12.0  # slab footprint and thickness


class Slab:
    def __init__(self, ox, oy):
        self.ox, self.oy = ox, oy

    def P(self, x, y, z=0.0):
        return (self.ox + (x - y) * CA, self.oy + (x + y) * SA - z)


def box_faces(s: Slab, x, y, w, d, h):
    top = [s.P(x, y, h), s.P(x + w, y, h), s.P(x + w, y + d, h), s.P(x, y + d, h)]
    right = [s.P(x + w, y, 0), s.P(x + w, y + d, 0), s.P(x + w, y + d, h), s.P(x + w, y, h)]
    left = [s.P(x, y + d, 0), s.P(x + w, y + d, 0), s.P(x + w, y + d, h), s.P(x, y + d, h)]
    return top, right, left


def feature_box(s, x, y, w, d, h, ts):
    top, right, left = box_faces(s, x, y, w, d, h)
    fills = fl(pts_d(left, True), INK, ts + 0.5) + fl(pts_d(right, True), "#0a2a58", ts + 0.5) + fl(pts_d(top, True), PLATE2, ts + 0.5)
    lines = (pl(pts_d(left, True), ts, 0.45, sw=1.1) + pl(pts_d(right, True), ts, 0.45, sw=1.1) +
             pl(pts_d(top, True), ts, 0.45, sw=1.1))
    return fills, lines


def feature_cyl(s, cx, cy, r, h, ts):
    ex, ey = s.P(cx, cy, h)
    rx, ry = r * CA * math.sqrt(2), r * SA * math.sqrt(2)
    by = ey + h
    body = (f"M{n(ex - rx)} {n(ey)} L{n(ex - rx)} {n(by)} A{n(rx)} {n(ry)} 0 0 0 {n(ex + rx)} {n(by)} "
            f"L{n(ex + rx)} {n(ey)} Z")
    ell = (f"M{n(ex - rx)} {n(ey)} A{n(rx)} {n(ry)} 0 1 0 {n(ex + rx)} {n(ey)} "
           f"A{n(rx)} {n(ry)} 0 1 0 {n(ex - rx)} {n(ey)} Z")
    fills = fl(body, INK, ts + 0.5) + fl(ell, PLATE2, ts + 0.5)
    lines = pl(body, ts, 0.5, sw=1.1) + pl(ell, ts, 0.5, sw=1.1)
    for frac in (0.34, 0.67):
        yy = ey + h * frac
        lines += pl(f"M{n(ex - rx)} {n(yy)} A{n(rx)} {n(ry)} 0 0 0 {n(ex + rx)} {n(yy)}", ts + 0.1, 0.4, sw=0.9,
                    stroke=DRAFT)
    return fills, lines


def slab_svg(k, s: Slab, ts):
    """Return SVG for one slab (back-to-front painter's order inside)."""
    top = [s.P(0, 0), s.P(L, 0), s.P(L, L), s.P(0, L)]
    right = [s.P(L, 0, 0), s.P(L, L, 0), s.P(L, L, -T), s.P(L, 0, -T)]
    left = [s.P(0, L, 0), s.P(L, L, 0), s.P(L, L, -T), s.P(0, L, -T)]
    fills = fl(pts_d(left, True), INK, ts + 0.4) + fl(pts_d(right, True), "#0a2a58", ts + 0.4) + fl(pts_d(top, True), PLATE, ts + 0.4)
    lines = pl(pts_d(left, True), ts, 0.5, sw=1.5) + pl(pts_d(right, True), ts, 0.5, sw=1.5) + pl(pts_d(top, True), ts, 0.7, sw=1.6)

    # faint 4x4 grid on the top face
    grid = ""
    for g in (24, 48, 72):
        grid += f"M{n(s.P(g, 0)[0])} {n(s.P(g, 0)[1])} L{n(s.P(g, L)[0])} {n(s.P(g, L)[1])} "
        grid += f"M{n(s.P(0, g)[0])} {n(s.P(0, g)[1])} L{n(s.P(L, g)[0])} {n(s.P(L, g)[1])} "
    fills += f'<path class="fl" d="{grid}" fill="none" stroke="{DRAFT}" stroke-width="0.7" stroke-opacity="0.28" style="--t:{ts + 0.4:.2f}s"/>'

    feat = ""  # features keep their own fill+line order so nearer parts occlude farther ones
    tf = ts + 0.45  # features start once the slab outline is down
    if k == 0:  # interface: a UI wireframe lying on the plate
        win = [s.P(10, 10), s.P(86, 10), s.P(86, 86), s.P(10, 86)]
        bar = [s.P(10, 10), s.P(86, 10), s.P(86, 22), s.P(10, 22)]
        ca = [s.P(16, 28), s.P(48, 28), s.P(48, 52), s.P(16, 52)]
        cb = [s.P(54, 28), s.P(80, 28), s.P(80, 52), s.P(54, 52)]
        fills += fl(pts_d(bar, True), PLATE2, tf + 0.4) + fl(pts_d(ca, True), "#0f3670", tf + 0.4) + fl(pts_d(cb, True), "#0f3670", tf + 0.4)
        lines += pl(pts_d(win, True), tf, 0.6, sw=1.1) + pl(pts_d(bar, True), tf, 0.4, sw=1.1)
        lines += pl(pts_d(ca, True), tf + 0.1, 0.4, sw=1.0) + pl(pts_d(cb, True), tf + 0.15, 0.4, sw=1.0)
        for i, xx in enumerate((15, 21, 27)):
            dot = [s.P(xx, 14.5), s.P(xx + 3, 14.5), s.P(xx + 3, 17.5), s.P(xx, 17.5)]
            lines += pl(pts_d(dot, True), tf + 0.2, 0.2, sw=0.9, stroke=RED)
        for yy, x2 in ((62, 80), (70, 70), (78, 58)):
            lines += pl(pts_d([s.P(16, yy), s.P(x2, yy)]), tf + 0.25, 0.35, sw=1.0, stroke=DRAFT)
    elif k == 1:  # services: three boxes wired together
        centers = [(23, 25), (71, 25), (47, 69)]
        wires = [(0, 1), (0, 2), (1, 2)]
        for a, b in wires:
            p, q = s.P(*centers[a]), s.P(*centers[b])
            lines += dl(pts_d([p, q]), tf, DRAFT, 1.0, "4 3")
        items = sorted([(c[0] - 11, c[1] - 11) for c in centers], key=lambda p: p[0] + p[1])
        for i, (x, y) in enumerate(items):
            f_, l_ = feature_box(s, x, y, 22, 22, 18, tf + 0.1 * i)
            feat += f_ + l_
    elif k == 2:  # data: three database drums
        items = sorted([(26, 28), (68, 28), (47, 66)], key=lambda p: p[0] + p[1])
        for i, (x, y) in enumerate(items):
            f_, l_ = feature_cyl(s, x, y, 13, 18, tf + 0.1 * i)
            feat += f_ + l_
    else:  # platform: a 2x2 cluster of containers
        items = sorted([(12, 12), (54, 12), (12, 54), (54, 54)], key=lambda p: p[0] + p[1])
        for i, (x, y) in enumerate(items):
            f_, l_ = feature_box(s, x, y, 30, 30, 12, tf + 0.08 * i)
            feat += f_ + l_
    return fills + lines + feat


# ---------------------------------------------------------------- build
parts = []

# --- name (plotted, single-stroke lettering) --------------------------------
NAME_X, NAME_CAP = 58, 56
name_lines = list(zip(CONFIG["name_lines"], (140, 226)))
t = 0.25
name_svg, max_w = "", 0.0
for text, base in name_lines:
    strokes, w = plot_text(text, NAME_X, base, NAME_CAP, font="futural")
    max_w = max(max_w, w)
    for s_ in strokes:
        if len(s_) < 2:
            continue
        length = stroke_len(s_)
        d = pts_d(s_) if length > 0.8 else f"M{n(s_[0][0])} {n(s_[0][1])} l0.01 0"
        dur = max(length / 2600.0, 0.04)
        name_svg += pl(d, t, dur, sw=4.2)
        t += dur + 0.012
    t += 0.08
t_name_end = t

# --- dimension line carrying the role --------------------------------------
x0, x1, ydim = NAME_X, NAME_X + max_w, 270
role = CONFIG["role"]
rw = semi.width(role, 23, 0.4)
cx = (x0 + x1) / 2
gap = 14
dim = ""
dim += pl(pts_d([(x0 + 9, ydim), (cx - rw / 2 - gap, ydim)]), t_name_end, 0.35, stroke=DRAFT, sw=1.3)
dim += pl(pts_d([(cx + rw / 2 + gap, ydim), (x1 - 9, ydim)]), t_name_end, 0.35, stroke=DRAFT, sw=1.3)
dim += pl(pts_d([(x0, 242), (x0, 280)]), t_name_end - 0.1, 0.25, stroke=DRAFT, sw=1.0)
dim += pl(pts_d([(x1, 242), (x1, 280)]), t_name_end - 0.1, 0.25, stroke=DRAFT, sw=1.0)
arrows = (f'<path d="M{n(x0)} {n(ydim)} L{n(x0 + 10)} {n(ydim - 3.6)} L{n(x0 + 10)} {n(ydim + 3.6)} Z" fill="{DRAFT}"/>'
          f'<path d="M{n(x1)} {n(ydim)} L{n(x1 - 10)} {n(ydim - 3.6)} L{n(x1 - 10)} {n(ydim + 3.6)} Z" fill="{DRAFT}"/>')
dim += fd(arrows, t_name_end + 0.2)
dim += fd(semi.text(role, cx, ydim + 7.2, 23, CHALK, tracking=0.4, anchor="middle"), t_name_end + 0.3)

# --- notes -----------------------------------------------------------------
notes = CONFIG["notes"][:3]
notes_svg = ""
for i, line in enumerate(notes):
    y = 326 + i * 29
    mark = f'<rect x="58" y="{y - 11}" width="7" height="7" fill="none" stroke="{RED}" stroke-width="1.3"/>'
    notes_svg += fd(mark + med.text(line, 78, y, 18, CHALK), t_name_end + 0.5 + i * 0.18)

# --- exploded stack ---------------------------------------------------------
OX = 748
oys = [64 + k * 104 for k in range(4)]
labels = CONFIG["layers"]
stack_svg = ""
# centre axis behind everything (visible only in the gaps)
axis = dl(pts_d([(OX, 40), (OX, 470)]), 0.3, DRAFT, 1.0, "14 4 2 4")
stack_svg += axis
for k in (3, 2, 1, 0):
    ts = 0.4 + (3 - k) * 0.6
    stack_svg += slab_svg(k, Slab(OX, oys[k]), ts)

# leaders + balloons (item numbers match the bill of materials in the README)
lead_svg = ""
for k in range(4):
    s = Slab(OX, oys[k])
    tipx, tipy = s.P(L, 0)
    bx = tipx + 36
    tl = 0.4 + (3 - k) * 0.6 + 1.1
    g = pl(pts_d([(tipx, tipy), (bx - 11, tipy)]), tl, 0.3, stroke=CHALK, sw=1.0)
    g += f'<circle cx="{n(tipx)}" cy="{n(tipy)}" r="2.6" fill="{RED}"/>'
    g += f'<circle cx="{n(bx)}" cy="{n(tipy)}" r="11" fill="{INK}" stroke="{CHALK}" stroke-width="1.3"/>'
    g += semi.text(str(k + 1), bx, tipy + 4.7, 14, CHALK, anchor="middle")
    g += semi.text(labels[k], bx + 19, tipy + 6, 18, CHALK, tracking=0.3)
    lead_svg += fd(g, tl)

# vertical dimension: "end to end"
vx = 624
ytop, ybot = oys[0], oys[3] + 2 * L * SA + T
vtxt = "end to end"
vw = med.width(vtxt, 17, 0.5)
ymid = (ytop + ybot) / 2
vdim = ""
vdim += pl(pts_d([(vx, ytop + 9), (vx, ymid - vw / 2 - 12)]), 3.5, 0.35, stroke=DRAFT, sw=1.3)
vdim += pl(pts_d([(vx, ymid + vw / 2 + 12), (vx, ybot - 9)]), 3.5, 0.35, stroke=DRAFT, sw=1.3)
vdim += pl(pts_d([(vx - 6, ytop), (OX - 5, ytop)]), 3.4, 0.3, stroke=DRAFT, sw=1.0)
vdim += pl(pts_d([(vx - 6, ybot), (OX - 5, ybot)]), 3.4, 0.3, stroke=DRAFT, sw=1.0)
varrows = (f'<path d="M{vx} {n(ytop)} L{vx - 3.6} {n(ytop + 10)} L{vx + 3.6} {n(ytop + 10)} Z" fill="{DRAFT}"/>'
           f'<path d="M{vx} {n(ybot)} L{vx - 3.6} {n(ybot - 10)} L{vx + 3.6} {n(ybot - 10)} Z" fill="{DRAFT}"/>')
vdim += fd(varrows, 3.7)
vdim += fd(med.text(vtxt, vx + 6, ymid, 17, CHALK, tracking=0.5, anchor="middle", rot=-90), 3.8)

# --- stamp (one beat at the end) -------------------------------------------
stamp_svg = ""
if CONFIG["stamp"]:
    big, small = CONFIG["stamp"]
    stamp = ""
    stamp += f'<rect x="-128" y="-33" width="256" height="66" rx="9" fill="{GREEN}" fill-opacity="0.08" stroke="{GREEN}" stroke-width="3"/>'
    stamp += f'<rect x="-120" y="-25" width="240" height="50" rx="5" fill="none" stroke="{GREEN}" stroke-width="1.3"/>'
    stamp += semi.text(big, 0, 3, 27, GREEN, tracking=2.6, anchor="middle")
    stamp += med.text(small, 0, 19.5, 13.5, GREEN, tracking=0.6, anchor="middle")
    stamp_svg = f'<g transform="translate(212 462)"><g class="stampg" transform="rotate(-8)">{stamp}</g></g>'

# --- title block -------------------------------------------------------------
tb_x, tb_y, tb_w, tb_h = 690, 476, 290, 38
cells = CONFIG["title_block"]
cw = tb_w / 3
tb = f'<rect x="{tb_x}" y="{tb_y}" width="{tb_w}" height="{tb_h}" fill="{INK}" fill-opacity="0.55" stroke="{CHALK}" stroke-width="1.4"/>'
for i, (lab, val) in enumerate(cells):
    x = tb_x + i * cw
    if i:
        tb += f'<path d="M{n(x)} {tb_y} L{n(x)} {tb_y + tb_h}" stroke="{CHALK}" stroke-width="1" stroke-opacity="0.7"/>'
    tb += med.text(lab, x + 8, tb_y + 13, 10.5, DRAFT, tracking=0.3)
    tb += semi.text(val, x + 8, tb_y + 30, 15, CHALK, tracking=0.2)

# --- frame + zone marks -------------------------------------------------------
frame = (f'<rect x="10" y="10" width="980" height="520" fill="none" stroke="{CHALK}" stroke-opacity="0.45" stroke-width="1"/>'
         f'<rect x="20" y="20" width="960" height="500" fill="none" stroke="{CHALK}" stroke-width="1.6"/>')
zones = ""
for i in range(1, 8):
    x = 20 + 120 * i
    zones += f'<path d="M{x} 10 L{x} 20 M{x} 520 L{x} 530" stroke="{CHALK}" stroke-opacity="0.45" stroke-width="1"/>'
for i in range(8):
    x = 20 + 120 * i + 60
    zones += med.text(str(i + 1), x, 17.3, 8, CHALK, anchor="middle", extra='fill-opacity="0.6"')
    zones += med.text(str(i + 1), x, 527.6, 8, CHALK, anchor="middle", extra='fill-opacity="0.6"')
for i in range(1, 4):
    y = 20 + 125 * i
    zones += f'<path d="M10 {y} L20 {y} M980 {y} L990 {y}" stroke="{CHALK}" stroke-opacity="0.45" stroke-width="1"/>'
for i, ch in enumerate("ABCD"):
    y = 20 + 125 * i + 62.5 + 3
    zones += med.text(ch, 15, y, 8, CHALK, anchor="middle", extra='fill-opacity="0.6"')
    zones += med.text(ch, 985, y, 8, CHALK, anchor="middle", extra='fill-opacity="0.6"')

# --- assemble -------------------------------------------------------------------
css = """
.pl{fill:none;stroke-linejoin:round;stroke-linecap:round;animation:plot var(--d,.6s) cubic-bezier(.45,.05,.3,1) var(--t,0s) backwards}
.fd{animation:fade .55s ease-out var(--t,0s) backwards}
.fl{animation:fade .7s ease-out var(--t,0s) backwards}
.stampg{transform-origin:0 0;animation:stamp .55s cubic-bezier(.2,.9,.3,1.15) 4.3s backwards}
@keyframes plot{from{stroke-dasharray:1;stroke-dashoffset:1;stroke-linecap:butt}to{stroke-dasharray:1;stroke-dashoffset:0;stroke-linecap:butt}}
@keyframes fade{from{opacity:0}}
@keyframes stamp{from{opacity:0;transform:rotate(-8deg) scale(1.7)}60%{opacity:1;transform:rotate(-8deg) scale(.95)}to{opacity:1;transform:rotate(-8deg) scale(1)}}
@media (prefers-reduced-motion:reduce){.pl,.fd,.fl,.stampg{animation:none}}
""".strip()

defs = (
    f'<radialGradient id="bg" cx="0.74" cy="0.45" r="0.75"><stop offset="0" stop-color="#15498f"/><stop offset="1" stop-color="{CY}"/></radialGradient>'
    f'<pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse">'
    f'<path d="M20 0V100M40 0V100M60 0V100M80 0V100M0 20H100M0 40H100M0 60H100M0 80H100" stroke="#9cc3ff" stroke-opacity="0.05" stroke-width="1" fill="none"/>'
    f'<path d="M0 0H100M0 0V100" stroke="#9cc3ff" stroke-opacity="0.11" stroke-width="1" fill="none"/></pattern>'
    f'<clipPath id="sheet"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
    f'{med.defs()}{semi.defs()}'
)

full_name = " ".join(CONFIG["name_lines"])
desc = (f"An engineering drawing that plots the name {full_name}, dimensions it as {CONFIG['role']}, and shows an exploded "
        f"four-layer stack ({', '.join(x.lower() for x in CONFIG['layers'])}). "
        + (f"Stamped {CONFIG['stamp'][0].lower()}, {CONFIG['stamp'][1].lower()}. " if CONFIG["stamp"] else "")
        + ". ".join(CONFIG["notes"]) + ".")

svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Lettering: Barlow Semi Condensed, (c) The Barlow Project Authors, SIL Open Font License 1.1. Name: Hershey Futura Light single-stroke font (public domain). -->
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{full_name}, {CONFIG["role"]}</title>
<desc id="d">{desc}</desc>
<defs>{defs}</defs>
<style>{css}</style>
<g clip-path="url(#sheet)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#grid)"/>
{frame}{zones}
{name_svg}
{dim}
{notes_svg}
{stack_svg}
{lead_svg}
{vdim}
{tb}
{stamp_svg}
</g>
</svg>
'''

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print("wrote", OUT, f"{len(svg) / 1024:.1f} KB", "name width", round(max_w), "plot ends", round(t_name_end, 2))
