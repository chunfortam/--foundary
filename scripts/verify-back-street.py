"""Verify additive Back Street documents against origin/main."""
import json
import subprocess
from pathlib import Path

from street_release_delta import REMOVED_TEMPLE_TOKEN_PATHS, migrate_friendly_npc_bars, unchanged_or_reviewed

root = Path(__file__).resolve().parents[1]
old = json.loads(subprocess.check_output(['git', 'show', 'origin/main:adventure.json'], cwd=root, text=True)
                 .replace('Du Guanshan', 'Du Hillwatch'))
new = json.loads((root / 'adventure.json').read_text())
migrate_friendly_npc_bars(old)


def documents(value, path='adventure'):
    found = {}
    if isinstance(value, dict):
        if '_id' in value:
            path += '/' + value['_id']
            found[path] = value.get('name', '(unnamed)')
        for key, child in value.items():
            found.update(documents(child, path + '/' + key))
    elif isinstance(value, list):
        for child in value:
            found.update(documents(child, path))
    return found


before, after = documents(old), documents(new)
assert not before.keys() - after.keys() - REMOVED_TEMPLE_TOKEN_PATHS, 'Unexpected IDs removed or changed'
print('PASS: existing document IDs preserved apart from the two retired Temple tokens.')
for key, values in old.items():
    if isinstance(values, list):
        existing = {v['_id']: v for v in new[key] if isinstance(v, dict) and '_id' in v}
        for value in values:
            if isinstance(value, dict) and '_id' in value:
                assert unchanged_or_reviewed(value, existing[value['_id']]), (key, value.get('name'))
    else:
        assert new[key] == values, key
print('PASS: existing documents match apart from reviewed changes, including friendly NPC bars.')
actor_names = {'求救老妇 Old woman begging for help', '七宝行掌柜 Seven Treasures manager', '七宝行伙计 Seven Treasures assistant'}
added_actors = [a for a in new['actors'] if a['name'] in actor_names]
scene_keys = ('B1', 'B2', 'B3')
added_scenes = [s for key in scene_keys for s in new['scenes'] if s['name'].split(' · ')[0] == key]
assert len(added_actors) == len(added_scenes) == 3
assert {a['name'] for a in added_actors} == actor_names
for actor in added_actors:
    assert 'GM convenience' in actor['system']['biography']['personalDescription']['value']
    assert actor['items'] == []
    for src in (actor['img'], actor['prototypeToken']['texture']['src']):
        assert (root / src.split('/', 2)[2]).is_file(), src
for scene, number, count, heading in zip(added_scenes, ('B1', 'B2', 'B3'), (8, 10, 6), ('The Guildhall', 'The burning house', 'Seven Treasures jeweller')):
    assert scene['name'].startswith(number + ' · ')
    assert (scene['width'], scene['height'], scene['grid']['size']) == (1536, 1024, 64)
    assert len(scene['tokens']) == count
    assert scene['flags']['gongruo-session0']['heading'] == heading
    page = next(p for j in new['journal'] for p in j['pages'] if p['_id'] == scene['journalEntryPage'])
    assert page['name'] == '后街 Back Street'
    assert sum(t['hidden'] for t in scene['tokens']) == {'B1': 1, 'B2': 5, 'B3': 0}[number]
    for token in scene['tokens']:
        assert 192 <= token['x'] < 1728 and 128 <= token['y'] < 1152
assert added_scenes[1]['environment']['darknessLevel'] == 0.4
print('PASS: Back Street documents: 3 actors, 3 scenes, 3 scene levels, 24 tokens.')
print('PASS: scene dimensions, token counts/visibility/bounds, assets, empty inventories and Back Street journal headings verified.')

for collection in ('actors', 'scenes'):
    ids = [doc['_id'] for doc in new[collection]]
    names = [doc['name'] for doc in new[collection]]
    assert len(ids) == len(set(ids)), collection
    assert len(names) == len(set(names)), collection
token_ids = [t['_id'] for s in new['scenes'] for t in s['tokens']]
assert len(token_ids) == len(set(token_ids))
scene_keys = [s['name'].split(' · ')[0] for s in new['scenes']]
assert len(scene_keys) == len(set(scene_keys))
for scene in new['scenes']:
    names = [t['name'] for t in scene['tokens']]
    assert len(names) == len(set(names)), scene['name']
actor_ids = {a['_id'] for a in new['actors']}
assert all(t['actorId'] in actor_ids for s in added_scenes for t in s['tokens'])
assert {s['name'].split(' · ')[0] for s in added_scenes} == {'B1', 'B2', 'B3'}
assert not {'21', '22', '23'} & {s['name'].split(' · ')[0] for s in new['scenes']}
print('PASS: B1–B3 keys are district-specific; all scene/actor names and IDs and token IDs are unique; actor references resolve.')
print('PASS: scene keys are unique across all districts; token names are unique within each scene (shared actors may recur across scenes).')
