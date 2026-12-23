#!/usr/bin/env python3
"""Render 'It Was The Cat' - a guilty dog beside a ruined Christmas dinner.

Pure standard library: pixels are painted into a bytearray and encoded as a
PNG with zlib/struct. Heru's standing approval (21 Nov 2026): "Okee cek
secara berkala, kalau ada bounty baru langsung saja entry", and 17 Dec 2026:
"Kedepan otomatis submit tanpa persetujuan saya" for free feasible items.
"""
import math
import os
import pathlib
import struct
import zlib

W = H = 1024

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, color, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.set(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        for y in range(int(cy - r - width), int(cy + r + width) + 1):
            for x in range(int(cx - r - width), int(cx + r + width) + 1):
                if abs(math.hypot(x - cx, y - cy) - r) <= width / 2:
                    self.set(x, y, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                    self.set(x, y, color, alpha)

    def star(self, cx, cy, r, color, alpha=1.0):
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        self.polygon(pts, color, alpha)

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            glyph = FONT[ch]
            for row, line in enumerate(glyph):
                for col, mark in enumerate(line):
                    if mark == "#":
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + (col + 1) * scale, y + (row + 1) * scale, color)
            cx += 6 * scale
        return cx - x

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 9))
               + chunk(b"IEND", b""))
        assert len(png) <= 1048576, len(png)
        path.write_bytes(png)
        return len(png)


def gradient(c, y0, y1, top, bottom):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        c.rect(0, y, W, y + 1, tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))


def paw(c, x, y, color, scale=1.0, alpha=0.9):
    c.ellipse(x, y, 20 * scale, 16 * scale, color, alpha)
    for dx, dy in ((-24, -16), (-8, -24), (9, -24), (25, -15)):
        c.ellipse(x + dx * scale, y + dy * scale, 8 * scale, 11 * scale, color, alpha)


def draw():
    c = Canvas()
    gradient(c, 0, 716, (255, 232, 190), (246, 190, 138))
    gradient(c, 716, H, (166, 108, 64), (116, 70, 40))
    for y in range(760, H, 58):  # floor planks
        c.line(0, y, W, y, 4, (96, 58, 34), 0.55)
    for x in range(-200, W, 210):
        c.line(x, 716, x + 90, H, 4, (96, 58, 34), 0.35)

    # Garland with glowing lights across the top.
    light_cols = [(220, 48, 48), (255, 196, 64), (64, 170, 90), (80, 140, 230)]
    for x in range(0, W + 20, 18):
        y = 46 + 34 * math.sin(x / 150.0)
        c.circle(x, y, 17, (38, 112, 62))
        c.circle(x + 8, y + 9, 13, (50, 134, 74))
    for i, x in enumerate(range(36, W, 74)):
        y = 52 + 34 * math.sin(x / 150.0)
        col = light_cols[i % 4]
        c.circle(x, y + 16, 17, col, 0.28)
        c.circle(x, y + 16, 8, col)
        c.circle(x - 3, y + 13, 3, (255, 255, 240))

    # Wreath on the wall.
    c.ring(112, 190, 58, 30, (42, 118, 66))
    c.ring(112, 190, 58, 14, (58, 142, 80))
    for ang in range(0, 360, 36):
        c.circle(112 + 58 * math.cos(math.radians(ang)),
                 190 + 58 * math.sin(math.radians(ang)), 8, (214, 44, 52))
    c.polygon([(112, 252), (82, 226), (84, 272)], (200, 36, 48))
    c.polygon([(112, 252), (142, 226), (140, 272)], (200, 36, 48))
    c.circle(112, 250, 11, (224, 52, 62))

    # Christmas tree, back right.
    c.rect(902, 560, 940, 640, (110, 72, 44))
    for i, (cy, half) in enumerate(((210, 92), (330, 128), (460, 162))):
        c.polygon([(921, cy - 150), (921 - half, cy + 130), (921 + half, cy + 130)],
                  [(34, 104, 60), (42, 122, 70), (36, 112, 64)][i])
    for i, (x, y) in enumerate([(921, 170), (880, 280), (958, 300), (850, 420),
                                (990, 440), (905, 500), (955, 540), (835, 545)]):
        c.circle(x, y, 13, light_cols[i % 4])
        c.circle(x - 4, y - 4, 4, (255, 255, 245))
    c.star(921, 78, 34, (255, 202, 64))
    c.rect(806, 628, 872, 690, (196, 44, 58))       # gift
    c.rect(832, 628, 846, 690, (255, 214, 92))
    c.rect(806, 652, 872, 664, (255, 214, 92))

    # The ruined dinner table, centre-right.
    c.rect(596, 620, 626, 790, (104, 66, 40))       # legs
    c.rect(838, 620, 868, 790, (104, 66, 40))
    c.polygon([(500, 540), (950, 540), (982, 656), (468, 656)], (250, 246, 238))
    c.polygon([(500, 540), (950, 540), (962, 592), (488, 592)], (206, 44, 56))
    for x in range(520, 950, 62):                   # cloth stripes
        c.line(x, 546, x - 12, 650, 9, (206, 44, 56), 0.35)
    c.ellipse(726, 552, 196, 44, (214, 220, 228))   # platter
    c.ellipse(726, 544, 178, 38, (240, 244, 248))
    # Picked-clean turkey carcass.
    c.ellipse(716, 512, 128, 58, (168, 102, 56))
    c.ellipse(700, 494, 96, 42, (196, 130, 74))
    for i in range(5):                              # exposed ribs
        c.line(652 + i * 30, 478, 646 + i * 30, 532, 8, (250, 240, 220))
    for sx, ex in ((606, 556), (826, 880)):         # bare drumstick bones
        c.line(sx, 512, ex, 478, 15, (250, 240, 220))
        c.circle(ex, 474, 15, (250, 240, 220))
        c.circle(ex + (12 if ex < sx else -12), 462, 13, (250, 240, 220))
    c.ellipse(726, 552, 120, 22, (128, 74, 36), 0.65)  # gravy pool
    # Toppled goblet, spilled wine, scattered peas and sprouts.
    c.polygon([(902, 566), (946, 542), (958, 566), (914, 588)], (150, 205, 225), 0.9)
    c.line(930, 588, 966, 606, 7, (150, 205, 225))
    c.ellipse(918, 606, 66, 15, (150, 26, 52), 0.85)
    for x, y in [(548, 578), (584, 596), (636, 584), (806, 592), (856, 576),
                 (566, 626), (760, 622), (884, 628)]:
        c.circle(x, y, 11, (86, 168, 74))
        c.circle(x - 3, y - 4, 4, (150, 216, 130))
    c.ellipse(566, 540, 52, 20, (226, 232, 238))    # upturned pie tin
    c.ellipse(566, 532, 44, 15, (188, 198, 208))
    c.line(846, 500, 884, 452, 12, (250, 246, 236))  # tipped candle
    c.ellipse(892, 444, 10, 18, (255, 170, 48))
    c.ellipse(892, 450, 5, 10, (255, 226, 130))

    # Toppled chair and floor wreckage.
    c.polygon([(856, 806), (976, 756), (996, 800), (876, 852)], (128, 82, 50))
    for x0, y0, x1, y1 in [(876, 846, 842, 946), (970, 806, 1006, 900)]:
        c.line(x0, y0, x1, y1, 17, (110, 68, 42))
    c.ellipse(660, 902, 92, 26, (240, 244, 248))    # fallen plate
    c.ellipse(660, 896, 70, 18, (214, 222, 230))
    c.polygon([(612, 896), (660, 876), (668, 902)], (252, 252, 252))  # shard
    c.ellipse(520, 948, 76, 24, (176, 104, 52))     # pie splat
    c.ellipse(520, 940, 52, 17, (204, 138, 76))
    for x, y in [(452, 884), (724, 846), (788, 918), (430, 956), (826, 972)]:
        c.circle(x, y, 12, (86, 168, 74))
    # Gravy-and-cranberry paw-print trail from table to dog.
    for i, (x, y) in enumerate([(640, 792), (560, 830), (486, 812), (420, 856)]):
        paw(c, x, y, (150, 26, 52) if i % 2 else (128, 74, 36), 0.95, 0.9)

    # ---- The culprit: big golden dog, front left, feigning innocence. ----
    c.ellipse(318, 956, 216, 40, (70, 42, 26), 0.35)          # shadow
    c.line(452, 880, 560, 812, 42, (206, 148, 82))            # tail, thumping
    c.circle(566, 806, 30, (226, 170, 102))
    c.ellipse(318, 800, 178, 190, (222, 162, 92))             # body
    c.ellipse(318, 842, 118, 132, (246, 206, 150))            # chest
    c.ellipse(196, 948, 86, 42, (206, 148, 82))               # haunches/feet
    c.ellipse(442, 948, 86, 42, (206, 148, 82))
    for fx in (196, 442):
        for dx in (-34, 0, 34):
            c.line(fx + dx, 926, fx + dx, 958, 6, (160, 108, 60))
    # Raised "who, me?" paw, stained cranberry-red.
    c.line(448, 742, 560, 640, 58, (222, 162, 92))
    c.ellipse(578, 622, 52, 46, (246, 206, 150))
    for dx, dy in ((-38, -34), (-12, -48), (16, -46), (40, -28)):
        c.ellipse(578 + dx, 622 + dy, 16, 21, (246, 206, 150))
    c.ellipse(578, 634, 34, 27, (186, 32, 56))                # red paw pad
    for dx, dy in ((-38, -34), (-12, -48), (16, -46), (40, -28)):
        c.ellipse(578 + dx, 622 + dy, 9, 12, (186, 32, 56))
    # Other paw hides a drumstick behind his back.
    c.line(196, 760, 96, 852, 56, (206, 148, 82))
    c.ellipse(84, 866, 48, 42, (246, 206, 150))
    c.ellipse(58, 812, 44, 62, (172, 104, 54))                 # drumstick meat
    c.ellipse(50, 792, 30, 42, (200, 134, 76))
    c.line(74, 862, 104, 916, 17, (250, 240, 220))
    c.circle(110, 924, 16, (250, 240, 220))
    c.circle(92, 934, 14, (250, 240, 220))

    # Head: ears pinned back, huge shifty eyes.
    c.ellipse(168, 478, 62, 138, (166, 104, 58))               # ears
    c.ellipse(472, 478, 62, 138, (166, 104, 58))
    c.ellipse(182, 492, 36, 104, (196, 134, 80))
    c.ellipse(458, 492, 36, 104, (196, 134, 80))
    c.circle(320, 452, 178, (232, 176, 104))
    c.ellipse(320, 392, 150, 108, (240, 192, 124))
    # Askew Santa hat.
    c.polygon([(196, 330), (330, 168), (452, 322)], (206, 44, 56))
    c.polygon([(330, 168), (452, 322), (392, 330), (318, 226)], (186, 36, 50))
    c.ellipse(326, 332, 142, 34, (252, 250, 246))
    c.circle(338, 160, 36, (252, 250, 246))
    # Raised guilty eyebrows.
    c.line(196, 356, 272, 330, 17, (140, 88, 48))
    c.line(368, 330, 444, 356, 17, (140, 88, 48))
    # Wide eyes glancing sideways at the wreckage.
    for ex in (238, 402):
        c.ellipse(ex, 412, 56, 64, (255, 255, 255))
        c.circle(ex + 26, 404, 27, (74, 46, 30))
        c.circle(ex + 30, 400, 19, (26, 18, 16))
        c.circle(ex + 38, 390, 8, (255, 255, 255))
        c.circle(ex + 18, 418, 5, (255, 255, 255))
    # Muzzle smeared with gravy; tight, innocent little mouth.
    c.ellipse(320, 548, 112, 82, (250, 220, 172))
    c.ellipse(320, 512, 46, 34, (44, 32, 34))                  # nose
    c.ellipse(306, 500, 16, 10, (120, 104, 108))
    c.line(320, 544, 320, 576, 8, (120, 80, 54))
    c.line(320, 576, 282, 590, 8, (120, 80, 54))
    c.line(320, 576, 360, 588, 8, (120, 80, 54))
    c.ellipse(252, 566, 40, 26, (140, 84, 40), 0.9)            # gravy smears
    c.ellipse(392, 556, 34, 22, (140, 84, 40), 0.9)
    c.line(282, 596, 278, 640, 13, (140, 84, 40))              # drips
    c.line(356, 592, 362, 630, 11, (150, 26, 52))
    c.circle(278, 648, 10, (140, 84, 40))
    c.circle(364, 638, 9, (150, 26, 52))
    c.circle(238, 520, 13, (186, 32, 56))                      # cranberry spots
    c.circle(416, 528, 11, (186, 32, 56))
    # Red bow tie, still perfectly neat. He is innocent, obviously.
    c.polygon([(320, 664), (252, 628), (252, 700)], (206, 44, 56))
    c.polygon([(320, 664), (388, 628), (388, 700)], (206, 44, 56))
    c.circle(320, 664, 20, (170, 32, 46))

    # Speech bubble: the defence rests.
    c.polygon([(452, 250), (560, 168), (520, 292)], (255, 255, 255))
    c.rect(430, 92, 968, 204, (255, 255, 255))
    for bx, by in [(430, 92), (968, 92), (430, 204), (968, 204)]:
        c.circle(bx, by, 26, (255, 255, 255))
    c.rect(404, 118, 994, 178, (255, 255, 255))
    label = "IT WAS THE CAT."
    scale = 6
    width = len(label) * 6 * scale - scale
    c.text(699 - width // 2, 126, label, scale, (52, 38, 34))

    # Soft border vignette.
    for i in range(10):
        alpha = 0.05
        c.rect(0, i, W, i + 1, (70, 40, 24), alpha)
        c.rect(0, H - i - 1, W, H - i, (70, 40, 24), alpha)
        c.rect(i, 0, i + 1, H, (70, 40, 24), alpha)
        c.rect(W - i - 1, 0, W - i, H, (70, 40, 24), alpha)
    return c


def main():
    out = pathlib.Path(os.environ.get("MAKEFUN_OUTPUT_DIR")
                       or os.environ.get("OUTPUT_DIR") or "/output")
    out.mkdir(parents=True, exist_ok=True)
    size = draw().save(out / "entry.png")
    assert W <= 1024 and H <= 1024 and size <= 1048576
    print(f"entry.png: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
