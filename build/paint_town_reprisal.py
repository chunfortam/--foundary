"""Paint the Keeper's three reprisal backgrounds over the Fencewall town art."""
from math import hypot
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from town_labels import FIXED, label

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
STAGES = {
    'the-gates-fall': 'The gates fall',
    'the-reprisal': 'The reprisal',
    'the-mourning-streets': 'The mourning streets',
}

# Positions follow the open streets, yards and shopfronts in town_base.webp.
PATROLS = [(752, 173, 1), (775, 289, -1), (752, 408, 1), (555, 424, -1),
           (320, 416, 1), (1014, 420, -1), (1336, 428, -1), (1367, 533, -1),
           (1203, 666, 1), (766, 620, -1), (600, 665, 1), (229, 657, 1),
           (752, 755, 1), (791, 821, -1), (1062, 808, 1), (924, 210, -1)]
YARDS = [(849, 261, -1), (869, 262, -1), (1398, 621, 1), (1419, 626, 1)]
GUTTERS = [
    [(755, 171), (766, 239), (749, 305), (759, 364), (757, 413)],
    [(520, 406), (571, 414), (626, 420), (695, 413), (725, 428)],
    [(810, 424), (861, 426), (933, 415), (1002, 420), (1051, 419)],
    [(1274, 417), (1313, 414), (1354, 421), (1353, 462), (1364, 494)],
    [(774, 452), (765, 505), (748, 537), (754, 583), (750, 635)],
    [(99, 650), (146, 645), (210, 652), (251, 640), (295, 654)],
    [(476, 653), (514, 660), (578, 651), (631, 660), (693, 655)],
    [(832, 652), (886, 651), (932, 659), (990, 646), (1046, 651)],
    [(1180, 647), (1225, 654), (1283, 664), (1359, 652), (1417, 659)],
    [(749, 638), (739, 645), (757, 652)],
    [(753, 745), (771, 774), (765, 815), (778, 849)],
    [(1008, 805), (1053, 814), (1106, 811), (1141, 827), (1172, 847)],
    [(257, 406), (202, 409), (151, 414), (106, 404)],
]
DOORS = [(524, 385), (692, 376), (994, 389), (1211, 395), (1410, 389),
         (305, 616), (530, 619), (648, 626), (835, 619), (1007, 622), (1309, 630)]
WRECKS = [(725, 393), (586, 419), (1033, 416), (1351, 457), (763, 515),
          (168, 652), (273, 655), (507, 656), (670, 655), (863, 653),
          (1005, 647), (1262, 654), (1430, 650), (791, 798), (1097, 821)]
MOURNING = DOORS + [(144, 389), (271, 389), (419, 388), (904, 396),
                    (103, 624), (206, 623), (358, 619), (444, 621), (580, 625),
                    (893, 620), (1141, 625), (1380, 635), (1447, 638),
                    (945, 817), (1060, 809), (1200, 807), (1298, 801), (1416, 816)]


def restore_back_street(base):
    # The original illustration already has one burned roof; restore this block for these views.
    block = base.crop((1000, 214, 1124, 322))
    mask = Image.new('L', block.size)
    ImageDraw.Draw(mask).polygon([(11, 34), (39, 10), (86, 8), (114, 32),
                                  (112, 92), (88, 101), (26, 99), (9, 77)], fill=255)
    base.paste(block, (1098, 214), mask.filter(ImageFilter.GaussianBlur(5)))


class Brush:
    def __init__(self, size):
        self.layer = Image.new('RGBA', tuple(n * 2 for n in size))
        self.draw = ImageDraw.Draw(self.layer)

    def polygon(self, points, color):
        self.draw.polygon([(2 * x, 2 * y) for x, y in points], fill=color)

    def line(self, points, color, width=1):
        self.draw.line([(2 * x, 2 * y) for x, y in points], fill=color, width=max(1, round(width * 2)))

    def oval(self, x, y, rx, ry, color, outline=None):
        self.draw.ellipse((2 * (x - rx), 2 * (y - ry), 2 * (x + rx), 2 * (y + ry)),
                          fill=color, outline=outline, width=2)

    def composite(self, art):
        art.alpha_composite(self.layer.resize(art.size, Image.Resampling.LANCZOS))


def wash_streets(art, intensity, dried):
    rng = Random(1128)
    brush = Brush(art.size)
    for path in GUTTERS[:4] if intensity == 1 else GUTTERS:
        for (x1, y1), (x2, y2) in zip(path, path[1:]):
            length = hypot(x2 - x1, y2 - y1)
            taper = 0.58 if y2 >= 840 else 1
            for _ in range(max(1, int(length / 18))):
                t = rng.random()
                cx, cy = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
                width = rng.uniform(1.8, 5.1) * intensity * taper
                for _ in range(rng.randrange(8, 17)):
                    x = cx + rng.gauss(0, width)
                    y = cy + rng.gauss(0, width * 0.53)
                    rx, ry = rng.uniform(0.8, width), rng.uniform(0.6, width * 0.65)
                    a = rng.randrange(68, 157)
                    color = (83, 49, 45, a) if dried else (119, 33, 41, a)
                    brush.oval(x, y, rx, ry, color)
    for x, y in DOORS[:4] if intensity == 1 else DOORS:
        for _ in range(22):
            brush.oval(x + rng.gauss(0, 6), y + rng.gauss(2.5, 2.4),
                       rng.uniform(0.7, 3.7), rng.uniform(0.5, 1.6),
                       (92, 48, 45, rng.randrange(65, 165)) if dried else (126, 33, 40, rng.randrange(85, 185)))
    brush.composite(art)


def horse(brush, x, y, facing, coat, mounted):
    def points(coords):
        return [(x + facing * u, y + v) for u, v in coords]

    ink = (52, 43, 41, 242)
    brush.oval(x, y, 12, 3, (42, 37, 37, 87))
    for ox, oy, toe in [(-8, -6, -11), (-5, -7, -3), (5, -7, 3), (8, -8, 11)]:
        brush.line(points([(ox, oy), (ox, -3), (toe, 0)]), ink, 1.35)
    brush.line(points([(-10, -9), (-14, -7), (-14, -4)]), ink, 1.7)
    brush.polygon(points([(-11, -11), (-7, -14), (4, -13), (8, -18), (11, -19),
                           (12, -16), (15, -14), (14, -12), (10, -13), (7, -7),
                           (1, -6), (-8, -7), (-11, -8)]), ink)
    brush.polygon(points([(-9, -11), (-6, -13), (4, -12), (8, -16), (10, -18),
                           (12, -15), (7, -9), (-6, -8)]), coat)
    brush.line(points([(9, -18), (9, -21)]), ink)
    brush.polygon(points([(-5, -14), (3, -14), (3, -8), (-4, -8)]), (113, 78, 58, 238))
    if mounted:
        brush.line(points([(0, -17), (0, -12), (3, -8)]), ink, 2.4)
        brush.line(points([(2, -21), (7, -17), (11, -16)]), ink)
        brush.polygon(points([(-4, -16), (-3, -23), (0, -25), (3, -22), (3, -16)]),
                      (76, 80, 73, 255))
        brush.oval(x, y - 25, 2.9, 2.9, ink)
        brush.line(points([(-4, -13), (7, -37)]), (72, 61, 53, 230), 0.85)
        brush.polygon(points([(6, -35), (8, -40), (8, -35)]), ink)


def foot_soldier(brush, x, y, facing, banner=False):
    shadow, ink = (48, 41, 40, 112), (56, 48, 45, 248)
    brush.oval(x, y, 4.1, 1.5, shadow)
    for dx in (-2, 2):
        brush.line([(x + dx, y - 6), (x + dx * 1.25 + facing, y)], ink, 1.35)
    brush.polygon([(x - 4, y - 4), (x - 3, y - 13), (x + 3, y - 13),
                   (x + 4, y - 4), (x, y - 6)], (82, 84, 74, 255))
    brush.line([(x - 2, y - 9), (x + 2, y - 9)], (145, 118, 89, 235))
    brush.oval(x, y - 14, 2.3, 2.6, ink)
    tip = y - (27 if banner else 20)
    brush.line([(x + facing * 6, tip), (x + facing * 5, y - 1)], ink, 1)
    if banner:
        brush.polygon([(x + facing * 6, tip), (x + facing * 16, tip + 3),
                       (x + facing * 13, tip + 7), (x + facing * 6, tip + 6)], (105, 43, 39, 248))


def occupation(brush, stage):
    coats = [(112, 86, 68, 245), (93, 83, 78, 250), (153, 134, 108, 245)]
    routes = ([0, 1, 2, 3, 5, 9, 12, 15], range(len(PATROLS)), [0, 12])[stage]
    for i in routes:
        x, y, facing = PATROLS[i]
        horse(brush, x - facing * 20, y - 7, facing, coats[i % len(coats)], True)
        if stage == 1 or (stage == 0 and i in (0, 2, 12)):
            horse(brush, x - facing * 43, y - 6, facing, coats[(i + 1) % len(coats)], True)
        foot_soldier(brush, x, y, facing, i in (0, 2, 9, 12))
        foot_soldier(brush, x + facing * 10, y - 2, facing)
        if stage == 1:
            foot_soldier(brush, x + facing * 20, y + 2, facing)
    if stage < 2:
        for i, (x, y, facing) in enumerate(YARDS):
            horse(brush, x, y, facing, coats[i % len(coats)], False)
            brush.line([(x + facing * 13, y - 13), (x + facing * 16, y - 8),
                        (x + facing * 16, y - 2)], (113, 89, 65, 225), 0.85)


def flight(brush, stage):
    rng = Random(527)
    wood, edge, timber = (105, 78, 57, 226), (61, 49, 44, 237), (180, 150, 112, 232)
    for x, y in DOORS[:5] if stage == 0 else DOORS:
        brush.polygon([(x - 5, y), (x - 5, y - 12), (x + 4, y - 13), (x + 4, y)], edge)
        brush.polygon([(x + 1, y), (x + 9, y + 5), (x + 10, y - 6), (x + 2, y - 11)], wood)
        brush.line([(x + 4, y - 9), (x + 3, y - 4), (x + 6, y - 1), (x + 4, y + 3)], timber)
    for i, (x, y) in enumerate(WRECKS[:4] if stage == 0 else WRECKS):
        brush.oval(x, y + 3, 11, 5, (65, 55, 51, 91))
        if i % 3 == 0:
            brush.polygon([(x - 10, y - 3), (x + 2, y - 7), (x + 10, y - 3),
                           (x + 3, y + 3), (x - 8, y + 3)], wood)
            brush.line([(x - 9, y + 2), (x + 4, y - 3), (x + 18, y + 3)], edge, 1.1)
            brush.oval(x + 4, y + 3, 4, 3, None, edge)
            brush.line([(x + 1, y + 1), (x + 7, y + 5)], edge)
            brush.line([(x + 2, y + 5), (x + 6, y + 1)], edge)
        else:
            brush.polygon([(x - 10, y - 5), (x - 3, y - 7), (x + 8, y + 2),
                           (x + 3, y + 4), (x - 3, y + 2), (x - 8, y + 4)], (156, 137, 107, 238))
            brush.line([(x - 13, y + 4), (x + 7, y - 4), (x + 12, y + 4)], wood, 1.2)
            brush.line([(x - 5, y - 6), (x + 8, y + 4)], edge, 1)
        for j in range(6 if stage == 0 else 15):
            u, v = x + rng.gauss(0, 15), y + rng.gauss(2, 4)
            if j % 7 == 0:
                brush.oval(u, v, 2.4, 1.3, timber, wood)
                brush.line([(u - 1.5, v), (u + 1, v)], wood, 0.6)
            elif j % 7 == 1:
                brush.oval(u, v, 2.3, 1, edge)
                brush.oval(u + 3, v - 2, 2, 0.9, edge)
            elif j % 7 == 2:
                brush.polygon([(u - 3, v), (u - 1.5, v - 3), (u + 1, v - 2),
                               (u + 3, v + 1), (u, v + 2)], (169, 155, 132, 243))
            else:
                brush.line([(u, v), (u + rng.uniform(-4, 4), v + 1.6)],
                           rng.choice([wood, edge, timber, (113, 103, 94, 242)]))


def mourn(brush, stage):
    rng = Random(690)
    cloth = (244, 239, 225, 253)
    fold = (166, 159, 149, 201)
    doors = MOURNING if stage == 2 else []
    for i, (x, y) in enumerate(doors):
        h = rng.uniform(8, 14)
        brush.line([(x - 8, y - h - 1), (x + 9, y - h)], (116, 103, 86, 229))
        brush.polygon([(x - 6, y - h), (x - 1, y - h + 1), (x - 3, y + 2), (x - 7, y)],
                      cloth)
        brush.polygon([(x + 2, y - h + 1), (x + 7, y - h), (x + 8, y + 1), (x + 3, y + 3)],
                      cloth)
        brush.line([(x - 3, y - h + 2), (x - 5, y)], fold)
        if i % 2 == 0:
            brush.line([(x + 12, y - h - 7), (x + 12, y - h + 4)], fold)
            brush.oval(x + 12, y - h + 3, 3.6, 4.5, cloth, fold)
            brush.line([(x + 11, y - h), (x + 11, y - h + 6)], fold, 0.7)
    if stage == 2:
        for x, y in [(733, 470), (756, 468), (780, 467), (805, 470)]:
            brush.polygon([(x - 5, y), (x + 5, y + 0.3), (x + 3, y + 8),
                           (x - 2, y + 6), (x - 4, y + 8)], cloth)
        brush.line([(721, 467), (749, 470), (779, 468), (815, 470)], fold)
        for x, y in [(709, 443), (814, 446), (739, 499), (784, 512), (1270, 663), (560, 663)]:
            brush.line([(x, y + 3), (x, y - 25)], fold, 1.7)
            brush.polygon([(x, y - 25), (x + 10, y - 23), (x + 9, y - 8),
                           (x + 5, y - 12), (x + 1, y - 9)], cloth)
            brush.line([(x + 4, y - 22), (x + 4, y - 12)], fold)
            for _ in range(38):
                u = x + rng.gauss(0, 19)
                v = y + rng.gauss(3, 7)
                brush.line([(u, v), (u + 2, v + rng.uniform(-1, 1))],
                           (232, 223, 201, rng.randrange(151, 231)))


def crows(brush, stage):
    rng = Random(596)
    ink = (43, 42, 45, 239)
    flocks = [(802, 389), (1120, 358), (395, 519), (1261, 550), (895, 779)]
    for x, y in flocks[:1] if stage == 0 else flocks:
        for _ in range(6 if stage == 1 else 4):
            u, v = x + rng.gauss(0, 27), y + rng.gauss(0, 17)
            s = rng.uniform(0.63, 1.16)
            brush.polygon([(u - 8 * s, v - 4 * s), (u - 4 * s, v - 2 * s), (u, v),
                           (u + 3 * s, v - 3 * s), (u + 8 * s, v - 6 * s),
                           (u + 5 * s, v - s), (u + s, v + s),
                           (u, v + 4 * s), (u - s, v + 2 * s), (u - 4 * s, v + s)], ink)
    if stage:
        for x, y in [(263, 552), (681, 548), (705, 548), (827, 540), (1130, 449), (1256, 467)]:
            brush.oval(x, y - 1.4, 2.6, 1.8, ink)
            brush.oval(x + 1.6, y - 3.1, 1.25, 1.15, ink)
            brush.line([(x - 1, y), (x - 3.7, y + 1)], ink)


def paint(base, stage):
    toned = ImageOps.colorize(ImageOps.grayscale(base), '#24252c', '#ccc9c1')
    art = Image.blend(base, toned, (0.62, 0.79, 0.93)[stage]).convert('RGBA')
    wash_streets(art, (1, 2, 1.55)[stage], dried=stage == 2)
    brush = Brush(art.size)
    flight(brush, stage)
    occupation(brush, stage)
    mourn(brush, stage)
    crows(brush, stage)
    brush.composite(art)
    for zh, en, cx, cy, size, red in FIXED:
        im = label(zh, en, size, red)
        art.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return art.convert('RGB')


if __name__ == '__main__':
    with Image.open(MAPS / 'town_base.webp') as original:
        base = original.convert('RGB')
    restore_back_street(base)
    for index, stage in enumerate(STAGES):
        path = MAPS / f'town_{stage}.webp'
        paint(base, index).save(path, quality=88)
        print(f'wrote {path.name} ({base.width}×{base.height})')
