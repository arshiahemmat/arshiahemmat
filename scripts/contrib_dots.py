#!/usr/bin/env python3
"""Draw the GitHub contribution calendar as an animated dot grid (SVG).

Each day is a dot. Busier days are larger and brighter; a wave of light
sweeps across the year. Standard library only.

    GITHUB_TOKEN=... python scripts/contrib_dots.py --user arshiahemmat --out dist/contributions.svg
    python scripts/contrib_dots.py --demo --out /tmp/demo.svg    # random data, for previews
"""
import argparse
import json
import os
import random
import urllib.request

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
COLORS = {1: "#34A853", 2: "#FBBC05", 3: "#EA4335", 4: "#4285F4"}
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{contributionCount contributionLevel weekday}}}}}}"""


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
    weeks = [[(wd, rnd.choices(range(5), [45, 25, 15, 10, 5])[0]) for wd in range(7)] for _ in range(53)]
    return weeks, sum([0, 2, 5, 9, 15][l] for w in weeks for _, l in w)


def render(weeks, total):
    step, x0, y0 = 21.5, 22, 58
    W = int(x0 * 2 + step * (len(weeks) - 1))
    H = int(y0 + step * 6 + 26)
    radius = {0: 2.2, 1: 4.2, 2: 5.6, 3: 7.0, 4: 8.4}
    dots = []
    for ci, week in enumerate(weeks):
        for wd, lvl in week:
            x, y = x0 + ci * step, y0 + wd * step
            delay = (ci + wd * 0.6) * 0.06
            if lvl == 0:
                dots.append(f'<circle class="z" cx="{x:.1f}" cy="{y:.1f}" r="{radius[0]}"/>')
            else:
                dots.append(f'<circle class="w" cx="{x:.1f}" cy="{y:.1f}" r="{radius[lvl]}" fill="{COLORS[lvl]}" '
                            f'style="animation-delay:{delay:.2f}s;transform-origin:{x:.1f}px {y:.1f}px"/>')
    caption = f"{total:,} contributions in the last year"
    style = """
.cap{font:600 17px 'Google Sans',Inter,'Segoe UI',Helvetica,Arial,sans-serif;fill:#3C4043}
.z{fill:#D0D7DE}
@media (prefers-color-scheme:dark){.cap{fill:#D1D7E0}.z{fill:#30363D}}
.w{animation:w 6s ease-in-out infinite}
@keyframes w{0%,30%,100%{transform:scale(1);opacity:.85}12%{transform:scale(1.35);opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="{caption}"><title>{caption}</title><style>{style}</style>'
            f'<text class="cap" x="{x0 - 6}" y="26">{caption}</text>{"".join(dots)}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "arshiahemmat"))
    ap.add_argument("--out", default="dist/contributions.svg")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    weeks, total = demo() if a.demo else fetch(a.user, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(render(weeks, total))
    print(f"wrote {a.out} ({total} contributions)")


if __name__ == "__main__":
    main()
