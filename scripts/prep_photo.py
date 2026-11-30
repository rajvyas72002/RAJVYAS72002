"""Prepare a portrait photo for ASCII conversion.

Steps: remove background (rembg, optional) -> composite on pure white ->
crop to the subject -> boost local contrast with CLAHE -> save grayscale PNG.

Usage:
    python scripts/prep_photo.py assets/source-photo.webp [assets/photo-prepped.png]
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

# Final crop aspect (width / height). Matches 100 cols x 53 rows of glyphs
# where one glyph cell is ~0.55 wide per 1.0 tall.
TARGET_ASPECT = (100 * 0.55) / 53
# Fraction of the subject's height to keep (from the top of the head down)
KEEP_HEIGHT = 0.70


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "assets/source-photo.webp")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "assets/photo-prepped.png")

    img = Image.open(src).convert("RGBA")
    try:
        from rembg import remove  # heavy dependency, only needed for raw photos

        img = remove(img)
        print("background removed with rembg")
    except ImportError:
        print("rembg not installed - assuming the background is already removed")

    white = Image.new("RGBA", img.size, (255, 255, 255, 255))
    white.alpha_composite(img)
    rgb = np.array(white.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    # Bounding box of the subject (anything not near-white)
    # (ignore faint halo pixels: a row/column counts only if it has real content)
    solid = gray < 200
    rows = np.where(solid.sum(axis=1) > 0.01 * gray.shape[1])[0]
    cols = np.where(solid.sum(axis=0) > 0.01 * gray.shape[0])[0]
    x0, x1, y0, y1 = cols.min(), cols.max(), rows.min(), rows.max()
    pad = int(0.02 * (y1 - y0))
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(gray.shape[1], x1 + pad), min(gray.shape[0], y1 + pad)
    # Keep head + upper chest: drop the lower part of the torso so the face is big
    y1 = y0 + int((y1 - y0) * KEEP_HEIGHT)

    # Widen or shorten the box to the target aspect, centred on the subject
    w, h = x1 - x0, y1 - y0
    if w / h < TARGET_ASPECT:
        new_w = int(h * TARGET_ASPECT)
        cx = (x0 + x1) // 2
        x0 = max(0, cx - new_w // 2)
        x1 = min(gray.shape[1], x0 + new_w)
    else:
        # Too wide (shoulders): trim the sides, keeping the head centred
        new_w = int(h * TARGET_ASPECT)
        head = gray[y0 : y0 + h // 3, x0:x1] < 240
        cx = x0 + int(np.mean(np.where(head)[1]))
        x0 = max(0, cx - new_w // 2)
        x1 = min(gray.shape[1], x0 + new_w)
    crop = rgb[y0:y1, x0:x1]

    # Local contrast boost on the L channel only
    lab = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(l)
    boosted = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2RGB)

    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(cv2.cvtColor(boosted, cv2.COLOR_RGB2GRAY)).save(out)
    print(f"saved {out} ({x1 - x0}x{y1 - y0})")


if __name__ == "__main__":
    main()
