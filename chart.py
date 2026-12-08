"""Draws the chart at the top of the profile from live GitHub numbers. Standard library only.

Needs GITHUB_TOKEN. Writes chart-dark.svg and chart-light.svg.
"""

import json
import os
import urllib.request
from datetime import date

USER = "kalp-cg"
QUERY = """query($login: String!) { user(login: $login) {
  createdAt
  repositories(privacy: PUBLIC, ownerAffiliations: OWNER) { totalCount }
  pullRequests(states: MERGED) { totalCount }
  contributionsCollection { contributionCalendar {
    totalContributions weeks { firstDay contributionDays { contributionCount } } } } } }"""

THEMES = {
    "dark": dict(bg="#17110e", edge="#3a2a22", ink="#fbefe6", muted="#b89f90", accent="#ee8051", go="#63d297"),
    "light": dict(bg="#fcf4ec", edge="#ead8c8", ink="#2a1712", muted="#785f50", accent="#b9522b", go="#157a45"),
}
W, H = 1000, 596
LEFT, RIGHT, TOP, BASE = 48, 940, 256, 426  # the chart area


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)["data"]["user"]


def draw(user, t):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [(date.fromisoformat(w["firstDay"]), sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in calendar["weeks"]]
    total = calendar["totalContributions"]
    x = [LEFT + (RIGHT - LEFT) * i / (len(weeks) - 1) for i in range(len(weeks))]
    running, y = 0, []
    for _, n in weeks:
        running += n
        y.append(BASE - (BASE - TOP) * running / max(total, 1))
    line = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in zip(x, y))
    peak = max(n for _, n in weeks) or 1
    bars = "".join(f'<rect x="{a - 5:.1f}" y="{BASE - 70 * n / peak:.1f}" width="11" height="{70 * n / peak:.1f}" rx="1.5"/>'
                   for a, (_, n) in zip(x, weeks) if n)
    months, last = "", None
    for a, (day, _) in zip(x, weeks):
        if day.month != last and last is not None and a < RIGHT - 10:
            months += f'<text x="{a:.1f}" y="458" text-anchor="middle">{day:%b}</text>'
        last = day.month
    stats = [(f"{total:,}", "contributions in a year"), (str(user["pullRequests"]["totalCount"]), "pull requests merged"),
             (str(user["repositories"]["totalCount"]), "public repositories")]
    cols = "".join(f'<text x="{48 + 330 * i}" y="528" class="num">{n}</text><text x="{48 + 330 * i}" y="560" class="small">{label}</text>'
                   for i, (n, label) in enumerate(stats))
    listed = date.fromisoformat(user["createdAt"][:10]).strftime("%B %Y")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Kalp Patel</title>
<desc id="d">Kalp Patel as an IPO. {total:,} GitHub contributions in the last 12 months, drawn as a stock chart.</desc>
<style>
text {{ font-family: -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {t['ink']}; }}
.small, .axis text {{ font-size: 22px; fill: {t['muted']}; }}
.num {{ font-size: 42px; font-weight: 700; }}
.line {{ fill: none; stroke: {t['accent']}; stroke-width: 5; stroke-linejoin: round; stroke-linecap: round; stroke-dasharray: 1; animation: draw 2.4s ease-out both; }}
.pulse {{ animation: pulse 2s ease-in-out 2.6s infinite; }}
@keyframes draw {{ from {{ stroke-dashoffset: 1; }} to {{ stroke-dashoffset: 0; }} }}
@keyframes pulse {{ 50% {{ opacity: .35; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t['accent']}" stop-opacity=".28"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></linearGradient></defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="{t['bg']}" stroke="{t['edge']}" stroke-width="1.5"/>
<text x="45" y="104" font-size="76" font-weight="800" letter-spacing="-2">Kalp Patel</text>
<text x="48" y="156" font-size="29" fill="{t['ink']}">I build apps for how India spends, invests and speaks.</text>
<text x="952" y="72" text-anchor="end" font-size="22" font-weight="700" style="fill:{t['go']}"><tspan class="pulse">●</tspan>  OPEN FOR SUBSCRIPTION</text>
<text x="952" y="104" text-anchor="end" class="small">roles, collabs, hackathons</text>
<g fill="{t['muted']}" opacity=".3">{bars}</g>
<path d="{line} L{RIGHT} {BASE} L{LEFT} {BASE} Z" fill="url(#a)"/>
<path d="M{LEFT} {BASE} H{RIGHT}" stroke="{t['edge']}" stroke-width="1.5"/>
<path d="{line}" fill="none" stroke="{t['accent']}" stroke-width="5" stroke-linejoin="round" opacity=".55"/>
<path d="{line}" pathLength="1" class="line"/>
<g><circle cx="{RIGHT}" cy="{y[-1]:.1f}" r="9" fill="{t['accent']}"/></g>
<text x="48" y="228" class="small"><tspan style="fill:{t['ink']}" font-weight="700">KALP</tspan> · listed on GitHub, {listed}</text>
<g class="axis">{months}</g>
{cols}
</svg>
"""


if __name__ == "__main__":
    user = fetch()
    for name, theme in THEMES.items():
        with open(f"chart-{name}.svg", "w", encoding="utf-8") as f:
            f.write(draw(user, theme))
