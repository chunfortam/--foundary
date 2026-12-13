"""Verify the 15 January staging and preserve the original adventure documents."""
import hashlib
import json
import math
from pathlib import Path
import string
import subprocess
import sys

from PIL import Image


root = Path(__file__).resolve().parents[1]
ref = sys.argv[1] if len(sys.argv) > 1 else 'origin/main'
old = json.loads(subprocess.check_output(['git', 'show', f'{ref}:adventure.json'], cwd=root, text=True)
                 .replace('Du Guanshan', 'Du Hillwatch'))
new = json.loads((root / 'adventure.json').read_text())
new_scenes = {scene['_id']: scene for scene in new['scenes']}
for before in old['scenes']:
    if before['name'].startswith('S1 · '):
        after = new_scenes[before['_id']]
        for field in ('description', 'background'):
            before[field] = after[field]
        before['levels'][0]['background'] = after['levels'][0]['background']
        after_tokens = {token['_id']: token for token in after['tokens']}
        for token in before['tokens']:
            fields = ('x', 'y', 'width', 'height', 'hidden') if 'Painted gate-tower' in token['name'] else ('x', 'y')
            token.update({field: after_tokens[token['_id']][field] for field in fields})
for key, before in old.items():
    if isinstance(before, list):
        by_id = {doc['_id']: doc for doc in new[key]}
        assert len(by_id) == len(new[key]), key
        for doc in before:
            assert by_id.get(doc['_id']) == doc, (key, doc['name'])
    else:
        assert new[key] == before, key

before_module = json.loads(subprocess.check_output(['git', 'show', f'{ref}:module.json'], cwd=root))
after_module = json.loads((root / 'module.json').read_text())
assert tuple(map(int, after_module['version'].split('.'))) > tuple(map(int, before_module['version'].split('.')))
print('PASS: Existing document IDs are stable; only the S1 battle map, staging and notes changed, and the module version increased.')

(du,) = [a for a in new['actors'] if a['name'] == '杜观山 Du Hillwatch']
assert du['prototypeToken']['name'] == du['name']
(people,) = [j for j in new['journal'] if j['name'] == '主持人 · GM: People 人物卡']
(du_page,) = [p for p in people['pages'] if p['name'] == 'Du Hillwatch 杜观山']
du_uuid = f"JournalEntry.{people['_id']}.JournalEntryPage.{du_page['_id']}"
assert any(f'data-uuid="{du_uuid}"' in page['text']['content']
           and '>Du Hillwatch 杜观山</a>' in page['text']['content']
           for journal in new['journal'] for page in journal['pages'])
print('PASS: Du Hillwatch’s actor, prototype token, and journal link use the bilingual name.')

(scene,) = [s for s in new['scenes'] if s['name'].startswith('S1 · ')]
alphabet = string.ascii_letters + string.digits
digest = hashlib.sha256(b'scene:crossing:niu-rescue').digest()
assert scene['_id'] == ''.join(alphabet[b % len(alphabet)] for b in digest[:16])
assert (scene['width'], scene['height'], scene['grid']['size']) == (1536, 1024, 64)
assert scene['grid']['type'] == 1
assert scene['background']['src'].endswith('/street_niu_corner.webp')
assert scene['levels'][0]['background'] == scene['background']
with Image.open(root / scene['background']['src'].split('/', 2)[2]) as art:
    assert art.size == (scene['width'], scene['height'])

journal = next(j for j in new['journal'] if j['_id'] == scene['journal'])
page = next(p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'])
flags = scene['flags']['gongruo-session0']
assert page['name'] == '街口 Street Crossing'
assert flags == {'journal': journal['_id'], 'page': page['_id'], 'heading': '15 January, noon: the rescue of Niu'}
assert flags['heading'] in page['text']['content']
assert 'reinforcements arrive after five rounds (pp. 28–29)' in page['text']['content']
assert 'the reinforcements do not arrive with the tower blocking the road' in page['text']['content']
assert 'with the tower blocking the road, no reinforcements arrive' in scene['description']
assert 'Keep their group marker hidden' in scene['description']
assert 'corner placement, galleries' in scene['description'] and 'invented staging' in scene['description']
rules = next(j for j in new['journal'] if j['name'] == '规则卡与文书 · Rules cards & handouts')
card = next(p for p in rules['pages'] if p['name'] == '规则卡 Set-piece rules')['text']['content']
assert 'with the tower blocking the road, no reinforcements arrive' in card
assert 'then Mongol reinforcements arrive' not in card
print('PASS: S1 uses its namespaced ID, separate background, and the 15 January GM journal heading.')

tokens = scene['tokens']
actors = {a['_id']: a for a in new['actors']}
assert len({t['name'] for t in tokens}) == len(tokens)
all_ids = [t['_id'] for s in new['scenes'] for t in s['tokens']]
assert len(set(all_ids)) == len(all_ids)
grid = scene['grid']['size']
width, height = scene['width'], scene['height']
left, top = [math.ceil(s * scene['padding'] / grid) * grid for s in (width, height)]
for token in tokens:
    assert token['actorId'] in actors and (root / token['texture']['src'].split('/', 2)[2]).is_file()
    assert left <= token['x'] <= left + width - token['width'] * grid, token['name']
    assert top <= token['y'] <= top + height - token['height'] * grid, token['name']


def named(part):
    return [t for t in tokens if part in t['name']]


def within(token, x0, y0, x1, y1):
    x, y = token['x'] - left, token['y'] - top
    return x0 <= x <= x1 - token['width'] * grid and y0 <= y <= y1 - token['height'] * grid


for i in range(1, 4):
    (cart,) = named(f'Cage cart {i}')
    (horse,) = named(f'Draught horse {i}')
    assert not cart['hidden'] and not horse['hidden'] and horse['x'] > cart['x']
    assert within(cart, 580, 420, 1536, 695) and within(horse, 580, 420, 1536, 695)
    prisoners = named(f'Prisoner {i}.')
    assert len(prisoners) == 3
    for p in prisoners:
        assert p['hidden']
        assert cart['x'] <= p['x'] <= cart['x'] + (cart['width'] - p['width']) * grid
        assert cart['y'] <= p['y'] <= cart['y'] + (cart['height'] - p['height']) * grid
assert len(named('Cage cart')) == len(named('Draught horse')) == 3
assert len(named('Prisoner')) == 9
for part, minimum, maximum, dex, hp, blade, armor in (
        ('Escort horseman', 3, 6, 50, 12, 45, 2), ('Escort foot soldier', 5, 8, 40, 11, 40, None)):
    group = named(part)
    assert all(within(t, 500, 420, 1536, 695) for t in group)
    assert len(group) == maximum and [t['hidden'] for t in group] == [False] * minimum + [True] * (maximum - minimum)
    (actor_id,) = {t['actorId'] for t in group}
    actor = actors[actor_id]
    system = actor['system']
    assert system['characteristics']['dex']['value'] == dex and system['attribs']['hp']['max'] == hp
    assert system['attribs'].get('armor', {}).get('value') == armor
    skills = {i['name']: i['system']['adjustments']['personal'] for i in actor['items'] if i['type'] == 'skill'}
    assert dex // 2 + skills['Dodge'] == 40 and 20 + skills['Fighting (Sword)'] == blade

for part in ('General Niu', 'Nameless Fang', 'Du Hillwatch', 'Winding Stream', 'Tower Jiang',
             'Loft Jiang', 'Ling Xuchun', 'Song Zeyi', 'reinforcements (group marker)', 'God-Arm Bow'):
    (token,) = named(part)
    assert token['hidden'], token['name']
assert named(du['name'])[0]['actorId'] == du['_id']
assert all(not t['hidden'] for t in named('Bystander'))
assert len(named('Painted gate-tower')) == 1 and len(named('Bystander')) == 3
(tower,) = named('Painted gate-tower')
(reinforcements,) = named('reinforcements (group marker)')
assert tower['hidden'] and within(tower, 300, 215, 635, 380)
assert within(reinforcements, 310, 0, 635, 220)
assert reinforcements['y'] < tower['y'] < min(t['y'] for t in named('Cage cart'))
assert tower['x'] <= reinforcements['x'] <= tower['x'] + tower['width'] * grid
assert sum(actors[t['actorId']]['type'] == 'character' for t in tokens) == 4
for name, position in (('Lu Bluecliff', (340, 400, 575, 525)),
                       ('Shen Pearl', (635, 220, 1000, 385)),
                       ('Xie Cloudmane', (320, 714, 900, 860)),
                       ('Ling Xuchun', (320, 714, 900, 860))):
    (pc,) = named(name)
    assert within(pc, *position), name
assert not named('Hermit') and not named('Sentry')
print('PASS: The carts and escort fit past the bend, the party covers the corner and galleries, and reinforcements stay hidden beyond the wreckage.')
