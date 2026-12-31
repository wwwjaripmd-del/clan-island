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

    def gradient(self, y1, y2, top, bottom):
        for y in range(max(0, y1), min(self.height, y2)):
            ratio = (y - y1) / max(1, y2 - y1 - 1)
            color = tuple(round(top[i] + (bottom[i] - top[i]) * ratio) for i in range(4))
            self.rect(0, y, self.width, y + 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        top, bottom = max(0, cy - ry), min(self.height, cy + ry + 1)
        left, right = max(0, cx - rx), min(self.width, cx + rx + 1)
        for y in range(top, bottom):
            for x in range(left, right):
                if ((x - cx) ** 2) / (rx * rx) + ((y - cy) ** 2) / (ry * ry) <= 1:
                    self.point(x, y, color)

    def line(self, x1, y1, x2, y2, color, width=1):
        steps = max(abs(x2 - x1), abs(y2 - y1), 1)
        for step in range(steps + 1):
            x = round(x1 + (x2 - x1) * step / steps)
            y = round(y1 + (y2 - y1) * step / steps)
            self.ellipse(x, y, width // 2, width // 2, color)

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
    elif name == "rooftop":
        image.gradient(0, 360, rgba("#6D7FB5"), rgba("#F3A478"))
        image.ellipse(514, 98, 42, 42, rgba("#FFE2A3"))
        image.polygon([(0, 246), (640, 246), (640, 360), (0, 360)], rgba("#303854"))
        image.rect(52, 141, 207, 259, rgba("#46506B"))
        for x in range(70, 190, 32):
            image.rect(x, 164, x + 18, 188, rgba("#A9C6DE"))
        image.rect(0, 268, 640, 281, rgba("#B8C0D2"))
        image.rect(0, 281, 640, 295, rgba("#65718B"))
        image.line(0, 258, 640, 258, rgba("#DBDCE4"), 4)
        for x in range(42, 640, 72):
            image.line(x, 258, x, 280, rgba("#DBDCE4"), 3)
    elif name == "sakura":
        image.gradient(0, 360, rgba("#F3AFC1"), rgba("#FFE3C4"))
        image.rect(0, 275, 640, 360, rgba("#D9A6A0"))
        image.polygon([(0, 360), (190, 278), (370, 278), (640, 360)], rgba("#E8C3B5"))
        image.polygon([(70, 312), (160, 155), (176, 161), (106, 325)], rgba("#533D48"))
        image.polygon([(155, 190), (250, 118), (262, 130), (177, 215)], rgba("#533D48"))
        image.polygon([(188, 165), (285, 178), (285, 192), (179, 185)], rgba("#533D48"))
        for x, y, r in ((135, 151, 34), (215, 121, 34), (282, 151, 31),
                        (180, 95, 29), (310, 111, 28), (115, 111, 24)):
            image.ellipse(x, y, r, r, rgba("#F8C7D4"))
        for x, y in ((361, 220), (429, 281), (514, 186), (567, 242), (342, 78)):
            image.ellipse(x, y, 4, 7, rgba("#FFF0E8"))
    elif name == "station":
        image.gradient(0, 360, rgba("#8AB8D0"), rgba("#E5C5A2"))
        image.rect(0, 132, 640, 275, rgba("#E7E1D2"))
        image.rect(0, 132, 640, 158, rgba("#506279"))
        image.rect(44, 177, 596, 247, rgba("#B8C7CA"))
        image.rect(65, 188, 571, 232, rgba("#546B7A"))
        for x in range(80, 560, 95):
            image.rect(x, 193, x + 62, 224, rgba("#B3D9E5"))
        image.rect(0, 248, 640, 267, rgba("#E6B95E"))
        image.rect(0, 277, 640, 288, rgba("#454B59"))
        image.line(0, 318, 640, 318, rgba("#C6CBD3"), 5)
        image.line(0, 344, 640, 344, rgba("#C6CBD3"), 5)
        for x in range(30, 640, 58):
            image.rect(x, 308, x + 8, 354, rgba("#6A5660"))
        image.rect(496, 40, 590, 92, rgba("#E8E1D2"))
        image.ellipse(543, 66, 20, 20, rgba("#53617B"))
        image.ellipse(543, 66, 15, 15, rgba("#FFF3D6"))
        image.line(543, 66, 543, 56, rgba("#53617B"), 2)
        image.line(543, 66, 551, 70, rgba("#53617B"), 2)
    elif name == "festival":
        image.gradient(0, 360, rgba("#20284D"), rgba("#7B3D66"))
        image.rect(0, 266, 640, 360, rgba("#372B49"))
        for x, y, r, color in ((77, 67, 25, "#FFD66B"), (247, 96, 20, "#FF8D89"),
                                (443, 57, 28, "#B8D9FF"), (560, 126, 16, "#FFCF78")):
            image.ellipse(x, y, r, r, rgba(color))
            image.ellipse(x, y, max(2, r // 3), max(2, r // 3), rgba("#FFF6D6"))
        for x in (74, 205, 368, 520):
            image.rect(x, 158, x + 8, 274, rgba("#4A3446"))
            image.ellipse(x + 4, 183, 20, 29, rgba("#FFB86B"))
            image.ellipse(x + 4, 183, 13, 21, rgba("#FFE4A1"))
        image.rect(18, 236, 177, 305, rgba("#754652"))
        image.rect(197, 250, 363, 310, rgba("#48515C"))
        image.rect(389, 226, 610, 309, rgba("#693D54"))
        for x in (40, 220, 414, 510):
            image.rect(x, 257, x + 36, 275, rgba("#FFD888"))
    elif name == "shrine":
        image.gradient(0, 360, rgba("#8BB4A7"), rgba("#DCE1BB"))
        image.rect(0, 252, 640, 360, rgba("#B99465"))
        image.polygon([(0, 257), (150, 212), (302, 251), (470, 208), (640, 250), (640, 300), (0, 300)], rgba("#335B49"))
        image.rect(116, 121, 151, 288, rgba("#B64046"))
        image.rect(489, 121, 524, 288, rgba("#B64046"))
        image.rect(96, 114, 544, 139, rgba("#B64046"))
        image.polygon([(73, 113), (116, 91), (524, 91), (567, 113)], rgba("#382E3C"))
        image.rect(135, 151, 505, 163, rgba("#E9C36F"))
        image.rect(250, 150, 390, 168, rgba("#6C323D"))
        image.polygon([(258, 168), (382, 168), (418, 282), (222, 282)], rgba("#D1AE75"))
        for x in (28, 72, 560, 610):
            image.ellipse(x, 210, 45, 70, rgba("#4E8158"))
    elif name == "seaside":
        image.gradient(0, 188, rgba("#86C9E3"), rgba("#D7EFF0"))
        image.ellipse(505, 77, 39, 39, rgba("#FFE4A0"))
        image.ellipse(154, 87, 30, 14, rgba("#F2FBF8"))
        image.ellipse(181, 87, 21, 17, rgba("#F2FBF8"))
        image.rect(0, 185, 640, 304, rgba("#3D9DC0"))
        for y, color in ((203, "#72C3D0"), (238, "#58B5C9"), (275, "#55A9C1")):
            image.line(0, y, 640, y + 2, rgba(color), 4)
        image.polygon([(0, 303), (120, 281), (260, 302), (408, 275), (640, 300), (640, 360), (0, 360)], rgba("#F2D39B"))
        image.polygon([(0, 185), (105, 164), (196, 187), (196, 200), (104, 182), (0, 202)], rgba("#E3F7EF"))
        image.rect(34, 302, 48, 350, rgba("#614B3B"))
        image.polygon([(40, 270), (6, 310), (74, 310)], rgba("#4E8B64"))
        image.polygon([(40, 246), (14, 281), (67, 281)], rgba("#5DA977"))
    elif name == "mountain":
        image.gradient(0, 360, rgba("#92B8DE"), rgba("#E8D7C8"))
        image.ellipse(510, 75, 35, 35, rgba("#FFF0C9"))
        image.polygon([(0, 284), (148, 88), (287, 284)], rgba("#607A93"))
        image.polygon([(91, 166), (148, 88), (204, 169), (174, 151), (149, 179), (126, 150)], rgba("#F4F3E9"))
        image.polygon([(180, 305), (380, 72), (575, 305)], rgba("#71869C"))
        image.polygon([(318, 144), (380, 72), (446, 151), (410, 132), (382, 164), (354, 132)], rgba("#F4F3E9"))
        image.polygon([(0, 292), (214, 235), (425, 286), (640, 226), (640, 360), (0, 360)], rgba("#527867"))
        image.rect(0, 327, 640, 360, rgba("#354F4A"))
        for x in (56, 106, 565, 608):
            image.rect(x - 5, 272, x + 5, 329, rgba("#534B45"))
            image.polygon([(x, 218), (x - 26, 282), (x + 26, 282)], rgba("#39705B"))
    elif name == "bedroom":
        image.gradient(0, 360, rgba("#6279A8"), rgba("#DFB4A3"))
        image.rect(48, 52, 282, 205, rgba("#D9D5D0"))
        image.rect(62, 65, 268, 192, rgba("#7EB4CC"))
        image.rect(161, 65, 169, 192, rgba("#E9E0D3"))
        image.rect(62, 126, 268, 134, rgba("#E9E0D3"))
        image.ellipse(215, 91, 19, 19, rgba("#FFE5B0"))
        image.rect(0, 276, 640, 360, rgba("#594D61"))
        image.rect(305, 197, 598, 276, rgba("#C99E91"))
        image.rect(289, 185, 610, 207, rgba("#E8CEC1"))
        image.rect(340, 171, 445, 207, rgba("#F0E4D9"))
        image.rect(462, 164, 479, 270, rgba("#735E59"))
        image.ellipse(469, 151, 22, 18, rgba("#FFD899"))
        image.rect(70, 230, 238, 251, rgba("#927F77"))
        image.rect(87, 213, 122, 230, rgba("#E5B765"))
    elif name == "city":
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
        raise ValueError(f"unknown background style: {name}")
    return image


def character(name):
    image = Image(180, 220)
    palettes = {
        "student": ("#304A7D", "#F4D6BA", "#382A3E", "#F3F0E7", "#D65E68"),
        "forest": ("#26775E", "#EFC9A5", "#56372F", "#D5B678", "#5E4430"),
        "night": ("#55519A", "#F0D3C3", "#292642", "#B9B8FF", "#E2DAFF"),
        "city": ("#B94E63", "#F3CFB5", "#3A293B", "#E8E2DF", "#FF9D9D"),
        "rooftop": ("#526A79", "#F4D7BB", "#633D37", "#F2E9D4", "#E3B66F"),
        "sakura": ("#B85F7D", "#F4D8C8", "#754A43", "#FFF0E5", "#E79AB1"),
        "station": ("#465A76", "#EECDB4", "#312D3B", "#D6E4E8", "#D87D76"),
        "festival": ("#7C4778", "#F4D7C3", "#38263A", "#F4B8C2", "#F4D06F"),
        "shrine": ("#9C3F4C", "#F2D3BB", "#3E2A35", "#F5E9D6", "#D8B66A"),
        "seaside": ("#397B9A", "#F5DCC6", "#745247", "#F2F1E5", "#F0A575"),
        "mountain": ("#426A69", "#EFCDB4", "#493B39", "#E0E5D7", "#D38367"),
        "dreamer": ("#61548E", "#F0D5C7", "#44334A", "#DBD8F2", "#A9C5E5"),
    }
    coat, skin, hair, shirt, detail = map(rgba, palettes[name])
    image.polygon([(18, 220), (22, 166), (45, 142), (90, 138), (135, 142),
                   (158, 166), (162, 220)], coat)
    image.ellipse(90, 102, 35, 44, skin)
    image.polygon([(53, 88), (49, 42), (69, 17), (111, 14), (137, 40),
                   (132, 90), (119, 68), (105, 78), (91, 52), (73, 78), (60, 72)], hair)
    eye = rgba("#382A3E")
    image.ellipse(76, 101, 9, 8, rgba("#FFF9F2"))
    image.ellipse(104, 101, 9, 8, rgba("#FFF9F2"))
    image.ellipse(77, 102, 4, 6, eye)
    image.ellipse(103, 102, 4, 6, eye)
    image.ellipse(78, 100, 2, 2, rgba("#FFFFFF"))
    image.ellipse(104, 100, 2, 2, rgba("#FFFFFF"))
    image.rect(68, 88, 83, 91, hair)
    image.rect(97, 88, 112, 91, hair)
    image.ellipse(67, 115, 5, 2, rgba("#E89A9B"))
    image.ellipse(113, 115, 5, 2, rgba("#E89A9B"))
    image.rect(88, 123, 94, 125, rgba("#B56E70"))
    image.polygon([(73, 146), (90, 169), (107, 146), (132, 160), (115, 220),
                   (65, 220), (48, 160)], shirt)
    image.polygon([(86, 169), (94, 169), (103, 211), (77, 211)], detail)
    if name in ("festival", "shrine"):
        image.polygon([(49, 157), (72, 147), (90, 169), (108, 147), (131, 157),
                       (160, 191), (140, 212), (124, 197), (119, 220),
                       (61, 220), (56, 197), (40, 212), (20, 191)], coat)
        image.polygon([(83, 164), (97, 164), (104, 213), (76, 213)], detail)
        image.ellipse(126, 54, 9, 9, rgba("#F7C8D1"))
        image.ellipse(133, 49, 7, 7, rgba("#FFE7A3"))
    if name in ("sakura", "student"):
        image.polygon([(53, 48), (62, 20), (86, 8), (117, 18), (137, 42),
                       (128, 51), (112, 34), (92, 47), (74, 32)], hair)
        image.polygon([(56, 57), (42, 125), (56, 145), (70, 75)], hair)
    if name == "forest":
        image.rect(38, 167, 47, 205, coat)
        image.rect(132, 167, 141, 205, coat)
    if name in ("city", "station", "rooftop"):
        image.polygon([(65, 153), (90, 169), (78, 188), (54, 166)], detail)
        image.polygon([(115, 153), (90, 169), (102, 188), (126, 166)], detail)
    if name == "mountain":
        image.polygon([(65, 157), (90, 174), (115, 157), (128, 183), (110, 195),
                       (123, 220), (57, 220), (70, 195), (52, 183)], detail)
    return image


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    characters = {
        "school": "student",
        "forest": "forest",
        "night": "night",
        "city": "city",
        "rooftop": "rooftop",
        "sakura": "sakura",
        "station": "station",
        "festival": "festival",
        "shrine": "shrine",
        "seaside": "seaside",
        "mountain": "mountain",
        "bedroom": "dreamer",
    }
    for name, character_name in characters.items():
        background(name).save(OUTPUT / f"background_{name}.png")
        character(character_name).save(OUTPUT / f"character_{character_name}.png")
    print(f"Wrote {len(characters) * 2} illustrations to {OUTPUT}")


if __name__ == "__main__":
    main()
