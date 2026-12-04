from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 3240, 1000
LEFT, STEP, CARD = 36, 354, 336
TOKEN_SIZE = 120

# Name, additional context, and roll/outcome as displayed on the strip.
TRACK = (
    ('Tea room', (), ('No roll',)),
    ('Courtyard', ('Dry pool',), ('No roll',)),
    ('Gallery roof', (), ('Climb or Jump',)),
    ('Stage roof', ('Rotten tiles',), ('DEX', 'Fall: 1D6')),
    ('Festival arch', ('彩楼',), ('Climb or Jump', 'Fall: 1D6')),
    ('Gap over|the alley', (), ('Jump', 'Fall: 1D6', 'to street level')),
    ('Front Street', ('Crowd with a', 'Mongol patrol'), ('DEX or Stealth',)),
    ('Riverside|alley', (), ('No roll',)),
    ('The reeds', (), ('Autumn escapes',)),
)


def starting_tokens():
    return (
        ('pc1', LEFT + 42, 604),
        ('liu', LEFT + 174, 604),
        ('pc2', LEFT + 42, 738),
        ('pc3', LEFT + 174, 738),
        ('autumn', LEFT + 2 * STEP + 42, 604),
    )


def keeper_notes():
    locations = []
    for name, details, rolls in TRACK:
        title = name.replace('|', ' ')
        if details:
            title += ' (' + ' '.join(details) + ')'
        outcome = rolls[0]
        if len(rolls) > 1:
            outcome += '; on failure, fall for 1D6 damage' + (' to street level' if len(rolls) > 2 else '')
        locations.append(f'<li><strong>{title}:</strong> {outcome}.</li>')

    return (
        '<p>When Autumn bolts from the Li Family Theatre 李家瓦子, switch to this strip. '
        '<strong>Start:</strong> Bluecliff, Captain Liu, Shen and Xie at <strong>1</strong>; Autumn 秋筠 at <strong>3</strong>. '
        'Use these fixed positions; Autumn is already on the gallery roof and does not roll for starting there.</p>'
        '<p><strong>Speed check:</strong> Each runner rolls CON once. Failure: MOV −1; '
        'Regular or Hard success: no change; Extreme or Critical success: MOV +1. '
        'Use adjusted MOV for this chase only. Keep the fixed opening positions rather than dropping runners by speed.</p>'
        '<p><strong>Rounds:</strong> Take turns in descending DEX order. Each runner gets '
        '<strong>1 + (their adjusted MOV − the slowest runner’s adjusted MOV)</strong> movement actions per round. '
        'Spend one to move one location. Spend one or two extra actions for one or two bonus dice on a cautious hazard check. '
        'At the same location, spend an action to try to grab or stop Autumn; sharing a box does not itself catch her.</p>'
        '<p><strong>Hazards:</strong> Check the roll as each runner enters a marked location. On failure, '
        'they get through but lose 1D3 movement actions (carry any deficit into later rounds) and suffer the listed '
        'fall damage where applicable. At 6, a failed jump puts them at street level; the route continues at 7.</p>'
        '<ol>' + ''.join(locations) + '</ol>'
        '<p><strong>End:</strong> If Autumn reaches 9 before she is stopped, she disappears into the reeds 芦苇荡. '
        'If they stop her first, return to the theatre notes for the confrontation.</p>'
    )


def render(output):
    ink, red, jade = '#2a342f', '#863a31', '#41645e'
    paper, light, gold = '#e7d6b1', '#f5e8c9', '#bea16c'
    image = Image.new('RGB', (WIDTH, HEIGHT), paper)
    draw = ImageDraw.Draw(image)
    serif = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
    sans = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
    cjk = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
    fonts = {name: ImageFont.truetype(path, size) for name, path, size in (
        ('title', serif, 84), ('subtitle', sans, 40), ('chinese', cjk, 40),
        ('name', serif, 39), ('roll', sans, 39), ('detail', sans, 38),
        ('badge', serif, 38), ('foot', sans, 36),
    )}

    def label(x, y, value, style, color=ink, anchor='mm'):
        draw.text((x, y), value, font=fonts[style], fill=color, anchor=anchor)

    draw.rectangle((0, 0, WIDTH, 169), fill=ink)
    draw.line((0, 168, WIDTH, 168), fill=gold, width=6)
    label(62, 54, 'The Autumn Chase', 'title', light, 'lm')
    label(65, 126, 'LI FAMILY THEATRE', 'subtitle', light, 'lm')
    label(483, 126, '李家瓦子', 'chinese', light, 'lm')
    label(WIDTH - 62, 68, 'CALL OF CTHULHU  /  7TH EDITION', 'subtitle', light, 'rm')
    label(WIDTH - 62, 123, 'THEATRE TO THE HAN RIVER', 'foot', '#dac397', 'rm')

    def vignette(i, x, color):
        def line(*points):
            draw.line([(x + a, 235 + b) for a, b in points], fill=color, width=5, joint='curve')

        def roof(a, b, width, height):
            line((a, b), (a + width // 8, b - 3), (a + width // 2, b - height),
                 (a + 7 * width // 8, b - 3), (a + width, b))
            line((a + 6, b + 6), (a + width - 6, b + 6))

        def oval(a, b, c, d):
            draw.ellipse((x + a, 235 + b, x + c, 235 + d), outline=color, width=5)

        if i == 1:
            oval(77, 19, 99, 48)
            line((14, 23), (22, 50), (67, 50), (79, 23), (14, 23))
            line((9, 58), (88, 58))
            line((38, 14), (44, 7), (42, 0))
            line((53, 14), (59, 7), (57, 0))
        elif i == 2:
            oval(4, 19, 102, 61)
            line((20, 37), (36, 39), (49, 31), (64, 38), (83, 31))
            line((36, 39), (44, 49), (42, 55))
            line((64, 38), (69, 49), (80, 50))
        elif i == 3:
            roof(3, 26, 102, 22)
            line((18, 34), (18, 58), (89, 58), (89, 34))
            for a in (34, 53, 72):
                line((a, 37), (a, 56))
        elif i == 4:
            roof(3, 29, 102, 25)
            line((16, 38), (16, 60), (42, 60))
            line((88, 38), (88, 60), (69, 60))
            line((48, 32), (61, 41), (51, 51), (60, 64))
        elif i == 5:
            roof(2, 23, 104, 21)
            roof(8, 38, 92, 14)
            line((18, 45), (18, 63))
            line((90, 45), (90, 63))
            line((30, 45), (30, 62))
            line((78, 45), (78, 62))
            line((30, 58), (78, 58))
        elif i == 6:
            roof(0, 44, 39, 13)
            roof(71, 44, 37, 13)
            line((31, 52), (31, 64))
            line((77, 52), (77, 64))
            line((24, 25), (38, 10), (54, 4), (70, 10), (85, 25))
            line((70, 24), (85, 25), (84, 12))
        elif i == 7:
            for a, b in ((17, 32), (46, 27), (74, 21)):
                oval(a, b, a + 15, b + 15)
                line((a - 7, 63), (a - 3, b + 22), (a + 17, b + 22), (a + 22, 63))
            line((97, 61), (102, 4), (106, 17))
        elif i == 8:
            line((3, 56), (24, 11), (45, 21), (33, 51), (3, 56))
            line((62, 20), (80, 11), (103, 41))
            line((76, 59), (88, 53), (97, 55), (107, 50))
            line((46, 61), (53, 31), (57, 24))
        else:
            line((0, 59), (17, 55), (39, 59), (62, 55), (84, 59), (108, 55))
            for a, b, c in ((16, 12, 25), (40, 3, 44), (70, 9, 65), (92, 19, 81)):
                line((a, b), (c, 53))
                line((a, b + 9), (a - 9, b + 4))

    for i, (name, details, rolls) in enumerate(TRACK, start=1):
        x = LEFT + (i - 1) * STEP
        color = jade if i in (1, 2, 8, 9) else red
        draw.rounded_rectangle((x + 3, 201, x + CARD + 3, 903), 15, fill='#c9b384')
        draw.rounded_rectangle((x, 196, x + CARD, 897), 15, fill=light, outline=gold, width=3)
        draw.rounded_rectangle((x + 14, 210, x + CARD - 14, 316), 8, fill='#ecdbb6')
        draw.rounded_rectangle((x + 26, 227, x + 97, 299), 7, fill=color)
        label(x + 61, 263, str(i), 'badge', light)
        vignette(i, x + 199, color)
        if i < len(TRACK):
            draw.polygon([(x + CARD + 3, 256), (x + STEP - 2, 263), (x + CARD + 3, 270)], fill=red)
        label_parts = name.split('|')
        for row, part in enumerate(label_parts):
            label(x + CARD / 2, 351 + row * 46, part, 'name')
        for row, detail in enumerate(details):
            label(x + CARD / 2, 403 + row * 38, detail, 'chinese' if detail == '彩楼' else 'detail', color)
        draw.line((x + 20, 469, x + CARD - 20, 469), fill=gold, width=2)
        for row, roll in enumerate(rolls):
            label(x + CARD / 2, 499 + row * 37, roll, 'roll' if row == 0 else 'detail', color)
        draw.rounded_rectangle((x + 25, 596, x + CARD - 25, 873), 9, fill='#eadbb8', outline='#d6bf92', width=2)
        for yy in (664, 798):
            for xx in (102, 234):
                draw.ellipse((x + xx - 50, yy - 50, x + xx + 50, yy + 50), outline='#decca5', width=2)

    draw.line((LEFT, 923, WIDTH - LEFT, 923), fill=gold, width=2)
    label(LEFT, 962, 'START   /   PARTY ON 1  ·  AUTUMN ON 3', 'foot', ink, 'lm')
    label(WIDTH - LEFT, 962, 'FOLLOW THE TRACK  →', 'foot', red, 'rm')
    image.save(output, quality=91, method=6)


if __name__ == '__main__':
    render(Path(__file__).resolve().parents[1] / 'assets/maps/autumn_chase.webp')
