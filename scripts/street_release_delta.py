"""Recognize exact rescue release edits in additive district checks."""
import hashlib
import json
from copy import deepcopy


# Each digest covers both complete documents, not just their IDs or approved fields.
REVIEWED_PAIRS = {
    'e4qx4uHyZ0lVZsBO': 'cbd9517438d3c1a0569452fc87cd6740f82cbcbc50e669272b14a1987766c6a8',  # rules card
    'n6hVi1oDQh4No8h9': 'e5e909b23b8db3bbfcdd2e71f446f8754f89c17955521230a7424f01274369ce',  # campaign notes
    'si5Zo8FV4vvEE89S': 'ec3f1bea1667a0edee421f2ef54a1d03a4ab036ce5c4b01787edecfcb7bc83ef',  # S2 notes
    'V1ABzvNY8FCgL3hr': 'd0b0ca7074736d1edba2afa2ca18465c4b0f00c9ebf28351275ccda36e295237',  # S1
    '0rim3HEmnDeQ9eg4': 'ee74a37bc8f29624f4d6f3c5c8ffc82938d214fdce4090dad0306ff604e7c8c0',  # tower reset
}
REVIEWED_PAUSE_PAIRS = {
    'n6hVi1oDQh4No8h9': 'd15482c4f67d52d097b521e584772e90fe4999b05cbd6e0630397d8e8a50d981',  # campaign notes
    'V1ABzvNY8FCgL3hr': '4e0dea812516287feab10f7ace5a0975446cb443b15bb10f2028cd007eab892d',  # S1
    '0rim3HEmnDeQ9eg4': 'a457fc64d7ca2b731669cee34d0ed3c63e41e45e2eb0bdbc73f5517de4cbdab0',  # tower reset
}
REVIEWED_NPC_COMBAT_PAIRS = {
    'n6hVi1oDQh4No8h9': 'e0a7793e86a1d6acf5e0489a72304f292c29d28832350fa5d3f3f0f5f5c5555f',  # campaign notes
    'V1ABzvNY8FCgL3hr': '8a678d48b7d576c516e5f6166ba1c2e50563df108bd290cad439bb34cd2007c2',  # S1
}
REVIEWED_NEXT_TURN_PAIRS = {
    'n6hVi1oDQh4No8h9': '9cff9738172ef30ff87aed0c0dfbc1915cc825190d792621ddc325eb9544bf07',  # campaign notes
    'V1ABzvNY8FCgL3hr': '9ecff0ac79799ccb3b66d2054bc64f115317c0e40f0ba1f956e8220ddbdbd4be',  # S1
}
REVIEWED_NPC_DIAGNOSTIC_PAIRS = {
    'n6hVi1oDQh4No8h9': 'a1f6d6286bebcb44d0de4843af3b232124b1df050807eee2b88cea9ca39bcbb0',
    'V1ABzvNY8FCgL3hr': '5ee554fff957da469589a6d2a30630079b28c8021e65f9c4a909d91dee8d4ae0',
}
REVIEWED_S1_RULING_PAIRS = {
    'n6hVi1oDQh4No8h9': 'ede67b3047b053f5b98d8908c61a68fe187255c42b26b2a4ebfc159a4d2c905a',
    'V1ABzvNY8FCgL3hr': '14acfab3d8a477c45cd1b3a2927f0cd027926e933ce041b08999aa3b0f76bf36',
    'xc7QcTurfhRYV5zh': '54c7b8d46a4798eb82f5902f74cfa430b99bd8398ec27d4f038c93559cd5b46f',
}
REVIEWED_HUAIDE_DODGE_PAIRS = {
    'n6hVi1oDQh4No8h9': 'a1ba8bd46973f3e2bf3e2226caa1f8bf7002e2accbabe850fc3bec7010bb5122',
    'xc7QcTurfhRYV5zh': '85c625748acd5834a0482d27d601251f430aa530c45393de8a58e938d6cfa86c',
}


def with_numeric_skill_bases(actor):
    actor = deepcopy(actor)
    ch = actor['system']['characteristics']
    for item in actor['items']:
        if item['type'] != 'skill':
            continue
        system = item['system']
        base = system['adjustments']['base']
        if base == system['base'] == '1/2*@DEX':
            system['adjustments']['base'] = ch['dex']['value'] // 2
        elif base == system['base'] == '@EDU':
            system['adjustments']['base'] = ch['edu']['value']
    return actor


def migrate_friendly_npc_bars(adventure):
    friendly_ids = set()
    for actor in adventure['actors']:
        prototype = actor['prototypeToken']
        if actor['type'] == 'npc' and prototype['disposition'] == 1 and prototype['displayBars'] in (40, 50):
            friendly_ids.add(actor['_id'])
            prototype['displayBars'] = 50
    for scene in adventure['scenes']:
        for token in scene['tokens']:
            if token['actorId'] in friendly_ids and token['displayBars'] == 40:
                token['displayBars'] = 50


def unchanged_or_reviewed(before, after):
    if before == after:
        return True
    if 'items' in before and 'characteristics' in before.get('system', {}) and with_numeric_skill_bases(before) == after:
        return True
    expected = (REVIEWED_PAIRS.get(before['_id']), REVIEWED_PAUSE_PAIRS.get(before['_id']),
                REVIEWED_NPC_COMBAT_PAIRS.get(before['_id']), REVIEWED_NEXT_TURN_PAIRS.get(before['_id']),
                REVIEWED_NPC_DIAGNOSTIC_PAIRS.get(before['_id']), REVIEWED_S1_RULING_PAIRS.get(before['_id']),
                REVIEWED_HUAIDE_DODGE_PAIRS.get(before['_id']))
    if not any(expected):
        return False
    pair = json.dumps([before, after], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(pair.encode()).hexdigest() in expected
