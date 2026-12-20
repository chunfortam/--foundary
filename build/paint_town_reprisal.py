"""Letter the Fencewall reprisal painting."""
from pathlib import Path

from PIL import Image

from town_labels import fixed_labels, label

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
ART = 'town_the-reprisal.webp'
PLATE = 'town_the-reprisal_base.webp'
TITLE = ('樊城城图', 'Fencewall: the town', 245, 960, 47, False)


def letter(plate):
    result = fixed_labels(plate).convert('RGBA')
    zh, en, cx, cy, size, red = TITLE
    title = label(zh, en, size, red)
    result.alpha_composite(title, (cx - title.width // 2, cy - title.height // 2))
    return result.convert('RGB')


if __name__ == '__main__':
    with Image.open(MAPS / PLATE) as plate:
        letter(plate).save(MAPS / ART, quality=88)
        print(f'wrote {ART} ({plate.width}×{plate.height})')
