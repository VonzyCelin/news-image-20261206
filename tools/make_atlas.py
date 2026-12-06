#!/usr/bin/env python3
"""Render glyph atlases for the news front page.

Build-time only: runs on the builder's machine with Pillow and the
system Liberation fonts. It writes one PNG + JSON pair per typeface
into the repository's assets/ directory. The entry program (main.py,
stdlib only) reads those pairs at run time; it never touches a font.

Atlas JSON schema (this file's own design):
    {
      "name": "masthead",
      "font": "LiberationSerif-Bold",
      "size": 62,
      "line_height": 74,
      "ascent": 46,
      "descent": 16,
      "image": "atlas_masthead.png",
      "glyphs": {
        "A": {"x": 0, "y": 0, "w": 41, "h": 46,
              "ax": 1, "ay": -46, "adv": 43},
        ...
      }
    }

For every glyph:
  x, y, w, h -- the glyph bitmap's rectangle inside the atlas PNG.
  ax         -- horizontal bearing: bitmap's left edge relative to the
                pen position (usually 0 or 1).
  ay         -- vertical bearing: bitmap's top edge relative to the
                text baseline (negative: the bitmap sits above it).
  adv        -- pen advance in pixels after drawing the glyph.

The atlas PNG is 8-bit grayscale: 0 is transparent, 255 is fully
covered. Glyphs are packed in rows, left to right, with a 2 px gap.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
FONTS = "/usr/share/fonts/truetype/liberation"

# Printable ASCII plus the punctuation this front page actually uses:
# em dash, en dash, minus sign, middle dot, curly quotes, bullet,
# and a few accented letters.
EXTRA = "\u2014\u2013\u2212\u00b7\u2018\u2019\u201c\u201d\u2022\u00e9\u00e8\u00fc"
CHARSET = "".join(chr(c) for c in range(32, 127)) + EXTRA

# name -> (font file, pixel size, line height)
FACES = {
    "masthead": ("LiberationSerif-Bold.ttf", 62, 74),
    "leadhead": ("LiberationSerif-Bold.ttf", 40, 48),
    "deck": ("LiberationSerif-Italic.ttf", 21, 27),
    "leadbody": ("LiberationSans-Regular.ttf", 18, 24),
    "cardhead": ("LiberationSans-Bold.ttf", 19, 23),
    "cardbody": ("LiberationSans-Regular.ttf", 14, 18),
    "stat": ("LiberationSans-Bold.ttf", 21, 25),
    "statlab": ("LiberationSans-Bold.ttf", 12, 15),
    "tag": ("LiberationSans-Bold.ttf", 12, 15),
    "small": ("LiberationSans-Regular.ttf", 12, 15),
    "tiny": ("LiberationSans-Regular.ttf", 11, 14),
}

PAD = 2          # gap between glyph tiles
ATLAS_W = 1024   # atlas sheet width


def render_face(name, filename, size, line_height):
    """Render one face into assets/atlas_<name>.{png,json}."""
    path = os.path.join(FONTS, filename)
    font = ImageFont.truetype(path, size)
    ascent, descent = font.getmetrics()

    # Measure every glyph first, then pack.
    tiles = {}
    for ch in CHARSET:
        # Anchor "ls": pen on the baseline, box relative to it.
        box = font.getbbox(ch, anchor="ls")
        if box is None:
            continue
        x0, y0, x1, y1 = box
        width = max(1, x1 - x0)
        height = max(1, y1 - y0)
        advance = int(round(font.getlength(ch)))
        tiles[ch] = {
            "box": (x0, y0, x1, y1),
            "w": width, "h": height, "adv": max(advance, 1),
        }

    # Shelf packing.
    positions = {}
    cx, cy = PAD, PAD
    row_h = 0
    for ch in CHARSET:
        t = tiles[ch]
        if cx + t["w"] + PAD > ATLAS_W:
            cx = PAD
            cy += row_h + PAD
            row_h = 0
        positions[ch] = (cx, cy)
        cx += t["w"] + PAD
        row_h = max(row_h, t["h"])
    sheet_h = cy + row_h + PAD

    sheet = Image.new("L", (ATLAS_W, sheet_h), 0)
    draw = ImageDraw.Draw(sheet)
    glyphs = {}
    for ch in CHARSET:
        t = tiles[ch]
        px, py = positions[ch]
        x0, y0, x1, y1 = t["box"]
        # Draw so the glyph's bbox lands exactly at (px, py).
        draw.text((px - x0, py - y0), ch, font=font, fill=255, anchor="ls")
        glyphs[ch] = {
            "x": px, "y": py, "w": t["w"], "h": t["h"],
            "ax": x0, "ay": y0, "adv": t["adv"],
        }

    png_name = "atlas_%s.png" % name
    sheet.save(os.path.join(ASSETS, png_name), optimize=True)
    meta = {
        "name": name,
        "font": filename[:-4],
        "size": size,
        "line_height": line_height,
        "ascent": ascent,
        "descent": descent,
        "image": png_name,
        "glyphs": glyphs,
    }
    with open(os.path.join(ASSETS, "atlas_%s.json" % name), "w") as fh:
        json.dump(meta, fh, separators=(",", ":"), sort_keys=True,
                  ensure_ascii=False)
    print("wrote atlas_%s (%d glyphs, %dx%d)" %
          (name, len(glyphs), ATLAS_W, sheet_h))


def main(argv):
    os.makedirs(ASSETS, exist_ok=True)
    names = argv[1:] or sorted(FACES)
    for name in names:
        filename, size, line_height = FACES[name]
        render_face(name, filename, size, line_height)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
