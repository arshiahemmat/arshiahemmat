#!/usr/bin/env python3
"""Build the animated SVGs used by the profile README.

Text is turned into vector paths, so the SVGs look the same everywhere
(an SVG shown through <img> cannot load web fonts).

    pip install fonttools pillow
    python scripts/build_assets.py --fonts /path/to/inter   # folder with Inter*.otf

Inter is SIL OFL (https://github.com/rsms/inter). Edit CONTENT, rerun, commit.
"""
import argparse
import os
import random

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- CONTENT
NAME = "Arshia Hemmat"
HEADER_LINE_1 = "Trustworthy AI  ·  Hallucination & uncertainty  ·  AI for biology"
HEADER_LINE_2 = "PhD student  ·  University of Cambridge & Wellcome Sanger Institute"
CARD_TITLE = ["Making AI trustworthy,", "from pixels to cells."]
CARD_LINES = [
    "PhD in the Lotfollahi lab, funded by the BBSRC DTP.",
    "Before: MSc at Oxford (Torr Vision Group, OATML)",
    "and CAMP at TU Munich.",
]
CARD_CHIPS = ["Hallucination", "Uncertainty", "Diffusion", "AI for biology"]

# ---------------------------------------------------------------- style
BLUE, RED, YELLOW, GREEN = "#4285F4", "#EA4335", "#FBBC05", "#34A853"
GOOGLE = [BLUE, RED, YELLOW, GREEN]
THEME = """.bg{fill:#FFFFFF;stroke:#E8EAED}.t1{fill:#202124}.t2{fill:#3C4043}.t3{fill:#5F6368}.e{stroke:#E0E3E7}
@media (prefers-color-scheme:dark){.bg{fill:#0D1117;stroke:#30363D}.t1{fill:#F0F3F6}.t2{fill:#D1D7E0}.t3{fill:#9198A1}.e{stroke:#262C36}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.hmtx = self.tt["hmtx"]

    def width(self, text, size):
        return sum(self.hmtx[self.cmap.get(ord(c), ".notdef")][0] for c in text) * size / self.upm

    def path(self, text, size, x, y, anchor="start"):
        if anchor == "middle":
            x -= self.width(text, size) / 2
        s = size / self.upm
        out = []
        for ch in text:
            name = self.cmap.get(ord(ch), ".notdef")
            pen = SVGPathPen(self.glyphs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
            self.glyphs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
            out.append(pen.getCommands())
            x += self.hmtx[name][0] * s
        return " ".join(c for c in out if c)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def svg(w, h, body, style, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{esc(title)}"><title>{esc(title)}</title><style>{THEME}{style}</style>{body}</svg>\n')


def header(F, display_font):
    """Coloured noise that denoises into the name, like a diffusion model, then back again."""
    W, H, DUR = 1200, 340, 10
    rnd = random.Random(3)
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).text((W / 2, 128), NAME, font=ImageFont.truetype(display_font, 124), fill=255, anchor="mm")
    px = im.load()
    pts = [(x, y) for y in range(0, H, 6) for x in range(0, W, 6) if px[x, y] > 128]
    rnd.shuffle(pts)
    pts = pts[:950]
    body = [f'<rect class="bg" x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20"/>']
    for x, y in pts:
        dx, dy = rnd.uniform(20, W - 20) - x, rnd.uniform(20, H - 20) - y
        c = GOOGLE[min(3, int(x / W * 4))]
        body.append(f'<circle class="d" cx="{x}" cy="{y}" r="2.6" fill="{c}" '
                    f'style="--x:{dx:.0f}px;--y:{dy:.0f}px;animation-delay:{rnd.uniform(0, .5):.2f}s"/>')
    body.append(f'<g class="sub"><path class="t1" d="{F["semi"].path(HEADER_LINE_1, 23, W / 2, 248, "middle")}"/>'
                f'<path class="t3" d="{F["reg"].path(HEADER_LINE_2, 18, W / 2, 284, "middle")}"/></g>')
    # a tiny sampler readout: t counts down from 1000 to 0 while the name forms
    for i, t in enumerate(["t = 1000", "t = 750", "t = 500", "t = 250", "t = 0"]):
        body.append(f'<path class="t3 s{i}" d="{F["mono"].path(t, 14, 28, 318)}"/>')
    style = f"""
.d{{transform:translate(var(--x),var(--y));animation:d {DUR}s infinite}}
@keyframes d{{0%,6%{{transform:translate(var(--x),var(--y));animation-timing-function:cubic-bezier(.25,.1,.25,1)}}
34%,82%{{transform:none;animation-timing-function:cubic-bezier(.5,0,.7,1)}}95%,100%{{transform:translate(var(--x),var(--y))}}}}
.sub{{animation:sub {DUR}s infinite}}
@keyframes sub{{0%,30%{{opacity:0;transform:translateY(6px)}}38%,82%{{opacity:1;transform:none}}88%,100%{{opacity:0}}}}
"""
    for i, (a, b) in enumerate([(0, 9), (9, 17), (17, 25), (25, 33), (33, 86)]):
        style += (f".s{i}{{opacity:0;animation:s{i} {DUR}s infinite}}"
                  f"@keyframes s{i}{{0%{{opacity:0}}{a}%{{opacity:0}}{a + .01}%,{b}%{{opacity:1}}{b + .01}%,100%{{opacity:0}}}}")
    return svg(W, H, "".join(body), style, f"{NAME}: {HEADER_LINE_1}")


def card(F):
    """About card: a short pitch on the left, a small network passing signals on the right."""
    W, H = 1200, 360
    rnd = random.Random(5)
    body = [f'<rect class="bg" x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20"/>']
    for i, c in enumerate(GOOGLE):
        body.append(f'<rect x="{56 + i * 28}" y="54" width="24" height="5" rx="2.5" fill="{c}" class="bar" style="animation-delay:{i * .15}s"/>')
    for i, line in enumerate(CARD_TITLE):
        body.append(f'<path class="t1" d="{F["bold"].path(line, 44, 54, 122 + i * 54)}"/>')
    for i, line in enumerate(CARD_LINES):
        body.append(f'<path class="t3" d="{F["reg"].path(line, 19, 56, 222 + i * 28)}"/>')
    x = 56
    for t, c in zip(CARD_CHIPS, GOOGLE):
        w = F["semi"].width(t, 15) + 30
        body.append(f'<rect x="{x}" y="296" width="{w:.0f}" height="32" rx="16" fill="none" stroke="{c}" stroke-width="1.5"/>'
                    f'<path fill="{c}" d="{F["semi"].path(t, 15, x + 15, 317)}"/>')
        x += w + 10
    layers = [3, 5, 5, 3]
    nodes = [[(790 + li * 110, 180 + (j - (n - 1) / 2) * 54) for j in range(n)] for li, n in enumerate(layers)]
    edges = [(a, b, li) for li in range(3) for a in nodes[li] for b in nodes[li + 1]]
    for a, b, _ in edges:
        body.append(f'<line class="e" stroke-width="1.2" x1="{a[0]}" y1="{a[1]:.0f}" x2="{b[0]}" y2="{b[1]:.0f}"/>')
    for k, (a, b, li) in enumerate(rnd.sample(edges, 18)):
        body.append(f'<line class="pulse" stroke="{GOOGLE[k % 4]}" x1="{a[0]}" y1="{a[1]:.0f}" x2="{b[0]}" y2="{b[1]:.0f}" '
                    f'style="animation-delay:{li * .6 + rnd.uniform(0, 2.4):.2f}s"/>')
    for li, layer in enumerate(nodes):
        for j, (nx, ny) in enumerate(layer):
            body.append(f'<circle class="n" cx="{nx}" cy="{ny:.0f}" r="9" fill="{GOOGLE[(li + j) % 4]}" '
                        f'style="animation-delay:{li * .6 + j * .1:.2f}s;transform-origin:{nx}px {ny:.0f}px"/>')
    style = """
.pulse{stroke-width:2.5;stroke-linecap:round;stroke-dasharray:30 400;stroke-dashoffset:30;animation:p 3s linear infinite}
@keyframes p{0%{stroke-dashoffset:30;opacity:0}10%{opacity:1}60%{stroke-dashoffset:-150;opacity:1}61%,100%{opacity:0}}
.n{animation:n 2.4s ease-in-out infinite}@keyframes n{0%,100%{transform:scale(1)}50%{transform:scale(1.22)}}
.bar{transform-box:fill-box;transform-origin:left;animation:bar 2.4s ease-in-out infinite alternate}
@keyframes bar{from{transform:scaleX(.35)}to{transform:scaleX(1)}}"""
    return svg(W, H, "".join(body), style, " ".join(CARD_TITLE) + " " + " ".join(CARD_LINES))


def divider():
    """A thin line with a Google-coloured segment gliding along it."""
    W, H = 1200, 12
    body = ['<line class="e" x1="0" y1="6" x2="1200" y2="6" stroke-width="1.5"/>']
    for i, c in enumerate(GOOGLE):
        body.append(f'<rect class="g" x="0" y="4.5" width="34" height="3" rx="1.5" fill="{c}" style="animation-delay:{i * .22:.2f}s"/>')
    style = ".g{animation:g 7s cubic-bezier(.6,0,.4,1) infinite}@keyframes g{0%{transform:translateX(-40px)}60%,100%{transform:translateX(1210px)}}"
    return svg(W, H, "".join(body), style, "divider")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", default="/usr/share/fonts/opentype/inter")
    ap.add_argument("--mono", default="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "assets"))
    a = ap.parse_args()
    F = {k: Font(os.path.join(a.fonts, f)) for k, f in
         [("reg", "Inter-Regular.otf"), ("semi", "Inter-SemiBold.otf"), ("bold", "InterDisplay-Bold.otf")]}
    F["mono"] = Font(a.mono)
    files = {"header.svg": header(F, os.path.join(a.fonts, "InterDisplay-Bold.otf")),
             "about.svg": card(F), "divider.svg": divider()}
    os.makedirs(a.out, exist_ok=True)
    for name, content in files.items():
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"{name:14s} {len(content) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
