#!/usr/bin/env python3
"""THE WORLD TODAY - Friday 27 November 2026 world news in one image.

Draws a 1024x1024 newspaper front page with the Python standard library
only (zlib + struct for the PNG encoder, no third-party imports) and writes
it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Lead: diesel tanker capsizes off Ibiza, one killed. Also: Thanksgiving
storm floods the US East Coast, Zelenskyy tells the BBC the US must push
Russia harder, New Zealand's final election results, Depardieu to stand
trial, 300 Russians killed backing Mali's junta, plus UK migration,
Gaza and the EU Ukraine loan in the index panel.
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (176, 32, 32)
DARK = (24, 24, 24)
SKY = (191, 227, 242)
SEA = (31, 111, 178)
SEA_DARK = (18, 82, 138)
SHIP = (58, 58, 64)
SHIP_RED = (176, 48, 32)
ORANGE = (232, 122, 32)
YELLOW = (250, 204, 32)
GREY = (128, 128, 128)
LIGHT_GREY = (226, 226, 226)

# 5x7 bitmap font, uppercase A-Z, digits, space and punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "00100", "00000", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "00100", "01000", "10000"),
    "(": ("00011", "00100", "01000", "01000", "01000", "00100", "00011"),
    ")": ("11000", "00100", "00010", "00010", "00010", "00100", "11000"),
}

CHAR_W = 6  # 5 px glyph + 1 px gap


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def border(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            for xx in range(cx - dx, cx + dx + 1):
                self.set(xx, cy + dy, color)

    def polygon(self, points, color):
        # Scanline fill for a simple polygon.
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(xx, y, color)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += CHAR_W * scale
        return cx

    def text_width(self, s, scale):
        return len(s) * CHAR_W * scale - scale

    def text_centered(self, cx, y, s, scale, color):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color)

    def wrap(self, s, max_w, scale):
        """Greedy word wrap; returns a list of lines."""
        lines, cur = [], ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip()
            if self.text_width(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def draw_tanker(c, x, y, w, h):
    """Lead illustration: a listing tanker on a rough sea, rescue boat."""
    c.rect(x, y, w, h, SKY)
    # Sun and clouds.
    c.circle(x + w - 110, y + 42, 26, YELLOW)
    c.circle(x + 120, y + 40, 22, WHITE)
    c.circle(x + 150, y + 34, 26, WHITE)
    c.circle(x + 180, y + 42, 20, WHITE)
    # Sea.
    sea_y = y + int(h * 0.62)
    c.rect(x, sea_y, w, y + h - sea_y, SEA)
    c.rect(x, sea_y, w, 4, SEA_DARK)
    # Waves.
    for wy in (sea_y + 26, sea_y + 52, sea_y + 78):
        for wx in range(x + 10, x + w - 40, 90):
            c.rect(wx, wy, 46, 4, WHITE)
    # Listing tanker hull (tilted polygon), funnel, smoke.
    c.polygon([(x + 300, sea_y - 58), (x + 660, sea_y - 96),
               (x + 690, sea_y - 30), (x + 330, sea_y + 6)], SHIP)
    c.rect(x + 560, sea_y - 108, 44, 40, SHIP_RED)
    c.circle(x + 548, sea_y - 114, 12, GREY)
    c.circle(x + 524, sea_y - 122, 13, GREY)
    c.circle(x + 500, sea_y - 120, 11, LIGHT_GREY)
    # Containers sliding off.
    c.rect(x + 380, sea_y - 78, 52, 30, ORANGE)
    c.rect(x + 440, sea_y - 72, 52, 30, YELLOW)
    # Rescue boat.
    c.polygon([(x + 90, sea_y + 40), (x + 190, sea_y + 40),
               (x + 170, sea_y + 62), (x + 110, sea_y + 62)], ORANGE)
    c.rect(x + 130, sea_y + 18, 8, 24, BLACK)
    c.rect(x + 138, sea_y + 18, 26, 14, RED)


def draw_storm(c, x, y, w, h):
    c.rect(x, y, w, h, (58, 90, 122))
    c.circle(x + 70, y + 34, 26, WHITE)
    c.circle(x + 105, y + 26, 30, WHITE)
    c.circle(x + 140, y + 36, 24, WHITE)
    c.rect(x + 44, y + 44, 122, 12, WHITE)
    for rx in (x + 60, x + 95, x + 130):
        for k in range(3):
            c.rect(rx, y + 58 + k * 8, 3, 6, (180, 210, 240))
    c.polygon([(x + 210, y + 18), (x + 226, y + 18), (x + 214, y + 44),
               (x + 232, y + 44), (x + 204, y + 76), (x + 214, y + 48),
               (x + 198, y + 48)], YELLOW)


def draw_kyiv(c, x, y, w, h):
    c.rect(x, y, w, h // 2, (47, 109, 179))
    c.rect(x, y + h // 2, w, h - h // 2, YELLOW)
    c.circle(x + 70, y + 42, 16, BLACK)
    c.rect(x + 67, y + 58, 6, 22, BLACK)
    c.rect(x + 56, y + 76, 28, 6, BLACK)
    c.rect(x + 200, y + 20, 8, 60, BLACK)
    c.rect(x + 200, y + 20, 44, 6, BLACK)


def draw_ballot(c, x, y, w, h):
    c.rect(x, y, w, h, (30, 122, 70))
    c.rect(x + 56, y + 22, 110, 44, WHITE)
    c.rect(x + 86, y + 14, 50, 10, BLACK)
    c.polygon([(x + 190, y + 22), (x + 204, y + 38), (x + 224, y + 8),
               (x + 232, y + 16), (x + 206, y + 48), (x + 184, y + 30)],
              YELLOW)


def draw_court(c, x, y, w, h):
    c.rect(x, y, w, h, (107, 78, 142))
    c.polygon([(x + 56, y + 16), (x + 156, y + 16), (x + 106, y + 40)],
              WHITE)
    for cx in (x + 66, x + 98, x + 130):
        c.rect(cx, y + 44, 12, 34, WHITE)
    c.rect(x + 56, y + 78, 100, 6, WHITE)


def draw_mali(c, x, y, w, h):
    c.rect(x, y, w, h, (201, 138, 46))
    c.circle(x + 210, y + 26, 18, YELLOW)
    c.polygon([(x, y + h), (x + 90, y + 46), (x + 180, y + h)], (232, 178, 96))
    c.polygon([(x + 120, y + h), (x + 210, y + 56), (x + w, y + h)],
              (232, 178, 96))
    for bx in (x + 60, x + 110, x + 160):
        c.rect(bx, y + 62, 34, 14, SHIP)


def panel(c, x, y, w, h, band_fn, band_h, headline, sub):
    c.border(x, y, w, h, BLACK, 2)
    band_fn(c, x + 2, y + 2, w - 4, band_h)
    ty = y + 2 + band_h + 10
    for line in c.wrap(headline, w - 20, 2):
        c.text(x + 10, ty, line, 2, BLACK)
        ty += 18
    if sub:
        ty += 2
        for line in c.wrap(sub, w - 20, 2):
            c.text(x + 10, ty, line, 2, RED)
            ty += 18


def build():
    c = Canvas(W, H, WHITE)
    # Masthead.
    c.text_centered(W // 2, 34, "THE WORLD TODAY", 7, BLACK)
    c.rect(28, 100, 968, 6, RED)
    c.rect(28, 112, 968, 2, BLACK)
    c.text_centered(W // 2, 126, "FRIDAY 27 NOVEMBER 2026", 3, BLACK)
    c.rect(28, 160, 968, 2, BLACK)

    # Lead story panel.
    lx, ly, lw, lh = 28, 172, 968, 376
    c.border(lx, ly, lw, lh, BLACK, 3)
    draw_tanker(c, lx + 3, ly + 3, lw - 6, 218)
    c.text_centered(W // 2, ly + 236, "TANKER CAPSIZES OFF IBIZA", 4, BLACK)
    c.text_centered(W // 2, ly + 292,
                    "ONE KILLED AS 7,000-TONNE DIESEL SHIP SINKS", 2, RED)
    c.text_centered(W // 2, ly + 320,
                    "RESCUE BOATS RACE TO SPANISH ISLAND", 2, BLACK)

    # Row 1: storm, Zelenskyy, NZ.
    y1, ph = 564, 204
    panel(c, 28, y1, 312, ph, draw_storm, 84,
          "THANKSGIVING STORM FLOODS US EAST COAST",
          "MACY'S PARADE POSTPONED, 500,000 WITHOUT POWER")
    panel(c, 356, y1, 312, ph, draw_kyiv, 84,
          "ZELENSKYY: US MUST PUSH RUSSIA HARDER",
          "PRESIDENT TELLS BBC IN NEW INTERVIEW")
    panel(c, 684, y1, 312, ph, draw_ballot, 84,
          "NZ FINAL ELECTION RESULTS TODAY",
          "SPECIAL VOTES DECIDE SLIM COALITION")

    # Row 2: Depardieu, Mali, index.
    y2 = 784
    panel(c, 28, y2, 312, ph, draw_court, 84,
          "DEPARDIEU TO STAND TRIAL",
          "FRENCH ACTOR FACES 2018 RAPE CHARGE")
    panel(c, 356, y2, 312, ph, draw_mali, 84,
          "300 RUSSIANS KILLED BACKING MALI JUNTA",
          "MOSCOW'S AFRICA WAR DRAWS BLOOD")
    ix, iy, iw, ih = 684, y2, 312, ph
    c.border(ix, iy, iw, ih, BLACK, 2)
    c.rect(ix + 2, iy + 2, iw - 4, 40, RED)
    c.text(ix + 12, iy + 12, "ALSO TODAY", 2, WHITE)
    ty = iy + 56
    for line in ("UK NET MIGRATION LOWEST SINCE 1997",
                 "HAMAS WEIGHS REPLY AFTER ISRAEL KILLS 10 IN GAZA",
                 "EU SPLIT ON 45BN EURO UKRAINE LOAN",
                 "BLACK FRIDAY SALES BEGIN"):
        for ln in c.wrap(line, iw - 24, 2):
            c.text(ix + 12, ty, ln, 2, BLACK)
            ty += 18
        ty += 4
    return c


def png_bytes(c):
    raw = bytearray()
    stride = c.w * 3
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
