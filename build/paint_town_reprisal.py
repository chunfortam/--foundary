"""Add the fixed Fencewall labels to the supplied ink-painting plates."""
from pathlib import Path

from PIL import Image

from town_labels import fixed_labels

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
STAGES = {
    'the-gates-fall': 'The gates fall',
    'the-reprisal': 'The reprisal',
    'the-mourning-streets': 'The mourning streets',
}


if __name__ == '__main__':
    for stage in STAGES:
        path = MAPS / f'town_{stage}.webp'
        with Image.open(MAPS / f'town_{stage}_base.webp') as plate:
            fixed_labels(plate).save(path, quality=88)
            print(f'wrote {path.name} ({plate.width}×{plate.height})')
