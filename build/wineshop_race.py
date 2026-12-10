from autumn_chase import HAZARDS, HEIGHT, MOVEMENT, SPEED_CHECK, TOKEN_SIZE, WIDTH, move_cost, pixel_bounds, pixels

KEY = 'front:wineshop-race'
NAME = 'F6 · Wineshop Rooftop Race 酒肆轻功赛'
JOURNAL = 'GM: Wineshop Rooftop Race 酒肆轻功赛'
HEADING = 'From the Wineshop to the red pennant'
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
    ('Tiled ridge', ('瓦脊',), ('Climb',)),
    ('Red pennant', ('红旗',), ('Jump',)),
)
STOPS = (
    ((495, 571), (489, 641), (520, 580)),
    ((564, 551), (578, 579), (573, 566)),
    ((609, 506), (594, 449), (628, 516)),
    ((688, 492), (693, 534), (710, 501)),
    ((770, 508), (779, 450), (785, 520)),
    ((864, 473), (907, 427), (882, 484)),
)
REVEAL_WINDOWS = {4: (608, 482, 756, 600), 5: (685, 437, 845, 550), 6: (768, 414, 974, 525)}


def slots(stop):
    x, y = pixels(STOPS[stop - 1][2])
    return ((x - 72, y), (x + 4, y))


def overlay_art(stop):
    return f'wineshop_race_stop_{stop}.webp'


def overlay_bounds(stop):
    return pixel_bounds(REVEAL_WINDOWS[stop])


def decorate(pens):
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


def keeper_notes(wineshop_id, macro_ids):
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
        '<p><strong>Invented for this table:</strong> This friendly match, the rooftop course, and the use of the '
        'Autumn Chase procedure here are optional table additions, not a contest from the scenario.</p>'
        '<p><strong>Start:</strong> Once the party knows the Wineshop, switch here for the showcase. '
        'Lu Bluecliff 陆青崖 (HO1) and Ling Xuchun 凌序春 (HO4) both begin at <strong>1</strong>. '
        'Each player rolls from their existing sheet. Keep spectators in the Wineshop.</p>'
        '<p><strong>Reveal the route:</strong> Stops 4–6 and their incoming paths start hidden. Run '
        f'{controls["next"]} as anyone first reaches each hidden stop. Use {controls["manage"]} to select a stop, '
        f'{controls["all"]} to show the route all at once, or {controls["reset"]} to cover 4–6 again '
        'without moving tokens. Use a player login on the table TV so unrevealed stops stay hidden.</p>'
        + SPEED_CHECK + ' Keep both racers in the fixed starting positions.</p>'
        + MOVEMENT + ' For equal DEX, higher adjusted MOV goes first; if still tied, randomly set the order once.</p>'
        + HAZARDS + '. A slip costs time, not HP; the racers can scramble back up. No pushed rolls.</p>'
        f'<ol>{locations}</ol>'
        '<p><strong>End:</strong> A successful Jump at 6 lets the racer touch the pennant immediately. '
        'On a failed Jump, put their token at 6 to mark the landing below the pennant, but end their turn without finishing. '
        'Starting on their next turn, pay the usual 1D3 movement-action penalty, carrying any deficit as usual. '
        'Once paid, they touch the pennant without another roll. The first to touch it wins. '
        'The match costs no action round and awards no clue or mechanical prize.</p>'
        f'<p>@UUID[Scene.{wineshop_id}]{{Return to F4: The Wineshop 酒肆}}</p>'
    )
