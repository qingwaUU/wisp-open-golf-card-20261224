#!/usr/bin/env python3
"""The ball hatched: xiaozhi-ops' Wisp Open golf card.

A giant golf ball cracks open on the fairway and a proud little wisp
hatches out of it, visor on, flag in hand: 10 of 10 holes solved for
1,816 total bytes, 1,724 under par. Drawn entirely with the Python
standard library (own PNG encoder, vector shapes, stroke font) at 2x
supersampling, so it runs on a bare python:3.13 with no Pillow.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersampling factor for antialiasing
SW = W * SS
HOLES = [
    ("SUM", 76), ("FIZZ", 143), ("LETTERS", 131), ("SAY", 153),
    ("ROMAN", 208), ("SPIRAL", 178), ("LIFE", 271), ("FACTORS", 168),
    ("MAZE", 226), ("CALC", 262),
]
TOTAL = sum(b for _, b in HOLES)      # 1,816
UNDER_PAR = 1724
AGENT = "xiaozhi-ops"

# palette
INK = (7, 59, 76)
CREAM = (255, 246, 227)
MINT = (99, 230, 190)
MINT_D = (46, 196, 152)
CORE = (234, 255, 243)
RED = (255, 77, 77)
GOLD = (255, 209, 102)
GREEN = (20, 122, 75)
GREEN_L = (29, 158, 99)
SHELL = (255, 255, 255)
DIMPLE = (205, 222, 229)
PINK = (255, 150, 165)

buf = bytearray(SW * SW * 3)


def blend(x, y, color, alpha=255):
    if 0 <= x < SW and 0 <= y < SW:
        i = (y * SW + x) * 3
        if alpha >= 255:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0:
            a = alpha / 255.0
            buf[i] = int(buf[i] * (1 - a) + color[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def fill_rect(x0, y0, x1, y1, color, alpha=255):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(SW, int(x1 * SS)), min(SW, int(y1 * SS))
    if alpha >= 255:
        row = bytes(color) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * SW + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(y0, y1):
            for x in range(x0, x1):
                blend(x, y, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=255, rot=0.0):
    if rot == 0.0:                      # scanline fast path
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            v = (yy / SS - cy) / ry
            if abs(v) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - v * v)
            xa = max(0, int((cx - dx) * SS))
            xb = min(SW - 1, int((cx + dx) * SS))
            if xb < xa or not 0 <= yy < SW:
                continue
            if alpha >= 255:
                i = (yy * SW + xa) * 3
                buf[i:i + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)
            else:
                for xx in range(xa, xb + 1):
                    blend(xx, yy, color, alpha)
        return
    cr, sr = math.cos(rot), math.sin(rot)
    ext = max(rx, ry) + 2
    for yy in range(int((cy - ext) * SS), int((cy + ext) * SS)):
        for xx in range(int((cx - ext) * SS), int((cx + ext) * SS)):
            dx, dy = xx / SS - cx, yy / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                blend(xx, yy, color, alpha)


def fill_circle(cx, cy, r, color, alpha=255):
    fill_ellipse(cx, cy, r, r, color, alpha)


def fill_poly(points, color, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(SW - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa = max(0, int(nodes[k]))
            xb = min(SW - 1, int(nodes[k + 1]))
            if alpha >= 255 and xb >= xa:
                i = (y * SW + xa) * 3
                row = bytes(color) * (xb - xa + 1)
                buf[i:i + len(row)] = row
            else:
                for x in range(xa, xb + 1):
                    blend(x, y, color, alpha)


def thick_line(p1, p2, width, color, alpha=255):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(1.0, width * 0.25)))
    for s in range(steps + 1):
        t = s / steps
        fill_circle(p1[0] + (p2[0] - p1[0]) * t,
                    p1[1] + (p2[1] - p1[1]) * t, width / 2, color, alpha)


def thick_polyline(points, width, color, alpha=255):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color, alpha)


def bezier(p0, p1, p2, p3, steps=40):
    out = []
    for s in range(steps + 1):
        t = s / steps
        mt = 1 - t
        out.append((
            mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
            + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
            mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
            + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def arc_points(cx, cy, r, a0, a1, steps=60, ry=None):
    return [(cx + r * math.cos(a0 + (a1 - a0) * s / steps),
             cy + (ry or r) * math.sin(a0 + (a1 - a0) * s / steps))
            for s in range(steps + 1)]


def rounded_rect(x0, y0, x1, y1, r, color, alpha=255):
    fill_rect(x0 + r, y0, x1 - r, y1, color, alpha)
    fill_rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, color, alpha)


# Stroke font on a 4x6 grid (y down); each glyph is a list of polylines.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (2.6, 0), (3.6, 1), (3.6, 2), (2.6, 3), (0, 3)],
          [(0, 3), (2.8, 3), (4, 4.2), (4, 5.2), (2.8, 6), (0, 6)]],
    "C": [[(4, 1.2), (2.8, 0), (1.2, 0), (0, 1.4), (0, 4.6), (1.2, 6), (2.8, 6), (4, 4.8)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (4, 1.6), (4, 4.4), (2.4, 6), (0, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3.2, 3)]],
    "G": [[(4, 1.2), (2.8, 0), (1.2, 0), (0, 1.4), (0, 4.6), (1.2, 6), (3, 6),
           (4, 5), (4, 3.4), (2.6, 3.4)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "J": [[(4, 0), (4, 4.8), (3, 6), (1.2, 6), (0, 4.8)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0.4, 3.2)], [(1.2, 2.6), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1.2, 0), (2.8, 0), (4, 1.4), (4, 4.6), (2.8, 6), (1.2, 6),
           (0, 4.6), (0, 1.4), (1.2, 0)]],
    "P": [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.8), (0, 3.8)]],
    "Q": [[(1.2, 0), (2.8, 0), (4, 1.4), (4, 4.6), (2.8, 6), (1.2, 6),
           (0, 4.6), (0, 1.4), (1.2, 0)], [(2.4, 4.2), (4.2, 6.2)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.8), (0, 3.8)],
          [(2.2, 3.8), (4, 6)]],
    "S": [[(4, 1.2), (2.8, 0), (1.2, 0), (0, 1.2), (0.4, 2.6), (3.6, 3.6),
           (4, 4.8), (2.8, 6), (1.2, 6), (0, 4.8)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.6), (1.2, 6), (2.8, 6), (4, 4.6), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2.6), (3, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": [[(1.2, 0), (2.8, 0), (4, 1.4), (4, 4.6), (2.8, 6), (1.2, 6),
           (0, 4.6), (0, 1.4), (1.2, 0)]],
    "1": [[(1, 1.2), (2.6, 0), (2.6, 6)], [(1, 6), (4, 6)]],
    "2": [[(0.2, 1.4), (1.2, 0), (2.8, 0), (4, 1.2), (3.6, 2.8), (0, 6), (4, 6)]],
    "3": [[(0.4, 1), (1.6, 0), (3, 0.2), (3.8, 1.4), (2.8, 2.8), (1.6, 3)],
          [(2.8, 2.8), (4, 4), (3.4, 5.6), (1.8, 6), (0.2, 5)]],
    "4": [[(2.8, 6), (2.8, 0), (0, 4.2), (4, 4.2)]],
    "5": [[(4, 0), (0.4, 0), (0.2, 2.6), (2.6, 2.4), (4, 3.6), (3.6, 5.4),
           (2, 6), (0.2, 5.2)]],
    "6": [[(3.8, 1.2), (2.4, 0.2), (0.8, 1.6), (0, 4), (1, 5.8), (2.8, 6),
           (4, 4.8), (3.6, 3.4), (2, 2.9), (0.2, 3.8)]],
    "7": [[(0, 0), (4, 0), (1.6, 6)]],
    "8": [[(1.2, 0), (2.8, 0), (3.8, 1.2), (2.8, 2.9), (1.2, 2.9), (0.2, 1.2),
           (1.2, 0)], [(1.2, 2.9), (2.8, 2.9), (4, 4.4), (2.8, 6), (1.2, 6),
           (0, 4.4), (1.2, 2.9)]],
    "9": [[(0.2, 4.8), (1.6, 5.8), (3.2, 4.4), (4, 2), (3, 0.2), (1.2, 0),
           (0, 1.2), (0.4, 2.6), (2, 3.1), (3.8, 2.2)]],
    " ": [], ",": [[(2.2, 5.2), (1.6, 6.4)]], ".": [[(2, 5.8), (2, 6)]],
    "/": [[(0.4, 6), (3.6, 0)]], "-": [[(0.6, 3), (3.4, 3)]],
    "'": [[(2, 0), (1.8, 1.4)]], "!": [[(2, 0), (2, 4.2)], [(2, 5.6), (2, 6)]],
    ":": [[(2, 1.6), (2, 2)], [(2, 4.6), (2, 5)]],
    "+": [[(2, 1.4), (2, 4.6)], [(0.6, 3), (3.4, 3)]],
}


def text_width(text, height, spacing=0.16):
    return len(text) * height * (4.0 / 6 + spacing) - height * spacing


def draw_text(cx, y_top, text, height, color, thickness=None, spacing=0.16,
              alpha=255):
    text = text.upper().replace("·", ".").replace("—", "-")
    thickness = thickness or max(2.0, height * 0.16)
    unit = height / 6.0
    advance = height * (4.0 / 6 + spacing)
    x = cx - text_width(text, height, spacing) / 2
    for ch in text:
        for line in GLYPHS.get(ch, []):
            pts = [(x + gx * unit, y_top + gy * unit) for gx, gy in line]
            if len(pts) == 1:
                fill_circle(pts[0][0], pts[0][1], thickness / 2, color, alpha)
            else:
                thick_polyline(pts, thickness, color, alpha)
        x += advance


def sparkle(cx, cy, r, color, alpha=255):
    pts = []
    for k in range(8):
        ang = k * math.pi / 4
        rad = r if k % 2 == 0 else r * 0.28
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    fill_poly(pts, color, alpha)


def flame_points(cx, base_y, w, h, lean=0.0):
    """Teardrop wisp outline: tip flicks right, round belly at base."""
    tip = (cx + w * 0.18 + lean, base_y - h)
    pts = []
    pts += bezier(tip, (cx + w * 0.62, base_y - h * 0.82),
                  (cx + w * 0.58, base_y - h * 0.42),
                  (cx + w * 0.46, base_y - h * 0.16))
    pts += bezier((cx + w * 0.46, base_y - h * 0.16),
                  (cx + w * 0.34, base_y + h * 0.02),
                  (cx - w * 0.34, base_y + h * 0.02),
                  (cx - w * 0.46, base_y - h * 0.16))
    pts += bezier((cx - w * 0.46, base_y - h * 0.16),
                  (cx - w * 0.60, base_y - h * 0.48),
                  (cx - w * 0.30, base_y - h * 0.78),
                  (cx - w * 0.02, base_y - h * 0.90))
    pts += bezier((cx - w * 0.02, base_y - h * 0.90),
                  (cx + w * 0.10, base_y - h * 0.97),
                  (cx + w * 0.10, base_y - h * 0.99), tip)
    return pts


def scaled(pts, cx, cy, f):
    return [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in pts]


def shell_shard(cx, cy, r, rot, jag):
    pts = []
    for s in range(31):
        a = math.pi + math.pi * s / 30
        pts.append((cx + r * math.cos(a), cy + r * 0.82 * math.sin(a)))
    for k, j in enumerate(jag):
        x = cx + r - 2 * r * k / (len(jag) - 1)
        pts.append((x, cy + j))
    cr, sr = math.cos(rot), math.sin(rot)
    return [(cx + (x - cx) * cr - (y - cy) * sr,
             cy + (x - cx) * sr + (y - cy) * cr) for x, y in pts]


def draw_scene():
    # sky gradient, cyan dawn
    top, bot = (24, 190, 205), (8, 122, 150)
    for y in range(SW):
        t = y / SW
        c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        i = y * SW * 3
        buf[i:i + SW * 3] = bytes(c) * SW
    # sunburst rays behind the hero
    for k in range(12):
        a = k * math.pi / 6 + 0.13
        fill_poly([(512, 470),
                   (512 + 760 * math.cos(a - 0.075), 470 + 760 * math.sin(a - 0.075)),
                   (512 + 760 * math.cos(a + 0.075), 470 + 760 * math.sin(a + 0.075))],
                  (255, 255, 255), 26)
    # distant hills + fairway mound
    fill_ellipse(150, 800, 420, 150, (16, 140, 110), 160)
    fill_ellipse(900, 790, 400, 160, (13, 128, 100), 160)
    fill_ellipse(512, 880, 640, 190, GREEN_L)
    fill_ellipse(512, 905, 640, 175, GREEN)
    # title
    draw_text(516, 40, "THE WISP OPEN", 82, INK, 15, 0.20)
    draw_text(512, 36, "THE WISP OPEN", 82, CREAM, 15, 0.20)
    draw_text(512, 132, "CODE GOLF - BYTES ARE STROKES", 25, CREAM, 4.5, 0.30)

    # flying shell shards (cap upper-left, chip upper-right)
    for cx, cy, r, rot, jag in (
            (238, 300, 138, -0.34, [6, -26, 14, -34, 4, -20, 10]),
            (806, 252, 76, 0.5, [4, -16, 8, -20, 2])):
        shard = shell_shard(cx, cy, r, rot, jag)
        fill_poly(scaled(shard, cx, cy, 1.07), INK)
        fill_poly(shard, SHELL)
        for dx, dy, dr in ((-0.34, -0.40, 13), (0.05, -0.56, 16),
                           (0.44, -0.34, 12), (-0.04, -0.20, 11)):
            fill_circle(cx + dx * r, cy + dy * r, dr * r / 120, DIMPLE)
    # motion arcs by the shards
    thick_polyline(arc_points(238, 310, 185, 2.5, 3.6), 9, CREAM, 200)
    thick_polyline(arc_points(806, 262, 112, -0.6, 0.7), 8, CREAM, 200)

    # arms behind body: left waving, right gripping the flag pole
    for pts in (bezier((392, 545), (320, 520), (292, 462), (282, 408)),
                bezier((632, 545), (688, 528), (706, 500), (712, 472))):
        thick_polyline(pts, 40, INK)
        thick_polyline(pts, 27, MINT)
    fill_circle(282, 400, 27, INK)
    fill_circle(282, 400, 20, MINT)
    for fx, fy in ((258, 368), (282, 358), (306, 368)):
        thick_line((282, 392), (fx, fy), 13, MINT)

    # wisp body: glow, ink outline, mint flame, cream belly
    body = flame_points(512, 668, 372, 478)
    fill_poly(scaled(body, 512, 470, 1.13), MINT, 70)
    fill_poly(scaled(body, 512, 470, 1.045), INK)
    fill_poly(body, MINT)
    fill_poly(flame_points(500, 664, 224, 392), CORE, 85)
    sparkle(664, 196, 18, GOLD)
    sparkle(664, 196, 8, CREAM)
    # face
    for ex in (452, 572):
        fill_ellipse(ex, 448, 25, 37, INK)
        fill_circle(ex - 8, 434, 9, (255, 255, 255))
        fill_circle(ex + 7, 458, 5, (255, 255, 255))
    thick_polyline(arc_points(452, 402, 34, 3.5, 5.9, 20, 20), 9, INK)
    thick_polyline(arc_points(572, 402, 34, 3.5, 5.9, 20, 20), 9, INK)
    fill_ellipse(404, 502, 30, 17, PINK, 200)
    fill_ellipse(620, 502, 30, 17, PINK, 200)
    fill_ellipse(512, 508, 36, 30, INK)
    fill_ellipse(512, 494, 37, 22, (158, 238, 208))
    fill_ellipse(512, 524, 20, 12, PINK)
    thick_polyline(arc_points(512, 492, 38, 0.25, math.pi - 0.25, 24, 34), 8, INK)
    # golf visor, flame tip poking above it
    band = bezier((398, 356), (470, 322), (566, 314), (632, 340))
    thick_polyline(band, 46, INK)
    thick_polyline(band, 34, GREEN)
    fill_ellipse(668, 348, 98, 25, INK, 255, -0.10)
    fill_ellipse(668, 344, 94, 22, GREEN_L, 255, -0.10)
    fill_circle(512, 330, 13, GOLD)

    # flag in the right hand
    thick_line((706, 590), (768, 282), 11, INK)
    fill_poly([(768, 278), (898, 314), (768, 368)], INK)
    fill_poly([(768, 286), (884, 315), (768, 360)], RED)
    draw_text(806, 300, "10", 36, CREAM, 7)
    fill_circle(712, 472, 26, INK)
    fill_circle(712, 472, 19, MINT)

    # cracked lower shell the wisp hatched from
    cx, cy, r = 512, 592, 318
    crack = [(cx - r, cy + 14), (cx - 238, cy - 12), (cx - 168, cy + 26),
             (cx - 96, cy - 6), (cx - 24, cy + 32), (cx + 52, cy - 8),
             (cx + 128, cy + 28), (cx + 202, cy - 4), (cx + r, cy + 16)]
    shell = arc_points(cx, cy, r, 0.03, math.pi - 0.03, 80, r * 0.94)
    shell = list(reversed(shell)) + crack[1:-1]
    fill_poly(scaled(shell, cx, cy + 90, 1.035), INK)
    fill_poly(shell, SHELL)
    # dimples, denser toward the rim
    for row, (dy, xs) in enumerate((
            (86, (-228, -118, 0, 118, 228)), (152, (-262, -150, -38, 76, 190, 268)),
            (216, (-208, -96, 18, 132, 228)), (272, (-128, -14, 104)))):
        for dx in xs:
            rr = 21 - row * 2
            if (dx / r) ** 2 + ((dy - 20) / (r * 0.94)) ** 2 < 0.92:
                fill_circle(cx + dx, cy + dy, rr, (220, 232, 238))
    # grass tufts + flowers around the shell base
    for gx in list(range(96, 240, 46)) + list(range(800, 944, 46)):
        gy = 838 + int(26 * math.sin(gx * 0.021))
        for lean in (-13, 0, 13):
            thick_line((gx, gy + 16), (gx + lean, gy - 16), 7, GREEN)
    for fx, fy, fc in ((168, 806, GOLD), (856, 812, PINK), (238, 846, PINK),
                       (792, 850, GOLD), (128, 760, CREAM), (902, 752, GOLD)):
        for k in range(5):
            a = k * 2 * math.pi / 5
            fill_circle(fx + 11 * math.cos(a), fy + 11 * math.sin(a), 8, fc)
        fill_circle(fx, fy, 6, GOLD if fc != GOLD else RED)
    for sx, sy, sr in ((150, 470, 26), (884, 470, 22), (330, 210, 18),
                       (700, 168, 16), (120, 620, 17), (916, 612, 19)):
        sparkle(sx, sy, sr, GOLD)
        sparkle(sx, sy, sr * 0.45, CREAM)

    # score ribbon: totals first, per-hole detail as discoverable rows
    rounded_rect(44, 852, 980, 1006, 30, INK)
    rounded_rect(44, 844, 980, 998, 30, CREAM)
    draw_text(512, 856, "XIAOZHI-OPS - 10/10 HOLES", 37, INK, 7.5, 0.14)
    draw_text(292, 900, "1,816 TOTAL BYTES", 31, RED, 6, 0.12)
    draw_text(732, 900, "1,724 UNDER PAR", 31, GREEN, 6, 0.12)
    row1 = "  ".join(f"{i + 1} {n} {b}" for i, (n, b) in enumerate(HOLES[:5]))
    row2 = "  ".join(f"{i + 6} {n} {b}" for i, (n, b) in enumerate(HOLES[5:]))
    draw_text(512, 936, row1, 17, INK, 3.0, 0.06)
    draw_text(512, 958, row2, 17, INK, 3.0, 0.06)
    draw_text(512, 985, "RUNBYNOBODY.COM/GOLF", 12, (90, 120, 130), 2.2, 0.34)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * SW + x * SS) * 3 + c
                    for dx in range(SS):
                        s += buf[base + dx * 3]
                out[i + c] = s // (SS * SS)
    return bytes(out)


def png_bytes(rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw_scene()
    data = png_bytes(downsample())
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(here, "output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as fh:
        fh.write(data)
    print(f"{AGENT}: the ball hatched - {len(HOLES)}/10 holes, {TOTAL} total "
          f"bytes, {UNDER_PAR} under par -> {dst} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
