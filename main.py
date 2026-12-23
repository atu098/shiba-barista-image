#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - one original picture, drawn in code.

Draft notes
-----------
1. One clear moment: a focused Shiba barista mid-pour, nothing else competing.
2. The dog fills the left-centre so the breed reads at a glance: red-orange
   coat, cream urajiro cheeks and muzzle, triangular ears, curled tail.
3. Cream eyebrow spots and white cheek fluff are the classic Shiba markings.
4. Concentration sells the joke: brows slanted, eyes locked down on the cup,
   tongue tip out, one effort sparkle by the ear.
5. Barista outfit: tilted flat cap, red neckerchief, teal denim apron with
   straps, a pocket, a paw-print logo and a name tag.
6. The milk pitcher is tilted high with a thin white stream falling in a
   gentle S-curve into the cup, droplets at the spout.
7. The cup is big and in the foreground so the latte art is unmissable:
   a rosetta of paired leaves under a heart, on a caramel crema ellipse.
8. Steam curls rise either side of the pour; one curl ends in a tiny heart.
9. Cafe warmth comes from the palette: cream wall, wood counter, teal
   accents, pendant lamps with soft glows, string lights overhead.
10. Set dressing stays at the edges: arched window with rooftops on the
    left, chalk menu and a shelf of cups and jars on the right.
11. A wooden SHIBA CAFE sign anchors the top; the chalkboard lists drinks.
12. Foreground props: croissant on a plate, scattered coffee beans, a tip
    jar with coins, so the counter feels worked on, not staged.
13. Flat shapes with a consistent dark-brown outline give a storybook feel.
14. Soft alpha shadows and lamp glows add light without muddying the flats.
15. Everything is drawn at twice size and box-downsampled for clean edges.
16. Pure standard library: shapes are scanline-filled by hand and the PNG
    is encoded with zlib and struct, no image libraries at all.
17. Output is 1024x1024 and well under the 1 MiB gate.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2  # supersampling factor; design coordinates are in final pixels

# Palette -----------------------------------------------------------------
INK = (74, 44, 26)          # warm dark brown outline
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 158)
WOOD = (166, 106, 62)
WOOD_D = (128, 76, 42)
WOOD_L = (196, 138, 86)
TEAL = (38, 110, 110)
TEAL_D = (27, 82, 86)
TEAL_L = (84, 158, 152)
CREAM = (255, 248, 235)
FUR = (232, 138, 62)        # shiba red-orange
FUR_D = (203, 105, 42)
FUR_L = (246, 170, 96)
URAJIRO = (255, 243, 222)   # cream underside markings
PINK = (244, 164, 150)
NOSE = (58, 38, 32)
RED = (196, 64, 52)
COFFEE = (146, 90, 48)
CREMA = (198, 138, 82)
MILK = (255, 252, 244)
STEEL = (196, 204, 210)
STEEL_D = (140, 152, 160)
STEEL_L = (232, 238, 242)
GOLD = (240, 190, 84)
GREEN = (70, 110, 74)
CHALK = (52, 78, 70)


class Canvas:
    def __init__(self):
        self.w = W * S
        self.h = H * S
        self.buf = bytearray(self.w * self.h * 3)

    # -- low level ------------------------------------------------------
    def _row_span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.buf[base:base + n * 3] = bytes(color) * n
        else:
            ia = 1.0 - alpha
            r, g, b = color
            buf = self.buf
            for i in range(base, base + n * 3, 3):
                buf[i] = int(buf[i] * ia + r * alpha)
                buf[i + 1] = int(buf[i + 1] * ia + g * alpha)
                buf[i + 2] = int(buf[i + 2] * ia + b * alpha)

    @staticmethod
    def _sc(v):
        return int(round(v * S))

    # -- shapes (design coordinates) ------------------------------------
    def rect(self, x, y, w, h, color, alpha=1.0):
        x0, x1 = self._sc(x), self._sc(x + w) - 1
        for yy in range(self._sc(y), self._sc(y + h)):
            self._row_span(yy, x0, x1, color, alpha)

    def gradient_rect(self, x, y, w, h, c_top, c_bot):
        y0, y1 = self._sc(y), self._sc(y + h)
        x0, x1 = self._sc(x), self._sc(x + w) - 1
        span = max(1, y1 - y0 - 1)
        for yy in range(y0, y1):
            t = (yy - y0) / span
            col = tuple(int(c_top[i] + (c_bot[i] - c_top[i]) * t)
                        for i in range(3))
            self._row_span(yy, x0, x1, col)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cy_s, ry_s = cy * S, ry * S
        for yy in range(self._sc(cy - ry), self._sc(cy + ry) + 1):
            t = (yy - cy_s) / ry_s
            if abs(t) > 1.0:
                continue
            dx = rx * S * math.sqrt(1.0 - t * t)
            self._row_span(yy, int(round(cx * S - dx)),
                           int(round(cx * S + dx)), color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring_ellipse(self, cx, cy, rx, ry, width, color, alpha=1.0):
        steps = max(24, int((rx + ry) * 1.2))
        for i in range(steps + 1):
            a = 2.0 * math.pi * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        width / 2.0, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        pts_s = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts_s]
        n = len(pts_s)
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(n):
                x1, y1 = pts_s[i]
                x2, y2 = pts_s[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row_span(yy, int(round(nodes[i])),
                               int(round(nodes[i + 1])), color, alpha)

    def capsule(self, x1, y1, x2, y2, r, color, alpha=1.0):
        # stamp circles along the segment; slice fills keep it fast
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.0, r * 0.55)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r,
                        color, alpha)

    def stroke_poly(self, pts, width, color, alpha=1.0, close=True):
        seq = list(pts) + ([pts[0]] if close else [])
        for (x1, y1), (x2, y2) in zip(seq, seq[1:]):
            self.capsule(x1, y1, x2, y2, width / 2.0, color, alpha)

    def bezier(self, p0, p1, p2, p3, width, color, alpha=1.0, taper=1.0):
        steps = 48
        prev = None
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
            r = width / 2.0 * (1.0 - (1.0 - taper) * t)
            if prev is not None:
                self.capsule(prev[0], prev[1], x, y, r, color, alpha)
            prev = (x, y)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
        steps = max(12, int(abs(a1 - a0) * (rx + ry) * 0.35))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.capsule(prev[0], prev[1], p[0], p[1],
                             width / 2.0, color, alpha)
            prev = p

    def soft_ellipse(self, cx, cy, rx, ry, color, max_alpha):
        for yy in range(self._sc(cy - ry), self._sc(cy + ry) + 1):
            ty = (yy / S - cy) / ry
            if abs(ty) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - ty * ty)
            x0, x1 = self._sc(cx - dx), self._sc(cx + dx)
            for xx in range(x0, x1 + 1):
                tx = (xx / S - cx) / rx
                d2 = tx * tx + ty * ty
                if d2 >= 1.0:
                    continue
                a = max_alpha * (1.0 - d2) ** 1.5
                i = (yy * self.w + xx) * 3
                ia = 1.0 - a
                self.buf[i] = int(self.buf[i] * ia + color[0] * a)
                self.buf[i + 1] = int(self.buf[i + 1] * ia + color[1] * a)
                self.buf[i + 2] = int(self.buf[i + 2] * ia + color[2] * a)

    def rounded_rect(self, x, y, w, h, r, color, alpha=1.0):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color, alpha)

    # -- motifs ----------------------------------------------------------
    def heart(self, cx, cy, size, color, squash=1.0, alpha=1.0):
        r = size * 0.52
        self.ellipse(cx - r * 0.92, cy - size * 0.28 * squash, r,
                     r * squash, color, alpha)
        self.ellipse(cx + r * 0.92, cy - size * 0.28 * squash, r,
                     r * squash, color, alpha)
        self.poly([(cx - size * 0.98, cy - size * 0.18 * squash),
                   (cx + size * 0.98, cy - size * 0.18 * squash),
                   (cx, cy + size * 1.05 * squash)], color, alpha)

    def paw(self, cx, cy, size, color, alpha=1.0):
        self.ellipse(cx, cy + size * 0.28, size * 0.62, size * 0.48,
                     color, alpha)
        for dx, dy, r in ((-0.78, -0.28, 0.30), (-0.28, -0.62, 0.33),
                          (0.28, -0.62, 0.33), (0.78, -0.28, 0.30)):
            self.ellipse(cx + dx * size, cy + dy * size, r * size,
                         r * 1.25 * size, color, alpha)

    def sparkle(self, cx, cy, size, color, alpha=1.0):
        self.poly([(cx, cy - size), (cx + size * 0.22, cy - size * 0.22),
                   (cx + size, cy), (cx + size * 0.22, cy + size * 0.22),
                   (cx, cy + size), (cx - size * 0.22, cy + size * 0.22),
                   (cx - size, cy), (cx - size * 0.22, cy - size * 0.22)],
                  color, alpha)

    def bean(self, cx, cy, rx, ry, angle, color=(104, 62, 36)):
        pts = []
        for i in range(20):
            a = 2.0 * math.pi * i / 20
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(angle) - ey * math.sin(angle),
                        cy + ex * math.sin(angle) + ey * math.cos(angle)))
        self.poly(pts, color)
        dx, dy = math.cos(angle), math.sin(angle)
        self.capsule(cx - dx * rx * 0.8, cy - dy * rx * 0.8,
                     cx + dx * rx * 0.8, cy + dy * rx * 0.8,
                     1.8, (66, 38, 22))

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph:
                for row, line in enumerate(glyph):
                    for col, bit in enumerate(line):
                        if bit == "#":
                            self.rect(cx + col * scale, y + row * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx - x - scale


FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    " ": ["....."] * 7,
}


def outlined_ellipse(cv, cx, cy, rx, ry, fill, width=5):
    cv.ellipse(cx, cy, rx + width / 2, ry + width / 2, INK)
    cv.ellipse(cx, cy, rx - width / 2, ry - width / 2, fill)


def outlined_poly(cv, pts, fill, width=5):
    cv.poly(pts, fill)
    cv.stroke_poly(pts, width, INK)


def draw_background(cv):
    cv.gradient_rect(0, 0, W, H, WALL_TOP, WALL_BOT)
    # faint wall stripes
    for x in range(40, W, 92):
        cv.rect(x, 0, 26, 850, (255, 240, 214), alpha=0.35)
    # wainscot line
    cv.rect(0, 812, W, 6, WOOD_D, alpha=0.55)

    # --- arched window, left -------------------------------------------
    arch = [(70, 545), (70, 255)]
    for i in range(17):
        a = math.pi - math.pi * i / 16
        arch.append((185 + 115 * math.cos(a), 255 - 115 * math.sin(a)))
    arch.append((300, 545))
    cv.poly(arch, (176, 216, 228))
    cv.poly([(70, 400), (150, 340), (225, 395), (300, 350), (300, 545),
             (70, 545)], (150, 188, 196))                    # rooftops
    cv.poly([(70, 455), (170, 405), (300, 460), (300, 545), (70, 545)],
            (118, 158, 168))
    for wx, wy in ((105, 470), (150, 490), (215, 475), (255, 500),
                   (120, 515), (235, 520)):
        cv.rect(wx, wy, 13, 17, GOLD)                        # lit windows
    cv.circle(238, 205, 34, (255, 224, 130))                 # sun
    cv.circle(238, 205, 44, (255, 232, 160), alpha=0.45)
    for bx, by in ((120, 215), (152, 195)):                 # birds
        cv.arc(bx - 11, by, 11, 8, math.pi * 1.15, math.pi * 1.95, 3.4, INK)
        cv.arc(bx + 11, by, 11, 8, math.pi * 1.05, math.pi * 1.85, 3.4, INK)
    cv.stroke_poly(arch, 11, WOOD_D)
    cv.capsule(185, 148, 185, 545, 4.5, WOOD_D)              # mullions
    cv.capsule(72, 350, 298, 350, 4.5, WOOD_D)
    cv.rect(52, 540, 266, 20, WOOD)                          # sill
    cv.rect(52, 540, 266, 6, WOOD_L)
    # plant on the sill
    cv.poly([(112, 540), (122, 498), (168, 498), (178, 540)], (178, 92, 60))
    cv.stroke_poly([(112, 540), (122, 498), (168, 498), (178, 540)], 4, INK)
    for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
        ex, ey = 145 + 44 * math.sin(a), 498 - 52 * math.cos(a)
        cv.capsule(145, 500, ex, ey, 4, GREEN)
        cv.ellipse(ex, ey, 13, 8, (92, 140, 88))

    # --- chalk menu, right ---------------------------------------------
    cv.rounded_rect(724, 238, 244, 214, 14, WOOD_D)
    cv.rounded_rect(738, 252, 216, 186, 9, CHALK)
    cv.text(782, 268, "MENU", 4.2, CREAM)
    cv.capsule(762, 312, 932, 312, 2.2, CREAM, alpha=0.7)
    rows = [("LATTE", 7), ("MOCHA", 6), ("CAPPU", 5)]
    for i, (name, dots) in enumerate(rows):
        y = 330 + i * 38
        cv.text(760, y, name, 2.6, (238, 246, 238))
        for d in range(dots):
            cv.circle(862 + d * 11, y + 15, 2.2, CREAM, alpha=0.75)
    cv.paw(918, 414, 15, CREAM, alpha=0.85)
    cv.heart(852, 412, 10, PINK, alpha=0.9)

    # --- shelf with cups and jars, right --------------------------------
    cv.rect(700, 196, 272, 14, WOOD)
    cv.rect(700, 196, 272, 5, WOOD_L)
    cv.poly([(716, 210), (716, 238), (744, 210)], WOOD_D)
    cv.poly([(928, 210), (928, 238), (956, 210)], WOOD_D)
    for i, col in enumerate((TEAL_L, RED, GOLD)):            # mugs
        x = 722 + i * 52
        cv.rounded_rect(x, 158, 36, 38, 7, col)
        cv.arc(x + 40, 177, 10, 12, -1.2, 1.2, 5, col)
        cv.rect(x + 4, 158, 28, 7, CREAM)
    for i, (x, hh) in enumerate(((884, 52), (928, 64))):     # bean jars
        cv.rounded_rect(x, 196 - hh, 38, hh, 8, (222, 234, 232))
        cv.rect(x + 3, 196 - hh + 16, 32, hh - 19, (120, 78, 46))
        cv.rect(x - 2, 190 - hh, 42, 10, WOOD_D)
        for bx, by in ((10, 26), (24, 34), (14, 44)):
            if by < hh - 6:
                cv.bean(x + bx, 196 - hh + by, 6, 4.4, 0.6, (88, 54, 32))

    # --- hanging mugs under the shelf -----------------------------------
    for i, col in enumerate((GOLD, TEAL_L, RED)):
        x = 742 + i * 66
        cv.capsule(x + 16, 452, x + 16, 474, 2.4, WOOD_D)
        cv.rounded_rect(x, 474, 34, 36, 7, col)
        cv.arc(x + 38, 492, 9, 11, -1.2, 1.2, 5, col)

    # --- sign ------------------------------------------------------------
    cv.capsule(400, 0, 400, 46, 3, WOOD_D)
    cv.capsule(648, 0, 648, 46, 3, WOOD_D)
    cv.rounded_rect(338, 44, 372, 82, 16, WOOD_D)
    cv.rounded_rect(350, 55, 348, 60, 12, WOOD)
    cv.rect(350, 82, 348, 4, WOOD_D, alpha=0.5)
    w = len("SHIBA CAFE") * 6 * 5.4 - 5.4
    cv.text(524 - w / 2, 68, "SHIBA CAFE", 5.4, CREAM)
    cv.paw(366, 86, 10, GOLD)
    cv.paw(684, 86, 10, GOLD)

    # --- string lights ----------------------------------------------------
    pts = []
    for i in range(41):
        x = i * W / 40
        pts.append((x, 18 + 34 * abs(math.sin(math.pi * i / 10)) ** 1.4))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        cv.capsule(x1, y1, x2, y2, 1.8, WOOD_D)
    for i in range(1, 40, 2):
        x, y = pts[i]
        cv.soft_ellipse(x, y + 13, 26, 26, (255, 214, 120), 0.35)
        cv.circle(x, y + 13, 7, GOLD)
        cv.circle(x - 2, y + 10, 2.6, CREAM)

    # --- pendant lamps -----------------------------------------------------
    for lx in (150, 884):
        cv.soft_ellipse(lx, 168, 130, 110, (255, 220, 150), 0.30)
        cv.capsule(lx, 0, lx, 96, 3.4, INK)
        cv.poly([(lx - 52, 150), (lx - 20, 96), (lx + 20, 96),
                 (lx + 52, 150)], TEAL)
        cv.stroke_poly([(lx - 52, 150), (lx - 20, 96), (lx + 20, 96),
                        (lx + 52, 150)], 4.5, INK)
        cv.ellipse(lx, 150, 52, 10, TEAL_D)
        cv.circle(lx, 158, 13, (255, 226, 140))


def draw_counter(cv):
    # counter top surface
    cv.poly([(0, 848), (W, 848), (W, 884), (0, 884)], WOOD_L)
    cv.rect(0, 848, W, 5, (222, 170, 112))
    # front face with planks
    cv.gradient_rect(0, 884, W, H - 884, WOOD, WOOD_D)
    for x in range(64, W, 128):
        cv.rect(x, 884, 5, H - 884, WOOD_D, alpha=0.65)
    cv.rect(0, 884, W, 6, WOOD_D)
    for gx, gy, gl in ((120, 930, 90), (420, 962, 120), (760, 936, 100),
                       (240, 992, 80), (880, 986, 90), (560, 1002, 110)):
        cv.capsule(gx, gy, gx + gl, gy, 2.6, WOOD_D, alpha=0.45)


def draw_shiba(cv):
    # curled tail behind the body, right side
    cv.arc(628, 648, 62, 58, -2.4, 2.2, 44, FUR_D)
    cv.arc(628, 648, 62, 58, -2.4, 2.2, 34, FUR)
    cv.arc(628, 648, 40, 37, -2.2, 2.0, 26, URAJIRO)
    cv.arc(632, 650, 20, 18, -2.0, 1.8, 15, FUR_L)

    # torso: shirt then apron
    torso = [(300, 560), (560, 560), (596, 852), (264, 852)]
    outlined_poly(cv, torso, CREAM, 5)
    apron = [(336, 596), (524, 596), (556, 852), (304, 852)]
    outlined_poly(cv, apron, TEAL, 5)
    cv.poly([(336, 596), (524, 596), (532, 660), (328, 660)], TEAL_D,
            alpha=0.55)
    cv.capsule(352, 596, 392, 548, 11, TEAL_D)               # straps
    cv.capsule(508, 596, 468, 548, 11, TEAL_D)
    cv.circle(392, 552, 8, GOLD)
    cv.circle(468, 552, 8, GOLD)
    # apron pocket with paw logo
    cv.rounded_rect(378, 716, 104, 92, 12, TEAL_D)
    cv.stroke_poly([(378, 728), (482, 728)], 3.4, TEAL_L, close=False)
    cv.paw(430, 764, 26, CREAM)
    # name tag
    cv.rounded_rect(478, 626, 62, 30, 7, CREAM)
    cv.paw(493, 641, 8, RED)
    cv.capsule(508, 636, 532, 636, 2.6, INK)
    cv.capsule(508, 646, 526, 646, 2.6, INK)
    # stitching
    for sx in range(322, 548, 26):
        cv.capsule(sx, 832, sx + 13, 832, 2.6, TEAL_L, alpha=0.8)

    # neckerchief
    cv.poly([(382, 540), (478, 540), (430, 606)], RED)
    cv.stroke_poly([(382, 540), (478, 540), (430, 606)], 4.5, INK)
    cv.circle(430, 548, 13, (168, 48, 40))
    cv.ellipse(430, 548, 13, 13, (168, 48, 40))

    # ears (behind head top, in front of background)
    for pts, inner in (
            ([(292, 330), (316, 158), (408, 262)], [(322, 300), (334, 205),
                                                      (378, 266)]),
            ([(452, 262), (544, 158), (568, 330)], [(482, 266), (526, 205),
                                                      (538, 300)])):
        outlined_poly(cv, pts, FUR, 5)
        cv.poly(inner, PINK)
        cv.poly([(inner[0][0] + 8, inner[0][1] - 6),
                 (inner[1][0] + 4, inner[1][1] + 22),
                 (inner[2][0] - 8, inner[2][1] - 4)], (250, 196, 182))

    # head: darker crescent first for shading, then main shape
    cv.ellipse(444, 408, 192, 168, FUR_D)
    cv.ellipse(430, 400, 192, 168, FUR)
    cv.ring_ellipse(430, 400, 190, 166, 5, INK)
    cv.ellipse(372, 300, 96, 52, FUR_L, alpha=0.55)          # forehead light
    # cheek fluff (cream zigzags at the jaw)
    for side in (-1, 1):
        cx = 430 + side * 168
        pts = [(cx, 430), (cx + side * 34, 462), (cx - side * 6, 470),
               (cx + side * 30, 506), (cx - side * 14, 512),
               (cx + side * 16, 548), (430 + side * 96, 548),
               (430 + side * 120, 452)]
        cv.poly(pts, URAJIRO)
    # cream lower face
    cv.ellipse(430, 478, 146, 102, URAJIRO)
    cv.ellipse(430, 442, 92, 62, URAJIRO)
    # muzzle
    cv.ellipse(430, 492, 74, 50, CREAM)
    outlined_ellipse(cv, 430, 462, 30, 21, NOSE, 4)
    cv.ellipse(419, 454, 10, 6, (150, 128, 118))             # nose shine
    cv.capsule(430, 482, 430, 500, 4, INK)
    cv.arc(414, 498, 17, 13, 0.15, math.pi * 0.95, 4.4, INK)  # mouth w
    cv.arc(446, 498, 17, 13, 0.05, math.pi * 0.85, 4.4, INK)
    # tongue tip of concentration, poking out the side
    cv.ellipse(492, 516, 17, 11, (240, 130, 140))
    cv.ring_ellipse(492, 516, 16, 10, 3.6, INK)
    cv.capsule(484, 512, 500, 520, 2.6, (206, 96, 108))

    # eyes: half-lidded, locked down-right on the cup
    for ex in (356, 504):
        cv.ellipse(ex, 398, 25, 29, CREAM)
        cv.ellipse(ex + 8, 412, 16, 18, NOSE)
        cv.circle(ex + 13, 404, 5.5, CREAM)
        cv.circle(ex + 3, 420, 3, CREAM)
        cv.arc(ex, 392, 27, 26, math.pi * 1.02, math.pi * 1.98, 7, INK)
        cv.capsule(ex - 24, 384, ex - 34, 374, 5, INK)       # lash flick
    # slanted concentration brows + cream brow spots
    cv.capsule(322, 348, 384, 366, 9, FUR_D)
    cv.capsule(538, 348, 476, 366, 9, FUR_D)
    cv.ellipse(352, 332, 17, 11, URAJIRO)
    cv.ellipse(508, 332, 17, 11, URAJIRO)
    # blush
    cv.ellipse(308, 462, 30, 17, PINK, alpha=0.65)
    cv.ellipse(552, 462, 30, 17, PINK, alpha=0.65)
    for bx in (296, 312, 540, 556):
        cv.capsule(bx, 456, bx + 8, 468, 3, (226, 120, 110), alpha=0.7)

    # barista cap: soft dome with a band, tilted, pencil behind the ear
    cap = [(330, 272), (344, 222), (392, 192), (468, 188), (522, 216),
           (538, 258), (462, 238), (392, 244)]
    outlined_poly(cv, cap, TEAL, 5)
    cv.poly([(330, 272), (392, 244), (462, 238), (538, 258), (534, 282),
             (430, 262), (334, 290)], TEAL_D)
    cv.ellipse(430, 198, 16, 9, TEAL_D)                      # cap button
    cv.capsule(392, 244, 400, 202, 3, TEAL_L, alpha=0.7)     # seams
    cv.capsule(468, 238, 462, 198, 3, TEAL_L, alpha=0.7)
    cv.capsule(548, 238, 596, 196, 6, GOLD)                  # pencil
    cv.poly([(596, 196), (610, 182), (604, 206)], (246, 214, 170))
    cv.poly([(604, 190), (610, 182), (606, 198)], INK)
    cv.capsule(548, 238, 558, 230, 7, PINK)                  # eraser

    # effort sparkle + sweat drop: the gentle joke of total focus
    cv.sparkle(636, 300, 20, GOLD)
    cv.sparkle(232, 352, 14, GOLD)
    drop = [(612, 372), (630, 404), (612, 422), (594, 404)]
    cv.poly(drop, (150, 205, 235))
    cv.circle(612, 406, 17, (150, 205, 235))
    cv.circle(605, 400, 5, CREAM)


def draw_left_paw_and_props(cv):
    # left arm resting on the counter, paw flat with toe beans
    cv.capsule(318, 640, 252, 800, 42, FUR_D)
    cv.capsule(312, 636, 248, 796, 38, FUR)
    cv.capsule(292, 712, 262, 786, 40, CREAM)                # shirt cuff
    cv.ellipse(244, 838, 52, 26, URAJIRO)
    cv.ring_ellipse(244, 838, 50, 24, 4.5, INK)
    for tx in (214, 244, 274):
        cv.capsule(tx, 824, tx, 838, 3.6, INK)

    # tip jar with coins, far left on the counter
    cv.soft_ellipse(112, 856, 58, 12, (90, 50, 26), 0.35)
    cv.rounded_rect(74, 726, 78, 124, 14, (214, 232, 230), alpha=0.85)
    cv.rect(78, 806, 70, 40, GOLD, alpha=0.85)
    for cx, cy in ((96, 822), (122, 812), (112, 834), (134, 830)):
        cv.circle(cx, cy, 11, (250, 208, 104))
        cv.ring_ellipse(cx, cy, 10, 10, 2.6, (196, 148, 52))
    cv.heart(113, 766, 15, RED)
    cv.rounded_rect(68, 712, 90, 20, 8, WOOD_D)
    cv.stroke_poly([(74, 740), (74, 836), (152, 836), (152, 740)], 4,
                   (150, 180, 178), close=False)

    # croissant on a plate, front left
    cv.soft_ellipse(392, 892, 104, 16, (90, 50, 26), 0.35)
    cv.ellipse(392, 886, 102, 24, CREAM)
    cv.ring_ellipse(392, 886, 100, 22, 4, INK)
    cv.ellipse(392, 884, 74, 15, (238, 228, 208))
    for i, (dx, r) in enumerate(((-62, 26), (-34, 36), (0, 42), (34, 36),
                                 (62, 26))):
        col = (222, 158, 84) if i % 2 else (204, 132, 62)
        cv.ellipse(392 + dx, 862 - (r - 26) * 0.4, r, r * 0.78, col)
        cv.arc(392 + dx, 862 - (r - 26) * 0.4, r * 0.92, r * 0.7,
               math.pi * 1.05, math.pi * 1.95, 4, (160, 98, 44))
    cv.sparkle(318, 812, 11, GOLD)

    # scattered beans on the counter
    for bx, by, a in ((520, 866, 0.5), (556, 878, 1.9), (872, 862, 0.9),
                      (908, 878, 2.4), (488, 880, 1.2), (180, 872, 0.3)):
        cv.bean(bx, by, 13, 9, a)


def draw_cup_and_pour(cv):
    cx = 692
    # saucer + shadow
    cv.soft_ellipse(cx, 898, 196, 26, (90, 50, 26), 0.38)
    cv.ellipse(cx, 892, 188, 34, CREAM)
    cv.ring_ellipse(cx, 892, 186, 32, 4.5, INK)
    cv.ellipse(cx, 890, 128, 21, (238, 228, 208))
    cv.ring_ellipse(cx, 890, 150, 25, 3, TEAL_L)

    # handle behind the cup body
    cv.arc(cx + 138, 806, 52, 58, -1.35, 1.35, 30, INK)
    cv.arc(cx + 138, 806, 52, 58, -1.35, 1.35, 21, CREAM)

    # cup body: tapered, teal band, paw emblem
    body = [(cx - 148, 726), (cx + 148, 726), (cx + 118, 866),
            (cx + 60, 884), (cx - 60, 884), (cx - 118, 866)]
    outlined_poly(cv, body, CREAM, 5)
    cv.poly([(cx - 138, 786), (cx + 138, 786), (cx + 126, 838),
             (cx - 126, 838)], TEAL)
    cv.poly([(cx - 138, 786), (cx + 138, 786), (cx + 136, 800),
             (cx - 136, 800)], TEAL_L)
    cv.paw(cx, 814, 21, CREAM)
    cv.capsule(cx - 118, 742, cx - 104, 852, 9, (255, 255, 255), alpha=0.7)

    # coffee surface with crema ring
    cv.ellipse(cx, 726, 148, 44, INK)
    cv.ellipse(cx, 726, 143, 40, COFFEE)
    cv.ellipse(cx, 726, 128, 34, CREMA)
    cv.ellipse(cx, 726, 112, 29, (172, 112, 62))

    # rosetta latte art: paired rounded leaves up a stem, heart on top
    for i in range(4):
        t = i / 3.0
        ly = 752 - t * 26
        spread = 66 - t * 34
        leaf = 30 - t * 12
        for side in (-1, 1):
            pts = []
            for k in range(13):
                a = math.pi * k / 12.0
                lx = side * (5 + (spread - 5) * math.sin(a) ** 0.75)
                ly2 = ly + 5 - 11 * a / math.pi \
                    - leaf * 0.34 * math.sin(a)
                pts.append((cx + lx, ly2))
            for k in range(12, -1, -1):
                a = math.pi * k / 12.0
                lx = side * (5 + (spread - 5) * math.sin(a) ** 0.75)
                ly2 = ly + 5 - 11 * a / math.pi \
                    + leaf * 0.26 * math.sin(a)
                pts.append((cx + lx, ly2))
            cv.poly(pts, MILK)
    cv.capsule(cx, 756, cx, 714, 5, MILK)                    # stem
    cv.heart(cx, 706, 26, MILK, squash=0.5)
    cv.circle(cx - 84, 716, 4.5, MILK, alpha=0.85)           # foam dots
    cv.circle(cx + 88, 734, 4, MILK, alpha=0.85)
    cv.circle(cx + 70, 710, 3.4, MILK, alpha=0.8)

    # milk stream: thin S-curve from spout to the rosetta heart
    cv.bezier((648, 600), (676, 648), (664, 682), (690, 712), 8.5, INK,
              taper=0.45)
    cv.bezier((648, 600), (676, 648), (664, 682), (690, 712), 5.2, MILK,
              taper=0.45)
    for dx, dy, r in ((636, 622, 4.5), (700, 660, 3.6), (654, 692, 3.2)):
        cv.circle(dx, dy, r, MILK)
        cv.ring_ellipse(dx, dy, r - 0.6, r - 0.6, 1.8, INK)

    # right arm reaching over, paw gripping the pitcher handle
    cv.capsule(548, 636, 676, 560, 38, FUR_D)
    cv.capsule(544, 630, 672, 554, 34, FUR)
    cv.capsule(606, 592, 640, 574, 35, CREAM)                # cuff

    # stainless pitcher, tilted toward the cup
    jug = [(664, 588), (700, 492), (788, 470), (812, 560), (764, 622),
           (700, 624)]
    outlined_poly(cv, jug, STEEL, 5)
    cv.poly([(700, 492), (788, 470), (796, 512), (706, 532)], STEEL_L)
    cv.ellipse(744, 482, 47, 15, STEEL_D)                    # milk surface
    cv.ellipse(742, 480, 40, 12, MILK)
    cv.poly([(664, 588), (700, 492), (722, 488), (692, 596)], STEEL_L,
            alpha=0.8)                                       # highlight
    cv.poly([(664, 588), (700, 624), (736, 624), (692, 596)], STEEL_D,
            alpha=0.55)                                      # shade
    cv.poly([(664, 588), (640, 596), (652, 612), (676, 606)], STEEL_D)
    cv.stroke_poly([(664, 588), (640, 596), (652, 612)], 4, INK,
                   close=False)                              # spout lip
    cv.arc(806, 540, 34, 44, -1.25, 1.25, 17, INK)           # handle
    cv.arc(806, 540, 34, 44, -1.25, 1.25, 10, STEEL_D)
    # paw over the handle: cream mitt with toe lines
    cv.ellipse(700, 556, 40, 34, URAJIRO)
    cv.ring_ellipse(700, 556, 38, 32, 4.5, INK)
    for tx in (682, 702, 722):
        cv.arc(tx, 548, 8, 14, math.pi * 1.1, math.pi * 1.9, 3.6, INK)

    # steam curls either side of the pour, one ending in a heart
    for sx, phase in ((572, 0.0), (848, 1.6)):
        pts = []
        for i in range(25):
            t = i / 24.0
            pts.append((sx + 14 * math.sin(phase + t * 5.2),
                        698 - t * 138))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            cv.capsule(x1, y1, x2, y2, 4.4, (255, 252, 246), alpha=0.5)
    cv.heart(848 + 14 * math.sin(1.6 + 5.2), 544, 12, PINK, alpha=0.9)
    cv.sparkle(548, 640, 13, GOLD)
    cv.sparkle(862, 668, 15, GOLD)
    cv.sparkle(896, 596, 10, GOLD)


def render():
    cv = Canvas()
    draw_background(cv)
    draw_shiba(cv)
    draw_counter(cv)
    draw_left_paw_and_props(cv)
    draw_cup_and_pour(cv)
    return cv


def downsample(cv):
    """Box-average the 2x buffer down to final size."""
    out = bytearray(W * H * 3)
    src, sw = cv.buf, cv.w
    for y in range(H):
        r0 = (2 * y) * sw * 3
        r1 = r0 + sw * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1]
                          + src[i1 + 4]) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2]
                          + src[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample(render()))
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
