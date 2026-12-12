#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A stdlib-only PNG painter. The joke: the leftovers are mid-poker-night
when the fridge door cracks open -- everyone freezes and stares at you,
the milk carton on guard duty salutes, and the cake is caught holding
its own missing slice behind its back.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
buf = bytearray(W * H * 3)

INK = (16, 24, 48)


def px(x, y, c, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            t = a / 255.0
            buf[i] = int(buf[i] * (1 - t) + c[0] * t)
            buf[i + 1] = int(buf[i + 1] * (1 - t) + c[1] * t)
            buf[i + 2] = int(buf[i + 2] * (1 - t) + c[2] * t)


def rect(x0, y0, x1, y1, c, a=255):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        dy = (y - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            px(x, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def poly(pts, c, a=255):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                px(x, y, c, a)


def line(x0, y0, x1, y1, w, c, a=255):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c, a)


def rrect(x0, y0, x1, y1, r, c, a=255):
    rect(x0 + r, y0, x1 - r, y1, c, a)
    rect(x0, y0 + r, x1, y1 - r, c, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c, a)


def outline_rrect(x0, y0, x1, y1, r, w, c):
    rrect(x0, y0, x1, y1, r, c)


def rot_rect(cx, cy, w, h, ang, c, a=255):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                   (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    poly(pts, c, a)
    return pts


def eyes(cx, cy, gap, r=17, look=(-6, -3), worried=True):
    for s in (-1, 1):
        ex = cx + s * gap
        circle(ex, cy, r + 4, INK)
        circle(ex, cy, r, (255, 255, 255))
        circle(ex + look[0], cy + look[1], r * 0.42, INK)
        circle(ex + look[0] - 3, cy + look[1] - 4, 3, (255, 255, 255))
        if worried:
            line(ex - r, cy - r - 14, ex + r * 0.7, cy - r - 4, 7, INK)


def mouth_o(cx, cy, r=13):
    circle(cx, cy, r + 4, INK)
    circle(cx, cy, r, (122, 42, 52))


def grin(cx, cy, w=44):
    for i in range(21):
        t = i / 20
        x = cx - w / 2 + w * t
        y = cy + math.sin(t * math.pi) * 16
        circle(x, y, 5, INK)


def card(cx, cy, ang, suit):
    rot_rect(cx, cy, 74, 104, ang, INK)
    rot_rect(cx, cy, 64, 94, ang, (252, 250, 244))
    circle(cx, cy - 6, 13, suit)
    circle(cx - 12, cy + 8, 10, suit)
    circle(cx + 12, cy + 8, 10, suit)
    poly([(cx, cy + 26), (cx - 7, cy + 10), (cx + 7, cy + 10)], suit)


def chips(cx, cy, c, n=4):
    for i in range(n):
        ellipse(cx, cy - i * 11, 34, 13, INK)
        ellipse(cx, cy - i * 11 - 3, 30, 11, c)
        ellipse(cx, cy - i * 11 - 3, 15, 6, (255, 255, 255), 150)


def background():
    # dark kitchen around the fridge
    for y in range(H):
        t = y / H
        c = (int(6 + 10 * t), int(12 + 16 * t), int(30 + 26 * t))
        rect(0, y, W, y + 1, c)
    # fridge shell
    rrect(52, 26, 972, 998, 46, INK)
    rrect(62, 36, 962, 988, 40, (196, 214, 226))
    # interior, cool gradient
    for y in range(58, 966):
        t = (y - 58) / 908
        c = (int(24 + 22 * t), int(64 + 30 * t), int(92 + 34 * t))
        rect(86, y, 938, y + 1, c)
    # bulb glow, many faint steps so it falls off smoothly
    for i in range(24, 0, -1):
        circle(512, 150, i * 19, (255, 226, 140), 7)
    # back-wall panel lines
    for x in (300, 512, 724):
        rect(x, 70, x + 5, 950, (255, 255, 255), 26)
    # the door is cracking open on the left: a blade of kitchen light
    poly([(86, 58), (150, 58), (112, 966), (86, 966)], (255, 240, 190), 200)
    poly([(86, 58), (112, 58), (96, 966), (86, 966)], (255, 252, 230), 230)
    # shelves
    for y in (318, 806):
        rect(92, y, 932, y + 16, INK)
        rect(92, y, 932, y + 9, (170, 205, 222))
        rect(92, y + 9, 932, y + 13, (255, 255, 255), 90)


def bulb_and_clock():
    line(512, 58, 512, 104, 10, INK)
    circle(512, 138, 46, INK)
    circle(512, 138, 39, (255, 224, 130))
    circle(496, 122, 13, (255, 250, 220))
    for ang in (0.5, 1.1, 1.9, 2.6, 3.6, 4.4, 5.2, 5.8):
        x0 = 512 + 58 * math.cos(ang)
        y0 = 138 + 58 * math.sin(ang)
        line(x0, y0, 512 + 76 * math.cos(ang), 138 + 76 * math.sin(ang),
             7, (255, 224, 130), 190)
    # wall clock, exactly 3:00
    circle(828, 196, 74, INK)
    circle(828, 196, 65, (248, 246, 236))
    for k in range(12):
        a = k * math.pi / 6
        circle(828 + 52 * math.cos(a), 196 + 52 * math.sin(a),
               6 if k % 3 == 0 else 3, INK)
    line(828, 196, 828, 152, 10, INK)          # minute hand up
    line(828, 196, 866, 196, 12, (206, 52, 64))  # hour hand at 3
    circle(828, 196, 9, INK)


def top_shelf():
    # sleepy jars and a bottle on the top shelf, silhouetted extras
    for cx, w, h, c, lid in ((205, 86, 150, (214, 84, 70), (240, 190, 70)),
                             (320, 74, 118, (110, 180, 110), (200, 60, 60)),
                             (648, 80, 140, (240, 160, 60), (90, 120, 200))):
        rrect(cx - w / 2 - 5, 318 - h - 5, cx + w / 2 + 5, 323, 16, INK)
        rrect(cx - w / 2, 318 - h, cx + w / 2, 318, 14, c)
        rect(cx - w / 2, 318 - h, cx + w / 2, 318 - h + 26, lid)
        rect(cx - w / 2 + 10, 318 - h + 40, cx - w / 2 + 24, 300,
             (255, 255, 255), 80)
    # ketchup bottle, eyes shut, missing the party
    rrect(742, 196, 806, 323, 14, INK)
    rrect(748, 202, 800, 318, 12, (196, 44, 52))
    poly([(756, 202), (792, 202), (782, 158), (766, 158)], (196, 44, 52))
    rect(762, 138, 786, 162, (240, 240, 240))
    line(760, 252, 780, 252, 6, INK)
    line(760, 268, 780, 268, 6, INK)


def milk_guard():
    # milk carton standing guard at the door crack, saluting you
    x0, x1, top, bot = 128, 262, 452, 806
    poly([(x0 - 6, top + 66), (195, top - 62), (x1 + 6, top + 66),
          (x1 + 6, bot + 6), (x0 - 6, bot + 6)], INK)
    poly([(x0, top + 62), (195, top - 52), (x1, top + 62)], (120, 180, 230))
    rect(x0, top + 62, x1, bot, (250, 250, 248))
    rect(x0, top + 210, x1, top + 300, (70, 140, 220))
    circle(195, top + 255, 34, (255, 255, 255))
    circle(195, top + 255, 24, (120, 190, 240))
    # guard cap
    poly([(150, top - 6), (240, top - 6), (228, top - 44), (162, top - 44)],
         (40, 70, 150))
    rect(146, top - 12, 244, top + 2, INK)
    circle(195, top - 26, 9, (255, 210, 80))
    eyes(195, top + 128, 34, 16, look=(-7, -2))
    mouth_o(195, top + 176, 11)
    # saluting arm up to the cap, other arm holding a flashlight down
    line(x1 - 6, top + 190, 302, top + 104, 20, INK)
    line(302, top + 104, 244, top - 8, 20, INK)
    circle(242, top - 10, 14, (250, 250, 248))
    line(x0 + 8, top + 200, 104, top + 300, 20, INK)
    poly([(88, top + 292), (122, top + 292), (134, top + 338),
          (76, top + 338)], (240, 190, 60))
    poly([(84, top + 338), (126, top + 338), (170, 806), (60, 806)],
         (255, 238, 170), 70)


def cheese():
    # cheese wedge, cards fanned, caught mid-bluff
    poly([(286, 640), (486, 640), (486, 452), (300, 560)], INK)
    poly([(296, 630), (476, 630), (476, 464), (308, 560)], (248, 196, 64))
    poly([(296, 630), (476, 630), (476, 588), (330, 588)], (232, 168, 40))
    for cx, cy, r in ((430, 540, 30), (362, 596, 20), (448, 606, 15)):
        circle(cx, cy, r, (214, 146, 32))
        circle(cx - r * 0.3, cy - r * 0.3, r * 0.45, (238, 178, 52))
    eyes(398, 520, 32, 15)
    grin(398, 562, 40)
    line(330, 610, 300, 668, 18, INK)
    line(462, 610, 492, 662, 18, INK)


def pickle():
    # tall pickle in sunglasses, the cool one, still frozen
    rrect(492, 356, 584, 652, 46, INK)
    rrect(500, 364, 576, 644, 40, (74, 160, 84))
    rrect(516, 384, 540, 620, 12, (130, 205, 130), 160)
    for cx, cy in ((556, 420), (528, 500), (558, 566), (522, 600)):
        circle(cx, cy, 7, (52, 120, 62))
    # sunglasses pushed up, eyes wide under them
    rrect(500, 398, 576, 432, 14, INK)
    rect(506, 404, 532, 426, (70, 90, 120))
    rect(544, 404, 570, 426, (70, 90, 120))
    eyes(538, 472, 26, 14)
    mouth_o(538, 516, 10)
    line(504, 560, 462, 640, 18, INK)
    line(574, 560, 616, 640, 18, INK)


def egg():
    # egg with a crack, holding its cards very still
    ellipse(672, 528, 82, 116, INK)
    ellipse(672, 528, 74, 108, (252, 248, 238))
    ellipse(644, 478, 24, 44, (255, 255, 255))
    poly([(626, 442), (650, 466), (638, 484), (664, 506), (650, 524),
          (676, 546)], (214, 196, 168))
    line(626, 442, 650, 466, 5, (190, 170, 140))
    line(650, 466, 638, 484, 5, (190, 170, 140))
    line(638, 484, 664, 506, 5, (190, 170, 140))
    eyes(672, 520, 30, 15)
    mouth_o(672, 566, 11)
    line(606, 584, 566, 650, 18, INK)
    line(736, 584, 772, 650, 18, INK)


def cake():
    # cake pretending it was never touched -- slice hidden behind its back
    poly([(778, 520), (922, 446), (922, 648), (778, 648)], INK)
    poly([(786, 526), (914, 458), (914, 640), (786, 640)], (246, 170, 190))
    rect(786, 526, 914, 556, (255, 240, 246))
    # the missing wedge, gaping
    poly([(786, 526), (848, 496), (848, 640), (786, 640)], (120, 70, 60))
    poly([(794, 534), (840, 510), (840, 632), (794, 632)], (168, 104, 84))
    ellipse(817, 574, 13, 20, (214, 160, 128))
    # frosting drips
    for cx in (862, 892):
        ellipse(cx, 562, 12, 24, (255, 240, 246))
    # cherry on top, stem up like an antenna
    line(888, 462, 910, 408, 7, (90, 140, 70))
    circle(886, 474, 27, INK)
    circle(886, 474, 22, (214, 40, 64))
    circle(878, 465, 7, (255, 200, 210))
    # guilty face on the tall side, eyes slid toward the door
    eyes(884, 584, 21, 13, look=(-5, 2))
    line(866, 620, 902, 614, 7, INK)
    # arm behind the back, holding the stolen slice
    line(914, 600, 952, 656, 18, INK)
    poly([(934, 640), (982, 618), (982, 690), (934, 690)], INK)
    poly([(940, 644), (976, 628), (976, 684), (940, 684)], (246, 170, 190))
    rect(940, 644, 976, 658, (255, 240, 246))
    circle(958, 636, 12, (214, 40, 64))


def table():
    # poker table: an upturned plate on the shelf
    poly([(392, 742), (632, 742), (668, 812), (356, 812)], INK)
    poly([(404, 748), (620, 748), (646, 806), (378, 806)], (120, 84, 58))
    ellipse(512, 716, 356, 128, INK)
    ellipse(512, 708, 344, 118, (146, 96, 62))
    ellipse(512, 700, 318, 102, (34, 128, 92))
    ellipse(512, 694, 286, 86, (44, 148, 106))
    # pot in the middle: a meatball and chip piles
    circle(512, 692, 40, INK)
    circle(512, 690, 34, (150, 88, 62))
    circle(496, 676, 10, (186, 124, 92))
    line(512, 656, 512, 636, 6, (90, 140, 70))
    chips(402, 726, (214, 52, 64), 5)
    chips(622, 726, (60, 110, 220), 4)
    chips(512, 762, (246, 196, 64), 3)
    chips(316, 700, (150, 80, 200), 3)
    chips(708, 700, (240, 130, 50), 4)
    # face-up cards on the felt
    card(452, 730, -0.18, (206, 52, 64))
    card(574, 734, 0.22, INK)
    # hands of cards held up, frozen
    card(300, 676, -0.5, (206, 52, 64))
    card(348, 660, -0.15, INK)
    card(492, 656, 0.35, (206, 52, 64))
    card(618, 664, -0.3, INK)
    card(774, 664, 0.4, (206, 52, 64))


def crisper():
    # bottom drawer: carrots asleep, one eye open
    rrect(150, 836, 874, 952, 26, INK)
    rrect(160, 846, 864, 942, 20, (120, 180, 205), 150)
    for cx, tilt in ((300, -30), (430, 18), (560, -14), (690, 26)):
        poly([(cx - 26, 850), (cx + 26, 850), (cx + tilt, 936)], (240, 128, 44))
        line(cx - 8, 850, cx - 26, 822, 9, (74, 160, 84))
        line(cx + 6, 850, cx + 4, 818, 9, (74, 160, 84))
        line(cx + 16, 850, cx + 32, 824, 9, (90, 180, 96))
    eyes(430, 886, 20, 10, look=(-4, -3), worried=False)
    rect(452, 846, 864, 942, (160, 210, 232), 70)
    rect(160, 846, 864, 866, (255, 255, 255), 70)
    # sleep marks over the drawer
    for cx, cy, s in ((796, 868, 16), (832, 838, 22)):
        line(cx, cy, cx + s, cy, 7, (200, 230, 250))
        line(cx + s, cy, cx, cy + s, 7, (200, 230, 250))
        line(cx, cy + s, cx + s, cy + s, 7, (200, 230, 250))


def vignette():
    for r, a in ((760, 30), (680, 36), (600, 42)):
        # darken corners with big soft rings drawn as alpha rects is costly;
        # instead stamp translucent dark circles at the corners
        for cx, cy in ((86, 58), (938, 58), (86, 966), (938, 966)):
            circle(cx, cy, r // 3, (4, 10, 26), a)


def draw():
    background()
    top_shelf()
    bulb_and_clock()
    milk_guard()
    cheese()
    pickle()
    egg()
    cake()
    table()
    crisper()
    vignette()


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = (os.environ.get("MAKEFUN_OUTPUT_DIR")
               or os.environ.get("MAKEFUN_BOT_DIR")
               or "/output")
    draw()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    return 0


if __name__ == "__main__":
    sys.exit(main())
