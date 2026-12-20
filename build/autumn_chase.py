from math import atan2, cos, hypot, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
CROP = (400, 295, 1380, 880)
SCALE = 3
WIDTH, HEIGHT = (CROP[2] - CROP[0]) * SCALE, (CROP[3] - CROP[1]) * SCALE
TOKEN_SIZE = 66
REVEAL_WINDOWS = {
    6: (765, 380, 1040, 550),
    7: (695, 490, 945, 665),
    8: (630, 580, 820, 830),
    9: (455, 625, 700, 810),
}
REVEAL_MACRO = 'Reveal Next Chase Stop'
WHOLE_ROUTE_MACRO = 'Reveal Whole Chase Route'
MANAGE_MACRO = 'Show or Hide Chase Stops'
HIDE_MACRO = 'Hide Chase Stops'
SHORTCUT_ART = 'autumn_chase_shortcut.webp'
SHORTCUT_WINDOW = (760, 425, 1100, 720)

# Name, additional context, and roll/outcome as displayed on the map.
TRACK = (
    ('Tea room', (), ()),
    ('Courtyard', ('Dry pool',), ()),
    ('Gallery roof', (), ('Climb or Jump',)),
    ('Stage roof', ('Rotten tiles',), ('DEX', 'Fall: 1D6')),
    ('Festival arch', ('彩楼',), ('Climb or Jump', 'Fall: 1D6')),
    ('Gap over the alley', (), ('Jump', 'Fall: 1D6', 'to street level')),
    ('Front Street', ('Crowd with a Mongol patrol',), ('DEX or Stealth',)),
    ('Riverside alley', (), ()),
    ('The reeds', (), ()),
)

# Coordinates in the painted map: route pin, callout, and token clearing.
STOPS = (
    ((1141, 487), (1253, 476), (1178, 499)),
    ((1065, 442), (1118, 558), (1080, 473)),
    ((1112, 421), (1210, 354), (1140, 419)),
    ((1030, 405), (988, 337), (1005, 427)),
    ((1019, 520), (1016, 608), (1048, 530)),
    ((931, 509), (857, 405), (906, 477)),
    ((800, 596), (794, 510), (824, 622)),
    ((692, 709), (713, 782), (732, 713)),
    ((534, 727), (528, 648), (506, 755)),
)


def pixels(point):
    return ((point[0] - CROP[0]) * SCALE, (point[1] - CROP[1]) * SCALE)


def pixel_bounds(window):
    left, top, right, bottom = window
    return (*pixels((left, top)), *pixels((right, bottom)))


def reveal_bounds(stop):
    return pixel_bounds(REVEAL_WINDOWS[stop])


def reveal_art(stop):
    return f'autumn_chase_stop_{stop}.webp'


def slots(stop):
    x, y = pixels(STOPS[stop - 1][2])
    return tuple((x + dx, y + dy) for dy in (-72, 4) for dx in (-72, 4))


def move_cost(rolls):
    return '1 move plus roll' if rolls else '1 move, no roll'


def starting_tokens():
    party = tuple((key, x, y) for key, (x, y) in zip(('pc1', 'liu', 'pc2', 'pc3'), slots(1)))
    x, y = slots(1)[2]
    return (*party, ('ling_xuchun', x - 76, y), ('autumn', *slots(3)[0]))


SPEED_CHECK = (
    '<p><strong>Speed check:</strong> Each runner rolls CON once. Failure: MOV −1; '
    'Regular or Hard success: no change; Extreme or Critical success: MOV +1. '
    'Use adjusted MOV for this chase only.'
)
MOVEMENT = (
    '<p><strong>Rounds:</strong> Take turns in descending DEX order. Each runner gets '
    '<strong>1 + (their adjusted MOV − the slowest runner’s adjusted MOV)</strong> movement actions per round. '
    'Every location costs 1 move to enter; the map marks which entries also require a roll. '
    'Spend one or two extra actions for one or two bonus dice on a cautious hazard check.'
)
HAZARDS = (
    '<p><strong>Hazards:</strong> Check the roll as each runner enters a marked location. On failure, '
    'they get through but lose 1D3 movement actions (carry any deficit into later rounds)'
)


def keeper_notes():
    locations = []
    for stop, (name, details, rolls) in enumerate(TRACK, 1):
        title = name
        if details:
            title += ' (' + ' '.join(details) + ')'
        outcome = move_cost(rolls)
        if rolls:
            outcome += ' — ' + rolls[0]
            if len(rolls) > 1:
                landing = ' to street level' if len(rolls) > 2 else ''
                outcome += f'; on failure, fall{landing} for 1D6 damage'
        if stop == 9:
            outcome += ' — Autumn escapes'
        locations.append(f'<li><strong>{title}:</strong> {outcome}.</li>')

    return (
        '<p>When Autumn bolts from the Li Family Theatre 李家瓦子, switch to this chase map. '
        '<strong>Start:</strong> Bluecliff, Captain Liu, Shen, Xie and Ling at <strong>1</strong>; Autumn 秋筠 at <strong>3</strong>. '
        'Use these fixed positions; Autumn is already on the gallery roof and does not roll for starting there.</p>'
        '<p><strong>Reveal the route:</strong> Stops 6–9 and the routes to them start hidden. '
        'Use a player account on the table TV; the Keeper’s own view can show hidden tiles. '
        f'Drag <strong>{REVEAL_MACRO}</strong> from the Macros directory to your hotbar. '
        'With this scene open, run it when anyone — Autumn or a pursuer — first reaches each hidden stop (6–9) in order. '
        'It reveals the next hidden stop and its incoming path after the highest visible stop, or starts at 6 if none is visible. '
        'Use the individual controls below if you need to reveal a stop out of order.</p>'
        f'<p>To show or hide a specific stop or the street shortcut on the table TV, run <strong>{MANAGE_MACRO}</strong> '
        'and select it. Use <strong>Hide all</strong> in that dialog or run '
        f'<strong>{HIDE_MACRO}</strong> to hide stops 6–9 and the shortcut again. This does not move any tokens.</p>'
        '<p><strong>Street shortcut (GM invention, not a CoC7 rulebook rule):</strong> When Autumn reaches stop 5, a player may roll '
        '<strong>Navigate, Idea or Spot Hidden</strong> to guess where she is heading. On a success, run '
        f'<strong>{WHOLE_ROUTE_MACRO}</strong> from the Macros directory to reveal stops 6–9, their paths and the shortcut all at once. '
        'Any pursuer still at stop 1 or 2 can then leave by the theatre gate and reach stop 7 for <strong>2 moves, no roll</strong>. '
        'Pursuers already on the roofs must follow the main route stop by stop. A pursuer who reaches 7 before Autumn can wait to cut her off.</p>'
        + SPEED_CHECK + ' Keep the fixed opening positions rather than dropping runners by speed.</p>'
        + MOVEMENT + ' '
        'At the same location, spend an action to try to grab or stop Autumn; sharing a box does not itself catch her.</p>'
        + HAZARDS + ' and suffer the listed '
        'fall damage where applicable. At 6, a failed jump puts them at street level; the route continues at 7.</p>'
        '<ol>' + ''.join(locations) + '</ol>'
        '<p><strong>End:</strong> If Autumn reaches 9 before she is stopped, she disappears into the reeds 芦苇荡. '
        'If they stop her first, return to the theatre notes for the confrontation.</p>'
    )


def scenery(inset_art='theatre.webp', inset_at=(955, 375), inset_size=(624, 416)):
    town = Image.open(MAPS / 'town_base.webp').resize((1400, 933), Image.Resampling.LANCZOS)
    image = town.crop(CROP).resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    inset = Image.open(MAPS / inset_art).resize(inset_size, Image.Resampling.LANCZOS)
    blend = Image.new('L', inset_size)
    ImageDraw.Draw(blend).rounded_rectangle((20, 20, inset_size[0] - 20, inset_size[1] - 20), radius=52, fill=255)
    image.paste(inset, pixels(inset_at), blend.filter(ImageFilter.GaussianBlur(17)))
    return image


def save_overlay(layer, box, destination):
    left, top, right, bottom = layer.getbbox()
    assert box[0] <= left < right <= box[2] and box[1] <= top < bottom <= box[3], (destination, box, layer.getbbox())
    layer.crop(box).save(destination, lossless=True)


def render(output, course=None):
    gold, red, jade = '#e1bf87', '#9c382a', '#3c6157'
    cream, shadow = '#fff0cc', '#362e27'
    stops, track, stop_slots = (STOPS, TRACK, slots) if course is None else (course.STOPS, course.TRACK, course.slots)
    reveal = REVEAL_WINDOWS if course is None else course.REVEAL_WINDOWS
    image = scenery() if course is None else scenery(*course.INSET)
    draw = ImageDraw.Draw(image)
    layers = [Image.new('RGBA', image.size) for _ in range(max(len(stops), max(reveal, default=0)))]
    pens = [ImageDraw.Draw(layer) for layer in layers]
    serif = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
    sans = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
    cjk = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
    fonts = {name: ImageFont.truetype(path, size) for name, path, size in (
        ('title', serif, 74), ('subtitle', sans, 35), ('chinese', cjk, 34),
        ('name', serif, 42), ('cost', sans, 40), ('detail', sans, 34), ('badge', serif, 32),
    )}

    def label(point, value, style, color=cream, anchor='mm', outline=5, pen=None):
        (draw if pen is None else pen).text(point, value, font=fonts[style], fill=color, anchor=anchor,
                  stroke_width=outline, stroke_fill=shadow)

    for inset, width in ((12, 5), (24, 2)):
        draw.rectangle((inset, inset, WIDTH - inset, HEIGHT - inset), outline=gold, width=width)
    title, subtitle, chinese, chinese_x, start = (
        ('The Autumn Chase', 'LI FAMILY THEATRE', '李家瓦子', 443, 'PARTY ON 1  ·  AUTUMN ON 3')
        if course is None else course.TITLE
    )
    label((65, 74), title, 'title', anchor='lm', outline=7)
    label((68, 130), subtitle, 'subtitle', anchor='lm')
    label((chinese_x, 130), chinese, 'chinese', anchor='lm')
    label((68, 179), start, 'subtitle', anchor='lm')
    label((WIDTH - 62, HEIGHT - 63), 'EVERY LOCATION COSTS 1 MOVE', 'subtitle', anchor='rm')
    label(pixels((947, 827)), 'H A N   R I V E R   汉 江', 'chinese', outline=4)

    # Painted patrol silhouettes and onlookers in the open market street.
    for x, y in (((764, 594), (785, 606), (758, 610)) if course is None else ()):
        draw = pens[6]
        px, py = pixels((x, y))
        draw.ellipse((px - 15, py + 5, px + 21, py + 15), fill='#56473d')
        draw.polygon([(px - 17, py + 8), (px - 13, py - 7), (px + 5, py - 6),
                      (px + 10, py - 15), (px + 17, py - 16), (px + 18, py - 6),
                      (px + 12, py - 2), (px + 10, py + 12), (px + 6, py + 12),
                      (px + 7, py + 4), (px - 9, py + 4), (px - 10, py + 12),
                      (px - 14, py + 12)], fill='#443934', outline='#9e8469', width=2)
        draw.line((px - 4, py - 8, px - 6, py - 24, px + 2, py - 30), fill='#773c32', width=5)
        draw.ellipse((px - 10, py - 31, px - 3, py - 23), fill='#3b322c')
    for x, y in (((742, 592), (747, 616), (771, 622), (796, 611), (809, 610), (781, 585)) if course is None else ()):
        draw = pens[6]
        px, py = pixels((x, y))
        draw.ellipse((px - 6, py + 3, px + 9, py + 9), fill='#695747')
        draw.polygon([(px - 4, py - 2), (px - 7, py + 7), (px + 5, py + 6), (px + 4, py - 3)],
                     fill='#8c7160', outline='#4d4038')
        draw.ellipse((px - 4, py - 8, px + 3, py - 2), fill='#493c31')

    if course is not None:
        course.decorate(draw, pens)

    pins = [pin for pin, _, _ in stops]
    paths = (
        [(stop, stop - 1, stop, ((698, 640), (698, 678)) if stop == 8 else (), red, None)
         for stop in range(2, len(stops) + 1)]
        if course is None else course.paths(red, jade)
    )
    for layer, origin, destination, bends, color, caption in paths:
        draw = pens[layer - 1]
        points = [pixels(point) for point in (pins[origin - 1], *bends, pins[destination - 1])]
        end = points[-1]
        for leg, (a, b) in enumerate(zip(points, points[1:])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = hypot(dx, dy)
            vx, vy = dx / length, dy / length
            begin = 34 if leg == 0 else 0
            finish = int(length) - (30 if b == end else 0)
            for offset in range(begin, finish, 31):
                segment = tuple((a[0] + vx * t, a[1] + vy * t) for t in (offset, min(offset + 20, finish)))
                draw.line(segment, fill=cream, width=15)
                draw.line(segment, fill=color, width=9)
            if leg == 0:
                angle = atan2(dy, dx)
                tip = (a[0] + dx * .60, a[1] + dy * .60)
                draw.polygon([tip, *[(tip[0] - 35 * cos(angle + side), tip[1] - 35 * sin(angle + side))
                                     for side in (-.58, .58)]], fill=color, outline=cream, width=3)
        if caption:
            point, text = caption
            label(pixels(point), text, 'detail', outline=4)

    # Delicate ties point from each numbered pin to its nearby cartographic annotation.
    for number, ((pin, callout, _), (_, details, rolls)) in enumerate(zip(stops, track), 1):
        draw = pens[number - 1]
        a, b = pixels(pin), pixels(callout)
        rows = 2 + bool(details) + bool(rolls) + (len(rolls) > 1)
        aim_y = b[1] + (rows - 1) * 39 / 2 if b[1] < a[1] else b[1]
        end = (b[0] + 0.2 * (a[0] - b[0]), aim_y)
        draw.line((a, end), fill=cream, width=7)
        draw.line((a, end), fill='#675244', width=3)

    for number, ((name, details, rolls), (pin, callout, _)) in enumerate(zip(track, stops), 1):
        draw = pens[number - 1]
        x, y = pixels(pin)
        color = red if rolls else jade
        draw.ellipse((x - 30, y - 30, x + 30, y + 30), fill=color, outline=cream, width=5)
        label((x, y - 1), str(number), 'badge', outline=0)
        for sx, sy in stop_slots(number):
            radius = TOKEN_SIZE // 2
            draw.ellipse((sx + 3, sy + 3, sx + 2 * radius - 3, sy + 2 * radius - 3),
                         fill='#44362788', outline='#f4d29bc9', width=3)
        x, y = pixels(callout)
        label((x, y), name, 'name')
        y += 47
        if details:
            label((x, y), details[0], 'chinese' if any(ord(char) > 127 for char in details[0]) else 'detail', '#f5d9ad')
            y += 41
        label((x, y), move_cost(rolls), 'cost', '#ffd6a0' if rolls else '#d6eed5')
        if rolls:
            label((x, y + 42), rolls[0], 'detail')
            if len(rolls) > 1:
                label((x, y + 81), ' '.join(rolls[1:]), 'detail', '#ffd6a0')

    if course is None:
        render_shortcut(output, image.size, label, cream)

    image = image.convert('RGBA')
    bounds = reveal_bounds if course is None else course.overlay_bounds
    art = reveal_art if course is None else course.overlay_art
    for stop, layer in enumerate(layers, 1):
        if stop in reveal:
            save_overlay(layer, bounds(stop), output.with_name(art(stop)))
        else:
            image.alpha_composite(layer)
    image.convert('RGB').save(output, quality=92, method=6)


def render_shortcut(output, size, annotate, cream):
    shortcut = Image.new('RGBA', size)
    draw = ImageDraw.Draw(shortcut)
    route = (STOPS[1][0], (1045, 453), (1044, 478), (1048, 493), (1075, 521),
             (1072, 548), (1030, 562), (965, 581), (843, 589), STOPS[6][0])
    points = [pixels(point) for point in route]
    direction = '#356b60'
    for leg, (a, b) in enumerate(zip(points, points[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dy)
        begin = 33 if leg == 0 else 0
        finish = int(length) - (31 if b == points[-1] else 0)
        for offset in range(begin, finish, 28):
            dash = [(a[0] + dx * t / length, a[1] + dy * t / length) for t in (offset, min(offset + 17, finish))]
            draw.line(dash, fill=cream, width=15)
            draw.line(dash, fill=direction, width=9)
        if leg in (4, 7):
            angle = atan2(dy, dx)
            tip = (a[0] + dx * .6, a[1] + dy * .6)
            draw.polygon([tip, *[(tip[0] - 34 * cos(angle + side), tip[1] - 34 * sin(angle + side))
                                 for side in (-.58, .58)]], fill=direction, outline=cream, width=3)
    x, y = pixels((900, 649))
    tie = (pixels((923, 584)), (x, y - 25))
    draw.line(tie, fill=cream, width=7)
    draw.line(tie, fill=direction, width=4)
    annotate((x, y), 'Street shortcut', 'name', '#d6eed5', pen=draw)
    annotate((x, y + 45), 'From 1 or 2', 'detail', pen=draw)
    annotate((x, y + 85), '2 moves, no roll', 'cost', '#d6eed5', pen=draw)
    save_overlay(shortcut, pixel_bounds(SHORTCUT_WINDOW), output.with_name(SHORTCUT_ART))

if __name__ == '__main__':
    render(MAPS / 'autumn_chase.webp')
