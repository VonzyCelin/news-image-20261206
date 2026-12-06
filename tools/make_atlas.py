#!/usr/bin/env python3
"""Build-time tool: bake glyph atlases from Liberation fonts (Pillow).

Runs only now, on the builder's machine. `main.py` never touches Pillow or
the system fonts: it reads the atlas PNG + JSON pairs this script writes
into assets/ and blits glyphs onto its own canvas. The atlases are committed
so the graded run needs nothing but the repository.

Fonts: Liberation Serif / Liberation Sans, SIL Open Font License 1.1
(see assets/README.md). Glyphs are rendered white-on-black greyscale;
main.py treats the pixel value as alpha and tints it with the text colour.

Usage:  python3 tools/make_atlas.py
Writes: assets/atlas_<name>.png + assets/atlas_<name>.json
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")

FONT_DIR = "/usr/share/fonts/truetype/liberation"
SERIF = os.path.join(FONT_DIR, "LiberationSerif-Regular.ttf")
SERIF_BOLD = os.path.join(FONT_DIR, "LiberationSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "LiberationSans-Regular.ttf")
SANS_BOLD = os.path.join(FONT_DIR, "LiberationSans-Bold.ttf")

# (atlas name, font file, pixel size)
SPECS = [
    ("masthead", SERIF_BOLD, 54),
    ("lead_head", SERIF_BOLD, 36),
    ("card_head", SERIF_BOLD, 23),
    ("lead_body", SERIF, 20),
    ("card_body", SERIF, 16),
    ("tag", SANS_BOLD, 13),
    ("label", SANS_BOLD, 15),
    ("body_sans", SANS, 15),
    ("small", SANS, 12),
    ("stat", SANS_BOLD, 19),
]

# Printable ASCII plus the punctuation the copy uses.
EXTRA = "—–·°€’‘“”×−…"
CHARS = "".join(chr(c) for c in range(32, 127)) + EXTRA

PAD = 2          # padding around each glyph in the atlas
ATLAS_W = 1024   # atlas width; rows wrap when full


def measure(font):
    """Per-glyph metrics from Pillow: bbox relative to the anchor point."""
    info = {}
    for ch in CHARS:
        left, top, right, bottom = font.getbbox(ch)
        info[ch] = {
            "bbox": (left, top, right, bottom),
            "w": right - left,
            "h": bottom - top,
            "advance": round(font.getlength(ch), 3),
        }
    return info


def pack_rows(info):
    """Greedy row packing. A row spans the full vertical extent of its
    glyphs (bbox top..bottom) so descenders never get clipped."""
    rows, cur = [], []
    cur_w = PAD
    top, bottom = 0, 0
    for ch in CHARS:
        gw = info[ch]["w"] + PAD * 2
        if cur and cur_w + gw > ATLAS_W:
            rows.append((cur, top, bottom))
            cur, cur_w, top, bottom = [], PAD, 0, 0
        cur.append(ch)
        cur_w += gw
        top = min(top, info[ch]["bbox"][1])
        bottom = max(bottom, info[ch]["bbox"][3])
    if cur:
        rows.append((cur, top, bottom))
    return rows


def build(name, font_path, size):
    font = ImageFont.truetype(font_path, size)
    info = measure(font)
    rows = pack_rows(info)

    total_h = sum(b - t + PAD * 2 for _, t, b in rows) + PAD
    atlas = Image.new("L", (ATLAS_W, total_h), 0)
    draw = ImageDraw.Draw(atlas)

    ascent, descent = font.getmetrics()
    glyphs = {}
    y = PAD
    for row_chars, row_top, row_bottom in rows:
        row_h = row_bottom - row_top + PAD * 2
        anchor_y = y + PAD - row_top  # baseline anchor for this row
        x = PAD
        for ch in row_chars:
            draw.text((x + PAD, anchor_y), ch, font=font, fill=255)
            left, top, right, bottom = info[ch]["bbox"]
            glyphs[ch] = {
                "x": x + PAD + left,
                "y": anchor_y + top,
                "w": right - left,
                "h": bottom - top,
                "dx": left,   # ink offset from the pen position
                "dy": top,    # ink offset from (baseline - ascent)
                "advance": info[ch]["advance"],
            }
            x += info[ch]["w"] + PAD * 2
        y += row_h

    png_path = os.path.join(ASSETS, "atlas_%s.png" % name)
    json_path = os.path.join(ASSETS, "atlas_%s.json" % name)
    atlas.save(png_path, optimize=True)
    meta = {
        "font": os.path.basename(font_path),
        "size": size,
        "ascent": ascent,
        "descent": descent,
        "line_height": ascent + descent,
        "glyphs": glyphs,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))
    print("%s: %dx%d %d KiB, %d glyphs" % (
        name, atlas.size[0], atlas.size[1],
        os.path.getsize(png_path) // 1024, len(glyphs)))


def main():
    os.makedirs(ASSETS, exist_ok=True)
    for name, path, size in SPECS:
        if not os.path.exists(path):
            print("MISSING FONT: %s" % path, file=sys.stderr)
            sys.exit(1)
        build(name, path, size)


if __name__ == "__main__":
    main()
