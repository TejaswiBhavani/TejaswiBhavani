"""Draws the cards on my profile from live GitHub data. A workflow runs it every day."""

import collections
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = "TejaswiBhavani"
OUT = Path(__file__).parent / "cards"
COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#4b8bbe", "PLpgSQL": "#7a8bb8", "HTML": "#e34c26", "Java": "#b07219",
          "CSS": "#8a5cd0", "Shell": "#89e051", "Astro": "#ff5a03"}


def get(path):
    headers = {"User-Agent": USER, "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + path, headers=headers), timeout=30) as answer:
        return json.load(answer)


def collect():
    since = get(f"/users/{USER}")["created_at"][:4]
    repos = [r for r in get(f"/users/{USER}/repos?per_page=100") if not r["fork"]]
    languages = collections.Counter()
    for repo in repos:
        languages.update(get(f"/repos/{USER}/{repo['name']}/languages"))
    commits, worked_on, page = 0, collections.Counter(), 1
    while page <= 10:
        found = get(f"/search/commits?q=author:{USER}&per_page=100&page={page}")
        commits = found["total_count"]
        worked_on.update(c["repository"]["full_name"] for c in found["items"])
        if page * 100 >= commits:
            break
        page += 1
    pulls = get(f"/search/issues?q=author:{USER}+type:pr")["total_count"]
    return {"since": since, "repos": len(repos), "demos": sum(bool(r["homepage"]) for r in repos), "commits": commits,
            "pulls": pulls, "worked_on": worked_on, "languages": languages}


def card(name, width, height, title, body):
    (OUT / name).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
<style>text{{font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#c9c9c9;font-size:14px}}.t{{fill:#fff;font-size:18px;font-weight:600}}.n{{fill:#fff;font-weight:700}}.e{{text-anchor:end}}.m{{text-anchor:middle}}</style>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="4.5" fill="#151515" stroke="#e4e2e2"/>
<text x="25" y="35" class="t">{escape(title)}</text>
{body}
</svg>
""", encoding="utf-8", newline="\n")


def main():
    d = collect()
    OUT.mkdir(exist_ok=True)

    rows = [("Total commits", d["commits"]), ("Pull requests", d["pulls"]), ("Repositories", d["repos"]), ("Projects with a live demo", d["demos"]), ("Repositories with my commits", len(d["worked_on"]))]
    card("stats.svg", 495, 195, "Tejaswi's GitHub Stats", "\n".join(
        f'<circle cx="31" cy="{62 + i * 27}" r="4" fill="#79ff97"/><text x="48" y="{67 + i * 27}">{k}</text><text x="470" y="{67 + i * 27}" class="n e">{v}</text>' for i, (k, v) in enumerate(rows)))

    total = sum(d["languages"].values())
    top = d["languages"].most_common(6)
    x, bar, legend = 25.0, [], []
    for i, (name, size) in enumerate(top):
        w = 445 * size / sum(s for _, s in top)
        color = COLORS.get(name, "#9f9f9f")
        bar.append(f'<rect x="{x:.1f}" y="55" width="{max(w - 2, 1):.1f}" height="12" fill="{color}"/>')
        left, y = 25 + i % 2 * 230, 100 + i // 2 * 30
        legend.append(f'<circle cx="{left + 6}" cy="{y - 5}" r="6" fill="{color}"/><text x="{left + 20}" y="{y}">{escape(name)} <tspan class="n">{size / total:.1%}</tspan></text>')
        x += w
    card("languages.svg", 495, 195, "Most Used Languages", "\n".join(bar + legend))

    tiles = [("Commits", d["commits"]), ("Pull requests", d["pulls"]), ("Repositories", d["repos"]), ("Live demos", d["demos"]), ("Languages", len([s for s in d["languages"].values() if s / total >= 0.01])), ("Since", d["since"])]
    cup = '<path d="M-13-16h26v9c0 9-5 15-13 15s-13-6-13-15zM-3 8h6v7h-6zM-10 15h20v5h-20zM-13-12h-7c0 8 3 12 9 13M13-12h7c0 8-3 12-9 13" fill="#e5b454" stroke="#e5b454" stroke-width="2" fill-opacity=".95"/>'
    cup = cup.replace("M-13-12h-7c0 8 3 12 9 13M13-12h7c0 8-3 12-9 13", "") + '<path d="M-13-12h-7c0 8 3 12 9 13M13-12h7c0 8-3 12-9 13" fill="none" stroke="#e5b454" stroke-width="3"/>'
    card("trophies.svg", 1000, 190, "Milestones so far", "\n".join(
        f'<g transform="translate({25 + i * 160} 55)"><rect width="150" height="112" rx="6" fill="#1f2127"/><g transform="translate(75 30)">{cup}</g><text x="75" y="78" class="n m" style="font-size:20px">{v}</text><text x="75" y="99" class="m">{k}</text></g>' for i, (k, v) in enumerate(tiles)))

    best = d["worked_on"].most_common(5)
    card("top-repos.svg", 1000, 60 + len(best) * 32, "Top Contributed Repositories", "\n".join(
        f'<text x="25" y="{72 + i * 32}">{escape(name.removeprefix(USER + "/"))}</text><rect x="390" y="{61 + i * 32}" width="{470 * n / best[0][1]:.0f}" height="12" rx="3" fill="#3178c6"/><text x="975" y="{72 + i * 32}" class="n e">{n} commits</text>' for i, (name, n) in enumerate(best)))
    print({k: v for k, v in d.items() if k not in ("languages", "worked_on")}, top, best)


if __name__ == "__main__":
    main()
