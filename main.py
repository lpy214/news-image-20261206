#!/usr/bin/env python3
"""news-image-20261206: draw "The World Today", a 1024x1024 front-page poster
summing up Sunday 6 December 2026 in seven stories, and write it to
/output/entry.png.

Pure Python 3 standard library only. The program rasterises its own 5x7
bitmap font, draws every picture from shapes, and encodes the PNG by hand,
so two runs write byte-identical output. No network, no randomness, no clock.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

Stories (each happened or first reported on 6 December 2026, as carried that
morning by the wires and the morning papers):
  1. US military executes Fort Hood gunman Nidal Hasan by firing squad,
     its first execution in 65 years.
  2. Explosions and fires aboard five oil tankers in the Strait of Hormuz
     as US-Iran tensions rise; a US F-16 goes down over the strait.
  3. Gaza braces for a new storm after earlier storms hit 220,000
     Palestinians and damaged 103,000 tents.
  4. Militants attack Barrick's Reko Diq mine in Pakistan: eight killed,
     hostages taken, rescue operation ends.
  5. An expressway tunnel fire in eastern China kills 26 people.
  6. Reuters: China tested a satellite-based missile interception in
     late October.
  7. UK spy chief says more than 600,000 Russian troops have been killed
     in Ukraine.
Also noted: Manchester United end an 11-game winless run; Brazil's Lula
has a cancerous skin lesion removed; Gambia awaits election results;
Errol Musk is hospitalised in Rome.
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------------------
# 5x7 bitmap font, drawn from a plain grid. Each glyph is 7 rows of 5 cells;
# '#' is ink, '.' is empty. Lowercase letters sit on the same baseline with
# a 5-cell x-height; descenders (g, j, p, q, y) drop into the last row.
# ---------------------------------------------------------------------------

FONT = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".####", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".###.", "#...#", "#....", "#...#", ".###."),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "###..", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", "..#..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "—": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.#.", "#..##"),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.##.", "#....", ".###."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    "•": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
    "~": (".....", ".....", ".#..#", "#.##.", ".....", ".....", "....."),
    "^": ("..#..", ".#.#.", "#...#", ".....", ".....", ".....", "....."),
    "\\": ("#....", ".#...", ".#...", "..#..", "...#.", "...#.", "....#"),
    "|": ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "{": ("...##", "..#..", "..#..", ".##..", "..#..", "..#..", "...##"),
    "}": ("##...", "..#..", "..#..", "..##.", "..#..", "..#..", "##..."),
}

# ---------------------------------------------------------------------------
# Canvas: an RGB pixel buffer with shape-drawing helpers.
# ---------------------------------------------------------------------------

PAPER = (246, 241, 231)
INK = (26, 26, 26)
NAVY = (22, 35, 63)
NAVY_LT = (38, 56, 92)
RED = (178, 34, 24)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
GREY = (110, 104, 92)
BORDER = (216, 210, 196)
CARD = (255, 255, 255)
TEAL = (18, 110, 105)
ORANGE = (214, 106, 24)
SLATE = (84, 96, 110)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if t == 1:
                self.set(x0, y0, c)
            else:
                r = t // 2
                self.fill_rect(x0 - r, y0 - r, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            half = int(math.sqrt(max(0, r * r - (yy - cy) * (yy - cy))))
            if fill:
                self.fill_rect(cx - half, yy, half * 2 + 1, 1, c)
            else:
                self.set(cx - half, yy, c)
                self.set(cx + half, yy, c)

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        for yy in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((yy - cy) / ry) ** 2 if ry else 0.0
            half = int(rx * math.sqrt(max(0.0, t)))
            if fill:
                self.fill_rect(cx - half, yy, half * 2 + 1, 1, c)
            else:
                self.set(cx - half, yy, c)
                self.set(cx + half, yy, c)

    def poly(self, pts, c):
        # Scanline fill of a simple polygon.
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill_rect(int(math.ceil(xs[j])), yy,
                               int(math.floor(xs[j + 1])) - int(math.ceil(xs[j])) + 1, 1, c)

    def poly_line(self, pts, c, t=1):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, t)


def png_bytes(cv):
    """Encode the canvas as a PNG: filter 0 on every row, zlib level 6."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Text: the bitmap font, word wrap, and left/centred drawing.
# ---------------------------------------------------------------------------

CHAR_W = 6  # glyph cell width in font units (5 ink + 1 gap)
LINE_H = 8  # glyph cell height in font units (7 ink + 1 gap)


def text_width(s, scale):
    return sum(CHAR_W for _ in s) * scale - scale


def draw_text(cv, x, y, s, c, text, bold=False):
    """Draw text at scale s; returns the x just past the last glyph."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT["?"])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.fill_rect(cx + gx * s, y + gy * s, s, s, c)
                    if bold:
                        cv.fill_rect(cx + gx * s + max(1, s // 2), y + gy * s, s, s, c)
        cx += CHAR_W * s
    return cx


def centre_text(cv, cx, y, s, c, text, bold=False):
    w = text_width(text, s)
    draw_text(cv, cx - w // 2, y, s, c, text, bold)


def draw_text_box(cv, x, y, w, scale, c, text, bold=False, leading=None):
    """Word-wrap text into lines of at most w pixels; returns lines used."""
    words = text.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    lh = (leading if leading is not None else LINE_H * scale + 2)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * lh, scale, c, ln, bold)
    return len(lines)

# ---------------------------------------------------------------------------
# Pictograms, each drawn from shapes inside a small box (x, y, w, h).
# ---------------------------------------------------------------------------

def icon_courthouse(cv, x, y, w, h):
    # A courthouse front on a navy panel, with the scales of justice above.
    cv.fill_rect(x, y, w, h, NAVY)
    cv.fill_rect(x, y + h - 8, w, 8, NAVY_LT)
    # Scales of justice.
    sx, sy = x + w // 2, y + 14
    cv.fill_rect(sx - 1, sy, 3, 26, GOLD)
    cv.line(sx - 26, sy + 4, sx + 26, sy + 4, GOLD, 2)
    cv.poly([(sx - 36, sy + 26), (sx - 16, sy + 26), (sx - 26, sy + 8)], GOLD)
    cv.poly([(sx + 16, sy + 26), (sx + 36, sy + 26), (sx + 26, sy + 8)], GOLD)
    cv.circle(sx, sy - 4, 4, GOLD)
    # Pediment and columns.
    by = y + 52
    cv.poly([(x + 8, by), (x + w - 8, by), (x + w // 2, by - 18)], WHITE)
    for i in range(4):
        cx = x + 16 + i * ((w - 32) // 3)
        cv.fill_rect(cx - 4, by + 6, 8, h - 66, WHITE)
    cv.fill_rect(x + 8, by + h - 62, w - 16, 6, WHITE)


def icon_tanker(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (214, 232, 240))
    # Sun and smoke.
    cv.circle(x + w - 18, y + 16, 9, GOLD)
    cv.circle(x + 30, y + 18, 5, SLATE)
    cv.circle(x + 42, y + 12, 7, SLATE)
    # Hull and containers, with a fire on deck.
    cv.poly([(x + 8, y + h - 34), (x + w - 8, y + h - 34),
             (x + w - 18, y + h - 14), (x + 18, y + h - 14)], RED)
    cv.fill_rect(x + 16, y + h - 52, 14, 18, NAVY)
    cv.fill_rect(x + 34, y + h - 52, 14, 18, TEAL)
    cv.fill_rect(x + 52, y + h - 46, 12, 12, GOLD)
    cv.poly([(x + w - 34, y + h - 34), (x + w - 22, y + h - 52),
             (x + w - 12, y + h - 34)], ORANGE)
    cv.poly([(x + w - 30, y + h - 34), (x + w - 22, y + h - 46),
             (x + w - 16, y + h - 34)], (255, 196, 66))
    # Waves.
    for i in range(3):
        yy = y + h - 8 + i * 3
        cv.line(x + 6 + i * 8, yy, x + w - 6 - i * 8, yy, NAVY_LT, 2)


def icon_storm(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (226, 232, 238))
    # Rain cloud.
    cv.circle(x + 26, y + 26, 14, SLATE)
    cv.circle(x + 46, y + 20, 17, SLATE)
    cv.circle(x + 64, y + 28, 13, SLATE)
    cv.fill_rect(x + 22, y + 26, 52, 12, SLATE)
    # Rain.
    for i in range(5):
        rx = x + 16 + i * 13
        cv.line(rx, y + 46, rx - 4, y + 60, TEAL, 2)
    # Tent below.
    cv.poly([(x + 14, y + h - 8), (x + w // 2, y + 58), (x + w - 14, y + h - 8)],
            (178, 34, 24))
    cv.poly([(x + w // 2 - 10, y + h - 8), (x + w // 2, y + 74),
             (x + w // 2 + 10, y + h - 8)], (60, 20, 16))


def icon_mine(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (232, 224, 205))
    # Mountains.
    cv.poly([(x + 4, y + h - 6), (x + 34, y + 30), (x + 62, y + h - 6)], SLATE)
    cv.poly([(x + 26, y + 42), (x + 34, y + 30), (x + 42, y + 42)], WHITE)
    cv.poly([(x + 40, y + h - 6), (x + 72, y + 18), (x + w - 4, y + h - 6)],
            NAVY_LT)
    # Crossed pickaxes.
    cv.line(x + 14, y + 22, x + w - 20, y + h - 22, INK, 3)
    cv.line(x + w - 14, y + 22, x + 20, y + h - 22, INK, 3)
    cv.poly([(x + 10, y + 16), (x + 22, y + 14), (x + 18, y + 26)], INK)
    cv.poly([(x + w - 22, y + 14), (x + w - 10, y + 16), (x + w - 18, y + 26)],
            INK)


def icon_tunnel(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (30, 30, 34))
    # Tunnel mouth, glowing from inside.
    cv.ellipse(x + w // 2, y + h - 10, w // 2 - 8, h - 26, (64, 60, 58))
    cv.ellipse(x + w // 2, y + h - 10, w // 2 - 18, h - 38, ORANGE)
    cv.ellipse(x + w // 2, y + h - 10, w // 2 - 28, h - 50, (255, 196, 66))
    # Road dashes leading in.
    cv.fill_rect(x + w // 2 - 2, y + h - 8, 4, 8, WHITE)
    cv.fill_rect(x + w // 2 - 2, y + h - 22, 4, 8, (200, 200, 200))
    # Flame above the mouth.
    cv.poly([(x + w // 2 - 10, y + 14), (x + w // 2, y + 2),
             (x + w // 2 + 10, y + 14), (x + w // 2, y + 10)], ORANGE)


def icon_satellite(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (16, 22, 40))
    # Orbit ring.
    cv.ellipse(x + w // 2, y + h // 2, w // 2 - 6, h // 2 - 14, NAVY_LT,
               fill=False)
    # Stars.
    for sx, sy in ((12, 12), (w - 14, 18), (16, h - 16), (w - 20, h - 12)):
        cv.set(x + sx, y + sy, WHITE)
        cv.set(x + sx + 1, y + sy, WHITE)
        cv.set(x + sx, y + sy + 1, WHITE)
    # Body and panels.
    cv.fill_rect(x + w // 2 - 10, y + h // 2 - 8, 20, 16, GOLD)
    cv.fill_rect(x + 8, y + h // 2 - 5, 16, 10, TEAL)
    cv.fill_rect(x + w - 24, y + h // 2 - 5, 16, 10, TEAL)
    cv.line(x + w // 2 - 10, y + h // 2, x + 8, y + h // 2, WHITE, 2)
    cv.line(x + w // 2 + 10, y + h // 2, x + w - 8, y + h // 2, WHITE, 2)
    # Dish and a small projectile streak.
    cv.poly([(x + w // 2 - 4, y + h // 2 - 8), (x + w // 2 + 4, y + h // 2 - 8),
             (x + w // 2, y + h // 2 - 20)], WHITE)
    cv.line(x + w - 26, y + 12, x + w - 8, y + 26, (255, 196, 66), 2)


def icon_helmet(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (228, 224, 212))
    # Soldier's helmet, front view.
    cv.ellipse(x + w // 2, y + h // 2 + 4, 30, 26, (74, 92, 58))
    cv.fill_rect(x + w // 2 - 36, y + h // 2 + 12, 72, 8, (58, 74, 46))
    cv.line(x + w // 2, y + h // 2 - 22, x + w // 2, y + h // 2 + 12,
            (58, 74, 46), 3)
    # Star on the helmet.
    cx, cy = x + w // 2, y + h // 2 - 2
    cv.poly([(cx, cy - 8), (cx + 2, cy - 2), (cx + 8, cy - 2), (cx + 3, cy + 2),
             (cx + 5, cy + 8), (cx, cy + 4), (cx - 5, cy + 8), (cx - 3, cy + 2),
             (cx - 8, cy - 2), (cx - 2, cy - 2)], GOLD)


# ---------------------------------------------------------------------------
# Layout helpers: kicker, headline, body and a story card.
# ---------------------------------------------------------------------------

def kicker(cv, x, y, text, color):
    draw_text(cv, x, y, 2, color, text, bold=True)
    cv.fill_rect(x, y + 18, text_width(text, 2), 3, color)


def headline(cv, x, y, w, scale, text, color=INK):
    """Uppercase headline, wrapped; returns the y below it."""
    lines = []
    words = text.split(" ")
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    lh = LINE_H * scale + 3
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * lh, scale, color, ln, bold=True)
    return y + len(lines) * lh


def story_card(cv, x, y, w, h, kicker_text, kick_color, title, body, icon):
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, BORDER, 1)
    cv.fill_rect(x, y, w, 5, kick_color)
    pad = 14
    ix = x + w - 96
    iy = y + 16
    icon(cv, ix, iy, 82, 82)
    kicker(cv, x + pad, y + 18, kicker_text, kick_color)
    ty = headline(cv, x + pad, y + 48, w - pad - 110, 2, title)
    body_y = max(ty + 6, y + 106)  # keep clear of the icon box
    draw_text_box(cv, x + pad, body_y, w - 2 * pad, 2, INK, body,
                  leading=LINE_H * 2 + 3)

# ---------------------------------------------------------------------------
# The poster.
# ---------------------------------------------------------------------------

def draw_poster():
    cv = Canvas(W, H, PAPER)

    # --- Masthead -------------------------------------------------------
    cv.fill_rect(0, 0, W, 112, NAVY)
    cv.fill_rect(0, 112, W, 4, GOLD)
    centre_text(cv, W // 2, 14, 5, WHITE, "THE WORLD TODAY", bold=True)
    centre_text(cv, W // 2, 66, 3, GOLD, "SUNDAY 6 DECEMBER 2026", bold=True)
    centre_text(cv, W // 2, 92, 2, (200, 208, 224),
                "ONE DAY  •  WORLD NEWS  •  ONE IMAGE")

    # --- Lead story -----------------------------------------------------
    lx, ly, lw, lh = 24, 130, 976, 262
    cv.fill_rect(lx, ly, lw, lh, CARD)
    cv.rect(lx, ly, lw, lh, BORDER, 1)
    cv.fill_rect(lx, ly, lw, 5, RED)
    kicker(cv, lx + 18, ly + 18, "UNITED STATES", RED)
    hy = headline(cv, lx + 18, ly + 48, 600, 3,
                  "FORT HOOD GUNMAN EXECUTED BY FIRING SQUAD")
    draw_text_box(cv, lx + 18, hy + 10, 600, 2, INK,
                  "Nidal Hasan, the former Army major who killed 13 "
                  "people in the 2009 Fort Hood rampage, was executed "
                  "by firing squad in Texas. It is the US military's "
                  "first execution in 65 years. The Supreme Court "
                  "turned down his last appeal an hour before, and "
                  "President Trump called the execution justice.",
                  leading=LINE_H * 2 + 4)
    icon_courthouse(cv, lx + lw - 330, ly + 18, 312, 222)

    # --- Row of three ---------------------------------------------------
    row_y = 406
    card_w = 314
    gap = 17
    card_h = 266
    stories_row1 = [
        ("MIDDLE EAST", TEAL, "FIRES ABOARD FIVE TANKERS IN STRAIT OF HORMUZ",
         "Explosions and fires hit five oil tankers in the strait "
         "as US-Iran tensions rise. A US F-16 also went down over "
         "the same waters.", icon_tanker),
        ("GAZA", ORANGE, "GAZA BRACES FOR A NEW STORM",
         "Earlier storms hit 220,000 Palestinians and damaged "
         "103,000 tents. With another storm coming, flooding raises "
         "health risks for families in tents.",
         icon_storm),
        ("PAKISTAN", SLATE, "EIGHT KILLED IN ATTACK ON REKO DIQ MINE",
         "Militants attacked Barrick's copper-gold mine in "
         "Balochistan, killing an Australian, two South Africans "
         "and five Pakistanis. Dozens were taken hostage.", icon_mine),
    ]
    for i, (kick, col, title, body, icon) in enumerate(stories_row1):
        story_card(cv, 24 + i * (card_w + gap), row_y, card_w, card_h,
                   kick, col, title, body, icon)

    # --- Row of three ---------------------------------------------------
    row2_y = 686
    stories_row2 = [
        ("CHINA", RED, "26 KILLED IN EXPRESSWAY TUNNEL FIRE",
         "A blaze in an expressway tunnel in eastern China killed "
         "26 people, the world's deadliest road tunnel fire.",
         icon_tunnel),
        ("SPACE", NAVY_LT, "CHINA TESTED SATELLITE MISSILE INTERCEPT",
         "Reuters reports China used a satellite in orbit in late "
         "October to launch a projectile at a missile fired from "
         "the ground.", icon_satellite),
        ("UKRAINE", TEAL, "600,000+ RUSSIAN TROOPS KILLED, SPY CHIEF SAYS",
         "Britain's spy chief says over 600,000 Russian troops "
         "have been killed in Ukraine. Kyiv's drones hit a chemical "
         "plant in Tver.", icon_helmet),
    ]
    for i, (kick, col, title, body, icon) in enumerate(stories_row2):
        story_card(cv, 24 + i * (card_w + gap), row2_y, card_w, card_h,
                   kick, col, title, body, icon)

    # --- Footer ---------------------------------------------------------
    fy = 960
    cv.fill_rect(24, fy, 976, 2, GOLD)
    draw_text(cv, 24, fy + 10, 2, RED, "ALSO TODAY:", bold=True)
    draw_text_box(cv, 24, fy + 32, 976, 2, INK,
                  "Manchester United end an 11-game winless run  •  "
                  "Lula has a skin lesion removed  •  "
                  "Gambia awaits vote results  •  "
                  "Errol Musk in Rome hospital.",
                  leading=LINE_H * 2 + 1)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(draw_poster())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
