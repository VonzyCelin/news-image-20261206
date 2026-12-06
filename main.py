#!/usr/bin/env python3
"""THE WORLD IN ONE DAY -- Sunday, 6 December 2026.

A program that draws one newspaper front page summing up the world's
news of 6 December 2026 and writes it to /output/entry.png (or
$MAKEFUN_OUTPUT_DIR/entry.png).

Everything is drawn in code: the masthead, the lead illustration, the
market figures, the story cards and their pictograms are all produced
by the rasteriser below. No photographs, no network, no fonts at run
time: the glyphs come from atlases built ahead of time by
tools/make_atlas.py (Pillow + system Liberation fonts) and shipped in
assets/ as PNG + JSON pairs. This file uses only the Python standard
library, so it runs the same way in the grader's sandbox.

Usage:
    python3 main.py [--verify]

--verify re-renders the page twice, checks the two renders are byte
identical, checks the size and dimension limits, checks that no text
block overflowed its box, and checks the README carries the make.fun
badges. It exits non-zero on any failure.
"""

import json
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- PNG codec
# A small, deterministic PNG reader and writer. The reader handles the
# 8-bit, non-interlaced colour types the atlases use (grey, grey+alpha,
# RGB, RGBA) and all five scanline filters. The writer emits 8-bit RGB
# with filter 0 on the first row and filter 2 (Up) afterwards, which
# compresses flat newspaper colours well, at zlib level 9.

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _png_chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(width, height, rgb):
    """Encode a width*height*3 RGB bytearray as a PNG byte string."""
    raw = bytearray()
    stride = width * 3
    prev = bytes(stride)
    for y in range(height):
        row = bytes(rgb[y * stride:(y + 1) * stride])
        if y == 0:
            raw.append(0)
            raw += row
        else:
            raw.append(2)
            raw += bytes((a - b) & 0xFF for a, b in zip(row, prev))
        prev = row
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        PNG_MAGIC
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data):
    """Decode a PNG into (width, height, channels, pixels).

    pixels is a bytearray of width*height*channels samples, row major.
    Only 8-bit, non-interlaced images are supported; the atlases are
    written that way, and anything else is a build error.
    """
    if data[:8] != PNG_MAGIC:
        raise ValueError("not a PNG")
    pos = 8
    width = height = None
    bit_depth = color_type = None
    interlace = 0
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
    if width is None:
        raise ValueError("PNG has no IHDR")
    if bit_depth != 8 or interlace != 0:
        raise ValueError("only 8-bit non-interlaced PNGs are supported")
    channels = {0: 1, 2: 3, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    pixels = bytearray(width * height * channels)
    prev = bytearray(stride)
    offset = 0
    for y in range(height):
        ftype = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + stride])
        offset += stride
        bpp = channels
        if ftype == 0:
            pass
        elif ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        else:
            raise ValueError("bad PNG filter %d" % ftype)
        pixels[y * stride:(y + 1) * stride] = row
        prev = row
    return width, height, channels, pixels


# ------------------------------------------------------------------- canvas
class Canvas:
    """A plain RGB canvas with the drawing primitives the page needs."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        r, g, b = colour
        self.px = bytearray([r, g, b] * (width * height))

    def set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def blend(self, x, y, colour, cover):
        """Blend colour over the pixel with coverage 0..255."""
        if cover <= 0 or not (0 <= x < self.width and 0 <= y < self.height):
            return
        if cover >= 255:
            self.set(x, y, colour)
            return
        i = (y * self.width + x) * 3
        r, g, b = colour
        self.px[i] = (r * cover + self.px[i] * (255 - cover)) // 255
        self.px[i + 1] = (g * cover + self.px[i + 1] * (255 - cover)) // 255
        self.px[i + 2] = (b * cover + self.px[i + 2] * (255 - cover)) // 255

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        r, g, b = colour
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def hline(self, x, y, w, colour):
        self.rect(x, y, w, 1, colour)

    def vline(self, x, y, h, colour):
        self.rect(x, y, 1, h, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line, endpoints inclusive."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, radius, colour):
        """Filled circle."""
        r2 = radius * radius
        for dy in range(-radius, radius + 1):
            half = int((r2 - dy * dy) ** 0.5)
            self.rect(cx - half, cy + dy, half * 2 + 1, 1, colour)

    def ring(self, cx, cy, radius, colour):
        """One-pixel circle outline."""
        x = radius
        y = 0
        err = 1 - radius
        while x >= y:
            for px, py in ((cx + x, cy + y), (cx + y, cy + x),
                           (cx - y, cy + x), (cx - x, cy + y),
                           (cx - x, cy - y), (cx - y, cy - x),
                           (cx + y, cy - x), (cx + x, cy - y)):
                self.set(px, py, colour)
            y += 1
            if err < 0:
                err += 2 * y + 1
            else:
                x -= 1
                err += 2 * (y - x) + 1

    def polygon(self, points, colour):
        """Filled polygon, scanline rasterised."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y0, y1 = max(0, min(ys)), min(self.height - 1, max(ys))
        edges = []
        n = len(points)
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if ay != by:
                edges.append((ax, ay, bx, by))
        for y in range(y0, y1 + 1):
            xs = []
            for ax, ay, bx, by in edges:
                if min(ay, by) <= y < max(ay, by):
                    t = (y - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = int(xs[i] + 0.5)
                xb = int(xs[i + 1] + 0.5)
                if xb >= xa:
                    self.rect(xa, y, xb - xa + 1, 1, colour)

    def to_png(self):
        return encode_png(self.width, self.height, self.px)


# ------------------------------------------------------------- atlas + text
OVERFLOWS = []  # text blocks that did not fit their box; --verify fails


class Atlas:
    """One glyph atlas: a grayscale PNG plus its JSON metrics."""

    def __init__(self, root, name):
        with open(os.path.join(root, "assets", "atlas_%s.json" % name)) as fh:
            meta = json.load(fh)
        with open(os.path.join(root, "assets", meta["image"]), "rb") as fh:
            aw, ah, channels, pixels = decode_png(fh.read())
        if channels != 1:
            raise ValueError("atlas %s is not grayscale" % name)
        self.name = name
        self.line_height = meta["line_height"]
        self.ascent = meta["ascent"]
        self.descent = meta["descent"]
        self.glyphs = meta["glyphs"]
        self.sheet_w = aw
        self.sheet = pixels

    def width(self, text):
        """Pen advance of text in pixels."""
        total = 0
        for ch in text:
            g = self.glyphs.get(ch)
            if g is None:
                raise ValueError("atlas %s has no glyph for %r" % (self.name, ch))
            total += g["adv"]
        return total

    def draw(self, canvas, x, baseline, text, colour):
        """Draw text with its baseline at y=baseline, pen starting at x."""
        for ch in text:
            g = self.glyphs[ch]
            gx = x + g["ax"]
            gy = baseline + g["ay"]
            for row in range(g["h"]):
                sy = gy + row
                if sy < 0 or sy >= canvas.height:
                    continue
                src = (g["y"] + row) * self.sheet_w + g["x"]
                for col in range(g["w"]):
                    cover = self.sheet[src + col]
                    if cover:
                        canvas.blend(gx + col, sy, colour, cover)
            x += g["adv"]
        return x


def wrap_text(atlas, text, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            trial = word if not current else current + " " + word
            if atlas.width(trial) <= max_width:
                current = trial
                continue
            if current:
                lines.append(current)
            # A single word wider than the box is split by character.
            while atlas.width(word) > max_width:
                cut = 0
                piece = ""
                for ch in word:
                    if atlas.width(piece + ch) > max_width:
                        break
                    piece += ch
                    cut += 1
                lines.append(piece)
                word = word[cut:]
            current = word
        if current or not lines:
            lines.append(current)
    return lines


def draw_block(canvas, atlas, x, y, width, text, colour, max_lines=None,
               align="left", label=""):
    """Draw wrapped text in a box; record an overflow if it does not fit.

    y is the top of the first line; the first baseline is y + ascent.
    Returns the y just below the last line drawn.
    """
    lines = wrap_text(atlas, text, width)
    if max_lines is not None and len(lines) > max_lines:
        OVERFLOWS.append("%s: %d lines for %d allowed (%r)"
                         % (label, len(lines), max_lines, text[:40]))
        lines = lines[:max_lines]
    for i, line in enumerate(lines):
        lx = x
        if align == "center":
            lx = x + (width - atlas.width(line)) // 2
        elif align == "right":
            lx = x + width - atlas.width(line)
        atlas.draw(canvas, lx, y + atlas.ascent + i * atlas.line_height,
                   line, colour)
    return y + len(lines) * atlas.line_height


def draw_line(canvas, atlas, x, baseline, text, colour, max_width=None,
              label=""):
    """Draw one line of text; record an overflow if it is too wide."""
    if max_width is not None and atlas.width(text) > max_width:
        OVERFLOWS.append("%s: line %d px wide for %d px box (%r)"
                         % (label, atlas.width(text), max_width, text[:40]))
    atlas.draw(canvas, x, baseline, text, colour)


# ------------------------------------------------------------------ palette
PAPER = (247, 243, 234)     # warm newsprint
INK = (26, 30, 36)          # body text
NAVY = (18, 38, 63)         # masthead and rules
NAVY_DARK = (12, 27, 46)
CRIMSON = (172, 32, 32)     # accent rule, tags, down moves
GOLD = (198, 158, 40)
SLATE = (96, 104, 116)      # muted text
HAIRLINE = (196, 190, 176)  # card borders
CARD = (255, 255, 255)
GREEN = (24, 112, 58)       # up moves
BAND = (233, 229, 219)       # markets band

SKY_TOP = (9, 15, 32)
SKY_MID = (22, 34, 62)
SKY_LOW = (44, 58, 90)
BLDG = (15, 21, 38)
BLDG_FAR = (26, 34, 56)
WINDOW = (255, 205, 110)
MOON = (236, 232, 210)
FLASH_CORE = (255, 244, 196)
FLASH_HOT = (255, 176, 64)
SMOKE_A = (128, 128, 138)
SMOKE_B = (92, 92, 106)
BEAM = (150, 172, 205)
GROUND = (8, 11, 22)


# ------------------------------------------------------- lead illustration
def draw_lead_art(cv, x, y, w, h):
    """Night over Gaza City: skyline, strike flash, smoke, searchlights.

    All shapes are drawn by hand in code. The flash marks the apartment
    block hit before dawn; the beams are searchlights over the city.
    """
    # Sky: stacked horizontal bands, dark at the top, lighter at the
    # horizon, so the city reads against it.
    bands = 10
    for i in range(bands):
        t = i / (bands - 1)
        r = int(SKY_TOP[0] + (SKY_LOW[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_LOW[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_LOW[2] - SKY_TOP[2]) * t)
        cv.rect(x, y + i * h // bands, w, h // bands + 1, (r, g, b))

    # Stars: fixed arithmetic placement, so the sky is identical on
    # every run (no clock, no randomness).
    for i in range(52):
        sx = x + (i * 137 + 41) % (w - 8) + 4
        sy = y + (i * 89 + 23) % (h // 2)
        if i % 7 == 0:
            cv.disc(sx, sy, 2, (220, 224, 235))
        else:
            cv.set(sx, sy, (200, 205, 220))

    # Moon, upper right, with two small craters.
    mx, my, mr = x + w - 62, y + 52, 24
    cv.disc(mx, my, mr, MOON)
    cv.disc(mx - 8, my - 5, 4, (214, 209, 186))
    cv.disc(mx + 7, my + 8, 3, (214, 209, 186))
    cv.disc(mx + 2, my - 12, 2, (214, 209, 186))

    horizon = y + h - 58
    # Far skyline, lighter, behind the near one.
    far = [(0, 34), (52, 52), (108, 40), (150, 62), (210, 44),
           (258, 58), (312, 38), (360, 50), (404, 36)]
    for bx, bh in far:
        cv.rect(x + bx, horizon - bh, 46, bh + 58, BLDG_FAR)
    # Near skyline: a row of dark blocks with lit windows.
    near = [(0, 88), (46, 118), (96, 96), (140, 132), (196, 104),
            (238, 142), (292, 110), (336, 126), (384, 92)]
    for k, (bx, bh) in enumerate(near):
        cv.rect(x + bx, horizon - bh, 44, bh + 58, BLDG)
        # Rooftop water tank on two of the blocks.
        if k in (2, 6):
            cv.rect(x + bx + 14, horizon - bh - 12, 16, 12, BLDG)
            cv.polygon([(x + bx + 12, horizon - bh - 12),
                        (x + bx + 22, horizon - bh - 20),
                        (x + bx + 32, horizon - bh - 12)], BLDG)
        # Lit windows in a fixed checker pattern.
        for row in range((bh - 14) // 16):
            for col in range(3):
                if (row * 3 + col + k) % 3 == 0:
                    cv.rect(x + bx + 7 + col * 13,
                            horizon - bh + 10 + row * 16, 6, 8, WINDOW)

    # Searchlight beams rising from two rooftops, slanting away from
    # each other so they read as beams, not as a roof.
    cv.polygon([(x + 60, horizon - 118), (x + 70, horizon - 118),
                (x + 18, y + 14), (x + 6, y + 14)], BEAM)
    cv.polygon([(x + 330, horizon - 126), (x + 340, horizon - 126),
                (x + 402, y + 14), (x + 390, y + 14)], BEAM)

    # The strike: a flash bursting from the middle block's upper
    # floors, with smoke curling up and out. The broken, jagged top
    # of the struck block is drawn first, so the flash sits in front
    # of it.
    fx, fy = x + 218, horizon - 100
    cv.polygon([(x + 196, horizon - 104), (x + 204, horizon - 120),
                (x + 212, horizon - 108), (x + 220, horizon - 122),
                (x + 230, horizon - 110), (x + 240, horizon - 104),
                (x + 240, horizon - 84), (x + 196, horizon - 84)],
               (8, 10, 18))
    cv.disc(fx, fy, 30, (255, 176, 64))
    cv.disc(fx, fy, 20, (255, 214, 120))
    cv.disc(fx, fy, 11, FLASH_CORE)
    for ang in range(8):
        dx = [0, 1, 1, 1, 0, -1, -1, -1][ang]
        dy = [-1, -1, 0, 1, 1, 1, 0, -1][ang]
        cv.line(fx, fy, fx + dx * 42, fy + dy * 42, FLASH_HOT)
        cv.line(fx, fy, fx + dx * 26, fy + dy * 26, FLASH_CORE)
    # Smoke plumes drifting up and left.
    cv.disc(fx - 18, fy - 34, 16, SMOKE_A)
    cv.disc(fx - 34, fy - 52, 13, SMOKE_B)
    cv.disc(fx - 8, fy - 56, 11, SMOKE_A)
    cv.disc(fx + 6, fy - 70, 9, SMOKE_B)
    cv.disc(fx - 48, fy - 66, 8, SMOKE_A)

    # Foreground rooftops along the bottom edge, in silhouette.
    cv.rect(x, y + h - 26, w, 26, GROUND)
    cv.polygon([(x + 20, y + h - 26), (x + 70, y + h - 46),
                (x + 120, y + h - 26)], GROUND)
    cv.polygon([(x + 300, y + h - 26), (x + 350, y + h - 44),
                (x + 400, y + h - 26)], GROUND)
    cv.rect(x + 250, y + h - 40, 4, 14, GROUND)
    cv.rect(x + 246, y + h - 44, 12, 4, GROUND)


# ------------------------------------------------------------------ icons
def icon_capitol(cv, x, y, colour):
    """A domed parliament building."""
    cv.polygon([(x + 4, y + 14), (x + 20, y + 2), (x + 36, y + 14)], colour)
    cv.rect(x + 18, y, 4, 6, colour)
    cv.disc(x + 20, y, 2, colour)
    cv.rect(x + 4, y + 14, 32, 4, colour)
    for i in range(4):
        cv.rect(x + 6 + i * 8, y + 18, 3, 12, colour)
    cv.rect(x + 2, y + 30, 36, 4, colour)
    cv.rect(x, y + 34, 40, 3, colour)


def icon_mountain(cv, x, y, colour):
    """A mine in the mountains: peak, sun, pick marks."""
    cv.polygon([(x + 2, y + 36), (x + 18, y + 8), (x + 30, y + 36)], colour)
    cv.polygon([(x + 18, y + 8), (x + 26, y + 20), (x + 18, y + 36),
                (x + 10, y + 20)], (255, 255, 255))
    cv.disc(x + 32, y + 8, 4, colour)
    cv.line(x + 32, y + 2, x + 32, y + 14, colour)
    cv.line(x + 26, y + 8, x + 38, y + 8, colour)


def icon_scales(cv, x, y, colour):
    """Scales of justice."""
    cv.vline(x + 20, y + 4, 28, colour)
    cv.line(x + 6, y + 8, x + 34, y + 8, colour)
    cv.disc(x + 20, y + 4, 2, colour)
    cv.polygon([(x + 2, y + 10), (x + 10, y + 10), (x + 6, y + 20)], colour)
    cv.polygon([(x + 30, y + 10), (x + 38, y + 10), (x + 34, y + 20)], colour)
    cv.rect(x + 12, y + 32, 16, 3, colour)


def icon_jet(cv, x, y, colour):
    """A fighter jet in profile, nose to the right."""
    cv.polygon([(x + 2, y + 22), (x + 14, y + 16), (x + 30, y + 18),
                (x + 38, y + 21), (x + 30, y + 24), (x + 14, y + 26)],
               colour)
    cv.polygon([(x + 12, y + 18), (x + 18, y + 6), (x + 22, y + 18)],
               colour)
    cv.polygon([(x + 12, y + 24), (x + 18, y + 34), (x + 22, y + 24)],
               colour)
    cv.polygon([(x + 4, y + 20), (x + 10, y + 14), (x + 12, y + 20)],
               colour)


def icon_bank(cv, x, y, colour):
    """A central bank: pediment, columns, steps."""
    cv.polygon([(x + 2, y + 12), (x + 20, y + 2), (x + 38, y + 12)], colour)
    cv.rect(x + 4, y + 12, 32, 3, colour)
    for i in range(4):
        cv.rect(x + 6 + i * 8, y + 15, 3, 14, colour)
    cv.rect(x + 2, y + 29, 36, 3, colour)
    cv.rect(x, y + 32, 40, 3, colour)


def icon_coin(cv, x, y, colour):
    """A coin with a B cut out of it."""
    cv.disc(x + 20, y + 18, 16, colour)
    cv.ring(x + 20, y + 18, 16, colour)
    cv.rect(x + 14, y + 9, 3, 18, (255, 255, 255))
    cv.rect(x + 17, y + 9, 8, 3, (255, 255, 255))
    cv.rect(x + 17, y + 16, 9, 3, (255, 255, 255))
    cv.rect(x + 17, y + 24, 8, 3, (255, 255, 255))
    cv.rect(x + 24, y + 12, 3, 4, (255, 255, 255))
    cv.rect(x + 25, y + 19, 3, 5, (255, 255, 255))


def icon_ballot(cv, x, y, colour):
    """A ballot box with a slip going in."""
    cv.rect(x + 8, y + 14, 24, 20, colour)
    cv.rect(x + 6, y + 12, 28, 3, colour)
    cv.polygon([(x + 14, y + 2), (x + 22, y + 2), (x + 20, y + 12),
                (x + 16, y + 12)], (255, 255, 255))
    cv.rect(x + 16, y + 4, 4, 8, colour)
    cv.rect(x + 12, y + 20, 16, 2, (255, 255, 255))
    cv.rect(x + 12, y + 26, 10, 2, (255, 255, 255))


def icon_satellite(cv, x, y, colour):
    """A satellite on its orbit arc, firing a small projectile."""
    cv.polygon([(x + 2, y + 30), (x + 38, y + 6)], colour)
    cv.rect(x + 4, y + 22, 10, 7, colour)
    cv.rect(x + 26, y + 10, 10, 7, colour)
    cv.rect(x + 15, y + 14, 10, 10, colour)
    cv.line(x + 20, y + 14, x + 20, y + 6, colour)
    cv.disc(x + 20, y + 5, 2, colour)
    cv.disc(x + 33, y + 26, 3, CRIMSON)
    cv.line(x + 27, y + 22, x + 31, y + 25, CRIMSON)


# ----------------------------------------------------------------- content
# Every fact below was checked against at least two published sources
# on 6 December 2026, or is labelled as a single-source report in
# METHODOLOGY.md. Markets are Friday 4 December closes: 5 December
# was a Saturday, so no market traded that day.

LEAD_KICKER = "MIDDLE EAST \u00b7 GAZA"
LEAD_HEADLINE = "Israel kills Hamas military chief in overnight Gaza strike"
LEAD_DECK = ("Six killed, two of them children, as a pre-dawn strike "
             "hits a Gaza City apartment block.")
LEAD_BODY = ("Hamas confirmed its military chief, Nafez Sbeih, and three "
             "other commanders were among the dead. Netanyahu and "
             "Defence Minister Katz said they ordered the strike. The "
             "US-brokered ceasefire of October 2025 remained formally "
             "in force.")
LEAD_CAPTION = ("Gaza City before dawn: the strike hit a residential "
                "block in the al-Sahaba district.")

MARKETS_LABEL = "MARKETS \u2014 FRIDAY'S CLOSE, 4 DECEMBER"
MARKETS_NOTE = "AI ROUT: NVIDIA \u22127.8%"
MARKETS = [
    ("S&P 500", "7,297.07", "\u22121.47%"),
    ("Nasdaq", "24,186.78", "\u22122.37%"),
    ("Nikkei 225", "59,944.73", "\u22122.70%"),
    ("Brent crude", "$91.63", "\u22121.41%"),
    ("Gold", "$3,783", "+0.3%"),
    ("Bitcoin", "$44,341", "\u221225.6% in 5 days"),
]

# tag, icon, headline, body. Icons are drawn by the functions above.
CARDS = [
    ("UNITED STATES", icon_capitol,
     "Schumer to quit in 2028",
     "\"It's time to pass the torch,\" says the Senate Democratic "
     "leader, 76, retiring in 2028."),
    ("PAKISTAN", icon_mountain,
     "Hostages killed at mine site",
     "Insurgents attacked the Reko Diq mining project in "
     "Balochistan, officials said."),
    ("UNITED STATES", icon_scales,
     "Fort Hood gunman executed",
     "Army executes Nidal Hasan by firing squad, the first military "
     "execution since 1961."),
    ("GULF", icon_jet,
     "US jet down near Hormuz",
     "An F-16 went down over the strait near Oman and the pilot was "
     "rescued."),
    ("JAPAN", icon_bank,
     "Bank of Japan plans third rise",
     "Kyodo: the bank told Tokyo it plans to lift its rate to 1.5% "
     "on 17\u201318 Dec."),
    ("CRYPTO", icon_coin,
     "Bitcoin's slide deepens",
     "Bitcoin fell to about $44,341, down 25.6% in five days, as AI "
     "security fears spread."),
    ("ISRAEL", icon_ballot,
     "Eisenkot's deadline",
     "Israel's opposition leader has until midnight to say he has "
     "formed a government."),
    ("SPACE", icon_satellite,
     "China orbit test 'brazen'",
     "Adm. Paparo said China's orbital weapon test \"lifted the veil "
     "on space warfare.\""),
]

ALSO_TODAY = [
    "GAMBIA \u2014 Barrow leads the early count in the marble-ballot "
    "presidential vote.",
    "AUSTRALIA \u2014 Meta bars 1.54m under-16 accounts in year one of "
    "the teen ban.",
    "UKRAINE \u2014 MI6 chief: 600,000+ Russian troops killed; 1.6m "
    "casualties in all.",
    "SPORT \u2014 Hadjar takes a maiden F1 pole for the Abu Dhabi "
    "season finale.",
    "IRAN \u2014 The foreign minister hints at a possible shift in "
    "nuclear doctrine.",
    "CULTURE \u2014 Trump grants a posthumous pardon to jazz singer "
    "Billie Holiday.",
    "CHINA \u2014 Ex-vice-minister of public security Meng Qingfeng "
    "is investigated.",
]

FOOTER_SOURCES = ("Sources: Reuters \u00b7 Associated Press \u00b7 CNN \u00b7 "
                  "The New York Times \u00b7 Kyodo News \u00b7 ESA \u00b7 "
                  "Formula 1 \u00b7 FIA")
FOOTER_NOTE = ("Markets: Friday 4 December closes. All artwork drawn in "
               "code. No photographs.")

BADGES = [
    "https://make.fun/badge/news-image-20261206.svg",
    "https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/rank.svg",
    "https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/reward.svg",
]


# ------------------------------------------------------------------ layout
W, H = 1024, 1024
M = 28                      # side margin
CW = W - 2 * M              # content width: 968


def render_page(root):
    """Draw the whole front page and return the Canvas."""
    OVERFLOWS.clear()
    atl = {name: Atlas(root, name) for name in
           ("masthead", "leadhead", "deck", "leadbody", "cardhead",
            "cardbody", "stat", "statlab", "tag", "small", "tiny")}
    cv = Canvas(W, H, PAPER)

    # Masthead: navy block, serif title, one-line subtitle.
    cv.rect(0, 0, W, 104, NAVY)
    cv.rect(0, 104, W, 2, GOLD)
    title = "THE WORLD IN ONE DAY"
    draw_line(cv, atl["masthead"], (W - atl["masthead"].width(title)) // 2,
              62, title, PAPER, label="masthead")
    sub = "THE DAY'S WORLD NEWS \u00b7 IN ONE IMAGE"
    draw_line(cv, atl["tiny"], (W - atl["tiny"].width(sub)) // 2, 92, sub,
              (200, 208, 220), label="masthead sub")

    # Dateline strip and crimson rule.
    draw_line(cv, atl["tag"], M, 126, "SUNDAY, 6 DECEMBER 2026", INK,
              label="dateline")
    right = "SUNDAY EDITION"
    draw_line(cv, atl["tag"], W - M - atl["tag"].width(right), 126, right,
              SLATE, label="dateline right")
    cv.hline(0, 136, W, HAIRLINE)
    cv.rect(0, 138, W, 4, CRIMSON)

    # Lead story: text on the left, drawn illustration on the right.
    y = 156
    draw_line(cv, atl["tag"], M, y + 12, LEAD_KICKER, CRIMSON,
              label="lead kicker")
    y = draw_block(cv, atl["leadhead"], M, y + 22, 524, LEAD_HEADLINE,
                   INK, max_lines=3, label="lead headline")
    y = draw_block(cv, atl["deck"], M, y + 10, 524, LEAD_DECK, (58, 58, 58),
                   max_lines=2, label="lead deck")
    y = draw_block(cv, atl["leadbody"], M, y + 12, 524, LEAD_BODY, INK,
                   max_lines=5, label="lead body")
    draw_lead_art(cv, 572, 156, 424, 322)
    draw_block(cv, atl["small"], 572, 486, 424, LEAD_CAPTION, SLATE,
               max_lines=2, label="lead caption")
    cv.hline(M, 522, CW, HAIRLINE)

    # Markets band: Friday's close (5 December was a Saturday).
    cv.rect(0, 534, W, 66, BAND)
    cv.hline(0, 534, W, NAVY)
    cv.hline(0, 599, W, NAVY)
    draw_line(cv, atl["tag"], M, 552, MARKETS_LABEL, NAVY,
              label="markets label")
    draw_line(cv, atl["tag"], W - M - atl["tag"].width(MARKETS_NOTE), 552,
              MARKETS_NOTE, CRIMSON, label="markets note")
    cell_w = (CW - 5 * 12) // 6
    for i, (name, value, change) in enumerate(MARKETS):
        cx = M + i * (cell_w + 12)
        # Name on the left, change right-aligned on the same row, so a
        # long change (Bitcoin's) can never run into its value.
        draw_line(cv, atl["statlab"], cx, 572, name, SLATE,
                  max_width=cell_w, label="market name %s" % name)
        colour = GREEN if change.startswith("+") else CRIMSON
        draw_line(cv, atl["statlab"], cx + cell_w - atl["statlab"].width(change),
                  572, change, colour, max_width=cell_w,
                  label="market change %s" % name)
        draw_line(cv, atl["stat"], cx, 594, value, INK,
                  max_width=cell_w, label="market value %s" % name)

    # Story cards: 4 across, 2 down.
    y = 616
    draw_line(cv, atl["tag"], M, y + 12, "AROUND THE WORLD", NAVY,
              label="cards header")
    y += 22
    card_w = (CW - 3 * 12) // 4
    card_h = 126
    for row in range(2):
        for col in range(4):
            tag, icon, head, body = CARDS[row * 4 + col]
            cx = M + col * (card_w + 12)
            cy = y + row * (card_h + 10)
            cv.rect(cx, cy, card_w, card_h, CARD)
            cv.rect(cx, cy, card_w, 1, HAIRLINE)
            cv.rect(cx, cy, 1, card_h, HAIRLINE)
            cv.rect(cx + card_w - 1, cy, 1, card_h, HAIRLINE)
            cv.rect(cx, cy + card_h - 1, card_w, 1, HAIRLINE)
            icon(cv, cx + card_w - 42, cy + 8, NAVY)
            draw_line(cv, atl["tag"], cx + 10, cy + 20, tag, CRIMSON,
                      max_width=card_w - 56, label="card tag %s" % tag)
            draw_block(cv, atl["cardhead"], cx + 10, cy + 26,
                       card_w - 64, head, INK, max_lines=2,
                       label="card head %s" % head[:20])
            draw_block(cv, atl["cardbody"], cx + 10, cy + 72,
                       card_w - 20, body, (58, 58, 58), max_lines=3,
                       label="card body %s" % head[:20])
    y += 2 * card_h + 10

    # Also today: two columns of one-line items.
    y += 6
    draw_line(cv, atl["tag"], M, y + 11, "ALSO TODAY", CRIMSON,
              label="also header")
    y += 18
    col_w = (CW - 20) // 2
    for i, item in enumerate(ALSO_TODAY):
        col = i // 4
        row = i % 4
        ix = M + col * (col_w + 20)
        iy = y + row * atl["tiny"].line_height
        draw_line(cv, atl["tiny"], ix, iy + atl["tiny"].ascent, item, INK,
                  max_width=col_w, label="also %d" % i)
    y += 4 * atl["tiny"].line_height + 6

    # Footer: sources and a note on how the image was made.
    cv.hline(M, y, CW, HAIRLINE)
    y += 4
    draw_block(cv, atl["tiny"], M, y, CW, FOOTER_SOURCES, SLATE,
               max_lines=1, align="center", label="footer sources")
    y += atl["tiny"].line_height
    draw_block(cv, atl["tiny"], M, y, CW, FOOTER_NOTE, SLATE,
               max_lines=1, align="center", label="footer note")
    y += atl["tiny"].line_height
    if y > H:
        OVERFLOWS.append("page runs %d px past the bottom" % (y - H))
    return cv


# -------------------------------------------------------------------- main
def output_path():
    base = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(".", "output")
    return os.path.join(base, "entry.png")


def run():
    root = os.path.dirname(os.path.abspath(__file__))
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv = render_page(root)
    if OVERFLOWS:
        for problem in OVERFLOWS:
            print("OVERFLOW: %s" % problem, file=sys.stderr)
        return 1
    with open(path, "wb") as fh:
        fh.write(cv.to_png())
    os.chmod(path, 0o644)
    return 0


def verify():
    """Re-render twice and check determinism, limits, fit and badges."""
    root = os.path.dirname(os.path.abspath(__file__))
    problems = []

    first = render_page(root).to_png()
    overflowed = list(OVERFLOWS)
    second = render_page(root).to_png()
    if first != second:
        problems.append("renders differ between runs")
    if overflowed:
        problems += ["overflow: %s" % p for p in overflowed]
    if len(first) > 1048576:
        problems.append("image is %d bytes, over the 1 MiB limit"
                        % len(first))
    width, height, channels, _ = decode_png(first)
    if (width, height) != (1024, 1024):
        problems.append("image is %dx%d, not 1024x1024" % (width, height))
    if channels != 3:
        problems.append("image has %d channels, expected RGB" % channels)

    readme = os.path.join(root, "README.md")
    try:
        with open(readme) as fh:
            text = fh.read()
    except OSError:
        text = ""
        problems.append("README.md is missing")
    for badge in BADGES:
        if badge not in text:
            problems.append("README.md is missing badge %s" % badge)

    for name in ("masthead", "leadhead", "deck", "leadbody", "cardhead",
                 "cardbody", "stat", "statlab", "tag", "small", "tiny"):
        try:
            Atlas(root, name)
        except Exception as exc:  # noqa: BLE001 - report and continue
            problems.append("atlas %s failed to load: %s" % (name, exc))

    if problems:
        for problem in problems:
            print("FAIL: %s" % problem)
        return 1
    print("PASS: deterministic, %d bytes, 1024x1024, no overflow, "
          "badges present" % len(first))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--verify":
        sys.exit(verify())
    sys.exit(run())
