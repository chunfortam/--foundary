"""Verify Scene 7's Free labels and their reveal settings."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'build'))
from paint_town_reprisal import STAGES
from town_labels import FIXED, GREEN, PLACES, fixed_labels, label

expected = {'wangwu', 'coffin', 'wineshop'}
mod = 'gongruo-session0'
adventure = json.loads((root / 'adventure.json').read_text())
town = next(scene for scene in adventure['scenes'] if scene['name'].startswith('7 · '))
grid_size = town['grid']['size']
tiles = {tile['flags'][mod]['place']: tile for tile in town['tiles'] if 'place' in tile['flags'][mod]}
assert len(tiles) == len(PLACES)
assert len(town['tiles']) == len(tiles) + 1
for key, zh, en, cx, cy, red, shown, group, when in PLACES:
    tile = tiles[key]
    assert tile['hidden'] == (not shown) and tile['flags'][mod]['start'] == bool(shown), key
    assert tile['texture']['src'] == f'modules/{mod}/assets/maps/town_labels/{key}.webp', key
    with Image.open(root / f'assets/maps/town_labels/{key}.webp') as asset:
        assert asset.size == (tile['width'], tile['height']), key
        assert (tile['x'], tile['y']) == (192 + int(cx - asset.width / 2), 128 + int(cy - asset.height / 2)), key
        if key in expected:
            rendered = label(zh, en, 20, red, 'Free')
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
print('PASS: Scene 7 has exactly three Free labels; all place tiles retain their reveal settings.')
print('PASS: Starting tokens do not cover any Town map label tiles.')

[overlay] = [tile for tile in town['tiles'] if tile['flags'][mod].get('townReprisal')]
assert overlay['hidden'] and overlay['alpha'] == 0 and overlay['locked']
assert overlay['sort'] < min(tile['sort'] for tile in tiles.values())
assert (overlay['x'], overlay['y']) == (192, 128)
assert (overlay['texture']['anchorX'], overlay['texture']['anchorY']) == (0, 0)
assert overlay['level'] == town['initialLevel']
assert (overlay['width'], overlay['height']) == (town['width'], town['height'])
assert len(STAGES) == 3
assert overlay['texture']['src'] == f'modules/{mod}/assets/maps/town_{next(iter(STAGES))}.webp'
images = set()
for stage in STAGES:
    with Image.open(root / f'assets/maps/town_{stage}_base.webp') as plate, Image.open(root / f'assets/maps/town_{stage}.webp') as art:
        assert plate.size == art.size == (town['width'], town['height'])
        unlabelled = plate.convert('RGB')
        rendered = art.convert('RGB')
        expected = fixed_labels(plate)
        difference = ImageChops.difference(rendered, expected)
        unlabelled_difference = ImageChops.difference(rendered, unlabelled)
        assert max(ImageStat.Stat(difference).mean) < 5, stage
        for zh, en, cx, cy, size, red in FIXED:
            im = label(zh, en, size, red)
            x, y = int(cx - im.width / 2), int(cy - im.height / 2)
            box = (x, y, x + im.width, y + im.height)
            labelled_error = sum(ImageStat.Stat(difference.crop(box)).mean)
            unlabelled_error = sum(ImageStat.Stat(unlabelled_difference.crop(box)).mean)
            assert labelled_error < unlabelled_error / 4, (stage, en)
        images.add(rendered.tobytes())
with Image.open(root / 'assets/maps/town.webp') as art:
    images.add(art.convert('RGB').tobytes())
assert len(images) == len(STAGES) + 1
print('PASS: Three distinct reprisal images align with Scene 7 below its place labels; the overlay starts invisible.')
print('PASS: All three ink paintings use the same seven fixed map labels as the original.')
