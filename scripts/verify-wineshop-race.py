import json
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'build'))
import wineshop_race as race

adventure = json.loads((root / 'adventure.json').read_text())
module = json.loads((root / 'module.json').read_text())['id']
scene, = (s for s in adventure['scenes'] if s['name'].startswith('F6 · '))
ordered = sorted(adventure['scenes'], key=lambda s: s['sort'])
wineshop = ordered[ordered.index(scene) - 1]
assert wineshop['name'].startswith('F4 · ')
assert scene['sort'] == scene['navOrder'] > wineshop['navOrder']
assert (scene['width'], scene['height'], scene['padding'], scene['grid']['type']) == (race.WIDTH, race.HEIGHT, 0, 0)
assert scene['levels'][0]['background'] == scene['background']


def art(texture):
    return Image.open(root / texture['src'].removeprefix(f'modules/{module}/'))


assert art(scene['background']).size == (race.WIDTH, race.HEIGHT)
actors = {a['_id']: a for a in adventure['actors']}
tokens = scene['tokens']
assert len(tokens) == 2 and tokens[0]['actorId'] != tokens[1]['actorId']
for token, (x, y), name in zip(tokens, race.slots(1), ('Lu Bluecliff', 'Ling Xuchun')):
    actor = actors[token['actorId']]
    assert name in actor['name'] and actor['type'] == 'character'
    assert token['actorLink'] and not token['hidden'] and (token['x'], token['y']) == (x, y)

tiles = scene['tiles']
assert [t['flags'][module].get('chaseStop', 'shortcut') for t in tiles] == [4, 5, 6, 7, 8, 'shortcut']
assert tiles[-1]['flags'][module] == {'chaseShortcut': True}
for stop, tile in zip(race.REVEAL_WINDOWS, tiles):
    left, top, right, bottom = race.overlay_bounds(stop)
    assert 0 <= left < right <= race.WIDTH and 0 <= top < bottom <= race.HEIGHT
    assert (tile['x'], tile['y'], tile['width'], tile['height']) == (left, top, right - left, bottom - top)
    assert tile['hidden'] and tile['locked'] and tile['level'] == scene['initialLevel']
    texture = tile['texture']
    assert (texture['anchorX'], texture['anchorY']) == (0, 0)
    image = art(texture)
    assert image.size == (tile['width'], tile['height'])
    assert image.mode == 'RGBA' and image.getchannel('A').getextrema() == (0, 255)

journal, = (j for j in adventure['journal'] if j['_id'] == scene['journal'])
page, = (p for p in journal['pages'] if p['_id'] == scene['journalEntryPage'])
assert journal['ownership']['default'] == 0
notes = page['text']['content']
assert 'From the scenario' in notes and 'Invented for this table' in notes
assert f'@UUID[Scene.{wineshop["_id"]}]' in notes
stops = [notes.index(f'{name} ({details[0]})') for name, details, _ in race.TRACK]
assert stops == sorted(stops)
assert all(rule in notes for rule in (race.SPEED_CHECK, race.MOVEMENT, race.HAZARDS))
assert {(a, b) for _, a, b, *_ in race.paths('red', 'jade')} == {
    (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (3, 7), (7, 8), (8, 5), (3, 5),
}
assert all(route in notes for route in ('3 → 4 → 5', '3 → 7 → 8 → 5', '3 → 5'))
assert 'Hard Jump. On failure, land on the awning and slide into 7 instead of 5' in notes
tricks, = (p for p in journal['pages'] if p['name'] == 'Racing tricks 轻功技巧')
assert tricks['_id'] != page['_id'] and tricks['ownership']['default'] == -1
assert f'@UUID[JournalEntry.{journal["_id"]}.JournalEntryPage.{tricks["_id"]}]{{{tricks["name"]}}}' in notes
tricks_text = tricks['text']['content']
assert 'Invented for this table' in tricks_text
assert all(trick in tricks_text for trick in ('Rattle the jars', 'Cut in', 'Call for cheers', 'Spring off the beam'))
assert '<ol>' + ''.join(f'<li>{line}</li>' for line in race.TRICKS_REFERENCE) + '</ol>' in tricks_text
full_rules = tricks_text.split('<h3>Full rules</h3>', 1)[1]
assert 'one penalty die on their next roll' in full_rules
assert 'roof stop (3, 4, or 5)' in full_rules and 'the rival skips their next turn' in full_rules
assert 'one bonus die on your own next roll' in full_rules
assert 'advance one extra stop' in full_rules and 'On failure, stay where you are and skip your next turn' in full_rules
finish = notes.split('<strong>End:</strong>', 1)[1].split('</p>', 1)[0]
assert 'successful Jump at 6 lets the racer touch the pennant immediately' in finish
assert 'end their turn without finishing' in finish
assert finish.index('next turn, pay the usual 1D3') < finish.index('Once paid, they touch the pennant')
for name in race.MACROS.values():
    macro, = (m for m in adventure['macros'] if m['name'] == name)
    assert macro['ownership']['default'] == 0 and f'@UUID[Macro.{macro["_id"]}]{{{name}}}' in notes

print('PASS: F6 follows F4, reuses both linked player characters, and starts with the fork and finish hidden on anchored route tiles.')
print('PASS: Keeper-only notes match the numbered course, reuse the Autumn Chase movement and hazard rules, and link all four controls.')
print('PASS: The course has three routes at the fork; Keeper notes cover shortcut failure and the four racing tricks.')
print('PASS: Keeper notes link the private Racing tricks reference and its updated full rules.')
print('PASS: A failed finish jump ends the current turn and requires the movement penalty before the racer may finish.')
