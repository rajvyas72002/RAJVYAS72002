"""Neofetch-style info card SVG. Rows fade and slide in on a stagger.

Usage:
    python scripts/make_info_card.py            -> info-card.svg (animated)
    STATIC=1 python scripts/make_info_card.py   -> frozen final frame
"""
import os
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path("info-card.svg")

# Same displayed height as the portrait: portrait is 388x391 shown at 370 wide.
W = 490
H = round(370 * 391 / 388)

USER, HOST = "raj", "jodhpur"
ROWS = [
    ("Role", "AI Engineer · Python Developer"),
    ("Now", "Assistant Engineer @ Genus Power Infra"),
    ("Work", "smart-meter data pipelines, NOMC automation"),
    ("Prev", "NetParam (CV intern) · Anand Rathi IT (AIOps)"),
    ("Vision", "PyTorch · OpenCV · YOLO · Deep SORT"),
    ("LLMs", "LangChain · RAG · OpenAI · Ollama"),
    ("Backend", "FastAPI · PostgreSQL · Redis · Docker"),
    ("Award", "TechVerse 2026 winner · AI RCA system"),
    ("Shipped", "Vault RAG (212 tests) · AutoTrack AI"),
    ("Edu", "MCA, AI & ML · JIET Jodhpur"),
    ("Off-code", "ex national badminton · reels @ Rajedits"),
    ("Status", "open to AI engineer roles"),
]

BG, BORDER, DIM, FG = "#0d1117", "#30363d", "#8b949e", "#c9d1d9"
GREEN, BLUE = "#39d353", "#58a6ff"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
PALETTE = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353", "#69f0a0", "#58a6ff", "#d2a8ff"]

START, STEP, DUR = 0.5, 0.18, 0.45


def main() -> None:
    static = os.environ.get("STATIC") == "1"
    x_key, x_val = 22, 116
    top = 58
    row_h = (H - top - 52) / len(ROWS)

    css = ""
    if not static:
        css = (
            "<style>"
            ".r{opacity:0;animation:in %.2fs ease-out forwards}"
            "@keyframes in{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:translateX(0)}}"
            "</style>" % DUR
        )

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Raj Vyas info card">',
        css,
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        '<circle cx="16" cy="11" r="4" fill="#ff5f56"/><circle cx="29" cy="11" r="4" fill="#ffbd2e"/><circle cx="42" cy="11" r="4" fill="#27c93f"/>',
        f'<text x="{W / 2:.0f}" y="14.5" fill="{DIM}" font-family="{FONT}" font-size="9" text-anchor="middle">{USER}@{HOST}: ~ $ neofetch</text>',
        f'<g font-family="{FONT}" font-size="12.5">',
    ]

    def row(i: int, inner: str) -> str:
        if static:
            return f"<g>{inner}</g>"
        return f'<g class="r" style="animation-delay:{START + i * STEP:.2f}s">{inner}</g>'

    head = (
        f'<text x="{x_key}" y="{top - 14}"><tspan fill="{GREEN}" font-weight="700">{USER}</tspan>'
        f'<tspan fill="{FG}">@</tspan><tspan fill="{GREEN}" font-weight="700">{HOST}</tspan></text>'
        f'<text x="{x_key}" y="{top}" fill="{DIM}">{"-" * 11}</text>'
    )
    out.append(row(0, head))

    for i, (k, v) in enumerate(ROWS, start=1):
        y = top + i * row_h
        inner = (
            f'<text x="{x_key}" y="{y:.1f}" fill="{BLUE}" font-weight="700">{escape(k)}</text>'
            f'<text x="{x_key + 72}" y="{y:.1f}" fill="{DIM}">:</text>'
            f'<text x="{x_val}" y="{y:.1f}" fill="{FG}">{escape(v)}</text>'
        )
        out.append(row(i, inner))

    # neofetch colour blocks
    by = H - 34
    blocks = "".join(
        f'<rect x="{x_key + j * 26}" y="{by}" width="22" height="14" rx="3" fill="{c}"/>' for j, c in enumerate(PALETTE)
    )
    cursor = ""
    if not static:
        cursor = (
            f'<rect x="{x_key + len(PALETTE) * 26 + 8}" y="{by}" width="8" height="14" fill="{GREEN}">'
            '<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/></rect>'
        )
    out.append(row(len(ROWS) + 1, blocks + cursor))
    out += ["</g>", "</svg>"]
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"saved {OUT} {W}x{H} static={static}")


if __name__ == "__main__":
    main()
