"""Verify the Autumn chase scene in the built adventure."""
import json
import re
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'build'))
import autumn_chase as chase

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
assert len(tiles) == len({tile['_id'] for tile in tiles}) == 5
assert [tile['flags'][module]['chaseStop'] for tile in tiles if 'chaseStop' in tile['flags'][module]] == [6, 7, 8, 9]
shortcut, = (tile for tile in tiles if tile['flags'][module].get('chaseShortcut'))
assert 'chaseStop' not in shortcut['flags'][module]
for tile in tiles:
    assert tile['hidden'] and tile['locked']
    assert tile['level'] == scene['initialLevel']
    assert 0 <= tile['x'] < tile['x'] + tile['width'] <= scene['width']
    assert 0 <= tile['y'] < tile['y'] + tile['height'] <= scene['height']
    stop = tile['flags'][module].get('chaseStop')
    left, top, right, bottom = chase.reveal_bounds(stop) if stop else chase.pixel_bounds(chase.SHORTCUT_WINDOW)
    # Foundry v14 takes the anchor from the texture and defaults to its center.
    assert (tile['texture']['anchorX'], tile['texture']['anchorY']) == (0, 0)
    assert 'anchorX' not in tile and 'anchorY' not in tile
    width, height = tile['width'], tile['height']
    foundry_left = tile['x'] - tile['texture'].get('anchorX', 0.5) * width
    foundry_top = tile['y'] - tile['texture'].get('anchorY', 0.5) * height
    assert (foundry_left, foundry_top, width, height) == (left, top, right - left, bottom - top)
    overlay_path = f'assets/maps/autumn_chase_stop_{stop}.webp' if stop else 'assets/maps/autumn_chase_shortcut.webp'
    assert tile['texture']['src'] == f'modules/{module}/{overlay_path}'
    with Image.open(root / overlay_path) as overlay:
        assert overlay.size == (tile['width'], tile['height'])
        assert overlay.getchannel('A').getextrema() == (0, 255)

party = ('Lu Bluecliff', 'Captain Liu', 'Shen Pearl', 'Xie Cloudmane', 'Ling Xuchun')
tokens = scene['tokens']
assert len(tokens) == 6
assert len({token['_id'] for token in tokens}) == 6
assert len({token['actorId'] for token in tokens}) == 6
actors = {actor['_id']: actor for actor in adventure['actors']}
size = scene['grid']['size']
for name, box in zip((*party, 'Autumn'), (1, 1, 1, 1, 1, 3)):
    token, = (t for t in tokens if name in t['name'])
    actor = actors[token['actorId']]
    assert name in actor['name'] and token['actorLink'] == actor['prototypeToken']['actorLink']
    assert not token['hidden'] and token['texture'] == actor['prototypeToken']['texture']
    left, top = {1: (2262, 540), 3: (2148, 300)}[box]
    if name == 'Ling Xuchun':
        assert token['x'] + size + 10 == left and token['y'] == top + 76
    else:
        assert left <= token['x'] <= token['x'] + token['width'] * size <= left + 142
    assert top <= token['y'] <= token['y'] + token['height'] * size <= top + 142
assert len({(token['x'], token['y']) for token in tokens}) == 6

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
assert 'first reaches each hidden stop (6–9)' in html
assert 'after the highest visible stop, or starts at 6 if none is visible' in html
assert chase.MANAGE_MACRO in macro['command']
whole, = (m for m in adventure['macros'] if m['name'] == 'Reveal Whole Chase Route')
assert whole['type'] == 'script' and whole['ownership']['default'] == 0
assert scene['_id'] in whole['command'] and 'chaseShortcut' in whole['command']
assert 'chaseShortcut' not in macro['command']
assert whole['name'] in html and 'GM invention, not a CoC7 rulebook rule' in html
for name in (chase.MANAGE_MACRO, chase.HIDE_MACRO):
    control, = (m for m in adventure['macros'] if m['name'] == name)
    assert control['type'] == 'script' and control['ownership']['default'] == 0
    assert 'if (!game.user.isGM) return;' in control['command'] and scene['_id'] in control['command']
    assert 'chaseStop' in control['command'] and 'chaseShortcut' in control['command']
    assert name in html
assert '<strong>Hide all</strong>' in html and 'This does not move any tokens.' in html
assert 'reaches stop 5' in html and 'Navigate, Idea or Spot Hidden' in html
assert 'still at stop 1 or 2' in html and 'reach stop 7' in html and '2 moves, no roll' in html
assert 'Pursuers already on the roofs must follow the main route stop by stop' in html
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
print('PASS: Four stop overlays and the street shortcut align with their map crops and start hidden.')
print('PASS: Keeper notes link the selective reveal, reset, and existing reveal controls.')
