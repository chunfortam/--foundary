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
    card_left = 36 + (box - 1) * 354
    assert card_left <= token['x'] <= token['x'] + token['width'] * size <= card_left + 336
    assert 596 <= token['y'] <= token['y'] + token['height'] * size <= 873

flags = scene['flags'][module]
journal, = (j for j in adventure['journal'] if j['_id'] == scene['journal'] == flags['journal'])
assert journal['ownership']['default'] == 0
page, = (p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'] == flags['page'])
html = page['text']['content']
assert f"<h2>{flags['heading']}" in html
assert 'CON once' in html and 'descending DEX' in html and 'slowest runner' in html
expected = (
    ('Tea room', 'No roll.'),
    ('Courtyard (Dry pool)', 'No roll.'),
    ('Gallery roof', 'Climb or Jump.'),
    ('Stage roof (Rotten tiles)', 'DEX; on failure, fall for 1D6 damage.'),
    ('Festival arch (彩楼)', 'Climb or Jump; on failure, fall for 1D6 damage.'),
    ('Gap over the alley', 'Jump; on failure, fall for 1D6 damage to street level.'),
    ('Front Street (Crowd with a Mongol patrol)', 'DEX or Stealth.'),
    ('Riverside alley', 'No roll.'),
    ('The reeds', 'Autumn escapes.'),
)
track_html = '<ol>' + ''.join(f'<li><strong>{name}:</strong> {result}</li>' for name, result in expected) + '</ol>'
assert track_html in re.sub(r'</?a\b[^>]*>', '', html)
playlist, = (p for p in adventure['playlists'] if p['_id'] == scene['playlist'])
sound, = (s for s in playlist['sounds'] if s['_id'] == scene['playlistSound'])
assert sound['path'] == f'modules/{module}/assets/music/Asian_Drums.ogg'
assert (root / 'assets/music/Asian_Drums.ogg').is_file()
print('PASS: Autumn chase art and gridless scene, five reused actors at 1 and 3, and Asian Drums.')
print('PASS: Linked GM-only notes match all nine chase locations in order.')
