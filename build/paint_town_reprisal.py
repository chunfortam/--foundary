"""Paint the three reprisal backgrounds over the original Fencewall ink wash."""
from math import cos, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from town_labels import FIXED, label

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
STAGES = {
    'first-smoke': 'First smoke',
    'city-ablaze': 'The city ablaze',
    'morning-after': 'The morning after',
}

# Painted roof ridges in town_base.webp, in source pixels.
NORTH = [(1150, 269, 0.95), (1282, 235, 0.7), (956, 329, 0.85)]
SOUTH = [(304, 569, 1.05), (505, 528, 0.85), (909, 573, 1.15), (1345, 563, 0.9)]


def smoke(size, x, y, scale, opacity, seed, color):
    rng = Random(seed)
    mask = Image.new('L', size)
    for layer in range(3):
        wash = Image.new('L', size)
        brush = ImageDraw.Draw(wash)
        for _ in range(95):
            t = rng.random()
            width = (8 + 51 * t) * scale
            cx = x + (120 * t + 19 * sin(t * 7)) * scale + rng.gauss(0, width * 0.43)
            cy = y - t ** 0.87 * 224 * scale + rng.gauss(0, width * 0.19)
            rx = width * rng.uniform(0.38, 0.85)
            ry = rx * rng.uniform(0.35, 0.74)
            brush.ellipse((cx - rx, cy - ry, cx + rx, cy + ry),
                          fill=int(opacity * (1 - t) ** 0.65 * rng.uniform(0.4, 1)))
        mask = Image.blend(mask, wash.filter(ImageFilter.GaussianBlur(4 + 5 * layer)), 0.45)
    plume = Image.new('RGBA', size, color)
    plume.putalpha(mask.point(lambda v: min(255, int(v * 1.7))))
    return plume


def burn(art, x, y, scale, seed, heat):
    rng = Random(seed)
    mask = Image.new('L', art.size)
    brush = ImageDraw.Draw(mask)
    r = 21 * scale
    brush.ellipse((x - r * 1.8, y - r, x + r * 1.8, y + r * 0.9), fill=230)
    glow = Image.new('RGBA', art.size, (235, 116, 43) if heat else (44, 39, 34))
    glow.putalpha(mask.filter(ImageFilter.GaussianBlur(0.52 * r)).point(lambda v: int(v * 0.68)))
    art.alpha_composite(glow)
    marks = Image.new('RGBA', art.size)
    brush = ImageDraw.Draw(marks)
    for _ in range(24 if heat else 13):
        u = rng.gauss(x, 12 * scale)
        v = rng.gauss(y, 3 * scale)
        h = rng.uniform(4, 22) * scale * heat if heat else rng.uniform(1, 3)
        w = rng.uniform(1, 5) * scale
        tip = rng.uniform(1, 7 if heat else 5)
        brush.polygon(((u - w, v + 1), (u - w * 0.7, v - h * 0.52), (u + tip, v - h),
                       (u + w * 0.38, v - h * 0.38), (u + w, v)),
                      fill=rng.choice([(255, 198, 109, 205), (210, 85, 31, 226), (247, 152, 64, 230)]
                                      if heat else [(154, 78, 44, 168), (54, 42, 37, 210)]))
    if heat:
        for _ in range(int(26 * heat)):
            dy = rng.random() ** 1.7 * 90
            u = x + dy * 0.37 + rng.gauss(0, 13 * scale)
            v = y - dy
            brush.line((u, v, u + 1.6, v - 2.1), fill=(247, 172, 85, rng.randrange(65, 198)))
    art.alpha_composite(marks.filter(ImageFilter.GaussianBlur(0.52)))


def aftermath(art):
    rng = Random(690)
    details = Image.new('RGBA', art.size)
    brush = ImageDraw.Draw(details)
    # White mourning streamers where the street meets the square; scattered paper below.
    for x, y in [(699, 416), (836, 427), (704, 453), (822, 464), (726, 487), (809, 492)]:
        length = rng.randrange(13, 22)
        brush.line((x, y + 3, x, y - length), fill=(56, 46, 36, 224), width=2)
        brush.polygon(((x, y - length), (x + 8, y - length + 3), (x + 7, y - 4),
                       (x + 3, y - 7), (x + 1, y - 5)), fill=(240, 232, 211, 223))
        brush.line((x + 4, y - length + 4, x + 3, y - 7), fill=(181, 173, 155, 133))
    for _ in range(185):
        x, y = rng.gauss(762, 44), rng.gauss(452, 29)
        a = rng.uniform(0, 6.28)
        dx, dy = 2.6 * cos(a), 2.6 * sin(a)
        brush.line((x, y, x + dx, y + dy), fill=(242, 232, 209, rng.randrange(65, 176)))
    art.alpha_composite(details.filter(ImageFilter.GaussianBlur(0.38)))


def paint(base, stage):
    tones = {
        'first-smoke': ('#372c29', '#edd7b6', 0.24, NORTH[:2], 0.72, 187, (49, 44, 41)),
        'city-ablaze': ('#291c1c', '#dfa27a', 0.59, NORTH + SOUTH, 1.22, 241, (43, 36, 35)),
        'morning-after': ('#34373a', '#cdc9bb', 0.76, NORTH + SOUTH, 0, 145, (118, 112, 104)),
    }
    black, white, tint, fires, heat, opacity, ink = tones[stage]
    wash = ImageOps.colorize(ImageOps.grayscale(base), black, white)
    art = Image.blend(base, wash, tint).convert('RGBA')
    for i, (x, y, scale) in enumerate(fires):
        burn(art, x, y, scale, 604 + i, heat)
    for i, (x, y, scale) in enumerate(fires):
        art.alpha_composite(smoke(art.size, x, y - 5, scale * (0.65 if not heat else heat),
                                  opacity, 140 + i, ink))
    if not heat:
        aftermath(art)
    for zh, en, cx, cy, size, red in FIXED:
        im = label(zh, en, size, red)
        art.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return art.convert('RGB')


if __name__ == '__main__':
    with Image.open(MAPS / 'town_base.webp') as original:
        base = original.convert('RGB')
    for stage in STAGES:
        path = MAPS / f'town_{stage}.webp'
        paint(base, stage).save(path, quality=88)
        print(f'wrote {path.name} ({base.width}×{base.height})')
