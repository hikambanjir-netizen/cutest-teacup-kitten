#!/usr/bin/env python3
"""Too Small to Sip -- Kitten in a Teacup.

Pure standard library only. Hand-rolled PNG encoder (zlib + struct) and a
small software rasteriser. Deterministic: no randomness, no timestamps.

Gate: writes /output/entry.png, 1024x1024, under 1 MiB.
"""
import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 224)
CREAM_BOT = (255, 224, 194)
GLOW = (255, 232, 200)
CUP_BLUE = (126, 200, 227)
CUP_BLUE_DARK = (94, 171, 205)
CUP_BLUE_LIGHT = (168, 220, 240)
GOLD = (232, 184, 75)
GOLD_DARK = (201, 149, 44)
SAUCER = (214, 238, 248)
GINGER = (245, 165, 92)
GINGER_DARK = (228, 138, 60)
GINGER_LIGHT = (252, 196, 130)
CREAM_FUR = (255, 233, 205)
PINK_INNER = (244, 164, 170)
PINK_NOSE = (235, 120, 135)
AMBER = (214, 138, 32)
AMBER_LIGHT = (240, 178, 64)
DARK = (43, 32, 26)
WHITE = (255, 255, 255)
BLUSH = (248, 170, 150)
STEAM = (255, 255, 255)
HEART = (238, 110, 130)


# ---------------------------------------------------------------- buffer
buf = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def blend_px(x, y, c, a):
    """Alpha-blend colour c (alpha 0..1) over the pixel at x, y."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(c[0] * a + buf[i] * (1.0 - a))
        buf[i + 1] = int(c[1] * a + buf[i + 1] * (1.0 - a))
        buf[i + 2] = int(c[2] * a + buf[i + 2] * (1.0 - a))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return (int(lerp(c1[0], c2[0], t)),
            int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


def fill_ellipse(cx, cy, rx, ry, color):
    """Filled ellipse, scanline based."""
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= H:
            continue
        dy = (y - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        x0 = max(0, int(cx - dx))
        x1 = min(W - 1, int(cx + dx))
        i = (y * W + x0) * 3
        for x in range(x0, x1 + 1):
            buf[i] = color[0]
            buf[i + 1] = color[1]
            buf[i + 2] = color[2]
            i += 3


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def blend_ellipse(cx, cy, rx, ry, color, a):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= H:
            continue
        dy = (y - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        for x in range(max(0, int(cx - dx)), min(W - 1, int(cx + dx)) + 1):
            blend_px(x, y, color, a)


def fill_poly(points, color):
    """Scanline polygon fill (even-odd)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(W - 1, int(xs[k + 1]))
            i = (y * W + xa) * 3
            for _ in range(xa, xb + 1):
                buf[i] = color[0]
                buf[i + 1] = color[1]
                buf[i + 2] = color[2]
                i += 3


def thick_line(x0, y0, x1, y1, w, color):
    """Thick line drawn as a chain of circles."""
    length = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(length / max(1.0, w * 0.4)))
    r = w / 2.0
    for s in range(steps + 1):
        t = s / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)


def arc_points(cx, cy, rx, ry, a0, a1, n=60):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def thick_arc(cx, cy, rx, ry, a0, a1, w, color):
    pts = arc_points(cx, cy, rx, ry, a0, a1)
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, color)


# ---------------------------------------------------------------- scene
def draw_background():
    for y in range(H):
        t = y / (H - 1)
        c = lerp_color(CREAM_TOP, CREAM_BOT, t)
        i = y * W * 3
        for x in range(W):
            buf[i] = c[0]
            buf[i + 1] = c[1]
            buf[i + 2] = c[2]
            i += 3
    # soft warm glow behind the kitten
    blend_ellipse(512, 430, 400, 380, GLOW, 0.55)


def draw_saucer_and_cup():
    # saucer
    fill_ellipse(512, 952, 430, 58, SAUCER)
    fill_ellipse(512, 946, 430, 52, CUP_BLUE_LIGHT)
    fill_ellipse(512, 944, 360, 40, SAUCER)
    # handle (behind the cup body, right side)
    thick_arc(872, 730, 78, 96, -1.25, 1.25, 34, CUP_BLUE_DARK)
    thick_arc(872, 730, 78, 96, -1.25, 1.25, 18, CUP_BLUE)
    # cup body
    fill_ellipse(512, 780, 380, 205, CUP_BLUE)
    fill_ellipse(512, 700, 380, 130, CUP_BLUE)
    # shading on the bowl
    blend_ellipse(640, 800, 220, 150, CUP_BLUE_DARK, 0.35)
    blend_ellipse(380, 760, 150, 120, CUP_BLUE_LIGHT, 0.45)


def draw_kitten():
    # ---- ears (behind the head circle) ----
    fill_poly([(330, 330), (392, 210), (470, 300)], GINGER)
    fill_poly([(694, 330), (632, 210), (554, 300)], GINGER)
    fill_poly([(362, 308), (398, 232), (448, 292)], PINK_INNER)
    fill_poly([(662, 308), (626, 232), (576, 292)], PINK_INNER)
    # ---- head ----
    fill_circle(512, 470, 252, GINGER)
    # lighter forehead / cheeks
    blend_ellipse(512, 400, 150, 90, GINGER_LIGHT, 0.5)
    blend_ellipse(512, 560, 190, 110, CREAM_FUR, 0.85)
    # forehead stripes
    for cx, wdt in ((452, 16), (512, 18), (572, 16)):
        thick_line(cx - 6, 268, cx + 4, 330, wdt, GINGER_DARK)
    # ---- eyes: big amber ----
    for ex in (408, 616):
        fill_circle(ex, 448, 62, WHITE)
        fill_circle(ex, 448, 50, AMBER)
        fill_circle(ex, 448, 40, AMBER_LIGHT)
        fill_circle(ex, 452, 24, DARK)
        fill_circle(ex - 14, 432, 12, WHITE)
        fill_circle(ex + 10, 466, 5, WHITE)
    # ---- nose + mouth ----
    fill_poly([(486, 536), (538, 536), (512, 566)], PINK_NOSE)
    thick_arc(512, 566, 26, 22, 0.15, math.pi - 0.15, 6, DARK)
    # ---- blush ----
    blend_ellipse(340, 560, 42, 26, BLUSH, 0.55)
    blend_ellipse(684, 560, 42, 26, BLUSH, 0.55)
    # ---- whiskers ----
    for (x0, y0, x1, y1) in (
        (300, 540, 210, 520), (302, 566, 214, 566), (300, 592, 212, 612),
        (724, 540, 814, 520), (722, 566, 810, 566), (724, 592, 812, 612),
    ):
        thick_line(x0, y0, x1, y1, 4, (120, 90, 70))


def draw_cup_front_and_paws():
    # front lip of the cup, overlapping the kitten's chin
    for y in range(648, 760):
        dy = (y - 648) / 108.0
        dx = 380 * math.sqrt(max(0.0, 1.0 - dy * dy))
        x0 = max(0, int(512 - dx))
        x1 = min(W - 1, int(512 + dx))
        i = (y * W + x0) * 3
        for _ in range(x0, x1 + 1):
            buf[i] = CUP_BLUE[0]
            buf[i + 1] = CUP_BLUE[1]
            buf[i + 2] = CUP_BLUE[2]
            i += 3
    # gold rim band on the lip edge
    thick_arc(512, 648, 380, 108, 0.08, math.pi - 0.08, 16, GOLD)
    thick_arc(512, 648, 380, 108, 0.08, math.pi - 0.08, 7, GOLD_DARK)
    # highlight on the bowl
    blend_ellipse(360, 800, 90, 110, CUP_BLUE_LIGHT, 0.5)
    # ---- paws draped over the rim ----
    for px in (372, 652):
        fill_ellipse(px, 648, 62, 44, GINGER)
        fill_ellipse(px, 640, 46, 30, GINGER_LIGHT)
        # toe lines
        for dx in (-20, 0, 20):
            thick_line(px + dx, 668, px + dx, 692, 4, GINGER_DARK)


def draw_steam():
    # Steam rises from the cup BEHIND the kitten, flanking the head, so it
    # never streaks across the face. Two curling wisps gathering into a heart.
    for base_x, phase in ((330, 0.0), (694, 1.6)):
        for s in range(0, 110):
            t = s / 109.0
            y = 660 - t * 380
            x = base_x + 30 * math.sin(t * 4.6 + phase) * (1.0 - t * 0.35)
            r = 14 - t * 4
            for yy in range(int(y - r), int(y + r) + 1):
                for xx in range(int(x - r), int(x + r) + 1):
                    if (xx - x) ** 2 + (yy - y) ** 2 <= r * r:
                        blend_px(xx, yy, STEAM, 0.32)


def draw_heart():
    # little heart where the steam gathers, above the kitten
    hx, hy = 512, 150
    fill_circle(hx - 24, hy - 6, 30, HEART)
    fill_circle(hx + 24, hy - 6, 30, HEART)
    fill_poly([(hx - 52, hy - 2), (hx + 52, hy - 2), (hx, hy + 58)], HEART)
    fill_circle(hx - 30, hy - 14, 10, (250, 160, 175))


def render():
    draw_background()
    draw_saucer_and_cup()
    draw_steam()          # behind the kitten: wisps flank the head
    draw_kitten()
    draw_cup_front_and_paws()
    draw_heart()          # heart floats above, in front of the steam


# ---------------------------------------------------------------- PNG
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    render()
    size = write_png(OUT)
    print(f"wrote {OUT} {size} bytes")


if __name__ == "__main__":
    main()
