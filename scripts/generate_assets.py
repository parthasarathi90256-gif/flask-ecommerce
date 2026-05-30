import math
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "static" / "img" / "products"
SCALE = 2
SIZE = (720 * SCALE, 540 * SCALE)


def rgba(color):
    if len(color) == 3:
        return (*color, 255)
    return color


def blend(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))


class Canvas:
    def __init__(self, top=(235, 237, 240, 255), bottom=(222, 225, 230, 255)):
        self.width, self.height = SIZE
        self.pixels = []
        for y in range(self.height):
            color = blend(top, bottom, y / max(self.height - 1, 1))
            self.pixels.extend([color] * self.width)
        self.rounded_rect(34, 34, 652, 472, 24, (255, 255, 255, 56))
        self.polygon([(58, 0), (238, 0), (182, 88), (252, 88), (114, 230), (166, 118), (76, 118)], (255, 255, 255, 58))
        self.polygon([(560, 42), (710, 18), (656, 146), (716, 132), (594, 302), (632, 178)], (255, 255, 255, 36))
        self.ellipse(360, 430, 250, 36, (15, 23, 42, 30))

    def xy(self, x, y):
        return round(x * SCALE), round(y * SCALE)

    def set(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            color = rgba(color)
            base = self.pixels[y * self.width + x]
            alpha = color[3] / 255
            self.pixels[y * self.width + x] = (
                round(color[0] * alpha + base[0] * (1 - alpha)),
                round(color[1] * alpha + base[1] * (1 - alpha)),
                round(color[2] * alpha + base[2] * (1 - alpha)),
                255,
            )

    def rect(self, x, y, w, h, color):
        x, y = self.xy(x, y)
        w, h = round(w * SCALE), round(h * SCALE)
        for yy in range(max(0, y), min(self.height, y + h)):
            for xx in range(max(0, x), min(self.width, x + w)):
                self.set(xx, yy, color)

    def rounded_rect(self, x, y, w, h, radius, color):
        x, y = self.xy(x, y)
        w, h, radius = round(w * SCALE), round(h * SCALE), round(radius * SCALE)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                near_left = xx < x + radius
                near_right = xx >= x + w - radius
                near_top = yy < y + radius
                near_bottom = yy >= y + h - radius
                if near_left and near_top:
                    ok = (xx - (x + radius)) ** 2 + (yy - (y + radius)) ** 2 <= radius ** 2
                elif near_right and near_top:
                    ok = (xx - (x + w - radius - 1)) ** 2 + (yy - (y + radius)) ** 2 <= radius ** 2
                elif near_left and near_bottom:
                    ok = (xx - (x + radius)) ** 2 + (yy - (y + h - radius - 1)) ** 2 <= radius ** 2
                elif near_right and near_bottom:
                    ok = (xx - (x + w - radius - 1)) ** 2 + (yy - (y + h - radius - 1)) ** 2 <= radius ** 2
                else:
                    ok = True
                if ok:
                    self.set(xx, yy, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy = self.xy(cx, cy)
        rx, ry = max(1, round(rx * SCALE)), max(1, round(ry * SCALE))
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1:
                    self.set(xx, yy, color)

    def circle(self, cx, cy, radius, color):
        self.ellipse(cx, cy, radius, radius, color)

    def ring(self, cx, cy, outer, inner, color):
        cx, cy = self.xy(cx, cy)
        outer, inner = round(outer * SCALE), round(inner * SCALE)
        for yy in range(cy - outer, cy + outer + 1):
            for xx in range(cx - outer, cx + outer + 1):
                d = math.hypot(xx - cx, yy - cy)
                if inner <= d <= outer:
                    self.set(xx, yy, color)

    def polygon(self, points, color):
        pts = [self.xy(x, y) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.height, max(ys) + 1)):
            nodes = []
            j = len(pts) - 1
            for i, point in enumerate(pts):
                xi, yi = point
                xj, yj = pts[j]
                if (yi < y <= yj) or (yj < y <= yi):
                    nodes.append(int(xi + (y - yi) / (yj - yi) * (xj - xi)))
                j = i
            nodes.sort()
            for i in range(0, len(nodes), 2):
                if i + 1 >= len(nodes):
                    break
                for x in range(max(0, nodes[i]), min(self.width, nodes[i + 1])):
                    self.set(x, y, color)

    def line(self, x1, y1, x2, y2, color, width=4):
        steps = round(max(abs(x2 - x1), abs(y2 - y1), 1) * SCALE)
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width, color)

    def glossy_rect(self, x, y, w, h, radius, color, highlight=(255, 255, 255, 70)):
        self.rounded_rect(x + 10, y + 14, w, h, radius, (15, 23, 42, 28))
        self.rounded_rect(x, y, w, h, radius, color)
        self.rounded_rect(x + 16, y + 18, w * 0.34, h * 0.72, radius * 0.5, highlight)

    def screen(self, x, y, w, h, radius):
        self.rounded_rect(x, y, w, h, radius, (37, 99, 235, 255))
        for i in range(int(h)):
            t = i / max(h - 1, 1)
            color = blend((255, 57, 174, 255), (10, 190, 239, 255), t)
            self.rect(x, y + i, w, 1, color)
        self.polygon(
            [(x + 8, y + h * 0.18), (x + w * 0.86, y + h * 0.02), (x + w, y + h * 0.18), (x + w * 0.18, y + h * 0.96)],
            (255, 255, 255, 52),
        )
        self.line(x + w * 0.28, y + h * 0.95, x + w * 0.92, y + h * 0.16, (143, 91, 255, 170), 4)
        self.line(x + w * 0.35, y + h * 0.96, x + w * 0.96, y + h * 0.22, (255, 255, 255, 120), 3)

    def save(self, path):
        raw = bytearray()
        for y in range(self.height):
            raw.append(0)
            for x in range(self.width):
                raw.extend(self.pixels[y * self.width + x])

        def chunk(kind, data):
            return (
                struct.pack(">I", len(data))
                + kind
                + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            )

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 6, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        path.write_bytes(png)


def draw_phone_front(c, x, y, w, h, radius=34):
    c.rounded_rect(x + 8, y + 12, w, h, radius, (15, 23, 42, 45))
    c.rounded_rect(x, y, w, h, radius, (17, 24, 39, 255))
    c.rounded_rect(x + 9, y + 10, w - 18, h - 20, radius - 8, (3, 7, 18, 255))
    c.screen(x + 18, y + 23, w - 36, h - 54, radius - 16)
    c.ellipse(x + w / 2, y + 26, 21, 13, (3, 7, 18, 255))
    c.circle(x + w / 2, y + 27, 4, (17, 24, 39, 255))
    c.rounded_rect(x + w * 0.36, y + h - 24, w * 0.28, 4, 2, (203, 213, 225, 175))


def draw_phone_back(c, x, y, w, h, radius=34):
    c.rounded_rect(x + 8, y + 12, w, h, radius, (15, 23, 42, 35))
    c.rounded_rect(x, y, w, h, radius, (244, 240, 229, 255))
    c.polygon([(x + 8, y + 28), (x + w * 0.55, y + 8), (x + w - 5, y + h * 0.34), (x + w * 0.48, y + h - 4), (x + 3, y + h * 0.78)], (255, 255, 255, 72))
    c.polygon([(x + 18, y + h * 0.92), (x + w * 0.66, y + h * 0.18), (x + w - 6, y + h * 0.42), (x + w * 0.42, y + h - 2)], (210, 202, 189, 38))
    c.rounded_rect(x + 20, y + 30, 66, 142, 24, (229, 224, 214, 255))
    c.circle(x + 53, y + 68, 26, (17, 24, 39, 255))
    c.circle(x + 53, y + 68, 17, (39, 39, 42, 255))
    c.circle(x + 45, y + 59, 7, (255, 255, 255, 72))
    c.circle(x + 53, y + 133, 26, (17, 24, 39, 255))
    c.circle(x + 53, y + 133, 17, (39, 39, 42, 255))
    c.circle(x + 44, y + 124, 7, (255, 255, 255, 70))
    c.circle(x + 75, y + 102, 8, (255, 255, 255, 255))

def phone():
    c = Canvas()
    draw_phone_back(c, 116, 74, 236, 386)
    draw_phone_front(c, 326, 46, 220, 418)
    c.rounded_rect(356, 375, 120, 28, 10, (2, 6, 23, 150))
    c.rounded_rect(374, 412, 118, 32, 10, (2, 6, 23, 150))
    return c


def laptop():
    c = Canvas()
    c.rounded_rect(142, 92, 436, 282, 20, (31, 41, 55, 255))
    c.rounded_rect(166, 118, 388, 218, 10, (15, 23, 42, 255))
    c.screen(176, 128, 368, 198, 7)
    c.polygon([(96, 374), (624, 374), (668, 430), (52, 430)], (148, 163, 184, 255))
    c.polygon([(134, 384), (586, 384), (610, 416), (110, 416)], (241, 245, 249, 255))
    c.rounded_rect(302, 389, 116, 13, 6, (100, 116, 139, 255))
    return c


def headphones():
    c = Canvas()
    c.ring(360, 258, 178, 159, (241, 245, 249, 255))
    c.ring(360, 258, 150, 139, (203, 213, 225, 255))
    c.line(192, 262, 214, 336, (156, 163, 175, 255), 10)
    c.line(528, 262, 506, 336, (156, 163, 175, 255), 10)
    c.circle(202, 248, 22, (241, 245, 249, 255))
    c.circle(518, 248, 22, (241, 245, 249, 255))
    c.glossy_rect(156, 302, 118, 176, 46, (229, 231, 235, 255), (255, 255, 255, 95))
    c.glossy_rect(446, 302, 118, 176, 46, (229, 231, 235, 255), (255, 255, 255, 95))
    c.rounded_rect(190, 328, 58, 120, 28, (24, 24, 27, 255))
    c.rounded_rect(472, 328, 58, 120, 28, (24, 24, 27, 255))
    c.rounded_rect(178, 316, 78, 146, 34, (15, 23, 42, 52))
    c.rounded_rect(464, 316, 78, 146, 34, (15, 23, 42, 52))
    return c


def watch():
    c = Canvas()
    c.rounded_rect(326, 44, 68, 160, 22, (31, 41, 55, 255))
    c.rounded_rect(326, 336, 68, 160, 22, (31, 41, 55, 255))
    c.circle(360, 270, 128, (15, 23, 42, 255))
    c.circle(360, 270, 104, (34, 197, 94, 255))
    c.circle(360, 270, 84, (22, 163, 74, 255))
    c.line(360, 270, 360, 205, (255, 255, 255, 255), 5)
    c.line(360, 270, 412, 304, (255, 255, 255, 255), 5)
    c.circle(360, 270, 8, (255, 255, 255, 255))
    return c


def shoes():
    c = Canvas()
    c.polygon([(118, 320), (232, 236), (402, 250), (542, 314), (604, 362), (170, 370)], (37, 99, 235, 255))
    c.polygon([(190, 314), (256, 268), (392, 280), (454, 318)], (96, 165, 250, 255))
    c.polygon([(132, 360), (612, 360), (582, 402), (150, 402)], (15, 23, 42, 255))
    c.rounded_rect(174, 402, 380, 22, 10, (241, 245, 249, 255))
    for x in range(284, 416, 28):
        c.line(x, 292, x + 42, 322, (255, 255, 255, 255), 3)
    return c


def backpack():
    c = Canvas()
    yellow = (214, 196, 50, 255)
    yellow_dark = (174, 151, 37, 255)
    yellow_light = (237, 222, 76, 255)
    zipper = (39, 39, 42, 255)

    c.line(348, 92, 386, 42, (31, 41, 55, 255), 9)
    c.line(386, 42, 430, 96, (31, 41, 55, 255), 9)
    c.rounded_rect(204, 94, 312, 370, 50, yellow)
    c.polygon([(198, 152), (254, 96), (464, 118), (520, 210), (482, 236), (244, 210)], yellow_light)
    c.polygon([(430, 112), (518, 164), (548, 430), (478, 462), (454, 224)], yellow_dark)
    c.rounded_rect(204, 250, 210, 152, 24, yellow_light)
    c.rounded_rect(224, 278, 174, 104, 18, yellow)
    c.rect(222, 278, 178, 10, zipper)
    c.circle(402, 288, 9, (244, 244, 245, 255))
    c.line(404, 294, 404, 330, zipper, 4)
    c.rounded_rect(264, 128, 208, 40, 18, yellow_dark)
    c.line(260, 172, 462, 194, (107, 88, 24, 255), 4)
    c.line(520, 210, 580, 408, yellow_dark, 12)
    c.line(202, 176, 154, 372, yellow_dark, 12)
    c.rect(478, 242, 44, 130, (190, 168, 43, 255))
    c.line(502, 252, 502, 348, zipper, 3)
    c.polygon([(220, 112), (266, 96), (240, 222), (190, 204)], (245, 234, 118, 82))
    c.line(306, 94, 500, 152, (247, 237, 118, 76), 10)
    return c


def speaker():
    c = Canvas()
    c.glossy_rect(220, 102, 280, 334, 38, (17, 24, 39, 255))
    c.circle(360, 230, 82, (59, 130, 246, 255))
    c.circle(360, 230, 45, (15, 23, 42, 255))
    c.circle(360, 358, 48, (250, 204, 21, 255))
    c.circle(360, 358, 24, (15, 23, 42, 255))
    for x in [300, 330, 360, 390, 420]:
        c.circle(x, 144, 6, (203, 213, 225, 255))
    return c


def mixer():
    c = Canvas()
    c.rounded_rect(285, 94, 150, 210, 28, (226, 232, 240, 235))
    c.rect(304, 116, 112, 172, (191, 219, 254, 150))
    c.rounded_rect(314, 54, 92, 48, 18, (15, 23, 42, 255))
    c.glossy_rect(252, 278, 216, 148, 30, (37, 99, 235, 255))
    c.circle(360, 350, 30, (250, 204, 21, 255))
    c.rect(230, 424, 260, 34, (15, 23, 42, 255))
    return c


def camera():
    c = Canvas()
    body = (18, 18, 21, 255)
    body_light = (39, 39, 42, 255)
    c.rounded_rect(98, 198, 524, 210, 26, body)
    c.rounded_rect(96, 242, 98, 174, 24, (24, 24, 27, 255))
    c.polygon([(248, 198), (288, 118), (432, 118), (478, 198)], body)
    c.rounded_rect(280, 138, 160, 52, 24, (31, 41, 55, 255))
    c.rounded_rect(126, 164, 102, 48, 22, body_light)
    c.circle(184, 162, 24, body_light)
    c.circle(524, 186, 18, (124, 58, 237, 255))
    c.circle(524, 186, 8, (250, 245, 255, 255))
    c.rounded_rect(568, 266, 36, 82, 18, (31, 41, 55, 255))
    for x in range(128, 240, 22):
        for y in range(218, 380, 22):
            c.circle(x, y, 3, (82, 82, 91, 255))

    c.circle(360, 296, 136, (63, 63, 70, 255))
    c.circle(360, 296, 116, (9, 9, 11, 255))
    c.circle(360, 296, 94, (82, 82, 91, 255))
    c.circle(360, 296, 78, (15, 23, 42, 255))
    c.circle(360, 296, 58, (88, 28, 135, 255))
    c.circle(360, 296, 42, (37, 99, 235, 255))
    c.circle(360, 296, 24, (17, 24, 39, 255))
    c.circle(336, 270, 28, (255, 255, 255, 90))
    c.circle(388, 320, 18, (255, 255, 255, 72))
    c.circle(352, 302, 8, (255, 255, 255, 155))
    for angle in range(0, 360, 30):
        x1 = 360 + math.cos(math.radians(angle)) * 103
        y1 = 296 + math.sin(math.radians(angle)) * 103
        x2 = 360 + math.cos(math.radians(angle + 8)) * 115
        y2 = 296 + math.sin(math.radians(angle + 8)) * 115
        c.line(x1, y1, x2, y2, (161, 161, 170, 255), 3)
    return c


def tablet():
    c = Canvas()
    draw_phone_front(c, 250, 44, 220, 420, 32)
    c.rounded_rect(248, 64, 224, 380, 30, (15, 23, 42, 28))
    c.rounded_rect(386, 392, 70, 22, 8, (2, 6, 23, 132))
    c.rounded_rect(382, 420, 74, 24, 8, (2, 6, 23, 132))
    return c


ASSETS = {
    "phone.png": phone,
    "laptop.png": laptop,
    "headphones.png": headphones,
    "watch.png": watch,
    "shoes.png": shoes,
    "backpack.png": backpack,
    "speaker.png": speaker,
    "mixer.png": mixer,
    "camera.png": camera,
    "tablet.png": tablet,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, maker in ASSETS.items():
        maker().save(OUT / filename)
    print(f"Generated {len(ASSETS)} professional product images in {OUT}")


if __name__ == "__main__":
    main()
