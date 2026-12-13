"""Composite S1 from the original painted crossing and render its staging previews."""
import argparse
import json
import math
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / 'assets/maps'
ART = 'street_niu_corner.webp'
SIZE = (1536, 1024)
RESAMPLE = Image.Resampling.LANCZOS


def patch(canvas, src, box, dest, outline, feather=8):
    x, y, w, h = dest
    piece = src.crop(box).resize((w, h), RESAMPLE)
    mask = Image.new('L', canvas.size)
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    canvas.paste(piece, (x, y), mask.filter(ImageFilter.GaussianBlur(feather)).crop((x, y, x+w, y+h)))


def fallen_tower(canvas, source):
    rng = random.Random('painted gate-tower')
    shadows = Image.new('RGBA', canvas.size)
    shade = ImageDraw.Draw(shadows)
    shade.ellipse((304, 236, 632, 386), fill=(41, 26, 19, 152))
    canvas.alpha_composite(shadows.filter(ImageFilter.GaussianBlur(13)))
    draw = ImageDraw.Draw(canvas)
    for _ in range(145):
        x = rng.randrange(312, 627)
        y = round(303 + (x - 470) * 0.12 + rng.triangular(-78, 77))
        l, h = rng.randrange(2, 13), rng.randrange(2, 8)
        draw.polygon([(x, y), (x+l, y-2), (x+l-2, y+h), (x-2, y+h-1)],
                     fill=rng.choice(('#59473a', '#7f6450', '#534e48', '#7c7468', '#b4a288')),
                     outline='#4c4035')
    for box, polygon, center, angle, scale in (
            ((642, 74, 901, 125), [(0, 11), (44, 0), (258, 4), (250, 35), (155, 50), (0, 44)],
             (468, 273), -13, 1.18),
            ((866, 125, 898, 283), [(5, 0), (28, 0), (26, 146), (13, 157), (3, 145)],
             (406, 320), 66, 1.25),
            ((630, 117, 673, 283), [(13, 0), (34, 3), (43, 36), (28, 62), (27, 156), (13, 166), (8, 61), (0, 40)],
             (525, 325), 76, 1.3),
            ((697, 119, 854, 199), [(0, 8), (61, 1), (154, 0), (152, 47), (137, 54), (112, 46), (104, 79), (76, 46), (0, 57)],
             (481, 318), -21, 1.0),
            ((608, 50, 733, 110), [(0, 0), (49, 24), (124, 21), (124, 56), (13, 59)],
             (354, 330), 21, 0.9)):
        fragment = source.crop(box).convert('RGBA')
        mask = Image.new('L', fragment.size)
        ImageDraw.Draw(mask).polygon(polygon, fill=255)
        fragment.putalpha(mask.filter(ImageFilter.GaussianBlur(0.6)))
        fragment = fragment.resize(tuple(round(s * scale) for s in fragment.size), RESAMPLE)
        fragment = fragment.rotate(angle, Image.Resampling.BICUBIC, expand=True)
        x, y = (c - s//2 for c, s in zip(center, fragment.size))
        shadow = Image.new('RGBA', fragment.size, (31, 23, 19, 0))
        shadow.putalpha(fragment.getchannel('A').filter(ImageFilter.GaussianBlur(2)).point(lambda a: a * 0.62))
        canvas.alpha_composite(shadow, (x + 3, y + 5))
        canvas.alpha_composite(fragment, (x, y))


def render():
    with Image.open(MAPS / 'street_niu.webp') as image:
        source = image.convert('RGB')
    canvas = Image.new('RGB', SIZE)
    columns = ((0, 600, 0, 310), (600, 945, 310, 635), (945, 1536, 635, 1536))
    rows = ((0, 400, 0, 409), (400, 550, 409, 696), (550, 1024, 696, 1024))
    for x0, x1, left, right in columns:
        for y0, y1, top, bottom in rows:
            region = source.crop((x0, y0, x1, y1)).resize((right-left, bottom-top), RESAMPLE)
            canvas.paste(region, (left, top))

    patch(canvas, source, (627, 548, 900, 1024), (293, 0, 361, 360),
          [(306, 0), (634, 0), (628, 104), (608, 186), (605, 265), (621, 325),
           (576, 347), (349, 358), (318, 311), (317, 258), (311, 199), (301, 104)], 10)
    patch(canvas, source, (0, 544, 560, 1010), (0, 382, 348, 642),
          [(0, 398), (259, 400), (303, 391), (323, 464), (325, 565), (340, 686),
           (343, 1023), (0, 1023)], 9)
    patch(canvas, source, (1045, 549, 1495, 1024), (305, 676, 602, 348),
          [(318, 714), (366, 717), (415, 705), (507, 705), (590, 703), (691, 693),
           (782, 689), (880, 693), (904, 723), (906, 1023), (315, 1023)], 13)
    canvas = canvas.convert('RGBA')
    fallen_tower(canvas, source)
    canvas.convert('RGB').save(MAPS / ART, 'WEBP', quality=93, method=6)


def previews(directory):
    adventure = json.loads((ROOT / 'adventure.json').read_text())
    (scene,) = [s for s in adventure['scenes'] if s['background']['src'].endswith('/' + ART)]
    with Image.open(MAPS / ART) as art:
        stage = art.convert('RGBA')
    stage.save(directory / 'niu-s1-corner-art.png')
    grid = scene['grid']['size']
    left, top = (grid * math.ceil(d * scene['padding'] / grid) for d in stage.size)
    for token in scene['tokens']:
        if token['hidden']:
            continue
        with Image.open(ROOT / token['texture']['src'].split('/', 2)[2]) as art:
            token_art = art.convert('RGBA')
        w, h = (round(token[side] * grid) for side in ('width', 'height'))
        token_art.thumbnail((w, h), RESAMPLE)
        stage.alpha_composite(token_art, (token['x'] - left + (w-token_art.width)//2,
                                          token['y'] - top + (h-token_art.height)//2))
    stage.save(directory / 'niu-s1-corner-staged.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previews', type=Path)
    args = parser.parse_args()
    if args.previews:
        previews(args.previews)
    else:
        render()
