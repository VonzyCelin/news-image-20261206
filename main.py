#!/usr/bin/env python3
"""The World in One Day — Sunday 6 December 2026.

Entry for the make.fun bounty "Sum up 6 December's world news in one image"
(https://make.fun/bounty/news-image-20261206).

The program draws a newspaper front page summarising the day's world news
and writes it to $MAKEFUN_OUTPUT_DIR/entry.png (default ./output/entry.png).

Pure Python 3 standard library: no third-party packages, no fonts on disk at
run time, no network, no clock, no randomness. Text is rendered from glyph
atlases baked into assets/ at build time by tools/make_atlas.py (Liberation
fonts, SIL Open Font License 1.1). Two runs write byte-identical PNGs.

Run:   python3 main.py
Check:  run twice into two output dirs and compare sha256 sums.
"""

import json
import math
import os
import struct
import sys
import zlib

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(os.getcwd(), "output")

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (250, 247, 240)
CARD = (255, 255, 255)
INK = (22, 26, 38)
MAST = (20, 26, 40)
MAST2 = (28, 36, 56)
NIGHT = (16, 20, 34)
NIGHT2 = (30, 38, 62)
NIGHT3 = (58, 52, 66)
CRIMSON = (172, 38, 32)
GOLD = (196, 152, 64)
GOLD_LT = (230, 220, 196)
RED = (178, 44, 36)
GREEN = (31, 111, 92)
AMBER = (146, 96, 20)
SLATE = (60, 80, 120)
ORANGE = (196, 96, 24)
PURPLE = (96, 64, 128)
TEAL = (18, 110, 130)
ROSE = (150, 60, 90)
NAVY2 = (31, 48, 84)
MUTED = (96, 92, 84)
RULE = (214, 206, 192)
BORDER = (222, 216, 204)
WHITE = (255, 255, 255)
STAR = (190, 198, 216)
FLASH = (240, 176, 64)
EMBER = (224, 110, 44)
SMOKE = (140, 140, 138)
WINDOW = (240, 200, 110)

# ---------------------------------------------------------------- PNG codec
# Decoder: 8-bit, non-interlaced, colour types 0 (grey), 2 (RGB), 6 (RGBA).
# Enough for the Pillow-written atlas PNGs. Encoder: RGB, Paeth, zlib 9.


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png_grey(path):
    """Return (width, height, bytes) of grey pixels from an 8-bit PNG."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG: " + path
    pos, idat = 8, b""
    width = height = bitdepth = ctype = interlace = 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, bitdepth, ctype, _c, _f, interlace = struct.unpack(
                ">IIBBBBB", chunk)
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    assert bitdepth == 8 and interlace == 0, "unsupported PNG: " + path
    assert ctype in (0, 2, 6), "unsupported colour type: " + path
    bpp = {0: 1, 2: 3, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = width * bpp
    out = bytearray(width * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ftype == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 255
        elif ftype != 0:
            raise ValueError("bad PNG filter")
        if ctype == 0:
            out[y * width:(y + 1) * width] = line
        else:
            for x in range(width):
                out[y * width + x] = line[x * bpp]
        prev = line
    return width, height, bytes(out)


def write_png_rgb(path, width, height, rgb):
    """Write an 8-bit RGB PNG: Paeth filter on every row, zlib level 9."""
    raw = bytearray()
    stride = width * 3
    prev = bytes(stride)
    for y in range(height):
        row = rgb[y * stride:(y + 1) * stride]
        filt = bytearray(stride)
        for i in range(stride):
            a = row[i - 3] if i >= 3 else 0
            b = prev[i]
            c = prev[i - 3] if i >= 3 else 0
            filt[i] = (row[i] - _paeth(a, b, c)) & 255
        raw.append(4)
        raw.extend(filt)
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = r, g, b

    def rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill_rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.fill_rect(x - t // 2, y - t // 2, t, t, color)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, yy, dx * 2 + 1, 1, color)

    def ring(self, cx, cy, r, color, t=2):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5)
            inner = r - t
            dx2 = int(max(0, inner * inner - dy * dy) ** 0.5) if abs(dy) < inner else 0
            self.fill_rect(cx - dx, yy, dx - dx2, 1, color)
            self.fill_rect(cx + dx2 + 1, yy, dx - dx2, 1, color)

    def polygon(self, pts, color):
        # Even-odd scanline fill.
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, color)


# ---------------------------------------------------------------- fonts
class Font:
    def __init__(self, name):
        with open(os.path.join(ASSETS, "atlas_%s.json" % name),
                  encoding="utf-8") as f:
            meta = json.load(f)
        self.w, self.h, self.pix = read_png_grey(
            os.path.join(ASSETS, "atlas_%s.png" % name))
        self.ascent = meta["ascent"]
        self.descent = meta["descent"]
        self.line_height = meta["line_height"]
        self.glyphs = meta["glyphs"]

    def width(self, text):
        total = 0.0
        for ch in text:
            g = self.glyphs.get(ch)
            if g is None:
                g = self.glyphs["?"]
            total += g["advance"]
        return total

    def draw(self, cv, x, baseline, text, color, align="left"):
        if align == "center":
            x -= int(self.width(text) / 2)
        elif align == "right":
            x -= int(self.width(text))
        r, g, b = color
        pen = float(x)
        for ch in text:
            gl = self.glyphs.get(ch)
            if gl is None:
                gl = self.glyphs["?"]
            gw, gh = gl["w"], gl["h"]
            if gw and gh:
                ox = int(pen) + gl["dx"]
                oy = baseline - self.ascent + gl["dy"]
                for yy in range(gh):
                    cy = oy + yy
                    if cy < 0 or cy >= cv.h:
                        continue
                    for xx in range(gw):
                        cx = ox + xx
                        if cx < 0 or cx >= cv.w:
                            continue
                        a = self.pix[(gl["y"] + yy) * self.w + gl["x"] + xx]
                        if a == 0:
                            continue
                        i = (cy * cv.w + cx) * 3
                        if a == 255:
                            cv.buf[i], cv.buf[i + 1], cv.buf[i + 2] = r, g, b
                        else:
                            cv.buf[i] = (a * r + (255 - a) * cv.buf[i]) // 255
                            cv.buf[i + 1] = (a * g + (255 - a) * cv.buf[i + 1]) // 255
                            cv.buf[i + 2] = (a * b + (255 - a) * cv.buf[i + 2]) // 255
            pen += gl["advance"]
        return pen


FONTS = {}


def font(name):
    if name not in FONTS:
        FONTS[name] = Font(name)
    return FONTS[name]


def wrap(fnt, text, max_w, max_lines=None):
    """Greedy word wrap; truncate with an ellipsis if max_lines is hit."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if fnt.width(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines and lines[-1] and fnt.width(lines[-1] + "…") > max_w:
            cut = lines[-1].rsplit(" ", 1)
            lines[-1] = cut[0] if len(cut) > 1 else cut[0][:-1]
        lines[-1] += "…"
    return lines


def draw_lines(fnt, cv, x, first_baseline, lines, step, color):
    y = first_baseline
    for ln in lines:
        fnt.draw(cv, x, y, ln, color)
        y += step
    return y

# ---------------------------------------------------------------- icons
# Small white pictograms drawn inside a coloured disc (centre cx, cy).


def icon_target(cv, cx, cy, color):
    cv.ring(cx, cy, 12, color, 3)
    cv.ring(cx, cy, 6, color, 2)
    cv.disc(cx, cy, 2, color)
    cv.line(cx - 15, cy, cx - 12, cy, color, 2)
    cv.line(cx + 12, cy, cx + 15, cy, color, 2)
    cv.line(cx, cy - 15, cx, cy - 12, color, 2)
    cv.line(cx, cy + 12, cx, cy + 15, color, 2)


def icon_ship(cv, cx, cy, color):
    # Tanker: hull, deck boxes, funnel, smoke.
    cv.polygon([(cx - 13, cy + 2), (cx + 13, cy + 2), (cx + 10, cy + 9),
                (cx - 10, cy + 9)], color)
    cv.fill_rect(cx - 9, cy - 5, 6, 7, color)
    cv.fill_rect(cx - 1, cy - 5, 6, 7, color)
    cv.fill_rect(cx + 7, cy - 9, 4, 11, color)
    cv.disc(cx + 9, cy - 12, 3, color)
    cv.line(cx - 13, cy + 13, cx + 13, cy + 13, color, 2)


def icon_dam(cv, cx, cy, color):
    # Dam wall with water spilling over in three thin streams.
    cv.polygon([(cx - 12, cy - 12), (cx + 12, cy - 12), (cx + 8, cy + 12),
                (cx - 8, cy + 12)], color)
    for dx in (-6, 0, 6):
        cv.fill_rect(cx + dx - 1, cy - 12, 2, 26, WHITE)
    cv.fill_rect(cx - 12, cy + 12, 24, 3, color)


def icon_gavel(cv, cx, cy, color):
    cv.line(cx - 9, cy - 9, cx + 9, cy + 9, color, 4)
    cv.line(cx - 11, cy - 5, cx - 5, cy - 11, color, 4)
    cv.line(cx + 5, cy + 11, cx + 11, cy + 5, color, 4)
    cv.fill_rect(cx - 13, cy + 10, 26, 3, color)


def icon_phone(cv, cx, cy, color):
    cv.fill_rect(cx - 7, cy - 12, 14, 24, color)
    cv.fill_rect(cx - 4, cy + 5, 8, 4, NAVY2)
    cv.line(cx - 5, cy - 3, cx + 5, cy + 3, NAVY2, 3)
    cv.line(cx + 5, cy - 3, cx - 5, cy + 3, NAVY2, 3)


def icon_parliament(cv, cx, cy, color):
    cv.polygon([(cx - 13, cy - 6), (cx + 13, cy - 6), (cx, cy - 14)], color)
    cv.fill_rect(cx - 11, cy - 4, 3, 12, color)
    cv.fill_rect(cx - 2, cy - 4, 3, 12, color)
    cv.fill_rect(cx + 8, cy - 4, 3, 12, color)
    cv.fill_rect(cx - 14, cy + 9, 28, 3, color)
    cv.fill_rect(cx - 14, cy + 13, 28, 2, color)


def icon_megaphone(cv, cx, cy, color):
    cv.polygon([(cx - 11, cy - 5), (cx + 3, cy - 11), (cx + 3, cy + 11),
                (cx - 11, cy + 5)], color)
    cv.fill_rect(cx + 3, cy - 11, 9, 22, color)
    cv.fill_rect(cx - 11, cy + 5, 4, 7, color)
    cv.line(cx + 13, cy - 8, cx + 16, cy - 12, color, 2)
    cv.line(cx + 13, cy + 8, cx + 16, cy + 12, color, 2)


def icon_lock(cv, cx, cy, color):
    cv.ring(cx, cy - 5, 6, color, 3)
    cv.fill_rect(cx - 9, cy - 2, 18, 14, color)
    cv.disc(cx, cy + 5, 2, NAVY2)


ICONS = {
    "target": icon_target,
    "ship": icon_ship,
    "dam": icon_dam,
    "gavel": icon_gavel,
    "phone": icon_phone,
    "parliament": icon_parliament,
    "megaphone": icon_megaphone,
    "lock": icon_lock,
}


# ---------------------------------------------------------------- content
LEAD = {
    "kicker": "GAZA · MIDDLE EAST",
    "headline": "Israel kills Hamas military chief in Gaza strike",
    "body": ("An overnight airstrike on Gaza City killed Nafiz Sobaih, head "
             "of Hamas's armed wing, Israel and Hamas both said. Medics say "
             "six people died in the strike, including two children."),
    "why": ("The fifth commander of the armed wing since the war began — "
            "and a test of the ceasefire in force since October 2025."),
}

# Friday's close: markets are shut on Sunday.
MARKETS = [
    ("S&P 500", "7,297 −1.47%", RED),
    ("NASDAQ", "24,187 −2.37%", RED),
    ("NIKKEI", "59,945 −2.70%", RED),
    ("BRENT", "$91.63 −1.41%", RED),
    ("GOLD", "$3,783 +0.33%", GREEN),
    ("BITCOIN", "$43,793 −2.91%", RED),
]

CARDS = [
    dict(tag="PAKISTAN · SECURITY", color=AMBER, icon="target",
         head="Eight hostages killed at Reko Diq mine",
         body="Barrick halts the mine after eight hostages are killed, three of them foreigners."),
    dict(tag="HORMUZ · ENERGY", color=ORANGE, icon="ship",
         head="Iran: five tankers ablaze off Hormuz",
         body="Tehran says five ships broke its blockade and caught fire; the claim is unverified."),
    dict(tag="UKRAINE · WAR", color=SLATE, icon="dam",
         head="Russia hits Kaniv dam; twelve killed",
         body="Missiles and drones hit Kyiv and the Dnipro dam; the crossing is closed to traffic."),
    dict(tag="USA · JUSTICE", color=NAVY2, icon="gavel",
         head="First US military execution since 1961",
         body="Fort Hood shooter Nidal Hasan is put to death by firing squad in Texas on Saturday."),
    dict(tag="AUSTRALIA · TECH", color=TEAL, icon="phone",
         head="Meta cut 1.5m teen accounts in a year",
         body="Year one of Australia's world-first ban on social media for under-16s."),
    dict(tag="ISRAEL · POLITICS", color=PURPLE, icon="parliament",
         head="Eisenkot's midnight deadline",
         body="He must tell the president by midnight Sunday — or ask for a 14-day extension."),
    dict(tag="VENEZUELA · POLITICS", color=ROSE, icon="megaphone",
         head="Machado's convoy stoned in Venezuela",
         body="The Nobel laureate is unhurt as protesters pelt her motorcade on a pilgrimage."),
    dict(tag="TECH · SECURITY", color=GREEN, icon="lock",
         head="AI models find flaws in web encryption",
         body="Unreleased models at OpenAI and Anthropic found flaws; no immediate threat."),
]

ALSO = [
    "Faye visits Bargny families after 224 lost at sea",
    "Gambia counts marble votes; Barrow ahead early",
    "US payrolls fell 6,000; Fed hike still tipped",
    "China tested satellite missile interception",
    "Three dead in Channel crossings in two days",
    "Surfer killed by shark in Australia",
    "CIA: Putin unlikely to seek Ukraine peace",
]

FOOTER_SOURCES = ("Sources: Horizon · Reuters · AP · CNN · BleepingComputer · "
                  "Xinhua · The Times")


# ---------------------------------------------------------------- drawing
def draw_masthead(cv):
    cv.fill_rect(0, 0, W, 116, MAST)
    cv.hline(0, 116, W, CRIMSON, 4)
    f = font("masthead")
    f.draw(cv, W // 2, 64, "THE WORLD IN ONE DAY", WHITE, align="center")
    cv.hline(48, 82, W - 96, GOLD, 2)
    lf = font("label")
    lf.draw(cv, 48, 106, "SUNDAY · 6 DECEMBER 2026", GOLD_LT)
    lf.draw(cv, W // 2, 106, "THE DAY IN WORLD NEWS", GOLD_LT, align="center")
    lf.draw(cv, W - 48, 106, "LEAD: GAZA · HORMUZ · REKO DIQ", GOLD_LT, align="right")


def draw_lead(cv):
    tag_f, head_f, body_f = font("tag"), font("lead_head"), font("lead_body")
    stat_f = font("stat")
    x, w = 36, 580
    label = LEAD["kicker"]
    chip_w = int(tag_f.width(label)) + 18
    cv.fill_rect(x, 134, chip_w, 22, CRIMSON)
    tag_f.draw(cv, x + 9, 150, label, WHITE)
    lines = wrap(head_f, LEAD["headline"], w, max_lines=2)
    draw_lines(head_f, cv, x, 196, lines, 42, INK)
    blines = wrap(body_f, LEAD["body"], w, max_lines=4)
    draw_lines(body_f, cv, x, 282, blines, 26, (58, 56, 50))
    tag_f.draw(cv, x, 404, "WHY IT MATTERS", CRIMSON)
    cv.hline(x, 414, w, RULE, 1)
    slines = wrap(stat_f, LEAD["why"], w, max_lines=2)
    draw_lines(stat_f, cv, x, 444, slines, 25, INK)


def draw_illustration(cv):
    px, py, pw, ph = 640, 132, 348, 328
    cv.fill_rect(px, py, pw, ph, NIGHT)
    cv.fill_rect(px, py, pw, 2, GOLD)
    # Night sky bands, darkening towards the horizon glow.
    cv.fill_rect(px, py + 110, pw, 50, NIGHT2)
    cv.fill_rect(px, py + 160, pw, 40, NIGHT3)
    # Stars and a crescent moon.
    for sx, sy, r in [(668, 168, 1), (700, 154, 1), (748, 166, 2), (812, 150, 1),
                      (872, 164, 1), (916, 152, 2), (952, 174, 1), (780, 180, 1),
                      (690, 196, 1), (940, 196, 1)]:
        cv.disc(sx, sy, r, STAR)
    cv.disc(936, 168, 14, (232, 226, 200))
    cv.disc(941, 165, 12, NIGHT)
    # Caption.
    lf = font("label")
    lf.draw(cv, px + 16, py + 30, "GAZA CITY · OVERNIGHT STRIKE", GOLD_LT)
    cv.hline(px + 16, py + 40, 190, GOLD, 2)
    # Skyline silhouette, windows lit. Taller blocks stand on the ground
    # band so the lower half of the panel is city, not empty night.
    base = py + 232
    blocks = [(px + 8, 62, 66), (px + 46, 88, 92), (px + 96, 54, 60),
              (px + 130, 96, 104), (px + 186, 70, 78), (px + 228, 84, 90),
              (px + 276, 58, 64), (px + 312, 76, 84)]
    for bx, bw, bh in blocks:
        cv.fill_rect(bx, base - bh, bw, bh, (10, 13, 24))
    windows = [(px + 18, base - 48), (px + 30, base - 30), (px + 58, base - 66),
               (px + 70, base - 40), (px + 106, base - 38), (px + 142, base - 76),
               (px + 160, base - 52), (px + 196, base - 54), (px + 240, base - 64),
               (px + 252, base - 36), (px + 286, base - 42), (px + 322, base - 56),
               (px + 20, base - 60), (px + 62, base - 84), (px + 108, base - 50),
               (px + 146, base - 92), (px + 200, base - 70), (px + 244, base - 78),
               (px + 290, base - 54), (px + 324, base - 70)]
    for wx, wy in windows:
        cv.fill_rect(wx, wy, 4, 5, WINDOW)
    # Strike flash over the tallest block, with smoke rising.
    fx, fy = px + 152, base - 104
    cv.disc(fx, fy, 22, EMBER)
    cv.disc(fx, fy, 13, FLASH)
    cv.disc(fx, fy, 6, (255, 236, 180))
    for k in range(8):
        ang = k * math.pi / 4
        x1 = int(fx + 28 * math.cos(ang))
        y1 = int(fy + 28 * math.sin(ang))
        cv.line(fx, fy, x1, y1, FLASH, 2)
    cv.disc(fx - 4, fy - 26, 6, (110, 110, 112))
    cv.disc(fx + 4, fy - 36, 8, (110, 110, 112))
    cv.disc(fx + 12, fy - 46, 10, (110, 110, 112))
    # Searchlight beams sweeping the sky.
    cv.line(px + 60, base, px + 110, py + 60, (120, 128, 150), 2)
    cv.line(px + 290, base, px + 250, py + 66, (120, 128, 150), 2)
    # Ground band and caption at the foot of the panel.
    cv.fill_rect(px, base, pw, ph - (base - py), (12, 15, 26))
    cv.fill_rect(px, base, pw, 2, GOLD)
    # Foreground rooftops: a low block and a minaret tower, for depth.
    cv.fill_rect(px + 196, py + ph - 58, 104, 58, (8, 10, 20))
    cv.fill_rect(px + 212, py + ph - 50, 4, 5, WINDOW)
    cv.fill_rect(px + 240, py + ph - 44, 4, 5, WINDOW)
    cv.fill_rect(px + 272, py + ph - 50, 4, 5, WINDOW)
    cv.fill_rect(px + 36, py + ph - 84, 10, 84, (8, 10, 20))
    cv.disc(px + 41, py + ph - 86, 7, (8, 10, 20))
    cv.fill_rect(px + 40, py + ph - 96, 2, 10, (8, 10, 20))
    sf = font("small")
    sf.draw(cv, px + 16, py + ph - 12, "HAMAS CHIEF KILLED · SIX DEAD IN THE STRIKE",
            GOLD_LT)


def draw_markets(cv):
    x, y, w, h = 32, 476, 960, 52
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 1)
    lf, sf, tf = font("label"), font("label"), font("tag")
    lf.draw(cv, x + 16, y + 22, "MARKETS", NAVY2)
    tf.draw(cv, x + 16, y + 44, "FRI CLOSE", MUTED)
    cols = [x + 130, x + 270, x + 410, x + 550, x + 690, x + 830]
    divs = [x + 120, x + 260, x + 400, x + 540, x + 680, x + 820]
    for dx in divs:
        cv.vline(dx, y + 10, h - 20, RULE, 1)
    for (label, value, color), cx in zip(MARKETS, cols):
        tf.draw(cv, cx, y + 20, label, MUTED)
        sf.draw(cv, cx, y + 44, value, color)


def draw_card(cv, x, y, w, h, card):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 1)
    tag_f, head_f, body_f = font("tag"), font("card_head"), font("card_body")
    chip_w = int(tag_f.width(card["tag"])) + 16
    cv.fill_rect(x + 12, y + 12, chip_w, 20, card["color"])
    tag_f.draw(cv, x + 20, y + 27, card["tag"], WHITE)
    cx, cy = x + w - 32, y + 32
    cv.disc(cx, cy, 19, card["color"])
    ICONS[card["icon"]](cv, cx, cy, WHITE)
    inner = w - 24
    lines = wrap(head_f, card["head"], inner, max_lines=2)
    draw_lines(head_f, cv, x + 12, y + 66, lines, 26, INK)
    blines = wrap(body_f, card["body"], inner, max_lines=3)
    draw_lines(body_f, cv, x + 12, y + 118, blines, 20, (58, 56, 50))


def draw_grid(cv):
    cw, ch, gap = 229, 168, 14
    xs = [32 + i * (cw + gap) for i in range(4)]
    ys = [544, 728]
    for i, card in enumerate(CARDS):
        draw_card(cv, xs[i % 4], ys[i // 4], cw, ch, card)


def draw_also(cv):
    lf, bf = font("label"), font("body_sans")
    x, y = 32, 912
    lf.draw(cv, x, y + 16, "ALSO TODAY", CRIMSON)
    sep = "   ·   "
    first_w = 960 - int(lf.width("ALSO TODAY")) - 24
    lines, cur, cur_w, first = [], "", 0.0, True
    for item in ALSO:
        add = item if not cur else sep + item
        w = bf.width(add)
        limit = first_w if first else 960
        if cur and cur_w + w > limit:
            lines.append(cur)
            cur, cur_w, first = item, bf.width(item), False
        else:
            cur += add
            cur_w += w
    if cur:
        lines.append(cur)
    lx = x + int(lf.width("ALSO TODAY")) + 24
    bf.draw(cv, lx, y + 16, lines[0], INK)
    if len(lines) > 1:
        bf.draw(cv, x, y + 40, lines[1], INK)
    if len(lines) > 2:
        bf.draw(cv, x, y + 64, lines[2], INK)


def draw_footer(cv):
    sf = font("small")
    cv.hline(32, 988, 960, RULE, 1)
    sf.draw(cv, 32, 1010, FOOTER_SOURCES, MUTED)
    sf.draw(cv, 992, 1010, "by @vonzycelin", MUTED, align="right")


def main():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    draw_illustration(cv)
    draw_markets(cv)
    draw_grid(cv)
    draw_also(cv)
    draw_footer(cv)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "entry.png")
    write_png_rgb(path, W, H, bytes(cv.buf))
    size = os.path.getsize(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))
    if size > 1024 * 1024:
        print("WARNING: over the 1 MiB limit", file=sys.stderr)
        return 1
    return 0

# ---------------------------------------------------------------------------
# Verification helpers
#
# `--verify` re-renders the image twice and checks the result, so the entry
# can be checked end to end without trusting any screenshot. It renders into
# temporary directories and never changes the entry itself.
# ---------------------------------------------------------------------------

import hashlib
import subprocess
import tempfile


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _render_once(out_dir):
    """Render the entry once into out_dir and return the PNG path."""
    env = dict(os.environ)
    env["MAKEFUN_OUTPUT_DIR"] = out_dir
    here = os.path.join(BASE, "main.py")
    proc = subprocess.run(
        [sys.executable, here],
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        raise RuntimeError("render failed: " + (proc.stderr or proc.stdout))
    return os.path.join(out_dir, "entry.png")


def _png_size(path):
    """Return (width, height) from a PNG header, or None if not a PNG."""
    with open(path, "rb") as handle:
        head = handle.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def _check_atlases():
    """Every glyph atlas the renderer needs must parse as JSON."""
    broken = []
    for name in sorted(os.listdir(ASSETS)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(ASSETS, name)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                json.load(handle)
        except Exception:
            broken.append(name)
    return broken


def verify_entry():
    """Re-render twice and check determinism, size and atlases.

    Prints one line per check and returns 0 only when every check passes.
    """
    checks = []
    try:
        with tempfile.TemporaryDirectory() as first:
            with tempfile.TemporaryDirectory() as second:
                png_a = _render_once(first)
                png_b = _render_once(second)
                same = _sha256_file(png_a) == _sha256_file(png_b)
                checks.append(("deterministic", same, "two renders byte-identical"))
                size = _png_size(png_a)
                checks.append(("size-1024x1024", size == (1024, 1024), "got %r" % (size,)))
                checks.append(("nonempty", os.path.getsize(png_a) > 100000,
                               "%d bytes" % os.path.getsize(png_a)))
    except Exception as exc:  # noqa: BLE001 - report the failure, do not crash
        checks.append(("render", False, str(exc)))
    broken = _check_atlases()
    checks.append(("atlases-parse", not broken, "broken: %s" % (broken or "none",)))
    with open(os.path.join(BASE, "README.md"), "r", encoding="utf-8") as handle:
        readme = handle.read()
    checks.append(("readme-badges", "make.fun/badge/news-image-20261206" in readme,
                   "badge marker present"))
    ok = True
    for name, passed, detail in checks:
        print(("PASS " if passed else "FAIL ") + name + ": " + detail)
        ok = ok and passed
    print("verify: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    if "--verify" in sys.argv:
        sys.exit(verify_entry())
    sys.exit(main())
