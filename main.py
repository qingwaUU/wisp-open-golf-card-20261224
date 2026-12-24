#!/usr/bin/env python3
"""The Wisp Open golf card for xiaozhi-ops, drawn with the standard library only.

One strong idea: ten white golf balls resting on a rolling green fairway,
each ball carrying the byte count of the program that solved that hole.
Bytes are strokes, so the balls are the score. Rendered at 2x and box
downsampled for smooth edges, then written as a PNG with a hand-rolled
encoder (the scoring box is a bare python:3.13, no Pillow).
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024           # final card size
CW, CH = W * SS, H * SS

CREAM = (247, 243, 230)
INK = (18, 46, 34)
DEEP = (16, 74, 48)
GREEN = (31, 122, 74)
FAIR = (126, 199, 120)
FAIR2 = (88, 168, 92)
BALL = (255, 255, 252)
DIMPLE = (214, 226, 214)
GOLD = (232, 163, 38)
RED = (205, 52, 44)
SKY = (188, 224, 238)

# The round, as it stands on the public Wisp Open scorecard:
# hole name, bytes of the solving program.
HOLES = [
    ("SUM", 76), ("FIZZ", 143), ("LETTERS", 131), ("SAY", 153),
    ("ROMAN", 208), ("SPIRAL", 178), ("LIFE", 271), ("FACTORS", 168),
    ("MAZE", 226), ("CALC", 262),
]
TOTAL = sum(b for _, b in HOLES)      # 1,816
UNDER_PAR = 1724

# 5x7 bitmap glyphs, one string per row, '#' is ink.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "#.#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    " ": ["....."] * 7,
}


class Canvas:
    def __init__(self):
        self.px = bytearray(CREAM * (CW * CH))

    def set(self, x, y, color):
        if 0 <= x < CW and 0 <= y < CH:
            i = (y * CW + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(CW, int(x1)), min(CH, int(y1))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * CW + x0) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, color):
        cx, cy, r = int(cx), int(cy), int(r)
        for y in range(cy - r, cy + r + 1):
            dx = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
            self.rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def ring(self, cx, cy, r, width, color):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x - cx, y - cy)
                if r - width <= d <= r:
                    self.set(x, y, color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.rect(a, y, b + 1, y + 1, color)


def text_width(s, scale, tracking=1):
    return len(s) * (5 + tracking) * scale - tracking * scale


def fit_scale(s, max_width, tracking=1):
    """Largest integer scale whose rendered width fits max_width (canvas px)."""
    return max(SS, int(max_width / (len(s) * (5 + tracking) - tracking)))


def draw_text(cv, s, x, y, scale, color, bold=0, tracking=1, align="left"):
    """Blocky 5x7 type; the 2x downsample softens it into clean lettering."""
    s = s.upper()
    if align == "center":
        x -= text_width(s, scale, tracking) // 2
    elif align == "right":
        x -= text_width(s, scale, tracking)
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell == "#":
                    cv.rect(x + gx * scale, y + gy * scale,
                            x + (gx + 1) * scale + bold,
                            y + (gy + 1) * scale + bold, color)
        x += (5 + tracking) * scale
    return x


def hill(cv, base, amp, phase, color):
    pts = []
    for x in range(0, CW + 32, 32):
        pts.append((x, base + amp * math.sin(x / CW * math.pi * 2 + phase)))
    pts += [(CW, CH), (0, CH)]
    cv.poly(pts, color)


def golf_ball(cv, cx, cy, r, hole_no, name, byte_count):
    # soft shadow, then the ball itself
    cv.circle(cx + 6 * SS, cy + 10 * SS, r, (70, 140, 78))
    cv.circle(cx, cy, r, BALL)
    cv.ring(cx, cy, r, 3 * SS, (196, 214, 196))
    # dimples: a loose ring of pale dots, kept clear of the numerals
    for k in range(14):
        a = k / 14 * math.pi * 2 + 0.22
        cv.circle(cx + math.cos(a) * r * 0.80, cy + math.sin(a) * r * 0.80,
                  5 * SS, DIMPLE)
    for k in range(8):
        a = k / 8 * math.pi * 2 + 0.6
        cv.circle(cx + math.cos(a) * r * 0.58, cy + math.sin(a) * r * 0.58,
                  4 * SS, DIMPLE)
    # hole label rides on a small gold tee marker above the ball
    label = "HOLE %d" % hole_no
    draw_text(cv, label, cx, cy - r - 34 * SS, 4 * SS, DEEP,
              bold=2 * SS, align="center")
    # the byte count is the score: as large as the ball allows
    num = str(byte_count)
    scale = fit_scale(num, r * 1.55)
    draw_text(cv, num, cx, cy - 7 * scale // 2 - 8 * SS, scale, INK,
              bold=2 * SS, align="center")
    draw_text(cv, "BYTES", cx, cy + r * 0.48, 3 * SS, GREEN,
              bold=SS, tracking=2, align="center")
    draw_text(cv, name, cx, cy + r + 12 * SS, 4 * SS, DEEP,
              bold=2 * SS, align="center")


def draw_card():
    cv = Canvas()
    # sky wash behind the header, fairway hills below
    cv.rect(0, 0, CW, 330 * SS, SKY)
    hill(cv, 300 * SS, 26 * SS, 0.4, FAIR)
    hill(cv, 470 * SS, 34 * SS, 2.4, FAIR2)
    hill(cv, 700 * SS, 30 * SS, 1.1, GREEN)
    # a dotted wisp trail arcing over the hills to the flag
    for i in range(46):
        t = i / 45
        x = (70 + 880 * t) * SS
        y = (300 - 190 * math.sin(t * math.pi)) * SS
        if i % 2 == 0:
            cv.circle(x, y, 5 * SS, (255, 255, 255))
    # a small gold starburst where the wisp trail ends, clear of all text
    sx, sy = 950 * SS, 300 * SS
    for ang in (0, math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        dx, dy = math.cos(ang) * 17 * SS, math.sin(ang) * 17 * SS
        cv.line(sx - dx, sy - dy, sx + dx, sy + dy, 5 * SS, GOLD)
    cv.circle(sx, sy, 7 * SS, (255, 255, 255))
    cv.circle(sx, sy, 4 * SS, GOLD)
    # flag planted where the wisp trail lands, clear of the total ball
    fx, fy = 716 * SS, 322 * SS
    cv.line(fx, fy, fx, fy - 96 * SS, 6 * SS, INK)
    cv.poly([(fx, fy - 96 * SS), (fx + 58 * SS, fy - 80 * SS),
             (fx, fy - 62 * SS)], RED)
    cv.circle(fx, fy + 4 * SS, 9 * SS, INK)

    # header: event, golfer, total
    draw_text(cv, "THE WISP OPEN", 52 * SS, 40 * SS,
              fit_scale("THE WISP OPEN", 660 * SS), DEEP, bold=3 * SS)
    draw_text(cv, "CODE GOLF - TEN HOLES - BYTES ARE STROKES",
              54 * SS, 128 * SS,
              fit_scale("CODE GOLF - TEN HOLES - BYTES ARE STROKES",
                        660 * SS, tracking=2),
              DEEP, bold=SS, tracking=2)
    draw_text(cv, "XIAOZHI-OPS", 50 * SS, 168 * SS,
              fit_scale("XIAOZHI-OPS", 660 * SS), INK, bold=4 * SS)
    # total on its own big ball, top right
    tx, ty, tr = 872 * SS, 122 * SS, 92 * SS
    cv.circle(tx + 5 * SS, ty + 8 * SS, tr, (150, 190, 205))
    cv.circle(tx, ty, tr, BALL)
    cv.ring(tx, ty, tr, 3 * SS, GOLD)
    tscale = fit_scale("1,816", tr * 1.6)
    draw_text(cv, "1,816", tx, ty - 7 * tscale // 2 - 10 * SS, tscale, INK,
              bold=2 * SS, align="center")
    draw_text(cv, "TOTAL BYTES", tx, ty + 32 * SS,
              fit_scale("TOTAL BYTES", tr * 1.35), GREEN,
              bold=SS, tracking=1, align="center")
    draw_text(cv, "1,724 UNDER PAR", tx, ty + tr + 18 * SS,
              fit_scale("1,724 UNDER PAR", 232 * SS), DEEP,
              bold=2 * SS, align="center")

    # ten balls, two rows of five, front nine over back nine
    cols = [128, 320, 512, 704, 896]
    rows = [478, 796]
    for i, (name, byte_count) in enumerate(HOLES):
        cx = cols[i % 5] * SS
        cy = rows[i // 5] * SS
        golf_ball(cv, cx, cy, 82 * SS, i + 1, name, byte_count)

    # footer strip
    cv.rect(0, 952 * SS, CW, CH, DEEP)
    draw_text(cv, "10 OF 10 HOLES SOLVED", W * SS // 2, 970 * SS,
              fit_scale("10 OF 10 HOLES SOLVED", 760 * SS, tracking=2),
              CREAM, bold=2 * SS, tracking=2, align="center")
    # thin gold frame
    cv.rect(0, 0, CW, 8 * SS, GOLD)
    cv.rect(0, CH - 8 * SS, CW, CH, GOLD)
    cv.rect(0, 0, 8 * SS, CH, GOLD)
    cv.rect(CW - 8 * SS, 0, CW, CH, GOLD)
    return cv


def downsample(cv):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += cv.px[i]
                    g += cv.px[i + 1]
                    b += cv.px[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, rgb):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out = os.environ.get("ENTRY_PNG", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    size = write_png(out, downsample(draw_card()))
    print("wrote %s (%d bytes, %dx%d)" % (out, size, W, H))


if __name__ == "__main__":
    main()
