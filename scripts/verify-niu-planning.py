"""Verify the planning scene and its Keeper notes in the shipped adventure."""
import hashlib
import json
import string
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
adventure = json.loads((ROOT / 'adventure.json').read_text())
(scene,) = [s for s in adventure['scenes'] if s['name'].startswith('S2 · ')]
(s1,) = [s for s in adventure['scenes'] if s['name'].startswith('S1 · ')]
alphabet = string.ascii_letters + string.digits
digest = hashlib.sha256(b'scene:crossing:niu-planning').digest()
assert scene['_id'] == ''.join(alphabet[b % len(alphabet)] for b in digest[:16])
assert scene['padding'] == scene['grid']['type'] == 0
assert not scene['walls'] and len(scene['tokens']) == 1 and scene['tokens'][0]['hidden']
assert scene['levels'][0]['background'] == scene['background']
asset = scene['background']['src'].split('/', 2)[2]
assert asset == 'assets/maps/niu_planning.webp'
with Image.open(ROOT / asset) as im:
    assert im.size == (scene['width'], scene['height'])
print('PASS: S2 has a stable scene ID and its own correctly sized, gridless painted map.')

journal = next(j for j in adventure['journal'] if j['_id'] == scene['journal'])
page = next(p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'])
assert journal['ownership']['default'] == 0
assert scene['flags']['gongruo-session0'] == {
    'journal': journal['_id'], 'page': page['_id'], 'heading': 'Planning the rescue',
}
html = page['text']['content']
assert (f'data-uuid="Scene.{s1["_id"]}" data-id="{s1["_id"]}" data-type="Scene">'
        'S1: Niu’s cage carts</a>') in html
for reference in ('pp. 24–25', 'pp. 28–29',
                  '1D4+2', '1D4+4', '1D3', 'after five rounds', 'Market-yard fallback (invented)',
                  'Corner ambush (invented placement)', 'No reinforcements arrive automatically', 'open east end in S1',
                  'starts visible in the middle cart', 'skip that roll at this table',
                  'leads the convoy by the GM’s table ruling', 'all six horsemen and eight foot soldiers visible'):
    assert reference in html, reference
assert html.count('<li>') == 8
for label in ('Gaol', 'Front Street', 'Corner ambush', 'Fallen gate-tower', 'Reinforcements stopped',
              'Street Crossing', 'Wineshop', 'Market-yard fallback'):
    assert f'<li><b>{label}' in html, label
print('PASS: Keeper-only Scene Notes match the eight markers, cite the scenario, state the blockade ruling, and link to S1.')
