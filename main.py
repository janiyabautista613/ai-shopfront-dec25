#!/usr/bin/env python3
"""Draw Your AI's Shopfront entry.

Draws one 600x800 portrait picture: "The Gilded Teapot", No. 42 --
a tea shop whose building is itself a giant copper teapot, standing
on a stone pavement.  Pure standard library: a small supersampling
rasteriser plus a hand-drawn stroke font, writing a PNG by hand, so
the program runs anywhere Python 3 does with nothing to install.
"""

import math
import os
import struct
import zlib

W, H = 600, 800          # final picture size (portrait)
SS = 2                   # supersampling factor for smooth edges
CW, CH = W * SS, H * SS  # canvas size


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def span(self, x0, x1, y, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = y * self.w * 3
        chunk = bytes(colour) * (x1 - x0 + 1)
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = chunk

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0), int(y1) + 1):
            self.span(x0, x1, y, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(cx - dx, cx + dx, y, colour)

    def ring(self, cx, cy, rx, ry, width, colour):
        steps = max(48, int(2 * math.pi * max(rx, ry) / 2))
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a),
                      width / 2, colour)

    def disc(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, pts, colour):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(nodes[i], nodes[i + 1], y, colour)

    def thick_line(self, pts, width, colour):
        r = width / 2
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / max(1.0, r * 0.6)))
            for s in range(steps + 1):
                t = s / steps
                self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, colour)

    def arc(self, cx, cy, rx, ry, a0, a1, width, colour):
        pts = []
        steps = 64
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.thick_line(pts, width, colour)

    def rrect(self, x0, y0, x1, y1, r, colour):
        self.rect(x0 + r, y0, x1 - r, y1, colour)
        self.rect(x0, y0 + r, x1, y1 - r, colour)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, colour)

    def downsample(self):
        out = bytearray(W * H * 3)
        for y in range(H):
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3
                    for dx in range(SS):
                        o = base + dx * 3
                        acc[0] += self.px[o]
                        acc[1] += self.px[o + 1]
                        acc[2] += self.px[o + 2]
                o = (y * W + x) * 3
                n = SS * SS
                out[o] = acc[0] // n
                out[o + 1] = acc[1] // n
                out[o + 2] = acc[2] // n
        return bytes(out)


# ---- a bold stroke font: each glyph is polylines in a 0..1 box ----
FONT = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.22, 0.62), (0.78, 0.62)]],
    "B": [[(0.1, 0), (0.1, 1)], [(0.1, 0), (0.62, 0), (0.85, 0.18),
           (0.85, 0.34), (0.62, 0.5), (0.1, 0.5)],
          [(0.62, 0.5), (0.9, 0.66), (0.9, 0.84), (0.62, 1), (0.1, 1)]],
    "C": [[(0.92, 0.2), (0.62, 0), (0.3, 0), (0.05, 0.28), (0.05, 0.72),
           (0.3, 1), (0.62, 1), (0.92, 0.8)]],
    "D": [[(0.1, 0), (0.1, 1)], [(0.1, 0), (0.55, 0), (0.92, 0.3),
           (0.92, 0.7), (0.55, 1), (0.1, 1)]],
    "E": [[(0.9, 0), (0.1, 0), (0.1, 1), (0.9, 1)], [(0.1, 0.5), (0.75, 0.5)]],
    "F": [[(0.9, 0), (0.1, 0), (0.1, 1)], [(0.1, 0.5), (0.72, 0.5)]],
    "G": [[(0.92, 0.2), (0.62, 0), (0.3, 0), (0.05, 0.28), (0.05, 0.72),
           (0.3, 1), (0.65, 1), (0.92, 0.78), (0.92, 0.55), (0.55, 0.55)]],
    "H": [[(0.1, 0), (0.1, 1)], [(0.9, 0), (0.9, 1)], [(0.1, 0.5), (0.9, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)], [(0.15, 1), (0.85, 1)]],
    "J": [[(0.85, 0), (0.85, 0.75), (0.6, 1), (0.25, 1), (0.05, 0.78)]],
    "K": [[(0.1, 0), (0.1, 1)], [(0.9, 0), (0.12, 0.52), (0.92, 1)]],
    "L": [[(0.1, 0), (0.1, 1), (0.9, 1)]],
    "M": [[(0.05, 1), (0.05, 0), (0.5, 0.55), (0.95, 0), (0.95, 1)]],
    "N": [[(0.08, 1), (0.08, 0), (0.92, 1), (0.92, 0)]],
    "O": [[(0.3, 0), (0.7, 0), (0.95, 0.25), (0.95, 0.75), (0.7, 1),
           (0.3, 1), (0.05, 0.75), (0.05, 0.25), (0.3, 0)]],
    "P": [[(0.1, 1), (0.1, 0), (0.65, 0), (0.92, 0.2), (0.92, 0.42),
           (0.65, 0.58), (0.1, 0.58)]],
    "Q": [[(0.3, 0), (0.7, 0), (0.95, 0.25), (0.95, 0.75), (0.7, 1),
           (0.3, 1), (0.05, 0.75), (0.05, 0.25), (0.3, 0)],
          [(0.62, 0.72), (0.98, 1.02)]],
    "R": [[(0.1, 1), (0.1, 0), (0.65, 0), (0.92, 0.2), (0.92, 0.42),
           (0.65, 0.58), (0.1, 0.58)], [(0.55, 0.58), (0.95, 1)]],
    "S": [[(0.9, 0.18), (0.6, 0), (0.28, 0), (0.08, 0.2), (0.12, 0.42),
           (0.5, 0.52), (0.88, 0.62), (0.92, 0.82), (0.68, 1), (0.32, 1),
           (0.08, 0.84)]],
    "T": [[(0.05, 0), (0.95, 0)], [(0.5, 0), (0.5, 1)]],
    "U": [[(0.08, 0), (0.08, 0.72), (0.3, 1), (0.7, 1), (0.92, 0.72),
           (0.92, 0)]],
    "V": [[(0.05, 0), (0.5, 1), (0.95, 0)]],
    "W": [[(0.02, 0), (0.22, 1), (0.5, 0.35), (0.78, 1), (0.98, 0)]],
    "X": [[(0.05, 0), (0.95, 1)], [(0.95, 0), (0.05, 1)]],
    "Y": [[(0.05, 0), (0.5, 0.45), (0.95, 0)], [(0.5, 0.45), (0.5, 1)]],
    "Z": [[(0.08, 0), (0.92, 0), (0.08, 1), (0.92, 1)]],
    "0": [[(0.32, 0), (0.68, 0), (0.9, 0.25), (0.9, 0.75), (0.68, 1),
           (0.32, 1), (0.1, 0.75), (0.1, 0.25), (0.32, 0)]],
    "1": [[(0.28, 0.22), (0.55, 0), (0.55, 1)], [(0.25, 1), (0.85, 1)]],
    "2": [[(0.12, 0.2), (0.35, 0), (0.68, 0), (0.9, 0.2), (0.88, 0.45),
           (0.1, 1), (0.92, 1)]],
    "3": [[(0.12, 0.15), (0.45, 0), (0.75, 0.05), (0.9, 0.25), (0.72, 0.48),
           (0.45, 0.5)], [(0.72, 0.48), (0.92, 0.68), (0.85, 0.9),
           (0.5, 1), (0.12, 0.88)]],
    "4": [[(0.68, 1), (0.68, 0), (0.05, 0.68), (0.95, 0.68)]],
    "5": [[(0.88, 0), (0.18, 0), (0.15, 0.42), (0.6, 0.38), (0.9, 0.55),
           (0.9, 0.82), (0.62, 1), (0.25, 1), (0.08, 0.85)]],
    "6": [[(0.85, 0.18), (0.55, 0), (0.25, 0.15), (0.08, 0.5), (0.1, 0.82),
           (0.35, 1), (0.68, 1), (0.9, 0.8), (0.88, 0.58), (0.62, 0.45),
           (0.3, 0.48), (0.1, 0.62)]],
    "7": [[(0.08, 0), (0.92, 0), (0.45, 1)]],
    "8": [[(0.32, 0), (0.68, 0), (0.88, 0.18), (0.8, 0.42), (0.5, 0.5),
           (0.2, 0.42), (0.12, 0.18), (0.32, 0)],
          [(0.5, 0.5), (0.85, 0.6), (0.9, 0.85), (0.65, 1), (0.35, 1),
           (0.1, 0.85), (0.15, 0.6), (0.5, 0.5)]],
    "9": [[(0.15, 0.82), (0.45, 1), (0.75, 0.85), (0.92, 0.5), (0.9, 0.18),
           (0.65, 0), (0.32, 0), (0.1, 0.2), (0.12, 0.42), (0.38, 0.55),
           (0.7, 0.52), (0.9, 0.38)]],
    "&": [[(0.85, 0.85), (0.35, 0.35), (0.2, 0.15), (0.4, 0), (0.6, 0.12),
           (0.45, 0.45), (0.15, 0.75), (0.25, 1), (0.6, 0.95), (0.95, 0.6)]],
    "-": [[(0.1, 0.5), (0.9, 0.5)]],
    ".": [[(0.45, 0.95), (0.55, 0.95)]],
    "'": [[(0.5, 0), (0.42, 0.25)]],
    " ": [],
}


def text_width(text, size, tracking=0.16):
    return len(text) * size * (0.72 + tracking) - size * tracking


def draw_text(c, text, cx, cy, size, colour, weight=None, tracking=0.16):
    """Centred stroke text. size = cap height in final-picture pixels."""
    s = size * SS
    w = text_width(text, size, tracking) * SS
    x = cx * SS - w / 2
    y = cy * SS - s / 2
    lw = (weight if weight else max(3.0, size * 0.17)) * SS
    for ch in text.upper():
        glyph = FONT.get(ch, [])
        for stroke in glyph:
            pts = [(x + gx * s * 0.72, y + gy * s) for gx, gy in stroke]
            if len(pts) == 1:
                c.disc(pts[0][0], pts[0][1], lw / 2, colour)
            elif pts:
                c.thick_line(pts, lw, colour)
        x += s * (0.72 + tracking)


def S(v):
    return v * SS


# ---------------- palette ----------------
SKY_TOP = rgb("#1d6f8e")
SKY_MID = rgb("#57b7c7")
SKY_LOW = rgb("#f7d9a0")
CREAM = rgb("#fff3d6")
INK = rgb("#26323f")
COPPER = rgb("#d95f33")
COPPER_D = rgb("#b54424")
COPPER_L = rgb("#f08a4b")
GOLD = rgb("#f2b33d")
GOLD_L = rgb("#ffd97a")
TEAL = rgb("#14655e")
TEAL_D = rgb("#0d4a45")
GLOW = rgb("#ffdf8e")
PINK = rgb("#e85d8a")
GREEN = rgb("#3e9b4f")
GREEN_D = rgb("#2c7a3c")
STONE = rgb("#b8a88f")
STONE_D = rgb("#97876e")
WHITE = rgb("#ffffff")


def draw():
    c = Canvas(CW, CH)

    # ---- sky: dawn gradient, sun, clouds, birds ----
    for y in range(int(S(700))):
        t = y / S(700)
        col = mix(SKY_TOP, SKY_MID, t * 1.6) if t < 0.62 else \
            mix(SKY_MID, SKY_LOW, (t - 0.62) / 0.38)
        c.span(0, CW - 1, y, col)
    # sun with halo, top right, fully in frame
    c.disc(S(505), S(88), S(62), mix(SKY_MID, GOLD_L, 0.45))
    c.disc(S(505), S(88), S(44), GOLD_L)
    c.disc(S(505), S(88), S(36), rgb("#ffe9a8"))
    for cx, cy, sc in ((105, 78, 1.0), (215, 48, 0.7), (395, 140, 0.62)):
        for dx, dy, r in ((-34, 6, 20), (0, -6, 27), (36, 6, 21), (2, 10, 24)):
            c.disc(S(cx + dx * sc), S(cy + dy * sc), S(r * sc),
                   rgb("#eaf7f5"))
    for bx, by, bs in ((150, 150, 13), (196, 128, 10), (88, 196, 9)):
        c.arc(S(bx - bs), S(by), S(bs), S(bs * 0.62), math.pi * 1.08,
              math.pi * 1.92, S(3.4), INK)
        c.arc(S(bx + bs), S(by), S(bs), S(bs * 0.62), math.pi * 1.08,
              math.pi * 1.92, S(3.4), INK)

    # ---- pavement ----
    c.rect(0, S(692), CW - 1, CH - 1, STONE)
    c.rect(0, S(692), CW - 1, S(700), STONE_D)
    for i, yy in enumerate((724, 756, 788)):
        c.rect(0, S(yy), CW - 1, S(yy + 3), STONE_D)
    for xx in (-40, 70, 180, 290, 400, 510, 620):
        c.thick_line([(S(300 + (xx - 300) * 0.82), S(700)),
                      (S(xx), S(800))], S(3), STONE_D)
    # warm pool of light under the shop
    c.ellipse(S(300), S(712), S(238), S(26), rgb("#cbb894"))

    # ---- teapot handle (behind body, right side) ----
    handle = [(S(468), S(352)), (S(532), S(368)), (S(556), S(424)),
              (S(548), S(492)), (S(500), S(540)), (S(460), S(548))]
    c.thick_line(handle, S(40), COPPER_D)
    c.thick_line([(x - S(4), y - S(5)) for x, y in handle], S(24), COPPER_L)

    # ---- spout (behind body, left side) ----
    spout = [(S(150), S(470)), (S(96), S(430)), (S(58), S(356)),
             (S(46), S(300)), (S(86), S(284)), (S(122), S(338)),
             (S(168), S(392)), (S(196), S(452))]
    c.polygon(spout, COPPER_D)
    spout_hi = [(S(150), S(452)), (S(104), S(414)), (S(72), S(350)),
                (S(62), S(306)), (S(84), S(298)), (S(112), S(344)),
                (S(152), S(396)), (S(178), S(442))]
    c.polygon(spout_hi, COPPER_L)
    # spout mouth
    c.ellipse(S(66), S(293), S(24), S(11), INK)
    c.ellipse(S(66), S(293), S(17), S(7), rgb("#5a2d1a"))

    # ---- teapot body ----
    c.ellipse(S(300), S(478), S(216), S(214), COPPER_D)
    c.ellipse(S(296), S(470), S(212), S(210), COPPER)
    # glossy highlight sweeping down the left belly
    c.arc(S(300), S(470), S(178), S(176), math.pi * 0.98, math.pi * 1.42,
          S(26), COPPER_L)
    c.arc(S(300), S(470), S(150), S(148), math.pi * 1.02, math.pi * 1.34,
          S(13), rgb("#f7b27a"))
    # decorative gold bands around the belly
    c.arc(S(300), S(470), S(206), S(204), math.pi * 0.06, math.pi * 0.94,
          S(7), GOLD)
    # little painted dots along the lower band
    for i in range(13):
        a = math.pi * (0.14 + 0.72 * i / 12)
        c.disc(S(300) + S(192) * math.cos(a), S(470) + S(190) * math.sin(a),
               S(5.5), GOLD_L)
    # foot / base ring the pot stands on
    c.ellipse(S(300), S(688), S(150), S(20), TEAL_D)
    c.ellipse(S(300), S(680), S(150), S(20), TEAL)
    c.ellipse(S(300), S(676), S(132), S(15), rgb("#1b7f74"))

    # ---- lid and knob, with steam ----
    c.ellipse(S(300), S(272), S(128), S(34), COPPER_D)
    c.ellipse(S(300), S(264), S(128), S(34), GOLD)
    c.ellipse(S(300), S(258), S(104), S(26), GOLD_L)
    c.rrect(S(288), S(214), S(312), S(240), S(8), COPPER_D)
    c.disc(S(300), S(208), S(21), COPPER)
    c.disc(S(293), S(201), S(7), COPPER_L)
    for sx, phase, hh in ((252, 0.0, 96), (300, 1.6, 118), (348, 3.1, 92)):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((S(sx + 17 * math.sin(phase + t * 5.2)),
                        S(196 - hh * t)))
        c.thick_line(pts, S(11), rgb("#ffffff"))
        c.thick_line(pts, S(5), rgb("#dff3f2"))

    # ---- the sign: cream banner across the belly ----
    c.rrect(S(112), S(306), S(488), S(470), S(26), INK)
    c.rrect(S(120), S(314), S(480), S(462), S(20), CREAM)
    draw_text(c, "THE GILDED", 300, 344, 34, TEAL_D, weight=6.2)
    draw_text(c, "TEAPOT", 300, 398, 52, COPPER_D, weight=10)
    draw_text(c, "FRESH TEA & CAKES", 300, 446, 18, TEAL, weight=3.4,
              tracking=0.12)

    # ---- round windows with glowing teacups inside ----
    for wx in (168, 432):
        c.disc(S(wx), S(548), S(58), GOLD)
        c.disc(S(wx), S(548), S(50), GLOW)
        c.disc(S(wx), S(548), S(50), rgb("#ffe9ad"))
        # shelves of colourful teapots / cups seen through glass
        c.rect(S(wx - 44), S(556), S(wx + 44), S(561), COPPER_D)
        for j, col in enumerate((PINK, TEAL, COPPER)):
            px = wx - 29 + j * 29
            c.ellipse(S(px), S(541), S(14), S(12), col)
            c.disc(S(px), S(527), S(4.5), col)
            c.polygon([(S(px - 12), S(543)), (S(px - 23), S(531)),
                       (S(px - 10), S(533))], col)
            c.arc(S(px + 15), S(541), S(6), S(7), -1.25, 1.25, S(3.5), col)
        for j, col in enumerate((TEAL, PINK, GOLD)):
            px = wx - 29 + j * 29
            c.polygon([(S(px - 12), S(571)), (S(px + 12), S(571)),
                       (S(px + 8), S(588)), (S(px - 8), S(588))], col)
            c.arc(S(px + 14), S(579), S(6), S(6), -1.25, 1.25, S(3), col)
        c.rect(S(wx - 44), S(592), S(wx + 44), S(596), COPPER_D)
        # window shine
        c.arc(S(wx), S(548), S(38), S(38), math.pi * 1.05, math.pi * 1.45,
              S(7), WHITE)
        c.ring(S(wx), S(548), S(54), S(54), S(7), COPPER_D)

    # ---- arched door in the middle, number 42 at the door ----
    c.rrect(S(238), S(492), S(362), S(692), S(52), INK)
    c.rrect(S(246), S(500), S(354), S(692), S(46), TEAL_D)
    c.rrect(S(254), S(508), S(346), S(692), S(40), TEAL)
    # door glass, warm light, hanging OPEN sign shape
    c.rrect(S(266), S(520), S(334), S(598), S(26), GLOW)
    c.rrect(S(266), S(520), S(334), S(598), S(26), rgb("#ffe9ad"))
    draw_text(c, "OPEN", 300, 560, 21, COPPER_D, weight=4.0, tracking=0.06)
    # number plaque on the door, big and unmissable
    c.disc(S(300), S(640), S(34), GOLD)
    c.ring(S(300), S(640), S(34), S(34), S(5), COPPER_D)
    draw_text(c, "42", 300, 642, 42, INK, weight=7.5, tracking=0.12)
    c.disc(S(343), S(640), S(5.5), GOLD_L)  # knob
    # step
    c.rrect(S(232), S(688), S(368), S(706), S(7), STONE_D)
    c.rrect(S(244), S(688), S(356), S(698), S(6), STONE)

    # ---- bunting strung from spout to handle over the sign ----
    bunt = []
    for i in range(41):
        t = i / 40
        x = 84 + (516 - 84) * t
        y = 292 - 40 * math.sin(math.pi * t) + 6 * t
        bunt.append((S(x), S(y)))
    c.thick_line(bunt, S(3.5), INK)
    flag_cols = [PINK, GOLD, TEAL, COPPER_L, rgb("#7a5fd0")]
    for i in range(9):
        t = 0.07 + 0.86 * i / 8
        x = 84 + (516 - 84) * t
        y = 292 - 40 * math.sin(math.pi * t) + 6 * t
        c.polygon([(S(x - 14), S(y + 2)), (S(x + 14), S(y + 2)),
                   (S(x), S(y + 30))], flag_cols[i % len(flag_cols)])

    # ---- planters with flowers flanking the door ----
    for px in (128, 472):
        c.polygon([(S(px - 34), S(656)), (S(px + 34), S(656)),
                   (S(px + 26), S(700)), (S(px - 26), S(700))], COPPER_D)
        c.rect(S(px - 38), S(644), S(px + 38), S(658), COPPER)
        for dx, dy, r in ((-24, -16, 17), (0, -26, 20), (24, -16, 17),
                          (-12, -34, 15), (14, -36, 15)):
            c.disc(S(px + dx), S(644 + dy), S(r), GREEN)
        for dx, dy in ((-26, -22), (-6, -40), (16, -28), (28, -44),
                       (2, -18), (-18, -44)):
            c.disc(S(px + dx), S(644 + dy), S(7), PINK)
            c.disc(S(px + dx), S(644 + dy), S(3), GOLD_L)

    # ---- chalkboard on the pavement: what is sold, in words too ----
    c.polygon([(S(52), S(724)), (S(122), S(724)), (S(130), S(792)),
               (S(44), S(792))], INK)
    c.polygon([(S(58), S(730)), (S(116), S(730)), (S(122), S(786)),
               (S(52), S(786))], TEAL_D)
    draw_text(c, "TEA", 87, 746, 27, CREAM, weight=5.0)
    # little chalk teacup under the word
    c.polygon([(S(70), S(766)), (S(104), S(766)), (S(98), S(782)),
               (S(76), S(782))], GOLD_L)
    c.arc(S(107), S(774), S(7), S(7), -1.2, 1.2, S(3.5), GOLD_L)
    # a cake stand on the other side of the pavement
    c.rect(S(492), S(752), S(498), S(788), INK)
    c.ellipse(S(495), S(790), S(26), S(6), INK)
    c.ellipse(S(495), S(750), S(40), S(9), GOLD)
    c.rrect(S(468), S(722), S(522), S(748), S(8), PINK)
    c.rrect(S(468), S(722), S(522), S(734), S(8), CREAM)
    for dx in (-18, 0, 18):
        c.disc(S(495 + dx), S(718), S(7), rgb("#c22e4a"))
        c.thick_line([(S(495 + dx), S(714)), (S(495 + dx + 4), S(704))],
                     S(3), GREEN_D)
    c.arc(S(495), S(750), S(44), S(34), math.pi, 2 * math.pi, S(4),
          rgb("#dff3f2"))

    return c


def write_png(path, pixels):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        probe = os.path.join(out_dir, ".probe")
        with open(probe, "wb") as fh:
            fh.write(b"x")
        os.remove(probe)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    pixels = draw().downsample()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, pixels)
    print(f"wrote {path}: {W}x{H} portrait, {size} bytes")


if __name__ == "__main__":
    main()
