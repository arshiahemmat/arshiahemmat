#!/usr/bin/env python3
"""Turn a GitHub contribution calendar into an animated Lego city (SVG).

Every day is one spot on a green baseplate. Busier days get taller towers,
stacked from Google-coloured 1x1 bricks. Standard library only.

    GITHUB_TOKEN=... python scripts/lego_city.py --user arshiahemmat --out dist/lego-city.svg
    python scripts/lego_city.py --demo --out /tmp/demo.svg   # random data, for previews
"""
import argparse
import json
import os
import random
import urllib.request

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
STACK = ["#4285F4", "#EA4335", "#FBBC05", "#34A853"]  # bottom to top
PLATE = "#34A853"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise SystemExit(f"GitHub API error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["weekday"], LEVELS[d["contributionLevel"]]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def demo():
    rnd = random.Random(7)
    weeks, total = [], 0
    for _ in range(53):
        week = []
        for wd in range(7):
            lvl = rnd.choices([0, 1, 2, 3, 4], [45, 25, 15, 10, 5])[0]
            total += [0, 2, 5, 9, 15][lvl]
            week.append((wd, lvl))
        weeks.append(week)
    return weeks, total


def shade(hex_color, f):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = [int(c * (1 + f)) if f < 0 else int(c + (255 - c) * f) for c in rgb]
    return "#%02X%02X%02X" % tuple(rgb)


def pts(*ps):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)


def render(weeks, total, user):
    U = (17.0, 2.6)     # one week to the right
    V = (-10.0, 8.0)    # one weekday down-left
    BH = 10.0           # height of one brick
    PT = 12.0           # baseplate thickness
    n_w = len(weeks)
    ox = 7 * -V[0] + 30
    oy = 4 * BH + 60
    W = int(ox + n_w * U[0] + 30)
    H = int(oy + n_w * U[1] + 7 * V[1] + PT + 50)

    def at(c, d, z=0.0):
        return (ox + c * U[0] + d * V[0], oy + c * U[1] + d * V[1] - z)

    out = []
    # baseplate: top face plus its two visible sides
    a, b, c_, d = at(0, 0), at(n_w, 0), at(n_w, 7), at(0, 7)
    out.append(f'<polygon points="{pts(d, c_, (c_[0], c_[1] + PT), (d[0], d[1] + PT))}" fill="{shade(PLATE, -.30)}"/>')
    out.append(f'<polygon points="{pts(b, c_, (c_[0], c_[1] + PT), (b[0], b[1] + PT))}" fill="{shade(PLATE, -.15)}"/>')
    out.append(f'<polygon points="{pts(a, b, c_, d)}" fill="{PLATE}"/>')

    def stud(cx, cy, color):
        rx, ry, sh = 4.2, 2.4, 2.6
        return (f'<rect x="{cx - rx:.1f}" y="{cy - sh:.1f}" width="{2 * rx:.1f}" height="{sh:.1f}" fill="{shade(color, -.2)}"/>'
                f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" fill="{shade(color, -.2)}"/>'
                f'<ellipse cx="{cx:.1f}" cy="{cy - sh:.1f}" rx="{rx}" ry="{ry}" fill="{shade(color, .18)}"/>')

    # draw from back to front so nearer towers cover farther ones
    cells = sorted(((ci, wd, lvl) for ci, w in enumerate(weeks) for wd, lvl in w), key=lambda t: (t[0] + t[1], t[0]))
    for ci, wd, lvl in cells:
        cx, cy = at(ci + .5, wd + .5)
        if lvl == 0:
            out.append(f'<g class="o">{stud(cx, cy, PLATE)}</g>')
            continue
        g = []
        m = 0.08  # small gap between neighbouring towers
        for k in range(lvl):
            col = STACK[k]
            z0, z1 = k * BH, (k + 1) * BH
            p = [at(ci + m, wd + m), at(ci + 1 - m, wd + m), at(ci + 1 - m, wd + 1 - m), at(ci + m, wd + 1 - m)]
            lo = [(x, y + 0) for x, y in p]
            top = [(x, y - z1) for x, y in lo]
            bot = [(x, y - z0) for x, y in lo]
            g.append(f'<polygon points="{pts(bot[3], bot[2], top[2], top[3])}" fill="{shade(col, -.28)}"/>')
            g.append(f'<polygon points="{pts(bot[1], bot[2], top[2], top[1])}" fill="{shade(col, -.12)}"/>')
            if k == lvl - 1:
                g.append(f'<polygon points="{pts(*top)}" fill="{col}"/>')
                g.append(stud(cx, cy - z1, col))
        out.append(f'<g class="t" style="animation-delay:{ci * .045 + wd * .02:.2f}s">{"".join(g)}</g>')

    caption = f"{total:,} contributions in the last year, one Lego brick at a time"
    style = """
.t{animation:drop 14s infinite both}
@keyframes drop{0%{transform:translateY(-160px);opacity:0;animation-timing-function:cubic-bezier(.3,1.5,.6,1)}
1.5%{opacity:1}5%,88%{transform:none;opacity:1}93%,100%{transform:translateY(-30px);opacity:0}}
.o{animation:pop .5s ease-out both;animation-delay:.2s}
@keyframes pop{from{opacity:0}to{opacity:1}}
.cap{font:600 18px 'Google Sans','Segoe UI',Inter,Helvetica,Arial,sans-serif;fill:#3C4043}
@media (prefers-color-scheme:dark){.cap{fill:#E8EAED}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="Lego city of {user}\'s GitHub contributions"><title>{caption}</title><style>{style}</style>'
            f'<text class="cap" x="{W / 2:.0f}" y="30" text-anchor="middle">{caption}</text>'
            f'{"".join(out)}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "arshiahemmat"))
    ap.add_argument("--out", default="dist/lego-city.svg")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    weeks, total = demo() if a.demo else fetch(a.user, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(render(weeks, total, a.user))
    print(f"wrote {a.out} ({total} contributions)")


if __name__ == "__main__":
    main()
