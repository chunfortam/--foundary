import argparse
from math import hypot
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import wineshop_race as race

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
INK, PARCHMENT, RED = '#322924', '#f2dfb5', '#9b4034'


def paint(cjk):
    rng = Random(1268)
    art = Image.open(MAPS / 'town_base.webp').crop((60, 285, 635, 630)).resize((race.WIDTH, race.HEIGHT))
    art = ImageEnhance.Color(art.filter(ImageFilter.GaussianBlur(2))).enhance(.68)
    art = Image.blend(art, Image.new('RGB', art.size, '#cbac83'), .39)
    d = ImageDraw.Draw(art)

    yard = ((12, 692), (546, 546), (932, 576), (1586, 835), (1586, 948), (12, 948))
    d.polygon(yard, fill='#af9272', outline='#735b47', width=4)
    for _ in range(2800):
        x, y = rng.randint(20, 1578), rng.randint(551, 935)
        if art.getpixel((x, y)) != (175, 146, 114):
            continue
        w = rng.randint(4, 23)
        d.line((x, y, x + w, y - 2), fill=rng.choice(('#a88c70', '#ba9d7d', '#b5997b', '#9d826a')), width=rng.randint(1, 3))
    d.line(((16, 698), (545, 558), (934, 589), (1584, 844)), fill='#c6aa88', width=4)

    def building(x, eave, width, height, tile, plaster):
        rise, depth, skew = 78, 54, 71
        floor = eave + height
        d.polygon(((x - 28, floor), (x + width + 32, floor), (x + width + 82, floor - 46),
                   (x + width + 78, floor + 15), (x + 10, floor + 32)), fill='#695748')
        d.polygon(((x + width - 9, eave), (x + width + skew, eave - depth),
                   (x + width + skew, floor - depth), (x + width - 9, floor)), fill='#786450', outline=INK, width=3)
        d.rectangle((x + 8, eave - 8, x + width - 8, floor), fill=plaster, outline=INK, width=4)
        for px in range(x + 20, x + width - 40, 86):
            d.rectangle((px, eave + 4, px + 7, floor), fill='#79503b')
            d.rectangle((px + 19, eave + 26, px + 61, floor - 9), fill='#514238', outline='#c3a07b', width=4)
            for bar in range(px + 25, px + 59, 7):
                d.line((bar, eave + 29, bar, floor - 13), fill='#90765c', width=2)
            d.line((px + 21, eave + 44, px + 59, eave + 44), fill='#c3a07b', width=2)
        for row in range(floor - 22, floor, 7):
            d.line((x + 9, row, x + width - 9, row), fill='#635248', width=2)
        ridge = ((x + 83, eave - rise), (x + width + 28, eave - rise))
        back = ((x + 116, eave - depth - 7), (x + width + skew + 20, eave - depth - 12))
        front = ((x - 16, eave - 8), (x + width + 16, eave - 8))
        d.polygon((ridge[0], ridge[1], back[1], back[0]), fill='#696760', outline=INK, width=3)
        d.polygon((ridge[1], back[1], (x + width + 10, eave), front[1]), fill='#57534d', outline=INK, width=3)
        d.polygon((front[0], ridge[0], ridge[1], front[1], (x + width - 6, eave + 8), (x + 9, eave + 8)),
                  fill=tile, outline=INK, width=4)
        for i in range(width // 10 + 1):
            f = i / (width // 10)
            start = (int(ridge[0][0] * (1 - f) + ridge[1][0] * f), eave - rise + 3)
            end = (int(front[0][0] * (1 - f) + front[1][0] * f), eave + int(6 - 34 * abs(f - .5)**2))
            d.line((start, ((start[0] + end[0]) // 2 + 3, eave - 32), end), fill='#494640', width=3)
            d.line(((start[0] + 4, start[1]), ((start[0] + end[0]) // 2 + 6, eave - 32), (end[0] + 4, end[1] - 1)),
                   fill=rng.choice(('#aaa092', '#898075', '#797269')), width=2)
        for row in range(19, rise - 7, 13):
            f = row / rise
            d.line((int(ridge[0][0] * f + front[0][0] * (1 - f)), eave - row,
                    int(ridge[1][0] * f + front[1][0] * (1 - f)), eave - row), fill='#5f574e', width=1)
        d.line(((ridge[0][0] - 8, ridge[0][1] - 9), ridge[0], ridge[1], (ridge[1][0] + 8, ridge[1][1] - 11)), fill=INK, width=8)
        d.line((ridge[0][0], ridge[0][1] - 2, ridge[1][0], ridge[1][1] - 2), fill='#c2a583', width=3)
        d.line(((x - 19, eave - 11), (x + 11, eave + 7), (x + width - 11, eave + 7), (x + width + 18, eave - 12)), fill='#c2a382', width=4)

    def deck(x, y, width, depth):
        d.polygon(((x - 20, y), (x + width, y), (x + width + 47, y - depth), (x + 31, y - depth)), fill='#977254', outline=INK, width=3)
        d.polygon(((x - 20, y), (x + width, y), (x + width, y + 18), (x - 20, y + 18)), fill='#694939', outline=INK, width=3)
        d.polygon(((x + width, y), (x + width + 47, y - depth), (x + width + 47, y - depth + 18),
                   (x + width, y + 18)), fill='#5e4436', outline=INK, width=2)
        for n in range(x - 10, x + width, 15):
            d.line((n, y - 2, n + 49, y - depth + 2), fill='#654d39', width=2)
            d.line((n + 2, y - 4, n + 51, y - depth + 2), fill='#b08b65', width=1)

    building(1129, 309, 392, 127, '#777268', '#b5a28b')
    building(991, 403, 303, 115, '#82796f', '#ba9f81')
    building(853, 481, 313, 113, '#736e62', '#ac9075')
    building(454, 567, 294, 116, '#76695c', '#b19577')
    deck(333, 718, 243, 63)
    deck(1157, 300, 291, 57)

    for x in (485, 573, 724):
        d.line((x, 569, x, 586), fill=INK, width=2)
        d.rounded_rectangle((x - 9, 581, x + 9, 605), radius=7, fill='#a24e3a', outline='#633e31', width=2)
        d.line((x - 3, 585, x - 3, 600), fill='#d78d59', width=2)
        d.line((x, 605, x, 611), fill='#613c30', width=2)

    for x, y in ((399, 674), (460, 666), (510, 658), (361, 704), (423, 698), (486, 692)):
        d.ellipse((x - 28, y - 13, x + 35, y + 8), fill='#604936')
        d.ellipse((x - 26, y - 52, x + 26, y + 1), fill='#3f3933', outline=INK, width=3)
        d.arc((x - 20, y - 47, x + 20, y - 4), 96, 249, fill='#877b69', width=4)
        d.ellipse((x - 21, y - 56, x + 21, y - 38), fill='#b35742', outline='#723d33', width=2)
        d.polygon(((x - 22, y - 47), (x - 12, y - 34), (x + 2, y - 39), (x + 14, y - 32), (x + 22, y - 47)), fill=RED)
        d.arc((x - 20, y - 53, x + 20, y - 40), 180, 345, fill='#c7835a', width=2)

    d.line((635, 672, 653, 547), fill=INK, width=16)
    d.line((632, 671, 650, 546), fill='#926343', width=9)
    for y in range(577, 647, 14):
        x = 648 - (y - 546) // 7
        d.line((x - 3, y, x + 10, y + 2), fill='#cfad7c', width=3)
    d.line((1347, 290, 1347, 205), fill=INK, width=7)
    d.ellipse((1341, 198, 1353, 209), fill='#d2ab6c', outline=INK, width=2)
    d.polygon(((1348, 211), (1381, 215), (1424, 209), (1408, 225), (1426, 232),
               (1390, 241), (1348, 232)), fill=RED, outline=INK, width=2)
    d.line(((1352, 217), (1382, 220), (1413, 216)), fill='#cf8264', width=2)
    d.line((145, 787, 237, 741), fill='#e6c89d', width=7)
    for x, y in ((62, 735), (98, 722), (135, 711), (1181, 725), (1241, 749), (1311, 776), (1381, 802), (1455, 830), (1521, 856)):
        d.ellipse((x - 32, y - 9, x + 34, y + 14), fill='#92795c')
        for _ in range(14):
            ox, oy, size = rng.randint(-28, 17), rng.randint(-19, 5), rng.randint(9, 20)
            d.ellipse((x + ox, y + oy, x + ox + size, y + oy + size//2),
                      fill=rng.choice(('#7b7962', '#85846a', '#979378', '#6e715d')))

    noise = Image.effect_noise(art.size, 11).convert('RGB')
    art = Image.blend(art, Image.blend(art, noise, .19), .8)
    d = ImageDraw.Draw(art)
    d.rectangle((12, 12, 1587, 947), outline=INK, width=4)
    d.rectangle((20, 20, 1579, 939), outline='#dbbb85', width=2)
    d.rectangle((29, 35, 663, 162), fill='#d9b98f', outline=INK, width=2)
    d.rectangle((35, 41, 657, 156), outline='#efe0b8', width=1)
    d.text((52, 46), 'Wineshop Rooftop Race', fill=INK, font=ImageFont.truetype(SERIF, 42))
    d.text((55, 103), 'FRONT STREET 前街   /   LIGHTNESS CONTEST 轻功赛', fill='#594239', font=ImageFont.truetype(cjk, 20))
    return art


def mark_stop(art, stop, cjk):
    name, check, (x, y), (label_x, label_y), _ = race.STOPS[stop - 1]
    d = ImageDraw.Draw(art)
    if stop > 1:
        px, py = race.STOPS[stop - 2][2]
        length = hypot(x - px, y - py)
        dx, dy = (x - px) / length, (y - py) / length
        for start in range(22, int(length) - 24, 17):
            end = min(start + 10, length - 23)
            line = (px + dx * start, py + dy * start, px + dx * end, py + dy * end)
            d.line(line, fill=INK, width=7)
            d.line(line, fill=PARCHMENT, width=3)
    edge = label_y - 29 if label_y > y else label_y + 29
    d.line((x, y, label_x, edge), fill=INK, width=4)
    d.line((x, y, label_x, edge), fill=PARCHMENT, width=2)
    d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=RED, outline=PARCHMENT, width=3)
    d.text((x, y), str(stop), font=ImageFont.truetype(SERIF, 21), fill=PARCHMENT, anchor='mm')
    for sx, sy in race.slots(stop):
        size = race.TOKEN_SIZE
        d.ellipse((sx, sy, sx + size, sy + size), fill='#372c25b8' if art.mode == 'RGBA' else INK, outline='#e3c799', width=2)
    d.rounded_rectangle((label_x - 126, label_y - 29, label_x + 126, label_y + 29), radius=7,
                        fill=INK, outline='#d2aa75', width=2)
    d.text((label_x, label_y - 10), name, font=ImageFont.truetype(cjk, 21), fill=PARCHMENT, anchor='mm')
    d.text((label_x, label_y + 15), check.upper(), font=ImageFont.truetype(SERIF, 12), fill='#e7ae80', anchor='mm')


def render(cjk, previews):
    base = paint(cjk)
    mark_stop(base, 1, cjk)
    base.save(MAPS / race.ART, quality=92)
    full = Image.open(MAPS / race.ART).convert('RGBA')
    if previews:
        previews.mkdir(parents=True, exist_ok=True)
        full.save(previews / 'wineshop-race-start.png')
    for stop in range(2, len(race.STOPS) + 1):
        marks = Image.new('RGBA', full.size)
        mark_stop(marks, stop, cjk)
        bounds = race.overlay_bounds(stop)
        marks.crop(bounds).save(MAPS / race.overlay_art(stop), lossless=True)
        full.alpha_composite(Image.open(MAPS / race.overlay_art(stop)).convert('RGBA'), bounds[:2])
    if previews:
        full.save(previews / 'wineshop-race-all-stops.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Paint the Wineshop race map and its reveal tiles.')
    parser.add_argument('--cjk-font', default='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
    parser.add_argument('--previews', type=Path)
    args = parser.parse_args()
    render(args.cjk_font, args.previews)
