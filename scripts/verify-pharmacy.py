"""Check the Pharmacy scene against a git revision (default: origin/main): old IDs kept, new scene and manager present."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'build'))
from print_sheets import mov, skill_value
from street_release_delta import with_numeric_skill_bases

base = sys.argv[1] if len(sys.argv) > 1 else 'origin/main'
old = json.loads(subprocess.check_output(['git', 'show', f'{base}:adventure.json'], cwd=root))
new = json.loads((root / 'adventure.json').read_text())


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
missing = before.keys() - after.keys()
assert not missing, f'Existing IDs removed or changed: {sorted(missing)}'
print(f'PASS: all {len(before)} existing document IDs preserved.')
old_actors = {a['_id'] for a in old['actors']}
added = [a for a in new['actors'] if a['name'] == '药铺掌柜 Pharmacy manager']
assert [a['name'] for a in added] == ['药铺掌柜 Pharmacy manager'], [a['name'] for a in added]
manager = added[0]
assert 'GM convenience' in manager['system']['biography']['personalDescription']['value']
assert manager['prototypeToken']['texture']['src'].endswith('/tokens/pharmacy_manager.webp')
added_scenes = [s for s in new['scenes'] if s['name'].startswith('8a · ')]
assert len(added_scenes) == 1
ph = added_scenes[0]
assert ph['name'].startswith('8a · 药铺') and ph['background']['src'].endswith('/maps/pharmacy.webp')
assert (root / 'assets/maps/pharmacy.webp').exists()
old_ling = next(a for a in old['actors'] if a['name'] in ('凌序春 Ling Xuchun', 'Ling Xuchun 凌序春'))
ling = next(a for a in new['actors'] if a['name'] == 'Ling Xuchun 凌序春')
assert ling['_id'] in old_actors
assert ling['_id'] == old_ling['_id'] and ling['type'] == 'character'
assert ling['system']['characteristics'] == old_ling['system']['characteristics']
assert ling['system']['attribs']['hp']['max'] == 12
assert ling['system']['attribs']['lck']['value'] == 65
print('PASS: Ling’s Luck is 65, as printed on book p. 53.')
assert mov({k: v['value'] for k, v in ling['system']['characteristics'].items()}) == 8
print('PASS: Ling’s printed MOV is 8 when STR equals SIZ.')
assert {a['_id']: with_numeric_skill_bases(a) for a in old['actors'] if a['type'] == 'character' and a['_id'] != ling['_id']} == {
    a['_id']: a for a in new['actors'] if a['type'] == 'character' and a['_id'] != ling['_id']}
skills = {item['name']: item for item in ling['items'] if item['type'] == 'skill'}
ch = {k: v['value'] for k, v in ling['system']['characteristics'].items()}
for name, rating in {
    'Fighting (Sword)': 70, 'Dodge': 60, 'Spot Hidden': 65, 'Climb': 60, 'Swim': 40,
    'Stealth': 70, 'Sleight of Hand': 45, 'Disguise': 60, 'Locksmith': 60, 'Jump': 35, 'Listen': 40, 'Fast Talk': 35,
}.items():
    assert skill_value(skills[name], ch) == rating, name
background, = [bio['value'] for bio in ling['system']['biography'] if bio['title'] == 'Background 背景']
assert 'Dodge lowered to 60 by GM ruling (book 70).' in background
assert 'Swim lowered to 40 by GM ruling (book 60).' in background
assert 'The investigators defeated Autumn 秋筠 and saved Ling Daiqiu 凌代秋 from the Green Rot 绿腐.' in background
assert 'To repay them for saving her brother, Ling Xuchun 凌序春 now rides with them.' in background
assert 'Background per GM.</small>' in background
print('PASS: Ling has Dodge 60 by GM ruling (book 70) and Disguise 60; her other skill ratings are unchanged.')
assert skills['Acupoint Strike 点穴']['system']['adjustments'] == {'base': 10, 'personal': 0}
assert not any('绣花针' in item['name'] for item in ling['items'])
letter, = [j for j in new['journal'] if j['name'] == 'Letter from Ling Xuchun 凌序春']
text = letter['pages'][0]['text']['content']
assert 'You defeated Autumn 秋筠 and saved my brother, Ling Daiqiu 凌代秋, from the Green Rot 绿腐.' in text
assert '绣花针</span> I gave you' in text
town = next(s for s in new['scenes'] if s['name'].startswith('7 · '))
town_ling, = [t for t in town['tokens'] if t['actorId'] == ling['_id']]
assert town_ling['hidden'] and town_ling['actorLink']
print('PASS: Ling is the fourth investigator with preserved book stats, rogue training, and a post-Autumn public letter.')
on_scene = {t['actorId'] for t in ph['tokens']}
assert {manager['_id'], ling['_id']} <= on_scene
assert ph['journalEntryPage'] and ph['flags']['gongruo-session0']['heading'] == 'The pharmacy' and ph['playlistSound']
tea = next(s for s in new['scenes'] if s['name'] == '8 · 茶楼 The Teahouse')
assert tea['sort'] < ph['sort'] and tea['navOrder'] < ph['navOrder']
print(f"NEW scene {ph['_id']}: {ph['name']} ({len(ph['tokens'])} tokens)")
print(f"NEW actor {manager['_id']}: {manager['name']}; Ling Xuchun keeps {ling['_id']}")
