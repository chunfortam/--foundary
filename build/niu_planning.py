from math import atan2, cos, hypot, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MAPS = Path(__file__).resolve().parents[1] / 'assets/maps'
ART = 'niu_planning.webp'
CROP = (44, 127, 1492, 723)
SCALE = 2
HEADER = 108
FOOTER = 116
WIDTH = (CROP[2] - CROP[0]) * SCALE
HEIGHT = (CROP[3] - CROP[1] + HEADER + FOOTER) * SCALE
PAPER, INK, MUTED = '#ead7ac', '#30251c', '#68523c'
RED, GREEN, BLUE, GOLD = '#8a3426', '#2d5746', '#374c60', '#6b471f'
PLUM = '#513850'

# Points are in the existing Fencewall painting, not in tactical grid squares.
STOPS = (
    ('Gaol', (824, 308), (870, 254), RED),
    ('Front Street', (667, 647), (631, 687), RED),
    ('Corner ambush', (350, 632), (466, 607), GOLD),
    ('Fallen gate-tower', (380, 542), (530, 539), GOLD),
    ('Reinforcements stopped', (366, 478), (560, 480), PLUM),
    ('Street Crossing', (771, 390), (895, 367), RED),
    ('Wineshop', (180, 478), (238, 447), GREEN),
    ('Market-yard fallback', (1372, 625), (1302, 579), BLUE),
)
PROCESSION = ((824, 308), (823, 324), (692, 330), (689, 422), (353, 422),
              (344, 468), (346, 538), (342, 645), (667, 647), (762, 646),
              (771, 600), (771, 390))
WINESHOP = ((354, 649), (337, 664), (128, 664), (104, 634), (104, 522),
            (129, 491), (180, 478))
FALLBACK = ((361, 649), (381, 667), (975, 665), (1328, 662), (1372, 625))
REINFORCEMENTS = ((333, 456), (333, 512))
BLOCKADE = (345, 542)


def keeper_notes(battle_scene):
    return (
        '<p>Show Du Hillwatch 杜观山’s sketch of the players’ plan. Wait for all three carts to pass '
        'the gate-tower, then ambush them as they round the corner. Bring the tower down behind them. '
        'General Niu 牛富 starts visible in the middle cart under the GM’s table ruling. Confirm how '
        'Nameless Fang 方未名 will signal the ambush, and who will '
        'carry him and cover the getaway. Then '
        f'switch to <a class="content-link" draggable="true" data-link data-uuid="Scene.{battle_scene}" '
        f'data-id="{battle_scene}" data-type="Scene">S1: Niu’s cage carts</a> for the rescue itself.</p>'
        '<p><b>Source:</b> Jiang Cen 江涔, <i>Crossing the Han 公若渡河</i>, Front Street (pp. 24–25) '
        'and Street Crossing (pp. 28–29). The book gives the sequence of landmarks, '
        'not a fixed street-by-street plan or escort formation.</p>'
        '<ol>'
        '<li><b>Gaol 监牢 (pp. 24–25, 28).</b> The gaol is hard to get into and out of. '
        'The condemned are taken from there along Front Street to the Street Crossing. The road traced '
        'between those places is invented.</li>'
        '<li><b>Front Street 前街 (pp. 24–25, 28).</b> There are three horse-drawn cage carts, with three '
        'shackled prisoners per cart. The book rolls 1D4+2 horsemen and 1D4+4 foot soldiers; S1 starts '
        'with all six horsemen and eight foot soldiers visible by the GM’s table ruling. The book calls for a '
        'secret 1D3 roll for Niu’s cart (p. 28); skip that roll at this table. Only Fang knows Niu’s face '
        'and can scout and signal. General Toghan 兀良哈·脱欢 leads the convoy by the GM’s table ruling, '
        'not as part of the book’s escort (p. 28). The cart spacing and escort positions in the inset are invented.</li>'
        '<li><b>Corner ambush (invented placement).</b> The party waits just past the turn, '
        'on the far side of the painted gate-tower 彩楼. The exact corner is not fixed by the book.</li>'
        '<li><b>Fallen gate-tower (pp. 24–25, 28–29).</b> Du suggests toppling a timber-and-silk '
        'gate-tower. This tower’s exact site is invented. Drop it across the road behind the last '
        'cart; the GM rules on how the party brings it down.</li>'
        '<li><b>Reinforcements stopped (GM’s table ruling).</b> The book brings in Mongol '
        'reinforcements after five rounds (pp. 28–29). The tower cuts off the north approach shown here. '
        'No reinforcements arrive automatically; the Keeper can bring horsemen in from the open east end in S1. '
        'The approaches are invented.</li>'
        '<li><b>Street Crossing 街口 (p. 28).</b> This is the execution ground and the meeting point '
        'on 15 January, and the carts’ destination if they are not stopped.</li>'
        '<li><b>Wineshop 酒肆 (pp. 24–25, 29).</b> The book allows flight through lanes or on horseback. '
        'Niu stays at the Wineshop afterward; the green approach and exact site are invented. '
        'Use the sketch after the party learns the Wineshop’s location.</li>'
        '<li><b>Market-yard fallback (invented).</b> The blue route and the covered yard as a temporary '
        'rally point are both invented. Neither is a guaranteed refuge or a new keyed encounter. '
        'Let the players change the plan.</li>'
        '</ol>'
    )


def render(source):
    left, top, _, _ = CROP
    im = Image.new('RGB', (WIDTH, HEIGHT), PAPER)
    painting = source.crop(CROP).resize((WIDTH, HEIGHT - (HEADER + FOOTER) * SCALE), Image.Resampling.LANCZOS)
    im.paste(painting, (0, HEADER * SCALE))
    d = ImageDraw.Draw(im)

    def px(pt):
        x, y = pt
        return (round((x - left) * SCALE), round((y - top + HEADER) * SCALE))

    def font(size, bold=False):
        face = 'DejaVuSerif-Bold.ttf' if bold else 'DejaVuSerif.ttf'
        return ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/{face}', size * SCALE)

    def label(pt, value, size, color=INK, bold=False, halo=False, anchor='lm'):
        d.text(px(pt), value, font=font(size, bold), fill=color, anchor=anchor,
               stroke_width=3 * SCALE if halo else 0, stroke_fill=PAPER)

    def line(points, color, width):
        d.line([px(pt) for pt in points], fill=color, width=width * SCALE, joint='curve')

    def box(bounds, fill, outline, radius=0):
        a, b, c, e = bounds
        d.rounded_rectangle((*px((a, b)), *px((c, e))), radius=radius*SCALE,
                            fill=fill, outline=outline, width=2*SCALE)

    def disk(pt, radius, color, rim=PAPER):
        x, y = pt
        d.ellipse((*px((x-radius, y-radius)), *px((x+radius, y+radius))),
                  fill=color, outline=rim, width=2*SCALE)

    def rubble(pt):
        x, y = pt
        for a, b in (((x-20, y-9), (x+21, y+10)), ((x-18, y+11), (x+19, y-11)),
                     ((x-23, y+2), (x+23, y+3))):
            line((a, b), PAPER, 10)
            line((a, b), GOLD, 6)

    def arrow(a, b, color):
        x, y = b
        theta = atan2(y - a[1], x - a[0])
        tail = [(x - 20*cos(theta + angle), y - 20*sin(theta + angle)) for angle in (-0.53, 0.53)]
        d.polygon([px(b), *[px(p) for p in tail]], fill=color, outline=PAPER, width=SCALE)

    def route(points, color, dashed=False, arrows=True):
        line(points, PAPER, 10)
        if not dashed:
            line(points, color, 5)
        for a, b in zip(points, points[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = hypot(dx, dy)
            if dashed:
                for start in range(0, int(length), 18):
                    end = min(start + 10, length)
                    line([(a[0] + t*dx/length, a[1] + t*dy/length) for t in (start, end)], color, 5)
            if arrows and length >= 80:
                t = 0.54 if length < 350 else 0.68
                arrow(a, (a[0] + t*dx, a[1] + t*dy), color)

    route(PROCESSION, RED)
    route(WINESHOP, GREEN, dashed=True)
    route(FALLBACK, BLUE, dashed=True)
    route(REINFORCEMENTS, PLUM, dashed=True)
    arrow(*REINFORCEMENTS, PLUM)
    rubble(BLOCKADE)
    for n, (name, pin, text, color) in enumerate(STOPS, 1):
        line((pin, text), PAPER, 4)
        line((pin, text), color, 1)
        disk(pin, 14, color)
        label(pin, str(n), 17, PAPER, bold=True, anchor='mm')
        label(text, name, 22, color, bold=True, halo=True, anchor='mm')

    box((1037, 155, 1468, 321), PAPER, MUTED, 6)
    label((1054, 178), '2   THE PROCESSION', 21, RED, bold=True)
    label((1054, 201), 'Illustrative escort positions', 16, MUTED)
    for i, x in enumerate((1146, 1237, 1328), 1):
        box((x-33, 234, x+17, 261), RED, INK, 3)
        for offset in (6, 13, 20):
            line(((x-30, 234+offset), (x-22, 234+offset)), PAPER, 1)
        label((x-5, 248), str(i), 16, PAPER, bold=True, anchor='mm')
        line(((x+16, 248), (x+23, 248)), INK, 2)
        box((x+23, 241, x+36, 255), GOLD, INK, 3)
    for pt in ((1100, 249), (1237, 222), (1390, 249)):
        disk(pt, 7, RED)
    for pt in ((1146, 222), (1170, 274), (1275, 274), (1351, 222), (1368, 274)):
        disk(pt, 5, MUTED)
    disk((1418, 249), 10, PLUM)
    label((1418, 249), 'T', 13, PAPER, bold=True, anchor='mm')
    arrow((1431, 249), (1457, 249), RED)
    disk((1064, 300), 7, RED)
    label((1078, 300), 'Horsemen', 16)
    disk((1218, 300), 5, MUTED)
    label((1230, 300), 'Foot guards', 16)
    disk((1357, 300), 9, PLUM)
    label((1357, 300), 'T', 12, PAPER, bold=True, anchor='mm')
    label((1372, 300), 'Toghan', 16)

    box((52, 27, 1484, 833), None, MUTED, 3)
    line(((52, 125), (1484, 125)), MUTED, 2)
    line(((52, 724), (1484, 724)), MUTED, 2)
    label((76, 62), 'General Niu’s rescue', 42, bold=True)
    label((78, 102), 'FENCEWALL  /  15 JANUARY  /  THE PARTY’S AMBUSH PLAN', 18, MUTED, bold=True)
    label((1450, 66), 'AMBUSH  ·  BLOCK  ·  GET AWAY', 21, RED, bold=True, anchor='rm')
    label((1450, 102), 'A sketch, not to scale', 17, MUTED, anchor='rm')
    for x, name, color, dash in (
        (86, 'Cart route', RED, False), (410, 'Lanes to the Wineshop', GREEN, True),
        (922, 'Market-yard fallback', BLUE, True),
    ):
        route(((x, 756), (x+58, 756)), color, dash)
        label((x+74, 756), name, 23, color, bold=True)
    disk((98, 801), 10, GOLD)
    label((119, 801), 'Corner ambush', 19, GOLD, bold=True)
    rubble((443, 801))
    label((478, 801), 'Tower blocks road behind carts', 19, GOLD, bold=True)
    route(((922, 801), (980, 801)), PLUM, dashed=True, arrows=False)
    label((996, 801), 'Reinforcements cut off', 19, PLUM, bold=True)
    return im


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Render General Niu’s planning map.')
    parser.add_argument('--preview', type=Path, help='Also render a PNG for visual review.')
    args = parser.parse_args()
    with Image.open(MAPS / 'town_base.webp') as source:
        render(source).save(MAPS / ART, quality=90)
    if args.preview:
        with Image.open(MAPS / ART) as image:
            image.save(args.preview)
