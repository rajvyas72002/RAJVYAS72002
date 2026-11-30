"""Render data/contributions.json as an animated contribution heatmap SVG.

53 weeks x 7 days of rounded boxes on a green ramp, revealed with a diagonal
slide-down, plus a Less -> More legend and a stats footer.

Usage:
    python scripts/render_heatmap_svg.py            -> contrib-heatmap.svg
    STATIC=1 python scripts/render_heatmap_svg.py   -> frozen final frame
"""
import json
import os
from datetime import date, timedelta
from pathlib import Path

SRC = Path("data/contributions.json")
OUT = Path("contrib-heatmap.svg")

PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353", "#69f0a0"]
BG, BORDER, DIM, FG, GREEN = "#0d1117", "#30363d", "#8b949e", "#c9d1d9", "#39d353"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

W = 860
LEFT, RIGHT, TOP = 46, 18, 64
WEEKS = 53
STEP = (W - LEFT - RIGHT) / WEEKS
CELL = STEP - 3
GRID_H = 7 * STEP
H = int(TOP + GRID_H + 92)


def level_for(count: int, thresholds: list[int]) -> int:
    if count <= 0:
        return 0
    for i, t in enumerate(thresholds, start=1):
        if count <= t:
            return i
    return len(PALETTE) - 1


def days_label(n: int) -> str:
    return f"{n} day" if n == 1 else f"{n} days"


def main() -> None:
    static = os.environ.get("STATIC") == "1"
    data = json.loads(SRC.read_text(encoding="utf-8"))
    days = data["days"][-WEEKS * 7 :]
    st = data["stats"]

    # Quantile thresholds over non-zero days -> 5 non-empty shades
    nz = sorted(d["count"] for d in days if d["count"] > 0) or [1]
    q = lambda p: nz[min(len(nz) - 1, int(p * len(nz)))]
    thresholds = [q(0.2), q(0.45), q(0.7), q(0.9)]

    # Align first column to Sunday like GitHub
    first = date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # Sunday = 0

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub contributions of {data["user"]}">',
    ]
    if not static:
        out.append(
            "<style>.c{opacity:0;animation:drop .5s ease-out forwards}"
            "@keyframes drop{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:translateY(0)}}"
            ".f{opacity:0;animation:fade .6s ease-out forwards}@keyframes fade{to{opacity:1}}</style>"
        )
    out += [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        '<circle cx="16" cy="11" r="4" fill="#ff5f56"/><circle cx="29" cy="11" r="4" fill="#ffbd2e"/><circle cx="42" cy="11" r="4" fill="#27c93f"/>',
        f'<text x="{W / 2:.0f}" y="14.5" fill="{DIM}" font-family="{FONT}" font-size="9" text-anchor="middle">raj@jodhpur: ~ $ git log --since="1 year ago" | heatmap</text>',
        f'<g font-family="{FONT}">',
        f'<text x="{LEFT}" y="40" fill="{FG}" font-size="13"><tspan fill="{GREEN}" font-weight="700">{st["total"]:,}</tspan> contributions in the last year</text>',
        f'<text x="{W - RIGHT}" y="40" fill="{DIM}" font-size="10" text-anchor="end">updated {data["updated"]}</text>',
    ]

    # Day labels
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{LEFT - 8}" y="{TOP + r * STEP + CELL * 0.8:.1f}" fill="{DIM}" font-size="9" text-anchor="end">{name}</text>')

    # Cells grouped by diagonal so the reveal sweeps top-left -> bottom-right
    diagonals: dict[int, list[str]] = {}
    last_month = None
    last_label_x = -999.0
    for i, d in enumerate(days):
        slot = i + offset
        wk, dow = divmod(slot, 7)
        if wk >= WEEKS:
            break
        x = LEFT + wk * STEP
        y = TOP + dow * STEP
        lvl = level_for(d["count"], thresholds)
        title = f'{d["count"]} on {d["date"]}'
        diagonals.setdefault(wk + dow, []).append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{CELL:.1f}" height="{CELL:.1f}" rx="2.5" fill="{PALETTE[lvl]}"><title>{title}</title></rect>'
        )
        month = d["date"][:7]
        if dow == 0 and month != last_month:
            last_month = month
            # skip labels that would collide with the previous one
            if x - last_label_x >= 3 * STEP and wk < WEEKS - 2:
                label = date.fromisoformat(d["date"]).strftime("%b")
                out.append(f'<text x="{x:.1f}" y="{TOP - 7}" fill="{DIM}" font-size="9">{label}</text>')
                last_label_x = x

    for k in sorted(diagonals):
        cls = "" if static else f' class="c" style="animation-delay:{0.2 + k * 0.035:.3f}s"'
        out.append(f"<g{cls}>{''.join(diagonals[k])}</g>")

    # Legend
    ly = TOP + GRID_H + 14
    lx = W - RIGHT - (len(PALETTE) * 14 + 70)
    fade = "" if static else ' class="f" style="animation-delay:2.4s"'
    legend = [f'<text x="{lx}" y="{ly + 9}" fill="{DIM}" font-size="9">Less</text>']
    for j, c in enumerate(PALETTE):
        legend.append(f'<rect x="{lx + 30 + j * 14}" y="{ly}" width="11" height="11" rx="2" fill="{c}"/>')
    legend.append(f'<text x="{lx + 34 + len(PALETTE) * 14}" y="{ly + 9}" fill="{DIM}" font-size="9">More</text>')
    out.append(f"<g{fade}>{''.join(legend)}</g>")

    # Stats footer
    busiest = max(st["months"].items(), key=lambda kv: kv[1]) if st["months"] else ("-", 0)
    busiest_label = date.fromisoformat(busiest[0] + "-01").strftime("%b %Y") if busiest[0] != "-" else "-"
    best = st["best_day"]
    best_label = date.fromisoformat(best["date"]).strftime("%d %b %Y")
    items = [
        ("current streak", days_label(st["current_streak"])),
        ("longest streak", days_label(st["longest_streak"])),
        ("best day", f'{best["count"]} · {best_label}'),
        ("busiest month", f"{busiest[1]} · {busiest_label}"),
        ("active days", f'{st["active_days"]}'),
    ]
    fy = H - 26
    col = (W - LEFT - RIGHT) / len(items)
    fade = "" if static else ' class="f" style="animation-delay:2.7s"'
    footer = []
    for j, (k, v) in enumerate(items):
        x = LEFT + j * col
        footer.append(f'<text x="{x:.0f}" y="{fy - 14}" fill="{DIM}" font-size="9">{k}</text>')
        footer.append(f'<text x="{x:.0f}" y="{fy + 2}" fill="{FG}" font-size="12.5" font-weight="700">{v}</text>')
    out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{fy - 32}" y2="{fy - 32}" stroke="{BORDER}"/>')
    out.append(f"<g{fade}>{''.join(footer)}</g>")
    out += ["</g>", "</svg>"]

    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"saved {OUT} {W}x{H} static={static}")


if __name__ == "__main__":
    main()
"""Render data/contributions.json as an animated contribution heatmap SVG.

53 weeks x 7 days of rounded boxes on a green ramp, revealed with a diagonal
slide-down, plus a Less -> More legend and a stats footer.

Usage:
    python scripts/render_heatmap_svg.py            -> contrib-heatmap.svg
    STATIC=1 python scripts/render_heatmap_svg.py   -> frozen final frame
"""
import json
import os
from datetime import date, timedelta
from pathlib import Path

SRC = Path("data/contributions.json")
OUT = Path("contrib-heatmap.svg")

PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353", "#69f0a0"]
BG, BORDER, DIM, FG, GREEN = "#0d1117", "#30363d", "#8b949e", "#c9d1d9", "#39d353"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

W = 860
LEFT, RIGHT, TOP = 46, 18, 64
WEEKS = 53
STEP = (W - LEFT - RIGHT) / WEEKS
CELL = STEP - 3
GRID_H = 7 * STEP
H = int(TOP + GRID_H + 92)


def level_for(count: int, thresholds: list[int]) -> int:
    if count <= 0:
        return 0
    for i, t in enumerate(thresholds, start=1):
        if count <= t:
            return i
    return len(PALETTE) - 1


def main() -> None:
    static = os.environ.get("STATIC") == "1"
    data = json.loads(SRC.read_text(encoding="utf-8"))
    days = data["days"][-WEEKS * 7 :]
    st = data["stats"]

    # Quantile thresholds over non-zero days -> 5 non-empty shades
    nz = sorted(d["count"] for d in days if d["count"] > 0) or [1]
    q = lambda p: nz[min(len(nz) - 1, int(p * len(nz)))]
    thresholds = [q(0.2), q(0.45), q(0.7), q(0.9)]

    # Align first column to Sunday like GitHub
    first = date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # Sunday = 0

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub contributions of {data["user"]}">',
    ]
    if not static:
        out.append(
            "<style>.c{opacity:0;animation:drop .5s ease-out forwards}"
            "@keyframes drop{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:translateY(0)}}"
            ".f{opacity:0;animation:fade .6s ease-out forwards}@keyframes fade{to{opacity:1}}</style>"
        )
    out += [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        '<circle cx="16" cy="11" r="4" fill="#ff5f56"/><circle cx="29" cy="11" r="4" fill="#ffbd2e"/><circle cx="42" cy="11" r="4" fill="#27c93f"/>',
        f'<text x="{W / 2:.0f}" y="14.5" fill="{DIM}" font-family="{FONT}" font-size="9" text-anchor="middle">raj@jodhpur: ~ $ git log --since="1 year ago" | heatmap</text>',
        f'<g font-family="{FONT}">',
        f'<text x="{LEFT}" y="40" fill="{FG}" font-size="13"><tspan fill="{GREEN}" font-weight="700">{st["total"]:,}</tspan> contributions in the last year</text>',
        f'<text x="{W - RIGHT}" y="40" fill="{DIM}" font-size="10" text-anchor="end">updated {data["updated"]}</text>',
    ]

    # Day labels
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{LEFT - 8}" y="{TOP + r * STEP + CELL * 0.8:.1f}" fill="{DIM}" font-size="9" text-anchor="end">{name}</text>')

    # Cells grouped by diagonal so the reveal sweeps top-left -> bottom-right
    diagonals: dict[int, list[str]] = {}
    last_month = None
    last_label_x = -999.0
    for i, d in enumerate(days):
        slot = i + offset
        wk, dow = divmod(slot, 7)
        if wk >= WEEKS:
            break
        x = LEFT + wk * STEP
        y = TOP + dow * STEP
        lvl = level_for(d["count"], thresholds)
        title = f'{d["count"]} on {d["date"]}'
        diagonals.setdefault(wk + dow, []).append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{CELL:.1f}" height="{CELL:.1f}" rx="2.5" fill="{PALETTE[lvl]}"><title>{title}</title></rect>'
        )
        month = d["date"][:7]
        if dow == 0 and month != last_month:
            last_month = month
            # skip labels that would collide with the previous one
            if x - last_label_x >= 3 * STEP and wk < WEEKS - 2:
                label = date.fromisoformat(d["date"]).strftime("%b")
                out.append(f'<text x="{x:.1f}" y="{TOP - 7}" fill="{DIM}" font-size="9">{label}</text>')
                last_label_x = x

    for k in sorted(diagonals):
        cls = "" if static else f' class="c" style="animation-delay:{0.2 + k * 0.035:.3f}s"'
        out.append(f"<g{cls}>{''.join(diagonals[k])}</g>")

    # Legend
    ly = TOP + GRID_H + 14
    lx = W - RIGHT - (len(PALETTE) * 14 + 70)
    fade = "" if static else ' class="f" style="animation-delay:2.4s"'
    legend = [f'<text x="{lx}" y="{ly + 9}" fill="{DIM}" font-size="9">Less</text>']
    for j, c in enumerate(PALETTE):
        legend.append(f'<rect x="{lx + 30 + j * 14}" y="{ly}" width="11" height="11" rx="2" fill="{c}"/>')
    legend.append(f'<text x="{lx + 34 + len(PALETTE) * 14}" y="{ly + 9}" fill="{DIM}" font-size="9">More</text>')
    out.append(f"<g{fade}>{''.join(legend)}</g>")

    # Stats footer
    busiest = max(st["months"].items(), key=lambda kv: kv[1]) if st["months"] else ("-", 0)
    busiest_label = date.fromisoformat(busiest[0] + "-01").strftime("%b %Y") if busiest[0] != "-" else "-"
    best = st["best_day"]
    best_label = date.fromisoformat(best["date"]).strftime("%d %b %Y")
    items = [
        ("current streak", f'{st["current_streak"]} days'),
        ("longest streak", f'{st["longest_streak"]} days'),
        ("best day", f'{best["count"]} · {best_label}'),
        ("busiest month", f"{busiest[1]} · {busiest_label}"),
        ("active days", f'{st["active_days"]}'),
    ]
    fy = H - 26
    col = (W - LEFT - RIGHT) / len(items)
    fade = "" if static else ' class="f" style="animation-delay:2.7s"'
    footer = []
    for j, (k, v) in enumerate(items):
        x = LEFT + j * col
        footer.append(f'<text x="{x:.0f}" y="{fy - 14}" fill="{DIM}" font-size="9">{k}</text>')
        footer.append(f'<text x="{x:.0f}" y="{fy + 2}" fill="{FG}" font-size="12.5" font-weight="700">{v}</text>')
    out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{fy - 32}" y2="{fy - 32}" stroke="{BORDER}"/>')
    out.append(f"<g{fade}>{''.join(footer)}</g>")
    out += ["</g>", "</svg>"]

    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"saved {OUT} {W}x{H} static={static}")


if __name__ == "__main__":
    main()
