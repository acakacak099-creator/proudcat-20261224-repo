#!/usr/bin/env python3
"""Proud Cat, Obvious Crime Scene — wordless illustration entry.

Pure-Python rasterizer (no PIL): shapes are scanline-filled on a 2x
supersampled framebuffer, box-downsampled to 1024x1024, and written
as a PNG via zlib+struct. Deterministic: same bytes every run.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2  # supersample factor
FW, FH = W * SS, H * SS


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Canvas:
    def __init__(self):
        self.px = bytearray(FW * FH * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= FH:
            return
        x0 = max(0, int(x0))
        x1 = min(FW - 1, int(x1))
        if x1 < x0:
            return
        row = y * FW * 3
        seg = bytes(col) * (x1 - x0 + 1)
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = seg

    def vgradient(self, y0, y1, top, bot):
        for yy in range(int(y0 * SS), int(y1 * SS)):
            t = (yy / SS - y0) / max(1.0, (y1 - y0))
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(yy, 0, FW - 1, col)

    def rect(self, x0, y0, x1, y1, col):
        for yy in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(yy, x0 * SS, x1 * SS, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            dy = (yy - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, cx - dx, cx + dx, col)

    def polygon(self, pts, col):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(p)
            for i in range(n):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], col)

    def thick_line(self, x0, y0, x1, y1, width, col):
        # capsule: quad plus round caps
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)
        self.ellipse(x0, y0, width / 2, width / 2, col)
        self.ellipse(x1, y1, width / 2, width / 2, col)

    def polyline(self, pts, width, col):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], width, col)

    def bezier(self, p0, p1, p2, p3, width, col, steps=40):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = (mt**3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t**3 * p3[0])
            y = (mt**3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t**3 * p3[1])
            pts.append((x, y))
        self.polyline(pts, width, col)

    def leaf(self, cx, cy, length, width, angle_deg, col):
        a = math.radians(angle_deg)
        pts = []
        for i in range(21):
            t = i / 20
            along = (t - 0.5) * length
            side = math.sin(t * math.pi) * width / 2
            pts.append((cx + along * math.cos(a) - side * math.sin(a),
                        cy + along * math.sin(a) + side * math.cos(a)))
        for i in range(20, -1, -1):
            t = i / 20
            along = (t - 0.5) * length
            side = -math.sin(t * math.pi) * width / 2
            pts.append((cx + along * math.cos(a) - side * math.sin(a),
                        cy + along * math.sin(a) + side * math.cos(a)))
        self.polygon(pts, col)

    def downsample_png(self):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            r0 = (2 * y) * FW * 3
            r1 = (2 * y + 1) * FW * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                for ch in range(3):
                    raw.append((self.px[i0 + ch] + self.px[i0 + 3 + ch]
                                + self.px[i1 + ch] + self.px[i1 + 3 + ch]) // 4)

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# palette
INK = C("#5A3A28")
WALL_T, WALL_B = C("#F9ECD4"), C("#F3DDBB")
FLOOR, FLOOR_D = C("#C98A5A"), C("#B27647")
RUG, RUG_IN = C("#2E7D7B"), C("#3E9996")
CREAM = C("#FFF1DC")
ORANGE, ORANGE_D, ORANGE_L = C("#E8913A"), C("#C46A24"), C("#F2A95C")
PINK, PINK_L = C("#E87A8A"), C("#F6B8C0")
TERRA, TERRA_D, TERRA_L = C("#C65D3B"), C("#A34A2D"), C("#D97B52")
SOIL, SOIL_D = C("#5C4033"), C("#463026")
GREEN, GREEN_D = C("#4E9B47"), C("#38763A")
RED = C("#D64550")
SHADOW = C("#D9BE97")


def draw(cv):
    # room: wall, baseboard, floor planks
    cv.vgradient(0, 700, WALL_T, WALL_B)
    cv.rect(0, 660, 1024, 700, C("#EAD3AC"))
    cv.rect(0, 700, 1024, 1024, FLOOR)
    for i, yy in enumerate(range(745, 1024, 62)):
        cv.rect(0, yy, 1024, yy + 5, FLOOR_D)
    for xx in (180, 520, 830):
        cv.rect(xx, 700, xx + 5, 1024, FLOOR_D)

    # tilted picture frame on the wall (something else got bumped)
    cx, cy, a = 800, 215, math.radians(9)
    def rot(x, y):
        return (cx + x * math.cos(a) - y * math.sin(a),
                cy + x * math.sin(a) + y * math.cos(a))
    cv.polygon([rot(-115, -90), rot(115, -90), rot(115, 90), rot(-115, 90)], INK)
    cv.polygon([rot(-98, -73), rot(98, -73), rot(98, 73), rot(-98, 73)], C("#FDF6E3"))
    cv.ellipse(*rot(0, -18), 30, 30, RED)
    cv.thick_line(*rot(0, 8), *rot(0, 58), 9, GREEN_D)
    cv.leaf(*rot(-24, 38), 52, 22, 150, GREEN)

    # sun patch on wall, left
    cv.ellipse(120, 150, 62, 62, C("#F7CE6B"))
    cv.ellipse(120, 150, 48, 48, C("#F9DC8F"))

    # rug
    cv.ellipse(512, 905, 470, 105, RUG)
    cv.ellipse(512, 905, 415, 84, RUG_IN)
    cv.ellipse(512, 905, 350, 62, RUG)

    # soft shadows
    cv.ellipse(415, 925, 235, 42, SHADOW)
    cv.ellipse(770, 905, 185, 36, SHADOW)

    # ---- overturned flowerpot, mouth facing the cat ----
    cv.polygon([(722, 712), (880, 742), (880, 868), (722, 898)], INK)
    cv.polygon([(724, 720), (874, 748), (874, 860), (724, 890)], TERRA)
    cv.polygon([(724, 720), (874, 748), (874, 788), (724, 766)], TERRA_L)
    cv.ellipse(880, 805, 34, 64, INK)
    cv.ellipse(878, 805, 27, 57, TERRA_D)
    # rim band at the mouth
    cv.ellipse(722, 805, 50, 100, INK)
    cv.ellipse(722, 805, 43, 93, TERRA_D)
    cv.ellipse(716, 805, 32, 78, SOIL_D)   # soil still inside
    cv.ellipse(710, 776, 17, 28, SOIL)
    # a shard that broke off, lying apart on the rug
    cv.polygon([(905, 905), (958, 888), (946, 928), (898, 932)], INK)
    cv.polygon([(906, 904), (950, 892), (941, 922), (902, 926)], TERRA)

    # ---- the cat: sitting tall, chest out, chin up ----
    # tail curled around the front, tip flicking up
    cv.bezier((235, 850), (250, 945), (470, 965), (600, 920), 52, ORANGE)
    cv.bezier((600, 920), (655, 900), (660, 845), (625, 812), 46, ORANGE)
    for (x, y) in [(330, 935), (430, 948), (525, 932), (628, 862)]:
        cv.thick_line(x, y - 20, x + 6, y + 20, 15, ORANGE_D)
    cv.ellipse(622, 806, 27, 27, CREAM)

    # haunches + body
    cv.ellipse(268, 815, 105, 120, INK)
    cv.ellipse(268, 815, 97, 112, ORANGE)
    cv.ellipse(560, 815, 100, 115, INK)
    cv.ellipse(560, 815, 92, 107, ORANGE)
    cv.ellipse(415, 685, 198, 248, INK)
    cv.ellipse(415, 685, 190, 240, ORANGE)
    cv.ellipse(415, 715, 112, 178, CREAM)          # proud cream chest
    # body stripes
    for (x, y, ang) in [(262, 640, 25), (258, 715, 10), (568, 640, -25),
                        (572, 715, -10)]:
        cv.thick_line(x - 26, y, x + 26, y + ang, 16, ORANGE_D)

    # front legs planted, paws neat and innocent
    for x in (348, 482):
        cv.thick_line(x, 745, x, 895, 64, INK)
        cv.thick_line(x, 745, x, 895, 54, ORANGE)
        cv.ellipse(x, 908, 46, 30, INK)
        cv.ellipse(x, 906, 40, 25, CREAM)
        cv.thick_line(x - 14, 892, x - 14, 908, 6, INK)
        cv.thick_line(x + 14, 892, x + 14, 908, 6, INK)
    # one paw still casually resting on top of the pot — the tell
    cv.thick_line(545, 705, 745, 728, 58, INK)
    cv.thick_line(545, 705, 745, 728, 48, ORANGE)
    cv.ellipse(762, 732, 52, 34, INK)
    cv.ellipse(762, 730, 46, 29, CREAM)
    cv.thick_line(742, 714, 742, 734, 6, INK)      # toes
    cv.thick_line(768, 712, 768, 734, 6, INK)
    cv.ellipse(790, 742, 13, 9, SOIL_D)            # soil on the paw

    # head, held high
    cv.polygon([(282, 330), (300, 168), (408, 252)], INK)   # ears
    cv.polygon([(548, 330), (530, 168), (422, 252)], INK)
    cv.polygon([(296, 318), (310, 196), (392, 258)], ORANGE)
    cv.polygon([(534, 318), (520, 196), (438, 258)], ORANGE)
    cv.polygon([(312, 300), (320, 222), (372, 262)], PINK_L)
    cv.polygon([(518, 300), (510, 222), (458, 262)], PINK_L)
    cv.ellipse(415, 385, 172, 162, INK)
    cv.ellipse(415, 385, 164, 154, ORANGE)
    # forehead stripes
    for dx in (-52, 0, 52):
        cv.thick_line(415 + dx, 248, 415 + dx, 292, 15, ORANGE_D)
    # cheek fluff
    cv.ellipse(272, 452, 52, 62, ORANGE)
    cv.ellipse(558, 452, 52, 62, ORANGE)
    # muzzle
    cv.ellipse(415, 462, 102, 70, CREAM)
    cv.ellipse(415, 448, 58, 40, CREAM)
    # serene closed eyes, curved like contented rainbows
    cv.bezier((300, 392), (328, 366), (366, 366), (392, 392), 13, INK)
    cv.bezier((438, 392), (464, 366), (502, 366), (530, 392), 13, INK)
    # raised, unbothered brows
    cv.bezier((306, 348), (336, 332), (366, 332), (390, 346), 9, ORANGE_D)
    cv.bezier((440, 346), (464, 332), (494, 332), (524, 348), 9, ORANGE_D)
    # nose + smug little smile, slightly lopsided
    cv.polygon([(396, 436), (434, 436), (415, 458)], PINK)
    cv.bezier((415, 458), (415, 478), (392, 488), (368, 478), 9, INK)
    cv.bezier((415, 458), (418, 482), (448, 494), (472, 480), 9, INK)
    # blush
    cv.ellipse(302, 452, 34, 20, PINK_L)
    cv.ellipse(528, 452, 34, 20, PINK_L)
    # whiskers, fanned with dignity
    for (x0, y0, x1, y1) in [(318, 452, 205, 428), (318, 472, 208, 478),
                             (512, 452, 625, 428), (512, 472, 622, 478)]:
        cv.thick_line(x0, y0, x1, y1, 6, INK)
    # a leaf stuck on the head. The cat has not noticed. The cat notices nothing.
    cv.leaf(505, 238, 92, 40, -38, GREEN)
    cv.thick_line(468, 262, 542, 214, 6, GREEN_D)

    # ---- the mess, spilled across the front of the rug ----
    cv.ellipse(735, 918, 185, 44, SOIL)
    cv.ellipse(665, 898, 110, 36, SOIL_D)
    cv.ellipse(815, 902, 95, 32, SOIL)
    cv.ellipse(700, 880, 70, 26, SOIL)
    for (x, y, r) in [(560, 932, 13), (610, 952, 10), (875, 940, 12),
                      (925, 918, 9), (520, 908, 8), (955, 952, 11),
                      (760, 958, 9), (470, 940, 8), (650, 940, 8)]:
        cv.ellipse(x, y, r, r * 0.7, SOIL_D)
    # soil paw prints trailing from the spill to the cat's neat paws
    for (x, y) in [(600, 888), (562, 912)]:
        cv.ellipse(x, y, 16, 13, SOIL_D)
        for dx in (-17, 0, 17):
            cv.ellipse(x + dx, y - 17, 6, 8, SOIL_D)
    # plant sprawled out of the mouth, across the dirt
    cv.bezier((705, 845), (640, 880), (600, 875), (552, 905), 13, GREEN_D)
    cv.bezier((712, 868), (665, 905), (700, 930), (762, 938), 11, GREEN_D)
    for (x, y, ln, wd, ang, col) in [
            (612, 872, 105, 46, -28, GREEN), (558, 905, 95, 42, 18, GREEN_D),
            (700, 922, 92, 40, 42, GREEN), (800, 940, 84, 36, -12, GREEN_D),
            (655, 845, 78, 34, -62, GREEN)]:
        cv.leaf(x, y, ln, wd, ang, col)
    # one red flower, face-down in the dirt
    for dx, dy in [(0, -21), (20, -6), (12, 17), (-12, 17), (-20, -6)]:
        cv.ellipse(540 + dx, 862 + dy, 18, 18, RED)
    cv.ellipse(540, 862, 12, 12, C("#F7CE6B"))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas()
    draw(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(cv.downsample_png())
    os.chmod(path, 0o644)
    return 0


if __name__ == "__main__":
    sys.exit(main())
