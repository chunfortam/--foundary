from pathlib import Path

KEY = 'front:wineshop-race'
NAME = 'F6 · Wineshop Rooftop Race 酒肆轻功赛'
JOURNAL = 'GM: Wineshop Rooftop Race 酒肆轻功赛'
HEADING = 'The lightness contest'
ART = 'wineshop_race.webp'
WIDTH, HEIGHT, TOKEN_SIZE = 1600, 960, 46
MACROS = {
    'next': 'Reveal Next Race Stop',
    'all': 'Reveal Whole Race Route',
    'reset': 'Reset Race Route',
}
# Name, check, landing pin, label center, and description of the approach.
STOPS = (
    ('Start line 起点', 'No roll', (230, 777), (181, 877), 'Both racers start in the courtyard.'),
    ('Wine jars 酒瓮', 'Jump', (445, 674), (459, 776), 'Spring across the red-capped jars on the loading platform.'),
    ('Loading beam 横梁', 'Climb', (661, 543), (673, 663), 'Shin up the timber beam to the low awning roof.'),
    ('Alley gap 窄巷', 'Jump', (878, 469), (903, 588), 'Clear the back lane onto the lower roof opposite.'),
    ('Tiled ridge 瓦脊', 'Climb', (1090, 357), (1112, 254), 'Clamber from the lower eaves to the high tiled ridge.'),
    ('Red pennant 红旗', 'Jump', (1337, 286), (1398, 173), 'Leap from the ridge to the flag platform and touch the pennant.'),
)
SLOT_DY = (15, 7, -24, -30, 0, -37)


def slots(stop):
    x, y = STOPS[stop - 1][2]
    return tuple((x + dx, y + SLOT_DY[stop - 1]) for dx in (22, 74))


def overlay_art(stop):
    return f'wineshop_race_stop_{stop}.webp'


def overlay_bounds(stop):
    _, _, (previous_x, previous_y), _, _ = STOPS[stop - 2]
    _, _, (x, y), (label_x, label_y), _ = STOPS[stop - 1]
    slot_y = slots(stop)[0][1]
    return (min(previous_x, x - 18, label_x - 127), min(y - 18, label_y - 31, slot_y),
            max(x + 122, label_x + 127), max(previous_y + 1, y + 18, label_y + 31, slot_y + TOKEN_SIZE + 1))


def keeper_notes(wineshop_id, macro_ids):
    controls = ' · '.join(f'@UUID[Macro.{macro_ids[key]}]{{{name}}}' for key, name in MACROS.items())
    stops = ''.join(f'<li><strong>{name} — {check}:</strong> {detail}</li>' for name, check, _, _, detail in STOPS)
    return (
        '<p><strong>From the scenario:</strong> The Wineshop 酒肆 is a hidden, no-round stop off Front Street 前街, '
        'with black-glazed jars under red cloth. Lightness 轻功 uses Climb 攀爬 and Jump 跳跃. '
        'Huaide’s 怀德 drinking challenge is separate and unchanged.</p>'
        '<p><strong>Invented for this table:</strong> This optional kung fu showcase, the rooftop layout, the '
        'HO1/HO4 match, and all race and timing rules below are table additions, not scenario rules. '
        'There is no prize, clue, damage, or action-round cost.</p>'
        '<p><strong>Start:</strong> Once the party knows the Wineshop, offer Lu Bluecliff 陆青崖 (HO1) and '
        'Ling Xuchun 凌序春 (HO4) a friendly race. Both linked tokens begin on the paired spaces at 1. '
        'Each player rolls for their own investigator using their current sheet. '
        'Leave spectators and the rest of the showcase in F4.</p>'
        '<p><strong>Race:</strong> Each beat, both racers attempt the <em>next</em> numbered stop from their current '
        'position. Reveal it before the leading racer rolls. On a regular success or better, move the token '
        'to that stop. On any failure, stay put; on the next beat, recover and move to that same stop '
        'without rolling. No pushed rolls. First to touch the pennant wins. If both arrive on the same beat, '
        'compare that beat’s success levels (critical, extreme, hard, regular, then recovery); '
        'equal results share the win.</p>'
        f'<ol>{stops}</ol>'
        '<p><strong>Keeper controls:</strong> Show the next stop as needed, reveal the whole route for a briefing, '
        'or reset the route to only stop 1 (move tokens back separately). Use a player login for the table TV '
        'so hidden route tiles stay hidden there.</p>'
        f'<p>{controls}</p><p>@UUID[Scene.{wineshop_id}]{{Return to F4: The Wineshop 酒肆}}</p>'
    )
