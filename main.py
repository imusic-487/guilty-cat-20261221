#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Pure-stdlib procedural cartoon: a dramatically guilty orange tabby sits
beside a freshly knocked-over coffee mug, paw still dripping, insisting
it was like that when he got here. Rendered at 2x and box-downsampled
for anti-aliasing; PNG is encoded by hand (zlib + struct only).
Deterministic: no randomness, no clock, no network, no fonts on disk.
"""
import math
import os
import struct
import zlib

W = H = 900
SS = 2                      # supersample factor
SW, SH = W * SS, H * SS

# ---------------------------------------------------------------- canvas
buf = bytearray(SW * SH * 3)


def _span(y, x0, x1, rgb):
    """Fill one supersampled scanline span [x0, x1] (inclusive-ish)."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(SW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(rgb) * n


def rect(x0, y0, x1, y1, rgb):
    for y in range(int(y0 * SS), int(y1 * SS)):
        _span(y, x0 * SS, x1 * SS - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, rgb)


def ring(cx, cy, rx, ry, thick, rgb):
    """Ellipse outline: outer ellipse minus inner, drawn as two spans."""
    cx, cy, rx, ry, th = cx * SS, cy * SS, rx * SS, ry * SS, thick * SS
    irx, iry = rx - th, ry - th
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (y - cy) / iry if iry > 0 else 2
        if abs(ti) < 1:
            dxi = irx * math.sqrt(1 - ti * ti)
            _span(y, cx - dx, cx - dxi, rgb)
            _span(y, cx + dxi, cx + dx, rgb)
        else:
            _span(y, cx - dx, cx + dx, rgb)


def poly(points, rgb):
    """Scanline polygon fill (even-odd)."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        yc = y + 0.5
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], rgb)


def line(x1, y1, x2, y2, thick, rgb):
    """Thick round-capped segment, stamped with discs."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * SS / 2))
    r = thick / 2
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, rgb)


def path(points, thick, rgb):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], thick, rgb)


def curve(p0, p1, p2, thick, rgb, steps=40):
    """Quadratic bezier stroke."""
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, thick, rgb)
        prev = (x, y)


def rot_rect(cx, cy, w, h, deg, rgb):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2),
                   (-w / 2, h / 2)):
        pts.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    poly(pts, rgb)
    return pts


# ---------------------------------------------------------------- palette
CREAM = (247, 232, 201)
WALL_D = (238, 216, 176)
WOOD = (176, 106, 54)
WOOD_D = (146, 84, 40)
INK = (58, 36, 24)
ORANGE = (243, 146, 55)
ORANGE_D = (205, 105, 28)
ORANGE_L = (252, 183, 102)
BELLY = (255, 238, 214)
PINK = (244, 140, 160)
PINK_D = (222, 96, 124)
WHITE = (255, 255, 255)
COFFEE = (74, 42, 22)
COFFEE_L = (120, 76, 40)
TEAL = (24, 138, 148)
TEAL_D = (15, 102, 112)
SWEAT = (96, 178, 235)
BLUSH = (250, 170, 150)

# ---------------------------------------------------------------- stroke font
# Glyphs as polylines in a 0..1 x 0..1 box (y down). Only letters we print.
GLYPH = {
    'I': [[(.5, 0), (.5, 1)], [(.15, 0), (.85, 0)], [(.15, 1), (.85, 1)]],
    'T': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    'W': [[(0, 0), (.22, 1), (.5, .25), (.78, 1), (1, 0)]],
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.22, .62), (.78, .62)]],
    'S': [[(.85, .15), (.55, 0), (.2, .08), (.12, .32), (.4, .48),
           (.78, .58), (.88, .8), (.6, 1), (.18, .92), (.08, .78)]],
    'L': [[(.15, 0), (.15, 1), (.9, 1)]],
    'K': [[(.15, 0), (.15, 1)], [(.9, 0), (.2, .5), (.95, 1)]],
    'E': [[(.9, 0), (.15, 0), (.15, 1), (.9, 1)], [(.15, .5), (.75, .5)]],
    'H': [[(.12, 0), (.12, 1)], [(.88, 0), (.88, 1)], [(.12, .5), (.88, .5)]],
    'N': [[(.1, 1), (.1, 0), (.9, 1), (.9, 0)]],
    'G': [[(.9, .2), (.6, 0), (.25, .08), (.08, .45), (.15, .85),
           (.5, 1), (.88, .9), (.9, .55), (.55, .55)]],
    'O': [[(.5, 0), (.88, .12), (1, .5), (.88, .88), (.5, 1),
           (.12, .88), (0, .5), (.12, .12), (.5, 0)]],
    'R': [[(.15, 1), (.15, 0), (.68, 0), (.9, .18), (.88, .42),
           (.62, .55), (.15, .55)], [(.55, .55), (.95, 1)]],
    '.': [[(.5, .92), (.5, 1)]],
    ' ': [],
}


def text(s, cx, y, size, thick, rgb, tracking=0.32):
    """Centred stroke text; size = cap height in px."""
    gw = size * 0.72
    total = len(s) * gw + (len(s) - 1) * size * tracking
    x = cx - total / 2
    for ch in s:
        for stroke in GLYPH.get(ch, []):
            pts = [(x + gx * gw, y + gy * size) for gx, gy in stroke]
            path(pts, thick, rgb)
        x += gw + size * tracking


# ---------------------------------------------------------------- scene
def draw():
    # wall + table
    rect(0, 0, W, H, CREAM)
    for x in range(60, W, 120):                    # faint wallpaper stripes
        rect(x, 0, x + 26, 648, WALL_D)
    rect(0, 648, W, H, WOOD)
    rect(0, 648, W, 662, WOOD_D)
    for y in (716, 790, 858):                      # plank seams
        rect(0, y, W, y + 5, WOOD_D)
    for x, y in ((140, 745), (620, 825), (820, 745), (330, 828)):
        ring(x, y, 26, 8, 4, WOOD_D)               # wood knots

    # caption, top
    text("IT WAS LIKE THAT", W / 2, 46, 50, 12, INK, tracking=0.20)

    # ---- coffee spill (under everything on the table) ----
    for cx, cy, rx, ry in ((690, 700, 150, 34), (580, 716, 120, 30),
                           (470, 728, 95, 24), (790, 684, 90, 24),
                           (640, 742, 130, 26), (820, 716, 60, 18)):
        ellipse(cx, cy, rx, ry, COFFEE)
    for cx, cy, rx, ry in ((640, 694, 70, 13), (520, 712, 46, 9),
                           (760, 676, 40, 8)):
        ellipse(cx, cy, rx, ry, COFFEE_L)          # glossy sheen
    for cx, cy, r in ((430, 706, 9), (405, 736, 7), (855, 668, 8),
                      (872, 700, 6), (500, 688, 6), (360, 752, 6)):
        ellipse(cx, cy, r, r * 0.6, COFFEE)        # splatter droplets

    # ---- tail (behind body), curled with a guilty twitch up ----
    curve((215, 640), (95, 640), (92, 500), 52, ORANGE)
    curve((92, 520), (92, 455), (140, 420), 46, ORANGE)
    ellipse(142, 418, 27, 27, ORANGE_L)            # tail tip
    for t in (0.25, 0.5, 0.75):                    # tail stripes
        x = 215 + (95 - 215) * t
        line(x, 618, x - 6, 662, 15, ORANGE_D)

    # ---- body ----
    ellipse(370, 585, 195, 168, ORANGE)
    ellipse(370, 620, 118, 118, BELLY)
    for i, dx in enumerate((-150, -168, 150, 168)):  # flank stripes
        curve((370 + dx, 520 + i % 2 * 55), (370 + dx * 1.06, 565 + i % 2 * 55),
              (370 + dx, 612 + i % 2 * 55), 14, ORANGE_D)
    # haunches + back feet
    ellipse(215, 690, 78, 52, ORANGE)
    ellipse(525, 690, 78, 52, ORANGE)
    ellipse(205, 722, 62, 26, ORANGE_L)
    ellipse(535, 722, 62, 26, ORANGE_L)
    for fx in (205, 535):                          # toe lines
        for dx in (-22, 0, 22):
            line(fx + dx, 706, fx + dx, 726, 6, ORANGE_D)
    # left front leg planted, very innocent
    curve((300, 600), (292, 680), (300, 718), 58, ORANGE)
    ellipse(302, 726, 40, 22, ORANGE_L)

    # ---- raised right paw, caught mid-air, still dripping ----
    curve((490, 560), (575, 520), (618, 452), 60, ORANGE)
    ellipse(628, 438, 46, 50, ORANGE_L)            # paw pad side to camera
    ellipse(628, 452, 24, 20, PINK)                # main bean
    for dx, dy in ((-30, -28), (-10, -40), (12, -40), (32, -26)):
        ellipse(628 + dx, 438 + dy, 10, 13, PINK)  # toe beans
    # coffee drip falling from the paw
    ellipse(640, 512, 8, 13, COFFEE)
    ellipse(640, 556, 6, 10, COFFEE)
    ellipse(642, 600, 5, 8, COFFEE)
    ring(643, 640, 26, 8, 5, COFFEE_L)             # ripple where it lands

    # ---- head ----
    # flattened airplane ears, pointing sideways-down: pure guilt
    poly([(238, 238), (88, 308), (196, 392), (262, 330)], ORANGE)
    poly([(502, 238), (652, 308), (544, 392), (478, 330)], ORANGE)
    poly([(222, 272), (132, 312), (202, 360)], PINK)
    poly([(518, 272), (608, 312), (538, 360)], PINK)
    ellipse(370, 368, 182, 168, ORANGE)
    ellipse(370, 442, 112, 78, BELLY)              # muzzle / chin patch
    # forehead tabby stripes
    for dx, ln in ((-72, 30), (-36, 40), (0, 44), (36, 40), (72, 30)):
        curve((370 + dx, 212), (370 + dx * 1.05, 212 + ln * 0.6),
              (370 + dx * 1.1, 212 + ln), 15, ORANGE_D)
    # cheek stripes
    for s in (-1, 1):
        curve((370 + s * 168, 400), (370 + s * 140, 418),
              (370 + s * 112, 424), 13, ORANGE_D)
        curve((370 + s * 160, 452), (370 + s * 132, 466),
              (370 + s * 106, 470), 13, ORANGE_D)

    # ---- the face: side-eye at the mug, brows up, tiny "o" mouth ----
    for ex in (296, 444):
        ellipse(ex, 362, 47, 56, WHITE)
        ring(ex, 362, 47, 56, 7, INK)
    # pupils shoved hard toward the spill (right) and slightly up
    for ex in (296, 444):
        ellipse(ex + 25, 382, 14, 20, INK)
        ellipse(ex + 20, 374, 5, 7, WHITE)

    # half-lowered lids, slanted: the classic caught-cat squint
    for ex, sgn in ((296, -1), (444, 1)):
        pts = []
        for i in range(13):
            a = math.pi + i / 12 * math.pi
            pts.append((ex + 49 * math.cos(a), 362 + 58 * math.sin(a)))
        pts.append((ex - sgn * 49, 336))
        pts.append((ex + sgn * 49, 350))
        poly(pts, ORANGE)
        curve((ex - sgn * 47, 336), (ex, 346), (ex + sgn * 47, 350), 8, INK)
    # worried raised brows, inner ends up
    curve((248, 296), (294, 264), (340, 276), 13, INK)
    curve((400, 276), (446, 264), (492, 296), 13, INK)
    # nose + philtrum + shocked little o
    poly([(348, 424), (392, 424), (370, 448)], PINK_D)
    line(370, 448, 370, 462, 7, INK)
    grimace = [(370 + dx, 492 + (5 if (dx // 16) % 2 else -5))
               for dx in range(-48, 49, 16)]
    path(grimace, 8, INK)
    poly([(392, 492), (404, 492), (398, 510)], WHITE)   # one nervous fang
    line(392, 492, 398, 510, 4, INK)
    line(404, 492, 398, 510, 4, INK)
    # droopy whiskers
    for s in (-1, 1):
        for i, dy in enumerate((-8, 14, 36)):
            curve((370 + s * 78, 440 + dy), (370 + s * 150, 446 + dy + i * 6),
                  (370 + s * 212, 466 + dy + i * 12), 6, INK)
    ellipse(258, 448, 30, 17, BLUSH)
    ellipse(482, 448, 30, 17, BLUSH)
    # sweat drops flying off
    for cx, cy, r in ((168, 252, 15), (576, 238, 17), (610, 300, 12)):
        poly([(cx, cy - r * 1.7), (cx - r, cy + r * 0.5),
              (cx + r, cy + r * 0.5)], SWEAT)
        ellipse(cx, cy + r * 0.45, r, r * 0.95, SWEAT)
        ellipse(cx - r * 0.35, cy + r * 0.2, r * 0.3, r * 0.42, WHITE)

    for cx, cy, r in ((452, 600, 9), (478, 640, 7), (430, 652, 6),
                      (505, 470, 6), (318, 668, 6)):
        ellipse(cx, cy, r, r * 0.8, COFFEE)        # splashed on the suspect

    # ---- knocked-over mug, mouth toward the spill ----
    # handle first (behind body), arcing up
    ring(748, 556, 50, 46, 17, TEAL_D)
    ring(748, 556, 50, 46, 17, TEAL)
    # body: a cylinder lying on its side, tilted, base up-right
    rot_rect(728, 636, 156, 124, -20, TEAL)
    rot_rect(728, 608, 156, 24, -20, TEAL_D)       # shaded top band
    # base ellipse (right end)
    ellipse(796, 608, 24, 56, TEAL_D)
    ellipse(796, 608, 15, 45, TEAL)
    # mouth ellipse (left end) with coffee still inside
    ellipse(656, 664, 32, 60, WHITE)
    ellipse(656, 664, 24, 50, COFFEE)
    ellipse(650, 642, 9, 20, COFFEE_L)
    # white paw-print logo on the mug: the evidence was branded
    ellipse(726, 640, 17, 14, WHITE)
    for dx, dy in ((-24, -18), (-8, -27), (9, -27), (24, -17)):
        ellipse(726 + dx, 640 + dy, 7.5, 10, WHITE)
    # coffee pouring out of the mouth into the puddle
    curve((636, 700), (612, 724), (580, 726), 17, COFFEE)
    curve((660, 714), (646, 736), (616, 740), 13, COFFEE)

    # ---- paw prints in the coffee, leading straight to the cat ----
    for cx, cy, s in ((588, 764, 1.15), (510, 788, 1.05), (436, 776, 0.95)):
        ellipse(cx, cy, 15 * s, 12 * s, COFFEE)
        for dx, dy in ((-17, -13), (-6, -19), (6, -19), (17, -12)):
            ellipse(cx + dx * s, cy + dy * s, 5.5 * s, 7.5 * s, COFFEE)

    # steam curls: it was fresh, and everyone knows it
    for sx in (700, 762):
        curve((sx, 540), (sx - 26, 500), (sx, 462), 9, (205, 190, 168))
        curve((sx, 462), (sx + 24, 428), (sx - 2, 396), 9, (205, 190, 168))

    # caption, bottom, on the table
    text("WHEN I GOT HERE.", W / 2, 812, 46, 11, CREAM, tracking=0.20)


# ---------------------------------------------------------------- output
def downsample():
    """Box-average the 2x buffer down to W x H RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        base0 = (2 * y) * SW * 3
        base1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            j = 3 * x
            row[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    candidates = []
    if out_dir:
        candidates.append(os.path.join(out_dir, "entry.png"))
    candidates.append("/output/entry.png")
    candidates.append("entry.png")
    for path in candidates:
        try:
            with open(path, "wb") as f:
                f.write(data)
            return
        except OSError:
            continue
    raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    main()
