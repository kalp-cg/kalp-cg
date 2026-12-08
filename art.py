"""Draws the animated dot-matrix art on the profile. Standard library only.

Needs GITHUB_TOKEN. Writes the SVGs in art/.
"""

import json
import os
import urllib.request
from datetime import date

USER = "kalp-cg"
QUERY = """query($login: String!) { user(login: $login) {
  pullRequests(states: MERGED) { totalCount }
  contributionsCollection { contributionCalendar {
    totalContributions weeks { firstDay contributionDays { contributionCount weekday } } } } } }"""

THEMES = {
    "dark": dict(bg="#15100d", band="#1b1511", edge="#3b2c22", hole="#0d1117", ink="#f8eadc", muted="#b59c8a", accent="#ff8a4c", go="#63d297"),
    "light": dict(bg="#f8f0e4", band="#f2e7d7", edge="#dcc9b4", hole="#ffffff", ink="#261a13", muted="#7a6352", accent="#c44f1d", go="#157a45"),
}

# 5x7 font: five columns a letter, lowest bit at the top.
FONT = {k: bytes.fromhex(v) for k, v in {
    " ": "0000000000", "&": "3649562050", ",": "0050300000", ".": "0060600000", "-": "0808080808", "/": "2010080402",
    "?": "0201590906", ":": "0000360000", "+": "08083E0808", "^": "60787E7860",
    "0": "3E5149453E", "1": "00427F4000", "2": "7249494946", "3": "2141494D33", "4": "1814127F10", "5": "2745454539",
    "6": "3C4A494931", "7": "4121110907", "8": "3649494936", "9": "464949291E",
    "A": "7C1211127C", "B": "7F49494936", "C": "3E41414122", "D": "7F4141413E", "E": "7F49494941", "F": "7F09090901",
    "G": "3E41415173", "H": "7F0808087F", "I": "00417F4100", "J": "2040413F01", "K": "7F08142241", "L": "7F40404040",
    "M": "7F021C027F", "N": "7F0408107F", "O": "3E4141413E", "P": "7F09090906", "Q": "3E4151215E", "R": "7F09192946",
    "S": "2649494932", "T": "01017F0101", "U": "3F4040403F", "V": "1F2040201F", "W": "3F4038403F", "X": "6314081463",
    "Y": "0304780403", "Z": "6159494D43"}.items()}

# file, name, two lines of description, made with, icon
PROJECTS = [
    ("dhanpath", "DHANPATH", "How much can I spend today?", "A budget that fills itself in.", "Flutter",
     "..#######..|......#....|..#######..|......#....|..#####....|....#......|.....#.....|......#....|.......#..."),
    ("awaaz", "DHANPATH AWAAZ", "Say what you spent, in Hindi,", "Gujarati or English.", "JavaScript",
     "....#......|....#...#..|..#.#...#..|..#.#.#.#..|#.#.#.#.#.#|..#.#.#.#..|..#.#...#..|....#...#..|....#......"),
    ("pulse-relay", "PULSE RELAY", "Turns an Android phone into", "your own SMS gateway.", "Kotlin",
     ".#########.|#.........#|#.........#|#.#..#..#.#|#.........#|#.........#|.#..######.|.#.#.......|.##........"),
    ("sentinelgraph", "SENTINELGRAPH", "Finds what broke production", "and suggests the fix.", "Python",
     "##.......##|##.......##|..#.....#..|...#####...|...#####...|...#####...|..#.....#..|##.......##|##.......##"),
    ("agentguard", "AGENTGUARD", "A firewall for AI coding", "agents.", "Python",
     "###########|#.........#|#.......#.#|#......#..#|#.#...#...#|.#.#.#...#.|.#..#....#.|..#.....#..|....###...."),
    ("glasshouse", "GLASSHOUSE", "See what your AI agent's", "payments give away.", "TypeScript",
     "...#####...|..#.....#..|.#..###..#.|#..#####..#|#..##.##..#|#..#####..#|.#..###..#.|..#.....#..|...#####..."),
    ("voice-rag", "VOICE RAG GOA", "Ask out loud, get answers", "from real sources.", "Python",
     "....###....|....###....|....###....|.#..###..#.|.#..###..#.|..#.....#..|...#####...|.....#.....|...#####..."),
    ("next", "YOUR IDEA?", "Roles, collabs, hackathons.", "Let's build it.", "Email me",
     "...#####...|..#.....#..|........#..|.......#...|.....##....|.....#.....|...........|.....#.....|..........."),
]

MOTION = """@keyframes print { from { opacity: .13 } to { opacity: 1 } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important } }"""


def dot(x, y, s):
    return f"M{x:.4g} {y:.4g}h{s:.3g}v{s:.3g}h-{s:.3g}z"


def columns(text, x, y, cell):
    """One path for each column of dots."""
    out = []
    for i, ch in enumerate(text):
        for c, bits in enumerate(FONT[ch]):
            out.append("".join(dot(x + (i * 6 + c) * cell, y + r * cell, cell * .82) for r in range(7) if bits >> r & 1))
    return out


def width(text, cell):
    return (len(text) * 6 - 1) * cell


def write(text, x, y, cell, fill, end=False, extra=""):
    if end:
        x -= width(text, cell)
    return f'<path d="{"".join(columns(text, x, y, cell))}" fill="{fill}" {extra}/>'


def printed(text, x, y, cell, fill, start, step):
    """Text that prints a column at a time, then glints now and then."""
    cols = columns(text, x, y, cell)
    return f'<g fill="{fill}">' + "".join(
        f'<path class="p" style="animation-delay:{start + i * step:.2f}s,{4 + i * .03:.2f}s" d="{d}"/>'
        for i, d in enumerate(cols) if d) + "</g>"


def recorder(user, t):
    W, H, L, R = 840, 654, 64, 776
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    best = max(days) or 1

    # the paper: pale bands, and a row of holes down each side
    paper = "".join(f'<rect y="{y}" width="{W}" height="24" fill="{t["band"]}"/>' for y in range(0, 606, 48))
    paper += "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="{t["hole"]}" stroke="{t["edge"]}" stroke-width="1.5"/>'
                     for x in (28, W - 28) for y in range(36, 600, 44))
    paper += f'<path d="M50 0V606M{W - 50} 0V606" stroke="{t["edge"]}" stroke-dasharray="2 6"/>'
    rule = lambda y: f'<path d="M{L} {y}H{R}" stroke="{t["edge"]}" stroke-width="2" stroke-dasharray="2 4"/>'

    # I build apps for how India spends / invests / speaks
    lead, cell = "I BUILD APPS FOR HOW INDIA ", 3.4
    words = "".join(write(w, L + len(lead) * 6 * cell, 206, cell, t["accent"], extra=f'class="w" style="animation-delay:{i * 3}s" opacity="{int(i == 0)}"')
                    for i, w in enumerate(("SPENDS", "INVESTS", "SPEAKS")))

    side = ""
    for i, (n, label) in enumerate(((sum(1 for d in days if d), "ACTIVE DAYS"), (best, "BEST DAY"), (user["pullRequests"]["totalCount"], "PRS MERGED"))):
        y = 286 + i * 47
        side += write(str(n), 586, y, 4, t["ink"], end=True) + write(label, 612, y + 6, 2.4, t["muted"])

    pitch = (R - L) / len(weeks)
    grid, months, seen, clear = "", "", None, 0
    for i, w in enumerate(weeks):
        x = L + i * pitch
        cells = ""
        for d in w["contributionDays"]:
            n = d["contributionCount"]
            look = f'fill="{t["accent"]}" opacity="{(.4, .6, .8, 1)[(n > 3) + (n > 10) + (n > 30)]}"' if n else f'fill="{t["muted"]}" opacity=".17"'
            cells += f'<rect x="{x:.1f}" y="{458 + d["weekday"] * pitch:.1f}" width="{pitch * .8:.1f}" height="{pitch * .8:.1f}" rx="1.5" {look}/>'
        grid += f'<g class="k" style="animation-delay:{2.4 + i * .03:.2f}s,{4.5 + i * .07:.2f}s">{cells}</g>'
        day = date.fromisoformat(w["firstDay"])
        if seen not in (None, day.month) and x > clear and x + 38 < R:
            months += write(f"{day:%b}".upper(), x, 564, 2.2, t["muted"])
            clear = x + 48
        seen = day.month

    tape = "".join(f"^ {p[1]}   " for p in [("", "ALLOTLY")] + PROJECTS[:-1])
    run = len(tape) * 18
    ticker = "".join(write(tape, 20 + run * k, 620, 3, "#ffab6b") for k in (0, 1))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Kalp Patel, with {cal['totalContributions']:,} GitHub contributions in 12 months">
<style>
.p {{ animation: print .05s linear backwards, glint 9s linear infinite }}
.k {{ animation: print .25s linear backwards, dim 7s ease-in-out infinite }}
.w {{ animation: word 9s step-end infinite }}
.head {{ opacity: 0; animation: head 1.65s linear .2s }}
.tape {{ animation: tape {run / 55:.0f}s linear infinite }}
.live {{ animation: live 1.6s ease-in-out infinite }}
@keyframes glint {{ 0%, 5%, 100% {{ fill: {t['ink']} }} 2% {{ fill: {t['accent']} }} }}
@keyframes dim {{ 0%, 12%, 100% {{ opacity: 1 }} 5% {{ opacity: .3 }} }}
@keyframes word {{ 0% {{ opacity: 1 }} 33.33% {{ opacity: 0 }} 100% {{ opacity: 0 }} }}
@keyframes head {{ from {{ opacity: 1; transform: none }} to {{ opacity: 1; transform: translateX({R - L}px) }} }}
@keyframes tape {{ to {{ transform: translateX(-{run}px) }} }}
@keyframes live {{ 50% {{ opacity: .2 }} }}
{MOTION}
</style>
<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{t['bg']}"/>{paper}
{write("KALP / GITHUB", L, 32, 2.5, t['muted'])}
{write("OPEN FOR SUBSCRIPTION", R, 32, 2.5, t['go'], end=True)}<circle class="live" cx="{R - width('OPEN FOR SUBSCRIPTION', 2.5) - 16:.0f}" cy="40.5" r="5.5" fill="{t['go']}"/>
{rule(66)}
{printed("KALP PATEL", L, 92, 12, t['ink'], .2, .028)}
<rect class="head" x="{L - 6}" y="84" width="7" height="100" rx="2" fill="{t['accent']}"/>
{write(lead, L, 206, cell, t['ink'])}{words}
{rule(256)}
{printed(f"{cal['totalContributions']:,}", L, 284, 13, t['ink'], 1.7, .025)}
{write("CONTRIBUTIONS IN 12 MONTHS", L, 398, 2.4, t['muted'])}
{side}
{rule(436)}
{grid}{months}
<rect y="606" width="{W}" height="48" fill="#0c0907"/><g class="tape">{ticker}</g>
</g>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t['edge']}" stroke-width="2"/>
</svg>
"""


def card(project, n, t):
    _, name, one, two, made, icon = project
    rows = icon.split("|")
    art = "".join(f'<g class="c" style="animation-delay:{n * .3 + c * .09:.2f}s"><path d="{"".join(dot(36 + c * 6.6, 45 + r * 6.6, 5.4) for r in range(9) if rows[r][c] == "#")}"/></g>' for c in range(11))
    holes = "".join(f'<circle cx="14" cy="{y}" r="4" fill="{t["hole"]}" stroke="{t["edge"]}"/>' for y in range(21, 140, 27))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 150" width="410" height="150">
<style>
text {{ font: 16px -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['ink']} }}
.c {{ animation: hop 3.6s ease-in-out infinite }}
@keyframes hop {{ 0%, 22%, 100% {{ transform: none }} 10% {{ transform: translateY(-7px) }} }}
{MOTION}
</style>
<rect x="1" y="1" width="408" height="148" rx="12" fill="{t['bg']}" stroke="{t['edge']}" stroke-width="2"/>{holes}
<path d="M26 3V147" stroke="{t['edge']}" stroke-dasharray="2 5"/>
<g fill="{t['accent']}">{art}</g>
{write(name, 130, 26, 3.1, t['ink'])}
<text x="130" y="76">{one}</text><text x="130" y="98">{two}</text>
<text x="130" y="128" style="font-size:14px;fill:{t['muted']}">{made}</text>
<path d="M376 123h14m-6-6l6 6l-6 6" fill="none" stroke="{t['accent']}" stroke-width="2"/>
</svg>
"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)["data"]["user"]


if __name__ == "__main__":
    user = fetch()
    for theme, t in THEMES.items():
        with open(f"art/recorder-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(recorder(user, t))
        for n, project in enumerate(PROJECTS):
            with open(f"art/{project[0]}-{theme}.svg", "w", encoding="utf-8") as f:
                f.write(card(project, n, t))
