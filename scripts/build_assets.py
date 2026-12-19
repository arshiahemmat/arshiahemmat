#!/usr/bin/env python3
"""Build the animated Lego-style SVGs used by the profile README.

Every piece of text is converted to vector paths, so the SVGs look the same
on every machine (an SVG shown through <img> cannot load web fonts).

    pip install fonttools
    python scripts/build_assets.py --fonts /path/to/inter/folder

The folder must hold Inter-Regular/SemiBold/Bold/ExtraBold.otf
(https://github.com/rsms/inter, SIL Open Font License) and a monospace font
(--mono, default DejaVuSansMono.ttf). Edit the CONTENT block below, rerun, commit.
"""
import argparse
import os

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# --------------------------------------------------------------------------
# CONTENT: edit freely
# --------------------------------------------------------------------------
GREETING = "Hello, world! I'm"
FIRST, LAST = "ARSHIA", "HEMMAT"
TAGLINE_1 = "Trustworthy multimodal AI  ·  Generative models  ·  AI for science"
TAGLINE_2 = "University of Oxford  ·  Torr Vision Group  ·  Sanger Institute"

NOW_BUILDING = [
    "debugging hallucinations in vision-language models",
    "physics-aware generative video models",
    "3D spatial transcriptomics with flow matching",
    "privacy shields for retrieval-augmented LLMs",
]

RESEARCH = [
    ("Trustworthy & Robust ML", ["Uncertainty, calibration,", "privacy-preserving ML"]),
    ("3D Perception", ["Video reasoning,", "3D-consistent generation"]),
    ("Multimodal LLMs", ["Vision-language benchmarks,", "hallucination analysis"]),
    ("AI for Science", ["Spatial transcriptomics,", "medical imaging"]),
]

TOOLBOX = [["Python", "PyTorch", "Hugging Face"], ["OpenCV", "Docker", "LaTeX"]]

SECTIONS = {
    "about": "About me",
    "building": "What I'm building",
    "research": "Research interests",
    "papers": "Selected papers",
    "toolbox": "Toolbox",
    "city": "My Lego city",
}

FOOTER = "Thanks for stopping by. Let's build something together!"

# --------------------------------------------------------------------------
BLUE, RED, YELLOW, GREEN = "#4285F4", "#EA4335", "#FBBC05", "#34A853"
GOOGLE = [BLUE, RED, YELLOW, BLUE, GREEN, RED]  # the order of the Google logo
INK_ON = {YELLOW: "#3B2C00"}  # dark letters on yellow, white elsewhere


def shade(hex_color, f):
    """f < 0 darkens, f > 0 lightens."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if f < 0:
        r, g, b = (int(c * (1 + f)) for c in (r, g, b))
    else:
        r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return "#%02X%02X%02X" % (r, g, b)


def ink(color):
    return INK_ON.get(color, "#FFFFFF")


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.hmtx = self.tt["hmtx"]

    def width(self, text, size):
        total = 0
        for ch in text:
            name = self.cmap.get(ord(ch), ".notdef")
            total += self.hmtx[name][0]
        return total * size / self.upm

    def path(self, text, size, x, y, anchor="start"):
        """SVG path data for text whose baseline starts at (x, y)."""
        w = self.width(text, size)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upm
        out = []
        for ch in text:
            name = self.cmap.get(ord(ch), ".notdef")
            pen = SVGPathPen(self.glyphs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
            self.glyphs[name].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
            out.append(pen.getCommands())
            x += self.hmtx[name][0] * s
        return " ".join(c for c in out if c)

    def fit(self, text, size, max_w):
        while self.width(text, size) > max_w and size > 8:
            size -= 0.5
        return size


def r(v):
    return round(v, 1)


SHARED_DEFS = """
  <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".30"/>
    <stop offset=".14" stop-color="#fff" stop-opacity=".06"/>
    <stop offset=".80" stop-color="#000" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity=".22"/>
  </linearGradient>
  <linearGradient id="studgloss" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity=".35"/>
    <stop offset=".45" stop-color="#fff" stop-opacity=".05"/>
    <stop offset="1" stop-color="#000" stop-opacity=".22"/>
  </linearGradient>"""

REDUCED_MOTION = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def brick(x, y, w, h, color, studs, stud_h=11, rx=6):
    """Front view of a brick whose body's top-left corner is (x, y)."""
    parts = []
    pitch = w / studs
    sw = min(pitch * 0.56, 34)
    for i in range(studs):
        sx = x + pitch * (i + 0.5) - sw / 2
        sy = y - stud_h
        parts.append(
            f'<rect x="{r(sx)}" y="{r(sy)}" width="{r(sw)}" height="{stud_h + 4}" rx="3" fill="{color}"/>'
            f'<rect x="{r(sx)}" y="{r(sy)}" width="{r(sw)}" height="{stud_h + 4}" rx="3" fill="url(#studgloss)"/>'
        )
    parts.append(f'<rect x="{r(x)}" y="{r(y)}" width="{r(w)}" height="{r(h)}" rx="{rx}" fill="{color}"/>')
    parts.append(f'<rect x="{r(x)}" y="{r(y)}" width="{r(w)}" height="{r(h)}" rx="{rx}" fill="url(#gloss)"/>')
    parts.append(
        f'<rect x="{r(x + .75)}" y="{r(y + .75)}" width="{r(w - 1.5)}" height="{r(h - 1.5)}" rx="{rx}" '
        f'fill="none" stroke="{shade(color, -0.25)}" stroke-width="1.5"/>'
    )
    return "".join(parts)


def label(font, text, size, cx, baseline, color, anchor="middle"):
    """Text with a small embossed shadow in a darker tone of the brick."""
    shadow = shade(color, -0.35) if ink(color) == "#FFFFFF" else shade(color, 0.45)
    d1 = font.path(text, size, cx + 2, baseline + 2.5, anchor)
    d2 = font.path(text, size, cx, baseline, anchor)
    return f'<path d="{d1}" fill="{shadow}" opacity=".55"/><path d="{d2}" fill="{ink(color)}"/>'


def svg(w, h, body, style, title):
    title = title.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{title}"><title>{title}</title>'
        f"<defs>{SHARED_DEFS}</defs><style>{style}{REDUCED_MOTION}</style>{body}</svg>\n"
    )


DROP = """
.drop{animation:drop 12s infinite both}
@keyframes drop{
  0%{transform:translateY(-560px);opacity:1;animation-timing-function:cubic-bezier(.55,0,1,.45)}
  5%{transform:translateY(0);animation-timing-function:cubic-bezier(0,.55,.45,1)}
  6.5%{transform:translateY(-16px);animation-timing-function:cubic-bezier(.55,0,1,.45)}
  7.6%{transform:translateY(0)}
  8.1%{transform:translateY(-3px)}
  8.6%,90%{transform:translateY(0);opacity:1}
  94%{transform:translateY(-36px);opacity:0}
  100%{transform:translateY(-560px);opacity:0}}
.fade{animation:fade .9s ease-out both}
@keyframes fade{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
"""


# --------------------------------------------------------------------------
def header(F):
    W, H = 1200, 430
    bw, bh, gap = 118, 84, 8
    row_w = 6 * bw + 5 * gap
    plate_y = 338
    x0 = (W - row_w - bw / 2) / 2
    body, shine_clip = [], []
    order = 0

    # background card
    body.append(f'<rect class="bg" x="0" y="0" width="{W}" height="{H}" rx="28"/>')
    # floating little bricks in the sky
    floaters = [(70, 70, BLUE, 1), (1080, 52, RED, 2), (150, 230, YELLOW, 1), (1110, 220, GREEN, 1),
                (980, 120, YELLOW, 1), (240, 110, GREEN, 2)]
    for i, (fx, fy, c, n) in enumerate(floaters):
        w = 30 * n
        body.append(f'<g class="float" style="animation-delay:-{i * 1.3}s;opacity:.55">'
                    f'{brick(fx, fy, w, 22, c, n, stud_h=6, rx=4)}</g>')

    # greeting
    body.append(f'<path class="ink2 fade" style="animation-delay:.1s" d="{F["semi"].path(GREETING, 30, W / 2, 62, "middle")}"/>')

    # wall: bottom row = last name, top row = first name (offset by half a brick)
    rows = [(LAST, plate_y - bh, x0 + bw / 2, 0), (FIRST, plate_y - 2 * bh, x0, 2)]
    for word, y, start, shift in rows:
        for i, ch in enumerate(word):
            c = GOOGLE[(i + shift) % len(GOOGLE)]
            x = start + i * (bw + gap)
            delay = 0.45 + order * 0.12
            order += 1
            body.append(
                f'<g class="drop" style="animation-delay:{delay:.2f}s">'
                f'{brick(x, y, bw, bh, c, 2)}'
                f'{label(F["xbold"], ch, 54, x + bw / 2, y + bh / 2 + 19, c)}</g>'
            )
            shine_clip.append(f'<rect x="{r(x)}" y="{r(y)}" width="{bw}" height="{bh}" rx="6"/>')

    # a sweep of light across the finished wall
    body.append(f'<clipPath id="wall">{"".join(shine_clip)}</clipPath>')
    body.append('<g clip-path="url(#wall)"><rect class="shine" x="-200" y="0" width="90" height="430" '
                'fill="#fff" opacity=".28" transform="skewX(-20)"/></g>')

    # baseplate
    px, pw = 60, W - 120
    body.append(f'<g class="fade" style="animation-delay:.2s">{brick(px, plate_y, pw, 18, GREEN, 36, stud_h=7, rx=5)}</g>')
    body.append(f'<path class="ink2 fade" style="animation-delay:2.2s" d="{F["semi"].path(TAGLINE_1, 21, W / 2, 392, "middle")}"/>')
    body.append(f'<path class="ink3 fade" style="animation-delay:2.5s" d="{F["reg"].path(TAGLINE_2, 18, W / 2, 418, "middle")}"/>')

    style = DROP + """
.bg{fill:#F1F5FE}.ink2{fill:#3C4043}.ink3{fill:#5F6368}
@media (prefers-color-scheme:dark){.bg{fill:#161B22}.ink2{fill:#E8EAED}.ink3{fill:#9AA0A6}}
.float{animation:float 6s ease-in-out infinite alternate}
@keyframes float{from{transform:translateY(-8px)}to{transform:translateY(8px)}}
.shine{animation:shine 7s 2.6s ease-in-out infinite}
@keyframes shine{0%{transform:skewX(-20deg) translateX(0)}35%,100%{transform:skewX(-20deg) translateX(1500px)}}
"""
    return svg(W, H, "".join(body), style, "Hello, world! I'm Arshia Hemmat")


def section(F, key, idx):
    text = SECTIONS[key]
    size = 30
    tw = F["bold"].width(text, size)
    bw = tw + 64
    studs = max(2, round(bw / 46))
    c = GOOGLE[idx % len(GOOGLE)]
    W, H = int(bw + 80), 78
    body = []
    # two little 1x1 bricks, like the start of a build
    for j, cc in enumerate(GOOGLE[idx + 1: idx + 3] or [GREEN, BLUE]):
        body.append(f'<g class="drop" style="animation-delay:{.05 + j * .12:.2f}s">{brick(4 + j * 32, 40, 28, 26, cc, 1, stud_h=7, rx=4)}</g>')
    x = 72
    body.append(
        f'<g class="drop" style="animation-delay:.35s">{brick(x, 14, bw, 52, c, studs, stud_h=9)}'
        f'{label(F["bold"], text, size, x + bw / 2, 51, c)}</g>'
    )
    return svg(W, H, "".join(body), DROP, text)


def typing(F):
    mono = F["mono"]
    size = 26
    W, H = 1200, 80
    slot = 5.0
    n = len(NOW_BUILDING)
    dur = slot * n
    prompt = "$ now_building --"
    px = 40
    base = 50
    body = [f'<rect class="term" x="0" y="0" width="{W}" height="{H}" rx="16"/>']
    for i, cc in enumerate([RED, YELLOW, GREEN]):
        body.append(f'<circle cx="{24 + i * 18}" cy="16" r="5.5" fill="{cc}"/>')
    body.append(f'<path fill="{GREEN}" d="{mono.path(prompt, size, px, base)}"/>')
    tx = px + mono.width(prompt + " ", size)
    cw = mono.width("a", size)
    for i, line in enumerate(NOW_BUILDING):
        k = len(line)
        # keyTimes over the whole cycle: type, hold, delete, rest hidden
        t0 = i * slot
        type_t, del_t = 1.9, 0.6
        hold_end = t0 + slot - del_t - 0.2
        times, widths = [0.0], [0]
        if t0 > 0:
            times.append(t0)
            widths.append(0)
        for s in range(1, k + 1):
            times.append(t0 + type_t * s / k)
            widths.append(s * cw)
        times.append(hold_end)
        widths.append(k * cw)
        steps = 10
        for s in range(1, steps + 1):
            times.append(hold_end + del_t * s / steps)
            widths.append(k * cw * (1 - s / steps))
        if times[-1] < dur:
            times.append(dur)
            widths.append(0)
        kt = ";".join(f"{t / dur:.4f}" for t in times)
        wv = ";".join(f"{w:.1f}" for w in widths)
        cxv = ";".join(f"{tx + w:.1f}" for w in widths)
        vis = ";".join("1" if t0 <= t < t0 + slot else "0" for t in times)
        color = [BLUE, RED, "#E8A800", GREEN][i % 4]
        body.append(
            f'<clipPath id="c{i}"><rect x="{tx:.1f}" y="10" height="60" width="0">'
            f'<animate attributeName="width" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{wv}"/>'
            f'</rect></clipPath>'
            f'<path clip-path="url(#c{i})" fill="{color}" d="{mono.path(line, size, tx, base)}"/>'
            f'<rect class="caret" y="{base - 22}" width="3" height="28" x="{tx:.1f}" opacity="0">'
            f'<animate attributeName="x" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{cxv}"/>'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vis}"/>'
            f'</rect>'
        )
    style = """.term{fill:#F8F9FA;stroke:#DADCE0}.caret{fill:#3C4043}
@media (prefers-color-scheme:dark){.term{fill:#0D1117;stroke:#30363D}.caret{fill:#E8EAED}}"""
    return svg(W, H, "".join(body), style, "Now building: " + "; ".join(NOW_BUILDING))


def research(F):
    W, H = 1200, 470
    cw, ch, gx, gy = 570, 184, 20, 46
    colors = [BLUE, RED, YELLOW, GREEN]
    body = []
    for i, (title, lines) in enumerate(RESEARCH):
        col, row = i % 2, i // 2
        x = 20 + col * (cw + gx)
        y = 32 + row * (ch + gy)
        c = colors[i]
        delay = 0.15 + (3 - i if row else i) * 0.0 + i * 0.18
        t_size = F["bold"].fit(title, 32, cw - 60)
        parts = [brick(x, y, cw, ch, c, 8, stud_h=12, rx=10)]
        parts.append(label(F["bold"], title, t_size, x + 32, y + 62, c, anchor="start"))
        for j, ln in enumerate(lines):
            s = F["semi"].fit(ln, 24, cw - 64)
            parts.append(f'<path fill="{ink(c)}" opacity=".92" d="{F["semi"].path(ln, s, x + 32, y + 112 + j * 34)}"/>')
        body.append(f'<g class="drop" style="animation-delay:{delay:.2f}s">{"".join(parts)}</g>')
    return svg(W, H, "".join(body), DROP, "Research interests: " + ", ".join(t for t, _ in RESEARCH))


def toolbox(F):
    W, H = 1200, 196
    bw, bh, gap = 290, 74, 10
    floor = 166
    wall = 3 * bw + 2 * gap + bw / 2
    left = (W - wall) / 2
    palette = [BLUE, RED, YELLOW, GREEN, BLUE, RED]
    body = []
    order = 0
    for ri, row in enumerate(reversed(TOOLBOX)):
        y = floor - (ri + 1) * bh
        start = left + (bw / 2 if ri == 0 else 0)
        for i, name in enumerate(row):
            c = palette[order]
            x = start + i * (bw + gap)
            body.append(
                f'<g class="drop" style="animation-delay:{.1 + order * .14:.2f}s">{brick(x, y, bw, bh, c, 4)}'
                f'{label(F["bold"], name, 30, x + bw / 2, y + bh / 2 + 11, c)}</g>'
            )
            order += 1
    body.append(brick(left - 30, floor, wall + 60, 16, "#9AA0A6", 34, stud_h=6, rx=4))
    return svg(W, H, "".join(body), DROP, "Toolbox: " + ", ".join(sum(TOOLBOX, [])))


def footer(F):
    W, H = 1200, 150
    body = [f'<path class="ink2" d="{F["semi"].path(FOOTER, 24, W / 2, 40, "middle")}"/>']
    train = []
    for i, c in enumerate([BLUE, RED, YELLOW, GREEN]):
        train.append(brick(i * 66, 82, 60, 30, c, 2, stud_h=7, rx=5))
    body.append(f'<g class="train">{"".join(train)}</g>')
    body.append(brick(40, 112, W - 80, 14, "#9AA0A6", 40, stud_h=5, rx=4))
    style = """.ink2{fill:#3C4043}@media (prefers-color-scheme:dark){.ink2{fill:#E8EAED}}
.train{animation:ride 9s linear infinite}
@keyframes ride{from{transform:translateX(-280px)}to{transform:translateX(1200px)}}"""
    return svg(W, H, "".join(body), style, FOOTER)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", default="/usr/share/fonts/opentype/inter")
    ap.add_argument("--mono", default="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "assets"))
    a = ap.parse_args()
    F = {
        "reg": Font(os.path.join(a.fonts, "Inter-Regular.otf")),
        "semi": Font(os.path.join(a.fonts, "Inter-SemiBold.otf")),
        "bold": Font(os.path.join(a.fonts, "Inter-Bold.otf")),
        "xbold": Font(os.path.join(a.fonts, "Inter-ExtraBold.otf")),
        "mono": Font(a.mono),
    }
    os.makedirs(a.out, exist_ok=True)
    files = {
        "header.svg": header(F),
        "now-building.svg": typing(F),
        "research.svg": research(F),
        "toolbox.svg": toolbox(F),
        "footer.svg": footer(F),
    }
    for i, key in enumerate(SECTIONS):
        files[f"section-{key}.svg"] = section(F, key, i)
    for name, content in files.items():
        with open(os.path.join(a.out, name), "w", encoding="utf-8") as fh:
            fh.write(content)
        print(f"{name:28s} {len(content) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
