from PIL import ImageFont

from autumn_chase import HAZARDS, HEIGHT, MOVEMENT, SPEED_CHECK, TOKEN_SIZE, WIDTH, move_cost, pixel_bounds, pixels

KEY = 'front:wineshop-race'
NAME = 'F6 · Wineshop Rooftop Race 酒肆轻功赛'
JOURNAL = 'GM: Wineshop Rooftop Race 酒肆轻功赛'
HEADING = 'From the Wineshop to the red pennant'
TRICKS_TITLE = 'Racing tricks 轻功技巧'
TRICKS_REFERENCE = (
    "Rattle the jars 惊瓮 is used from stop 2. Roll Throw against the rival's Dodge. A win makes the rival's next roll harder.",
    'Cut in 抢道 is used when both share a stop on the roof. Roll DEX against DEX. A win makes the rival skip a turn.',
    "Call for cheers 喝彩 is used on the detour when the rival is there too. Roll Charm against the rival's POW. A win makes the racer's own next roll easier.",
    'Spring off the beam 借梁 is used right after a successful Climb. Roll a Hard Jump. A success moves the racer one extra stop, and a failure costs a turn.',
)
ART = 'wineshop_race.webp'
TITLE = ('Wineshop Rooftop Race', 'FRONT STREET', '前街酒肆', 376, 'BLUECLIFF AND LING ON 1')
INSET = ('wineshop.webp', (460, 512), (207, 138))
MACROS = {
    'next': 'Reveal Next Race Stop',
    'all': 'Reveal Whole Race Route',
    'manage': 'Show or Hide Race Stops',
    'reset': 'Reset Race Route',
}
TRACK = (
    ('Wineshop start', ('酒肆起点',), ()),
    ('Wine jars', ('酒瓮',), ('Jump',)),
    ('Loading beam', ('横梁',), ('Climb',)),
    ('Alley gap', ('窄巷',), ('Jump',)),
    ('Tiled ridge', ('瓦脊',), ('Climb from 4',)),
    ('Red pennant', ('红旗',), ('Jump',)),
    ('Market lane', ('市巷',), ()),
    ('Back stair', ('后梯',), ()),
)
STOPS = (
    ((495, 571), (489, 641), (520, 580)),
    ((564, 551), (578, 579), (573, 566)),
    ((609, 506), (560, 441), (644, 513)),
    ((688, 492), (693, 534), (710, 501)),
    ((770, 508), (809, 390), (751, 528)),
    ((864, 473), (940, 427), (882, 484)),
    ((646, 601), (638, 646), (668, 612)),
    ((760, 606), (787, 643), (786, 617)),
)
REVEAL_WINDOWS = {
    4: (608, 482, 756, 600), 5: (685, 375, 875, 557), 6: (768, 414, 1010, 525),
    7: (581, 490, 725, 705), 8: (635, 490, 873, 708), 9: (595, 345, 788, 520),
}
SHORTCUT = 9
REVEAL_STAGES = ((4, 5, 7, 8, 'shortcut'), (6,))


def paths(red, jade):
    return [
        *((stop, stop - 1, stop, (), red, None) for stop in range(2, 7)),
        (7, 3, 7, ((613, 555),), jade, None),
        (8, 7, 8, (), jade, ((704, 596), 'Safe detour')),
        (8, 8, 5, ((808, 571),), jade, None),
        (SHORTCUT, 3, 5, ((647, 389), (718, 389)), '#8a5730', ((674, 365), 'Hard Jump · 1 move')),
    ]


def slots(stop):
    x, y = pixels(STOPS[stop - 1][2])
    return ((x - 72, y), (x + 4, y))


def overlay_art(stop):
    return 'wineshop_race_shortcut.webp' if stop == SHORTCUT else f'wineshop_race_stop_{stop}.webp'


def overlay_bounds(stop):
    return pixel_bounds(REVEAL_WINDOWS[stop])


def decorate(draw, pens):
    left, top, right, bottom = 62, 1195, 1380, 1692
    draw.rounded_rectangle((left, top, right, bottom), radius=16, fill='#362e27', outline='#e1bf87', width=4)
    font_dir = '/usr/share/fonts/opentype/noto'
    heading = ImageFont.truetype(f'{font_dir}/NotoSerifCJK-Bold.ttc', 45, index=2)
    body = ImageFont.truetype(f'{font_dir}/NotoSansCJK-Regular.ttc', 34, index=2)
    draw.text((left + 30, top + 20), TRICKS_TITLE, font=heading, fill='#e1bf87', anchor='lt')
    y = top + 95
    for number, reference in enumerate(TRICKS_REFERENCE, 1):
        draw.text((left + 30, y), f'{number}.', font=body, fill='#e1bf87', anchor='lt')
        line = ''
        for word in reference.split():
            candidate = f'{line} {word}' if line else word
            if body.getlength(candidate) > right - left - 109:
                draw.text((left + 79, y), line, font=body, fill='#fff0cc', anchor='lt')
                y += 41
                line = word
            else:
                line = candidate
        draw.text((left + 79, y), line, font=body, fill='#fff0cc', anchor='lt')
        y += 56
    assert y <= bottom

    jars = pens[1]
    for point in ((554, 555), (559, 557), (564, 559)):
        x, y = pixels(point)
        jars.ellipse((x - 7, y - 12, x + 7, y + 3), fill='#3d3229', outline='#a08b74', width=1)
        jars.ellipse((x - 6, y - 12, x + 6, y - 7), fill='#873c31', outline='#c08b65', width=1)
    flag = pens[5]
    x, y = pixels((874, 466))
    flag.line((x, y, x, y - 39), fill='#352d25', width=4)
    flag.polygon(((x, y - 39), (x + 32, y - 35), (x + 25, y - 21), (x, y - 26)),
                 fill='#913e2e', outline='#e3bf87', width=2)


def tricks_notes():
    reference = ''.join(f'<li>{reference}</li>' for reference in TRICKS_REFERENCE)
    return (
        f'<h2>{TRICKS_TITLE}</h2>'
        '<p><strong>Invented for this table:</strong> These are optional racing tricks, not scenario rules.</p>'
        f'<ol>{reference}</ol>'
        '<h3>Full rules</h3>'
        '<p>Each racer may attempt each named trick once. A trick costs one movement action '
        'instead of moving, except Spring off the beam. For an opposed roll, compare success levels (Critical, Extreme, Hard, Regular); '
        'break equal successes with the higher tested rating. If both fail or are still tied, the trick has no effect. '
        'Penalty dice from tricks do not stack. No tricks against a racer already recovering under the pennant.</p>'
        '<ul><li><strong>Rattle the jars 惊瓮:</strong> From 2, rattle a lid if the rival is at 2 or 3. Oppose Throw with the '
        'rival’s Dodge. If the thrower wins, the rival takes one penalty die on their next roll in the race.</li>'
        '<li><strong>Cut in 抢道:</strong> While sharing a roof stop (3, 4, or 5), oppose DEX with DEX. If the cutter wins, '
        'the rival skips their next turn. No contact or damage.</li>'
        '<li><strong>Call for cheers 喝彩:</strong> From 7 or 8, if the rival is also on 7 or 8, oppose Charm with their POW. '
        'If the performer wins, gain one bonus die on your own next roll in the race.</li>'
        '<li><strong>Spring off the beam 借梁:</strong> Immediately after a successful Climb into 3 or 5, try a free Hard Jump. '
        'On success, advance one extra stop along a marked route without spending a movement action; resolve any hazard on that leg as usual. '
        'On failure, stay where you are and skip your next turn. This is a separate maneuver, not a pushed roll.</li></ul>'
    )


def keeper_notes(wineshop_id, macro_ids, tricks_uuid):
    controls = {key: f'@UUID[Macro.{macro_ids[key]}]{{{name}}}' for key, name in MACROS.items()}
    locations = ''.join(
        f'<li><strong>{name} ({details[0]}):</strong> {move_cost(rolls)}'
        + (f' — {rolls[0]}' if rolls else '') + '.</li>'
        for name, details, rolls in TRACK
    )
    return (
        '<p><strong>From the scenario:</strong> The Wineshop 酒肆 is a hidden, no-round stop off Front Street 前街, '
        'with black-glazed jars under red cloth. Lightness 轻功 uses Climb 攀爬 and Jump 跳跃. '
        'Huaide’s 怀德 drinking challenge is separate and unchanged.</p>'
        '<p><strong>Invented for this table:</strong> This friendly match, the rooftop course, its fork and racing tricks, '
        'and the use of the Autumn Chase procedure here are optional table additions, not a contest from the scenario.</p>'
        '<p><strong>Start:</strong> Once the party knows the Wineshop, switch here for the showcase. '
        'Lu Bluecliff 陆青崖 (HO1) and Ling Xuchun 凌序春 (HO4) both begin at <strong>1</strong>. '
        'Each player rolls from their existing sheet. Keep spectators in the Wineshop.</p>'
        '<p><strong>Reveal the route:</strong> Only 1–3 start visible. Run '
        f'{controls["next"]} when either racer reaches 3 to show the entire fork, and again when one reaches 5 to show the finish. '
        f'Use {controls["manage"]} to select a stop or the shortcut, '
        f'{controls["all"]} to show the route all at once, or {controls["reset"]} to cover all later sections again '
        'without moving tokens. Use a player login on the table TV so unrevealed stops stay hidden.</p>'
        + SPEED_CHECK + ' Keep both racers in the fixed starting positions.</p>'
        + MOVEMENT + ' For equal DEX, higher adjusted MOV goes first; if still tied, randomly set the order once.</p>'
        + HAZARDS + '. A slip costs time, not HP; the racers can scramble back up. No pushed rolls.</p>'
        '<p><strong>The fork at 3:</strong> Follow the marked arrows; each leg costs one move. Both racers choose independently.</p>'
        '<ul><li><strong>Roof route 屋脊:</strong> 3 → 4 → 5. Jump into 4, then Climb into 5; both are Regular hazards.</li>'
        '<li><strong>Safe detour 绕行:</strong> 3 → 7 → 8 → 5. Take the market lane and back stair; three moves, no rolls.</li>'
        '<li><strong>Long leap 飞跃:</strong> 3 → 5. One move and a Hard Jump. On failure, land on the awning and slide into '
        '7 instead of 5; lose 1D3 movement actions under the normal hazard rule, then proceed along the safe detour.</li></ul>'
        f'<ol>{locations}</ol>'
        f'<p>Open @UUID[{tricks_uuid}]{{{TRICKS_TITLE}}} for the quick reference and full rules.</p>'
        '<p><strong>End:</strong> A successful Jump at 6 lets the racer touch the pennant immediately. '
        'On a failed Jump, put their token at 6 to mark the landing below the pennant, but end their turn without finishing. '
        'Starting on their next turn, pay the usual 1D3 movement-action penalty, carrying any deficit as usual. '
        'Once paid, they touch the pennant without another roll. The first to touch it wins. '
        'The match costs no action round and awards no clue or mechanical prize.</p>'
        f'<p>@UUID[Scene.{wineshop_id}]{{Return to F4: The Wineshop 酒肆}}</p>'
    )
