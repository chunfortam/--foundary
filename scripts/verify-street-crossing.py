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
sys.path.insert(0, str(root / 'build'))
from print_sheets import db_build, skill_value
from street_release_delta import (
    migrate_friendly_npc_bars, reviewed_ho4_change, reviewed_temple_change,
    wineshop_cast_change, with_numeric_skill_bases,
)

ref = sys.argv[1] if len(sys.argv) > 1 else 'origin/main'
old = json.loads(subprocess.check_output(['git', 'show', f'{ref}:adventure.json'], cwd=root, text=True)
                 .replace('Du Guanshan', 'Du Hillwatch'))
new = json.loads((root / 'adventure.json').read_text())
unchanged_adventure = old == new
migrate_friendly_npc_bars(old)
LOCAL_MUSIC = 'assets/music/local/wu_wang_yi.ogg'
TOGHAN_ID = '3LEbrX7jwD9sqwo2'
actors = {a['_id']: a for a in new['actors']}
for actor in old['actors']:
    if actor['_id'] == 'xc7QcTurfhRYV5zh':
        actor['system']['attribs']['armor'] = {'value': 3}
        brawl = next(item for item in actor['items'] if item['type'] == 'skill' and item['name'] == 'Fighting (Brawl)')
        brawl['system']['adjustments']['personal'] = 50 - brawl['system']['adjustments']['base']
        dodge = next(item for item in actor['items'] if item['type'] == 'skill' and item['name'] == 'Dodge')
        dodge['system']['adjustments']['personal'] = 70 - actor['system']['characteristics']['dex']['value'] // 2
    if actor['name'] in ('押送步兵 Escort foot soldier', '押送骑兵 Escort horseman'):
        system = actor['system']
        system['characteristics']['dex']['value'] = 45
        system['attribs'].update(hp={'value': 12, 'max': 12, 'auto': False}, armor={'value': 2})
        dodge = next(s for s in actor['items'] if s['type'] == 'skill' and s['name'] == 'Dodge')
        dodge['system']['adjustments']['personal'] = 40 - 45 // 2
expected_skills = {
    (actor['_id'], item['_id']): skill_value(item, {k: v['value'] for k, v in actor['system']['characteristics'].items()})
    for actor in old['actors'] for item in actor['items'] if item['type'] == 'skill'
}
old['actors'] = [with_numeric_skill_bases(actor) for actor in old['actors']]
checked_skills = 0
for actor in new['actors']:
    for item in actor['items']:
        if item['type'] != 'skill':
            continue
        adjustments = item['system']['adjustments']
        assert all(type(value) is int for value in adjustments.values()), (actor['name'], item['name'], adjustments)
        if (actor['_id'], item['_id']) in expected_skills:
            assert sum(adjustments.values()) == expected_skills[actor['_id'], item['_id']], (actor['name'], item['name'])
        checked_skills += 1
winding = actors['cz33T31uYlNeFKCN']
assert sum(next(i['system']['adjustments'] for i in winding['items'] if i['name'] == 'Dodge').values()) == 65
print(f'PASS: CoC7 computes numeric adjustments for all {checked_skills} skills across {len(actors)} actors; kit totals are preserved.')
huaide = actors['xc7QcTurfhRYV5zh']
assert huaide['system']['attribs']['armor']['value'] == 3
assert sum(next(i['system']['adjustments'] for i in huaide['items'] if i['name'] == 'Fighting (Brawl)').values()) == 50
assert sum(next(i['system']['adjustments'] for i in huaide['items'] if i['name'] == 'Dodge').values()) == 70
new_scenes = {scene['_id']: scene for scene in new['scenes']}
for before in old['scenes']:
    if before['name'].startswith('S1 · '):
        after = new_scenes[before['_id']]
        before['description'] = after['description']
        before.update(playlist=None, playlistSound=None)
        before['flags']['gongruo-session0']['niuBattleMusic'] = after['flags']['gongruo-session0']['niuBattleMusic']
        before['flags']['gongruo-session0']['niuConvoy'] = after['flags']['gongruo-session0']['niuConvoy']
        before['flags']['gongruo-session0']['niuReinforcements'] = after['flags']['gongruo-session0']['niuReinforcements']
        before['flags']['gongruo-session0']['niuCombatSides'] = after['flags']['gongruo-session0']['niuCombatSides']
        old_token_ids = {token['_id'] for token in before['tokens']}
        before['tokens'].extend(t for t in after['tokens'] if 'Mongol reinforcement horseman' in t['name']
                                and t['_id'] not in old_token_ids)
        for token in before['tokens']:
            name = token['name']
            if 'General Niu' in name or ('Prisoner ' in name and 'Prisoner 2.2' not in name):
                token.update(hidden=False, sort=1)
            elif 'Escort horseman' in name or 'Escort foot soldier' in name or 'Ling Xuchun' in name:
                token['hidden'] = False
new_journals = {j['_id']: j for j in new['journal']}
for journal in old['journal']:
    for page in journal['pages']:
        if page['name'] in ('街口 Street Crossing', 'Planning the rescue'):
            current = next(p for p in new_journals[journal['_id']]['pages'] if p['_id'] == page['_id'])
            page['text']['content'] = current['text']['content']
        elif page['name'] == '前街 Front Street':
            page['text']['content'] = page['text']['content'].replace(
                " the monk: use Du's numbers plus armour 2 and the kasaya.",
                ' the monk (Keeper ruling): HP 16, Brawl 50, Dodge 50, armour 3. The golden kasaya prize still grants armour 2 and fire immunity.')
        elif page['name'] == '人物 Campaign NPCs':
            page['text']['content'] = page['text']['content'].replace(
                'as Du; armour 2; Iron Shirt', 'HP 16, Brawl 50, Dodge 50, armour 3 (Keeper ruling)')
        elif page['name'] == '规则卡 Set-piece rules':
            page['text']['content'] = page['text']['content'].replace(
                'with the tower blocking the road, no reinforcements arrive.',
                'the fallen tower cuts off reinforcements on the north approach.')
        if page['name'] in ('前街 Front Street', '人物 Campaign NPCs'):
            page['text']['content'] = page['text']['content'].replace(
                'HP 16, Brawl 50, Dodge 50, armour 3', 'HP 16, Brawl 50, Dodge 70, armour 3')
playlists = {p['_id']: p for p in new['playlists']}
for playlist in old['playlists']:
    if playlist['name'] == '公若渡河 · Music':
        playlist['description'] = playlists[playlist['_id']]['description']
        (local_sound,) = [s for s in playlists[playlist['_id']]['sounds'] if s['path'].split('/', 2)[2] == LOCAL_MUSIC]
        previous_sound = next((s for s in playlist['sounds'] if s['_id'] == local_sound['_id']), None)
        if previous_sound is None:
            playlist['sounds'].append(local_sound)
        else:
            previous_sound['description'] = local_sound['description']
new_macros = {m['_id']: m for m in new['macros']}
for macro in old['macros']:
    if macro['name'] in ('Collapse the gate-tower', 'Raise the gate-tower (reset)'):
        macro['command'] = new_macros[macro['_id']]['command']
for key, before in old.items():
    if isinstance(before, list):
        by_id = new_scenes if key == 'scenes' else {doc['_id']: doc for doc in new[key]}
        assert len(by_id) == len(new[key]), key
        for doc in before:
            current = by_id.get(doc['_id'])
            assert (current == doc or reviewed_ho4_change(doc, current) or reviewed_temple_change(doc, current)
                    or wineshop_cast_change(doc, current)), (key, doc['name'])
    else:
        assert new[key] == before, key

before_module = json.loads(subprocess.check_output(['git', 'show', f'{ref}:module.json'], cwd=root))
after_module = json.loads((root / 'module.json').read_text())
if unchanged_adventure and before_module == after_module:
    print('PASS: Adventure documents and module version match the reference.')
else:
    assert tuple(map(int, after_module['version'].split('.'))) > tuple(map(int, before_module['version'].split('.')))
    print('PASS: Existing document IDs are stable and the module version increased.')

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
assert scene['playlist'] is None and scene['playlistSound'] is None
music = scene['flags']['gongruo-session0']['niuBattleMusic']
assert music['sound'] == local_sound['_id'] and local_sound in playlists[music['playlist']]['sounds']
assert all(s['playlistSound'] != local_sound['_id'] for s in new['scenes'])
assert local_sound['name'].startswith('吾往矣 (Wu Wang Yi)') and local_sound['repeat']
sound_digest = hashlib.sha256(b'sound:local/wu_wang_yi.ogg').digest()
assert local_sound['_id'] == ''.join(alphabet[b % len(alphabet)] for b in sound_digest[:16])
for playlist in playlists.values():
    for sound in playlist['sounds']:
        asset = sound['path'].split('/', 2)[2]
        assert asset == LOCAL_MUSIC or (root / asset).is_file(), asset
print('PASS: S1 starts without a playlist or sound; Wu Wang Yi is reserved for the tower macros.')
digest = hashlib.sha256(b'scene:crossing:niu-rescue').digest()
assert scene['_id'] == ''.join(alphabet[b % len(alphabet)] for b in digest[:16])
assert (scene['width'], scene['height'], scene['grid']['size']) == (1536, 1024, 64)
assert scene['grid']['type'] == 1
assert scene['background']['src'].endswith('/street_niu_approach.webp')
assert scene['levels'][0]['background'] == scene['background']
with Image.open(root / scene['background']['src'].split('/', 2)[2]) as art:
    assert art.size == (scene['width'], scene['height'])

journal = next(j for j in new['journal'] if j['_id'] == scene['journal'])
page = next(p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'])
flags = scene['flags']['gongruo-session0']
assert page['name'] == '街口 Street Crossing'
assert flags == {'journal': journal['_id'], 'page': page['_id'], 'heading': '15 January, noon: the rescue of Niu',
                 'niuBattleMusic': music, 'niuConvoy': flags['niuConvoy'], 'niuReinforcements': flags['niuReinforcements'],
                 'niuCombatSides': flags['niuCombatSides']}
combat_sides = {actors[actor_id]['name']: side for actor_id, side in flags['niuCombatSides'].items()}
assert len(combat_sides) == 17
assert sum(side == 'mongol' for side in combat_sides.values()) == 5
assert [name for name, side in combat_sides.items() if side == 'noncombatant'] == ['兀良哈·脱欢 General Toghan']
assert not any(name in combat_sides for name in ('牛富 General Niu', '越南柯 Doctor Yue, the Hollow Physician'))
assert flags['heading'] in page['text']['content']
assert 'reinforcements arrive after five rounds (pp. 28–29)' in page['text']['content']
assert 'old reinforcement group marker hidden' in scene['description']
assert 'visible in the middle cart (cart 2)' in scene['description'] and '1D3 as in the book (p. 28)' in scene['description']
assert 'secret 1D3 roll' in page['text']['content'] and 'starts visible in the middle cart' in page['text']['content']
assert 'DEX 45, HP 12, DB +1D4, Dodge 40, Bow 45 and Armour 2. Brawl: foot 40, horse 45.' in page['text']['content']
for notes in (scene['description'], page['text']['content']):
    assert '吾往矣 (Wu Wang Yi)' in notes and LOCAL_MUSIC in notes and 'S1 has no music' in notes
    assert '“Collapse the gate-tower” starts' in notes and '“Raise the gate-tower (reset)” stops it' in notes
    assert '车队入场 Convoy rides in' in notes and 'halts it in place' in notes
    assert 'no automatic reinforcements' in notes and '援军到 Reinforcements arrive' in notes
    assert 'March speed (grid squares per second)' in notes and '0.625' in notes
    assert 'Time Stop freezes both groups; unpause to resume from the same spot' in notes
    assert 'Auto-resolve NPC turns' in notes and 'NPC回合 NPC round' in notes
    assert 'all six horsemen and eight foot soldiers are visible' in notes
    assert 'leads the convoy in addition to the escort on p. 28' in notes
    assert 'STR 75 DEX 60 POW 50 CON 70 APP 55 SIZ 80 INT 50 · HP 15 DB +1D4 · Brawl/Sabre 75, Dodge 70, Spot 60.' in notes
assert 'corner placement, galleries' in scene['description'] and 'invented staging' in scene['description']
rules = next(j for j in new['journal'] if j['name'] == '规则卡与文书 · Rules cards & handouts')
card = next(p for p in rules['pages'] if p['name'] == '规则卡 Set-piece rules')['text']['content']
assert 'the fallen tower cuts off reinforcements on the north approach' in card
assert 'then Mongol reinforcements arrive' not in card
print('PASS: S1 uses its namespaced ID, separate background, and the 15 January GM journal heading.')

tokens = scene['tokens']
assert len({t['name'] for t in tokens}) == len(tokens)
all_ids = [t['_id'] for s in new['scenes'] for t in s['tokens']]
assert len(set(all_ids)) == len(all_ids)
grid = scene['grid']['size']
width, height = scene['width'], scene['height']
left, top = [math.ceil(s * scene['padding'] / grid) * grid for s in (width, height)]
tiles = {t['flags']['gongruo-session0']['niuTower']: t for t in scene['tiles']}
assert len(scene['tiles']) == 2 and set(tiles) == {'standing', 'fallen'}
for state, tile in tiles.items():
    assert tile['hidden'] == (state == 'fallen') and tile['locked']
    assert tile['texture']['anchorX'] == tile['texture']['anchorY'] == 0
    assert (tile['x'] - left, tile['y'] - top, tile['width'], tile['height']) == (282, 63, 378, 335)
    assert tile['texture']['src'].endswith(f'/street_niu_tower_{state}.webp')
    with Image.open(root / tile['texture']['src'].split('/', 2)[2]) as overlay:
        assert overlay.size == (tile['width'], tile['height'])
        assert overlay.getchannel('A').getextrema() == (0, 255)
print('PASS: Standing and fallen tower tiles align on the approach; only the standing tile starts visible.')
for token in tokens:
    assert token['actorId'] in actors and (root / token['texture']['src'].split('/', 2)[2]).is_file()
    right = left + width
    if 'Mongol reinforcement horseman' in token['name']:
        assert token['hidden'] and right <= token['x'] <= right + left - token['width'] * grid, token['name']
    else:
        assert left <= token['x'] <= right - token['width'] * grid, token['name']
    assert top <= token['y'] <= top + height - token['height'] * grid, token['name']


def named(part):
    return [t for t in tokens if part in t['name']]


def within(token, x0, y0, x1, y1):
    x, y = token['x'] - left, token['y'] - top
    return x0 <= x <= x1 - token['width'] * grid and y0 <= y <= y1 - token['height'] * grid


(niu,) = named('General Niu')
(spare,) = named('Prisoner 2.2')
assert not niu['hidden'] and spare['hidden'] and within(spare, 300, 770, 600, 900)
for i in range(1, 4):
    (cart,) = named(f'Cage cart {i}')
    (horse,) = named(f'Draught horse {i}')
    assert not cart['hidden'] and not horse['hidden'] and horse['x'] > cart['x']
    assert within(cart, 580, 420, 1536, 695) and within(horse, 580, 420, 1536, 695)
    prisoners = [p for p in named(f'Prisoner {i}.') if p != spare]
    if i == 2:
        prisoners.append(niu)
    assert len(prisoners) == 3
    for p in prisoners:
        assert not p['hidden']
        assert (p['elevation'], p['sort']) > (cart['elevation'], cart.get('sort', 0))
        assert cart['x'] <= p['x'] <= cart['x'] + (cart['width'] - p['width']) * grid
        assert cart['y'] <= p['y'] <= cart['y'] + (cart['height'] - p['height']) * grid
assert len(named('Cage cart')) == len(named('Draught horse')) == 3
assert len(named('Prisoner')) == 9
(toghan,) = named('General Toghan')
(lead_horseman,) = named('Escort horseman 1')
assert toghan['actorId'] == TOGHAN_ID and not toghan['hidden']
assert within(toghan, 1383, 420, 1536, 695)
for follower in named('Escort ') + named('Draught horse') + named('Cage cart'):
    assert toghan['x'] > follower['x']
    if not follower['hidden']:
        assert (toghan['x'] >= follower['x'] + follower['width'] * grid
                or toghan['y'] >= follower['y'] + follower['height'] * grid
                or follower['y'] >= toghan['y'] + toghan['height'] * grid)
assert not lead_horseman['hidden'] and toghan['y'] == lead_horseman['y']
print('PASS: General Toghan is visible at the head of the convoy, ahead of its lead horseman.')
for part, count, base_name, brawl in (
        ('Escort horseman', 6, '蒙古骑兵 Mongol horseman', 45),
        ('Escort foot soldier', 8, '蒙古士兵 Mongol soldier', 40)):
    group = named(part)
    assert all(within(t, 500, 420, 1536, 695) for t in group)
    assert len(group) == count and all(not t['hidden'] for t in group)
    (actor_id,) = {t['actorId'] for t in group}
    (base,) = [a for a in actors.values() if a['name'] == base_name]
    for actor in (actors[actor_id], base):
        system = actor['system']
        ch = {k: v['value'] for k, v in system['characteristics'].items()}
        assert ch == dict(str=60, con=60, siz=70, dex=45, app=45, int=45, pow=50, edu=40)
        hp = system['attribs']['hp']
        assert hp['value'] == hp['max'] == 12
        if actor is not base:
            assert hp['auto'] is False
        assert system['attribs']['armor']['value'] == 2
        assert db_build(ch['str'] + ch['siz'])[0] == '+1D4'
        skills = {i['name']: skill_value(i, ch) for i in actor['items'] if i['type'] == 'skill'}
        assert skills['Dodge'] == 40 and skills['Firearms (Bow)'] == 45
        assert skills['Fighting (Brawl)'] == skills['Fighting (Sword)'] == brawl
print('PASS: Both S1 escorts use the kit’s Mongol soldier stats, with fixed HP 12 and foot Brawl 40 / horse Brawl 45.')

for part in ('Nameless Fang', 'Du Hillwatch', 'Winding Stream', 'Tower Jiang',
             'Loft Jiang', 'Song Zeyi', 'reinforcements (group marker)', 'God-Arm Bow'):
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
reinforcement_route = flags['niuReinforcements']
assert reinforcement_route['entryX'] == left + width
riders = {t['_id']: t for t in named('Mongol reinforcement horseman')}
assert len(riders) == len(reinforcement_route['riders']) == 12
assert set(riders) == {rider['id'] for rider in reinforcement_route['riders']}
blockers = [t for t in tokens if not t['hidden']]
for point in reinforcement_route['riders']:
    rider = riders[point['id']]
    assert rider['actorId'] == named('Escort horseman')[0]['actorId']
    assert (point['homeX'], point['y']) == (rider['x'], rider['y'])
    slot = dict(rider, x=point['x'])
    assert within(slot, 1300, 400, width, 696)
    for blocker in blockers:
        assert (slot['x'] + slot['width'] * grid <= blocker['x'] or
                blocker['x'] + blocker['width'] * grid <= slot['x'] or
                slot['y'] + slot['height'] * grid <= blocker['y'] or
                blocker['y'] + blocker['height'] * grid <= slot['y']), (slot['name'], blocker['name'])
    blockers.append(slot)
print('PASS: Twelve kit horsemen start hidden beyond the east edge and block the road without overlapping staged tokens.')
assert sum(actors[t['actorId']]['type'] == 'character' for t in tokens) == 4
for name, position in (('Lu Bluecliff', (340, 400, 575, 525)),
                       ('Shen Pearl', (635, 220, 1000, 385)),
                       ('Xie Cloudmane', (320, 714, 900, 860)),
                       ('Ling Xuchun', (320, 714, 900, 860))):
    (pc,) = named(name)
    assert within(pc, *position) and not pc['hidden'], name
assert not named('Hermit') and not named('Sentry')
print('PASS: The carts and escort fit past the bend, the party covers the corner and galleries, and reinforcements stay hidden beyond the wreckage.')
print('PASS: All nine prisoners render above their carts, including Niu in cart 2; all 14 escort soldiers start visible.')
