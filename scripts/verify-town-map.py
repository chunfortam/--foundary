"""Verify Scene 7's qualified no-round labels and their reveal settings."""
import json
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'build'))
from town_labels import GREEN, PLACES, label

expected = {
    'theatre': "Autumn's disguise help (1/day)",
    'wangwu': 'eating',
    'coffin': 'eating',
    'wineshop': 'once address known',
}
mod = 'gongruo-session0'
adventure = json.loads((root / 'adventure.json').read_text())
town = next(scene for scene in adventure['scenes'] if scene['name'].startswith('7 · '))
grid_size = town['grid']['size']
tiles = {tile['flags'][mod]['place']: tile for tile in town['tiles']}
assert len(tiles) == len(town['tiles']) == len(PLACES)
for key, zh, en, cx, cy, red, shown, group, when in PLACES:
    tile = tiles[key]
    assert tile['hidden'] == (not shown) and tile['flags'][mod]['start'] == bool(shown), key
    assert tile['texture']['src'] == f'modules/{mod}/assets/maps/town_labels/{key}.webp', key
    with Image.open(root / f'assets/maps/town_labels/{key}.webp') as asset:
        assert asset.size == (tile['width'], tile['height']), key
        assert (tile['x'], tile['y']) == (192 + int(cx - asset.width / 2), 128 + int(cy - asset.height / 2)), key
        if key in expected:
            rendered = label(zh, en, 20, red, expected[key])
            assert asset.convert('RGBa').tobytes() == rendered.convert('RGBa').tobytes(), key
        else:
            assert all(color != GREEN for _, color in asset.getcolors(asset.width * asset.height)), key
assert tiles['wineshop']['hidden'], 'Wineshop must stay hidden until revealed'
for token in town['tokens']:
    for tile in tiles.values():
        assert (
            token['x'] + token['width'] * grid_size <= tile['x']
            or token['x'] >= tile['x'] + tile['width']
            or token['y'] + token['height'] * grid_size <= tile['y']
            or token['y'] >= tile['y'] + tile['height']
        ), (token['name'], tile['flags'][mod]['place'])
print('PASS: Scene 7 has four qualified no-round labels; all place tiles retain their reveal settings.')
print('PASS: Starting tokens do not cover any Town map label tiles.')
