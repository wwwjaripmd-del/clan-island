#!/usr/bin/env python3
"""Generate the small, original PNG illustrations bundled by the Android app."""

import pathlib
import struct
import zlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "app/src/main/assets/visuals"


def rgba(color):
    color = color.lstrip("#")
    return tuple(int(color[index:index + 2], 16) for index in (0, 2, 4)) + (255,)


class Image:
    def __init__(self, width, height, color=(0, 0, 0, 0)):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def point(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            offset = (y * self.width + x) * 4
            self.pixels[offset:offset + 4] = bytes(color)

    def rect(self, x1, y1, x2, y2, color):
        for y in range(max(0, y1), min(self.height, y2)):
            start = (y * self.width + max(0, x1)) * 4
            end = (y * self.width + min(self.width, x2)) * 4
            if start < end:
                self.pixels[start:end] = bytes(color) * ((end - start) // 4)

    def ellipse(self, cx, cy, rx, ry, color):
        top, bottom = max(0, cy - ry), min(self.height, cy + ry + 1)
        left, right = max(0, cx - rx), min(self.width, cx + rx + 1)
        for y in range(top, bottom):
            for x in range(left, right):
                if ((x - cx) ** 2) / (rx * rx) + ((y - cy) ** 2) / (ry * ry) <= 1:
                    self.point(x, y, color)

    def polygon(self, points, color):
        minimum_y = max(0, min(point[1] for point in points))
        maximum_y = min(self.height - 1, max(point[1] for point in points))
        for y in range(minimum_y, maximum_y + 1):
            crossings = []
            for index, (x1, y1) in enumerate(points):
                x2, y2 = points[(index + 1) % len(points)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    crossings.append(round(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
            crossings.sort()
            for index in range(0, len(crossings) - 1, 2):
                self.rect(crossings[index], y, crossings[index + 1] + 1, y + 1, color)

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = b"".join(
            b"\x00" + self.pixels[y * self.width * 4:(y + 1) * self.width * 4]
            for y in range(self.height)
        )

        def chunk(name, data):
            body = name + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">2I5B", self.width, self.height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b"")
        )
        path.write_bytes(png)


def background(name):
    image = Image(640, 360)
    if name == "school":
        image.rect(0, 0, 640, 220, rgba("#182A4A"))
        image.rect(0, 220, 640, 360, rgba("#314B73"))
        image.polygon([(0, 286), (640, 268), (640, 360), (0, 360)], rgba("#E8B964"))
        image.rect(48, 126, 244, 263, rgba("#6B7890"))
        image.polygon([(60, 126), (146, 66), (232, 126)], rgba("#D8D6C8"))
        for x in (82, 172):
            image.rect(x, 146, x + 38, 184, rgba("#9EC8E8"))
        image.rect(126, 202, 168, 263, rgba("#41516B"))
        image.ellipse(532, 68, 28, 28, rgba("#FFC66D"))
        image.ellipse(335, 65, 24, 12, rgba("#C4DCEE"))
        image.ellipse(355, 65, 17, 15, rgba("#C4DCEE"))
    elif name == "forest":
        image.rect(0, 0, 640, 230, rgba("#123B39"))
        image.rect(0, 230, 640, 360, rgba("#27685A"))
        image.polygon([(0, 286), (150, 247), (300, 290), (478, 247), (640, 285), (640, 360), (0, 360)], rgba("#174C42"))
        for x, top, size in ((24, 32, 90), (112, 80, 68), (565, 36, 90), (620, 86, 66)):
            image.rect(x - 9, top + size, x + 9, 325, rgba("#092D2B"))
            image.polygon([(x, top), (x - size // 2, top + size), (x + size // 2, top + size)], rgba("#6BB77C"))
        image.polygon([(0, 325), (150, 299), (305, 324), (470, 302), (640, 321), (640, 360), (0, 360)], rgba("#78D5BA"))
        image.ellipse(362, 311, 54, 4, rgba("#A9E6B0"))
    elif name == "night":
        image.rect(0, 0, 640, 360, rgba("#211D43"))
        image.rect(0, 240, 640, 360, rgba("#34305F"))
        image.ellipse(520, 80, 39, 39, rgba("#B9B8FF"))
        image.ellipse(542, 65, 36, 36, rgba("#211D43"))
        for x, y, r in ((78, 66, 3), (182, 120, 2), (285, 54, 3), (390, 142, 2), (565, 171, 3), (130, 186, 2), (436, 50, 2)):
            image.ellipse(x, y, r, r, rgba("#FFFFFF"))
        image.polygon([(0, 284), (98, 212), (175, 264), (257, 166), (356, 284), (420, 219), (502, 275), (563, 186), (640, 240), (640, 360), (0, 360)], rgba("#15152D"))
        image.rect(0, 335, 640, 360, rgba("#FFC66D"))
    else:
        image.rect(0, 0, 640, 220, rgba("#3A233E"))
        image.rect(0, 220, 640, 330, rgba("#92566E"))
        buildings = ((0, 117, 92, 307), (98, 72, 219, 307), (228, 145, 321, 307),
                     (330, 96, 440, 307), (450, 55, 549, 307), (560, 130, 640, 307))
        for x1, y1, x2, y2 in buildings:
            image.rect(x1, y1, x2, y2, rgba("#282941"))
            for x in range(x1 + 18, x2 - 8, 40):
                for y in range(y1 + 24, y2 - 20, 44):
                    image.rect(x, y, x + 14, y + 19, rgba("#FFCF82"))
        image.rect(0, 307, 640, 360, rgba("#282941"))
        image.rect(0, 329, 640, 334, rgba("#FF9D9D"))
    return image


def character(name):
    image = Image(180, 220)
    palettes = {
        "student": ("#304A7D", "#F4D6BA", "#382A3E", "#F3F0E7", "#D65E68"),
        "forest": ("#26775E", "#EFC9A5", "#56372F", "#D5B678", "#5E4430"),
        "night": ("#55519A", "#F0D3C3", "#292642", "#B9B8FF", "#E2DAFF"),
        "city": ("#B94E63", "#F3CFB5", "#3A293B", "#E8E2DF", "#FF9D9D"),
    }
    coat, skin, hair, shirt, detail = map(rgba, palettes[name])
    image.polygon([(18, 220), (22, 166), (45, 142), (90, 138), (135, 142),
                   (158, 166), (162, 220)], coat)
    image.ellipse(90, 102, 35, 44, skin)
    image.polygon([(53, 88), (49, 42), (69, 17), (111, 14), (137, 40),
                   (132, 90), (119, 68), (105, 78), (91, 52), (73, 78), (60, 72)], hair)
    image.rect(69, 94, 81, 99, rgba("#382A3E"))
    image.rect(99, 94, 111, 99, rgba("#382A3E"))
    image.polygon([(73, 146), (90, 169), (107, 146), (132, 160), (115, 220),
                   (65, 220), (48, 160)], shirt)
    image.polygon([(86, 169), (94, 169), (103, 211), (77, 211)], detail)
    if name == "forest":
        image.rect(38, 167, 47, 205, coat)
        image.rect(132, 167, 141, 205, coat)
    if name == "city":
        image.polygon([(65, 153), (90, 169), (78, 188), (54, 166)], detail)
        image.polygon([(115, 153), (90, 169), (102, 188), (126, 166)], detail)
    return image


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    characters = {"school": "student", "forest": "forest", "night": "night", "city": "city"}
    for name, character_name in characters.items():
        background(name).save(OUTPUT / f"background_{name}.png")
        character(character_name).save(OUTPUT / f"character_{character_name}.png")
    print(f"Wrote 8 illustrations to {OUTPUT}")


if __name__ == "__main__":
    main()
