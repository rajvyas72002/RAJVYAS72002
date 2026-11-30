"""Turn the prepped photo into an animated ASCII-portrait SVG.

Each row is revealed by a left-to-right clip wipe with a block cursor on the
wipe edge. Rows are staggered top to bottom, play once and freeze.

Usage:
    python scripts/make_ascii_svg.py            -> raj-ascii.svg (animated)
    STATIC=1 python scripts/make_ascii_svg.py   -> frozen final frame
"""
import os
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image

SRC = Path("assets/photo-prepped.png")
OUT = Path("raj-ascii.svg")

COLS, ROWS = 100, 53
# Sparse -> dense. Light glyphs on a dark card, so bright skin gets dense
# glyphs and dark hair/clothes get sparse ones (a "positive" image).
RAMP = " .`:-=+*cs#%@"
BG_CUTOFF = 247  # pure-white background pixels become spaces
GAMMA = 1.35

CHAR_W, ROW_H, FONT = 3.6, 6.55, 6.4
PAD_X, PAD_TOP, PAD_BOTTOM, BAR = 14, 10, 12, 22
W = PAD_X * 2 + COLS * CHAR_W
H = BAR + PAD_TOP + ROWS * ROW_H + PAD_BOTTOM

ROW_DUR, ROW_GAP, START = 0.32, 0.055, 0.3
BG, BORDER, FG, DIM = "#0d1117", "#30363d", "#c9d1d9", "#8b949e"


def to_ascii(img: Image.Image) -> list[str]:
    gray = img.convert("L")
    # Background mask from the full-res image, downsampled: a cell is background
    # when nearly all of its pixels are pure white.
    mask_full = (np.asarray(gray) >= BG_CUTOFF).astype(np.uint8) * 255
    bg = np.asarray(Image.fromarray(mask_full).resize((COLS, ROWS), Image.BOX)) > 110
    # Brightness of the subject only, stretched to the full range
    small = np.asarray(gray.resize((COLS, ROWS), Image.LANCZOS), dtype=np.float32)
    subj = small[~bg]
    lo, hi = np.percentile(subj, 2), np.percentile(subj, 98)
    norm = np.clip((small - lo) / max(hi - lo, 1), 0, 1) ** GAMMA
    lines = []
    for r in range(ROWS):
        chars = []
        for c in range(COLS):
            if bg[r, c]:
                chars.append(" ")
            else:
                # brighter pixel -> denser glyph; subject is never fully blank
                idx = 1 + int(norm[r, c] * (len(RAMP) - 2) + 0.5)
                chars.append(RAMP[idx])
        lines.append("".join(chars).rstrip())
    return lines


def build_svg(lines: list[str], static: bool) -> str:
    text_w = COLS * CHAR_W
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" role="img" aria-label="ASCII portrait of Raj Vyas">',
        "<defs>",
    ]
    if not static:
        for i in range(ROWS):
            y = BAR + PAD_TOP + i * ROW_H
            b = START + i * ROW_GAP
            out.append(
                f'<clipPath id="r{i}"><rect x="{PAD_X}" y="{y:.2f}" height="{ROW_H + 0.5:.2f}" width="0">'
                f'<animate attributeName="width" from="0" to="{text_w:.1f}" begin="{b:.3f}s" dur="{ROW_DUR}s" fill="freeze"/>'
                "</rect></clipPath>"
            )
    out += [
        "</defs>",
        f'<rect x="0.5" y="0.5" width="{W - 1:.0f}" height="{H - 1:.0f}" rx="10" fill="{BG}" stroke="{BORDER}"/>',
        f'<circle cx="16" cy="11" r="4" fill="#ff5f56"/><circle cx="29" cy="11" r="4" fill="#ffbd2e"/><circle cx="42" cy="11" r="4" fill="#27c93f"/>',
        f'<text x="{W / 2:.0f}" y="14.5" fill="{DIM}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9" text-anchor="middle">raj@jodhpur: ~/portrait.txt</text>',
        f'<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="{FONT}" fill="{FG}" xml:space="preserve" style="white-space:pre">',
    ]
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        y = BAR + PAD_TOP + i * ROW_H + ROW_H * 0.8
        # Browsers collapse runs of spaces inside <img> SVGs, so offset the
        # leading blanks with x and turn inner spaces into no-break spaces.
        lead = len(line) - len(line.lstrip(" "))
        body = line.lstrip(" ").replace(" ", "\u00a0")
        x = PAD_X + lead * CHAR_W
        length = len(body) * CHAR_W
        clip = "" if static else f' clip-path="url(#r{i})"'
        out.append(
            f'<text x="{x:.1f}" y="{y:.2f}" textLength="{length:.1f}" lengthAdjust="spacingAndGlyphs"{clip}>{escape(body)}</text>'
        )
        if not static:
            b = START + i * ROW_GAP
            top = BAR + PAD_TOP + i * ROW_H
            out.append(
                f'<rect y="{top:.2f}" width="{CHAR_W:.1f}" height="{ROW_H:.2f}" fill="#39d353" opacity="0" x="{PAD_X}">'
                f'<set attributeName="opacity" to="0.9" begin="{b:.3f}s"/>'
                f'<animate attributeName="x" from="{PAD_X}" to="{PAD_X + text_w:.1f}" begin="{b:.3f}s" dur="{ROW_DUR}s" fill="freeze"/>'
                f'<set attributeName="opacity" to="0" begin="{b + ROW_DUR:.3f}s"/>'
                "</rect>"
            )
    out += ["</g>", "</svg>"]
    return "\n".join(out)


def main() -> None:
    static = os.environ.get("STATIC") == "1"
    lines = to_ascii(Image.open(SRC))
    OUT.write_text(build_svg(lines, static), encoding="utf-8")
    total = START + ROWS * ROW_GAP + ROW_DUR
    print(f"saved {OUT}  viewBox {W:.0f}x{H:.0f}  animation {total:.1f}s  static={static}")


if __name__ == "__main__":
    main()
