"""Verify the Autumn chase scene in the built adventure."""
import json
import re
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
adventure = json.loads((root / 'adventure.json').read_text())
manifest = json.loads((root / 'module.json').read_text())
module = manifest['id']
scene, = (s for s in adventure['scenes'] if s['name'].startswith('F5 · '))
art = scene['background']['src']
assert art == scene['levels'][0]['background']['src']
assert art == f'modules/{module}/assets/maps/autumn_chase.webp'
assert Image.open(root / 'assets/maps/autumn_chase.webp').size == (scene['width'], scene['height'])
assert scene['grid']['type'] == 0 and scene['padding'] == 0
assert scene['navigation'] and not scene['tokenVision']

tiles = scene['tiles']
assert [tile['flags'][module]['chaseStop'] for tile in tiles] == [6, 7, 8, 9]
assert len({tile['_id'] for tile in tiles}) == 4
for tile, stop in zip(tiles, (6, 7, 8, 9)):
    assert tile['hidden'] and tile['locked']
    assert tile['level'] == scene['initialLevel']
    assert 0 <= tile['x'] < tile['x'] + tile['width'] <= scene['width']
    assert 0 <= tile['y'] < tile['y'] + tile['height'] <= scene['height']
    overlay_path = f'assets/maps/autumn_chase_stop_{stop}.webp'
    assert tile['texture']['src'] == f'modules/{module}/{overlay_path}'
    with Image.open(root / overlay_path) as overlay:
        assert overlay.size == (tile['width'], tile['height'])
        assert overlay.getchannel('A').getextrema() == (0, 255)

party = ('Lu Bluecliff', 'Captain Liu', 'Shen Pearl', 'Xie Cloudmane')
tokens = scene['tokens']
assert len(tokens) == 5
assert len({token['_id'] for token in tokens}) == 5
assert len({token['actorId'] for token in tokens}) == 5
actors = {actor['_id']: actor for actor in adventure['actors']}
size = scene['grid']['size']
for name, box in zip((*party, 'Autumn'), (1, 1, 1, 1, 3)):
    token, = (t for t in tokens if name in t['name'])
    actor = actors[token['actorId']]
    assert name in actor['name'] and token['actorLink'] == actor['prototypeToken']['actorLink']
    assert not token['hidden'] and token['texture'] == actor['prototypeToken']['texture']
    left, top = {1: (2262, 540), 3: (2148, 300)}[box]
    assert left <= token['x'] <= token['x'] + token['width'] * size <= left + 142
    assert top <= token['y'] <= token['y'] + token['height'] * size <= top + 142
assert len({(token['x'], token['y']) for token in tokens}) == 5

flags = scene['flags'][module]
journal, = (j for j in adventure['journal'] if j['_id'] == scene['journal'] == flags['journal'])
assert journal['ownership']['default'] == 0
page, = (p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'] == flags['page'])
html = page['text']['content']
assert f"<h2>{flags['heading']}" in html
assert 'CON once' in html and 'descending DEX' in html and 'slowest runner' in html
assert 'Every location costs 1 move to enter' in html
macro, = (m for m in adventure['macros'] if m['name'] == 'Reveal Next Chase Stop')
assert macro['type'] == 'script' and macro['ownership']['default'] == 0
assert macro['name'] in html and 'Stops 6–9 and the routes to them start hidden' in html
assert scene['_id'] in macro['command'] and 'chaseStop' in macro['command']
expected = (
    ('Tea room', '1 move, no roll.'),
    ('Courtyard (Dry pool)', '1 move, no roll.'),
    ('Gallery roof', '1 move plus roll — Climb or Jump.'),
    ('Stage roof (Rotten tiles)', '1 move plus roll — DEX; on failure, fall for 1D6 damage.'),
    ('Festival arch (彩楼)', '1 move plus roll — Climb or Jump; on failure, fall for 1D6 damage.'),
    ('Gap over the alley', '1 move plus roll — Jump; on failure, fall to street level for 1D6 damage.'),
    ('Front Street (Crowd with a Mongol patrol)', '1 move plus roll — DEX or Stealth.'),
    ('Riverside alley', '1 move, no roll.'),
    ('The reeds', '1 move, no roll — Autumn escapes.'),
)
track_html = '<ol>' + ''.join(f'<li><strong>{name}:</strong> {result}</li>' for name, result in expected) + '</ol>'
assert track_html in re.sub(r'</?a\b[^>]*>', '', html)
playlist, = (p for p in adventure['playlists'] if p['_id'] == scene['playlist'])
sound, = (s for s in playlist['sounds'] if s['_id'] == scene['playlistSound'])
assert sound['path'] == f'modules/{module}/assets/music/Asian_Drums.ogg'
assert (root / 'assets/music/Asian_Drums.ogg').is_file()
print('PASS: Autumn chase art and gridless scene, five reused actors at 1 and 3, and Asian Drums.')
print('PASS: Linked GM-only notes match all nine chase locations in order.')
print('PASS: Four transparent stop overlays start hidden and have a GM reveal macro.')
