"""Recognize the exact v0.6.45 → v0.6.46 rescue edits in additive district checks."""
import hashlib
import json


# Each digest covers both complete documents, not just their IDs or approved fields.
REVIEWED_PAIRS = {
    'e4qx4uHyZ0lVZsBO': 'cbd9517438d3c1a0569452fc87cd6740f82cbcbc50e669272b14a1987766c6a8',  # rules card
    'n6hVi1oDQh4No8h9': 'e5e909b23b8db3bbfcdd2e71f446f8754f89c17955521230a7424f01274369ce',  # campaign notes
    'si5Zo8FV4vvEE89S': 'ec3f1bea1667a0edee421f2ef54a1d03a4ab036ce5c4b01787edecfcb7bc83ef',  # S2 notes
    'V1ABzvNY8FCgL3hr': 'd0b0ca7074736d1edba2afa2ca18465c4b0f00c9ebf28351275ccda36e295237',  # S1
    '0rim3HEmnDeQ9eg4': 'ee74a37bc8f29624f4d6f3c5c8ffc82938d214fdce4090dad0306ff604e7c8c0',  # tower reset
}


def unchanged_or_reviewed(before, after):
    if before == after:
        return True
    expected = REVIEWED_PAIRS.get(before['_id'])
    if expected is None:
        return False
    pair = json.dumps([before, after], sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(pair.encode()).hexdigest() == expected
