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
REVIEWED_TEMPLE_PAIRS = {
    '4NDNnhnUTcyt2Acj': 'cc97dbed77fd618ebfb136db431a84627e13f45cbde68ad7f871cd5ce3dd160e',
    'HYDq12WAiPjYzwwW': '60e0e1e63e4ffd9ff377a880cc83f5669ffeb4979fba5d7de32259a4df01ba57',
    'n6hVi1oDQh4No8h9': '506e5a5b44148bec78e517cda1d0933351eae671114860d9d722428d6e6a9a10',
    'DTZqtwTQ7pzBk69h': '091987372797b7dd4e10391b42f27ac082578ba191dc6ad87018c9da30ed82f9',
}
REMOVED_TEMPLE_TOKEN_PATHS = {
    f'adventure/j3PDAbZmhwquadWd/scenes/DTZqtwTQ7pzBk69h/tokens/{token_id}'
    for token_id in ('3a9ulzsN4gAH9aBf', '9BhzqDhbbvxe1iux')
}

def wineshop_cast_change(before, after):
    if before['_id'] != 'v9FdWlgx7o4kv2Eh' or after is None:
        return False
    pair = json.dumps([before, after], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(pair.encode()).hexdigest() == 'e201324767db0830980b545226a3461d21e6ee9b41812c12f36cd7aea0982bc8'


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


REVIEWED_HO4_PAIRS = {
    '3vzF0fwW7TBzP8zs': '734b21d6ffc268a54300841495ae1b2477af32b36e4dff9f45a209562b3ab1fe',  # 0
    'prL5UtKta9cXOJa2': '8518f241a5c70bc81851059815d0798df9747f5a58551a4cb0f5952ee86a7b6c',  # 0a
    'qKFUWwxwyzrugncJ': 'e39d102b89a7a0edee7fa5e7343e8e79b0787ae9178ffa4446b915daea69c49e',  # 0c
    'ZRjpg4xbna3cLcnN': 'e54aca2ccf4cb70e4340817636565f04417d7f5b8e843d9ac60b4f75db80753f',  # 1
    'dhEN6XyCdeZih8kp': '2d19ae1c664dd842a39efcd8bdd847c4dcec52de272a085684375e01066d55df',  # 2
    'hQYhhQytNrF9CYjp': '8e108574aa57cad88df157d5403cfc586c9353699cbd274feb809657464b5160',  # 3
    'UNDtCrupcyKA0yaq': '9efba64c8816bcbe14d6e011b9b4ba477e6beba5786e019ee4571f12b11410e0',  # 4
    '84VdBZq8Qyha7Olg': '1cce2487156a9f552d95da4b668875244fee33c42f5b2a2311c27707d9230d6b',  # 5
    'OoLHnajeVMjqArah': '5544c23b1e3d67a1d1b6782622d1155b52dc4250710d38a2c0549a10ebd979f8',  # 6
    '43x3N3MiZgj1bOdq': 'a457e4ad51adf4dc560abc9d3a0759d87539d34a569d7f23e64f98e53f9c4fbb',  # 7
    'vjeNc4tI45M1TD53': '1f5a9139f2fb2a8d733b2c018a44a52184608149efe497ed9160437298bbbd2b',  # 8
    'gvFWVQkFynNa3kJO': '8a368eb24a8d4117401915808875c1be48b268a83c43dc4a705eca3540fe3986',  # 8a
    'L2kH9prksDxcJeVS': 'f2893680c0cacd426479a9d38119ff860837ee0e491f310ff4217ded8fdb98e5',  # 9
    'DTZqtwTQ7pzBk69h': '274bacfc2763ab938448c02197222deec24a367e77bc8975e61e8831b70c8931',  # 10
    'XmLTAUhnix3lUXEa': 'f81a00df7674a0315047dc5eeeefdb1829ce958f39f8eb328fd4b2d9b6109059',  # 11
    'wkpaChaejjJaZTNR': 'a0002b8b230636e66c2a3cc39d8c0742049eef50679d51209b872e9efa0a6bf5',  # 12
    'W5yoGmhzgJ1eiYPt': '6877b897e5dd8f1b1801ea9acc749fd584ce7cfdc3fad94c77b05020a6fbe92a',  # 13
    'rQY9OwgfZgJodFzn': '361179f86345f888c07cdddbf25faf14d968bcc625e4b06f36c153109189fa58',  # 14
    'NWzNett6nQGIEsvr': 'ea6eeefe108dfeef556df55ab14118c9583d350405919bb12a7d8d9821823016',  # 15
    'CbMlWddoRRN6zLlp': '57103e5249bebf0fddeecbbd81523abf4c4a081e4fd2a359f50e98aa344c9745',  # R1
    'xdz729UwK8W7jxHn': '336b9cbbc690d1ac3c7df2a6f6f5362e26c5d186792963f43d997550a1ce5535',  # 16
    'IfPDDys8Ev4umDal': 'fa8479c517b4bd964b55bbebcfae2c181d5028bd07e4bf0866162b62ad9d6553',  # R2
    'ye7iggxq3TeefXSP': '3b9a30954f370b573cdca9d7e02a97a25677c5970f50d60fd8c902ca2ea4ed14',  # 17
    'H2rJl445eVO6S59b': '901111e6a72f063271741610274e1a6a8ac9146ebff22459636f37e3fefba1a5',  # M1
    'UJY2J0MIfNBFqct5': 'f006fbb06e7c767a37c148bcdc55463359adca3fc6288f311c69c2688c8a0930',  # M2
    'bTzqKNAYdTcAxizb': 'de995083861453707f531a0c5a5b4c3b6b1966ac652660fc44c5ba0116f12187',  # M3
    'bAnlqWx8dt1VdVHi': 'c52a54d8014556512f1b851831f3e0d75cb1b161a8ce88fa77971950895c7e9a',  # B1
    'vbDcWTed64bUquSo': '026844c38b93443514b7619b8c3d62545a0eeba10c598d5c6400b716e25b0a46',  # B2
    'OT4sfBaSUTWxU9Jc': 'cddad2762dd6ec3ef5bd34ea10f35d1c06e588035231e8b5b3a184e3dd7afc2f',  # B3
    'Szolgq3TqIPZWA0H': 'e1c88e2ca92d6b3e6e82f49ade32741b4df48ed0a6e37587917ce559839d83ea',  # F1
    '71SjXuAzbagCdfaJ': '5315080f4187049632dc97974a4226b80ca8f9ab2488b826e09e8cc6455174b5',  # F2
    'pFRAB0RcmSQpUuNN': '9fcbd38942cdd1f08a9af6f5f9f9b01ed0ebb526fe6850caed0dd227fcd504f6',  # F3
    'v9FdWlgx7o4kv2Eh': '21025034e67a93da0a830f36c13f3755caf4b06cea7a14d5d83d5c5e94764d36',  # F4
    'V1ABzvNY8FCgL3hr': 'c333d31aa1dd2c05db733e87ddf72d92f16236d4eab5983fbf5fbfe9dc7588e2',  # S1
    'bWHI2dkvPP4CdxrF': 'b1e8094c663b2ea54938f109edbb5c90edf8f0a9a49f1310214946536469d25b',  # F5
    'fDbsTL1HTl1BpLXA': 'cb1d89b2ddbe5aafcc0280626941365086b115a23cfc1e74d900004acd0af126',  # S2
    'HYDq12WAiPjYzwwW': 'd0c10eba159b715216ed3b14a55f5da1cd48900dc0fd3e094892103269a11a0d',  # 玩家入门 · Player Primer
    'n6hVi1oDQh4No8h9': 'e7713c7fb261240524f08b60cef43d7a93163944179368f41587fc5e3b61e858',  # 主持人 · GM: Campaign (Days 1–6)
    'i2XSA1ZyGaGENqeb': '4b6b0315b66bcf9200481aa047eaf229fcabd6a42f101a1927dfe55c2b75c2bd',  # GM: The Autumn Chase 秋筠
}


def reviewed_ho4_change(before, after):
    digest = REVIEWED_HO4_PAIRS.get(before['_id'])
    if not digest or after is None:
        return False
    pair = json.dumps([before, after], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(pair.encode()).hexdigest() == digest


def reviewed_temple_change(before, after):
    digest = REVIEWED_TEMPLE_PAIRS.get(before['_id'])
    if not digest or after is None:
        return False
    pair = json.dumps([before, after], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(pair.encode()).hexdigest() == digest


def unchanged_or_reviewed(before, after):
    if before == after:
        return True
    if (reviewed_ho4_change(before, after) or reviewed_temple_change(before, after)
            or wineshop_cast_change(before, after)):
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
