import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import autumn_chase as chase
import wineshop_race as race


def preview(maps, name, overlays=()):
    image = Image.open(maps / name).convert('RGBA')
    for art, (x, y, *_rest) in overlays:
        image.alpha_composite(Image.open(maps / art).convert('RGBA'), (x, y))
    return image.convert('RGB')


def save_previews(directory):
    directory.mkdir(parents=True, exist_ok=True)
    race_start = preview(chase.MAPS, race.ART)
    race_full = preview(chase.MAPS, race.ART, [(race.overlay_art(i), race.overlay_bounds(i)) for i in race.REVEAL_WINDOWS])
    race_start.save(directory / 'wineshop-race-start.png')
    race_full.save(directory / 'wineshop-race-all-stops.png')
    autumn_full = preview(chase.MAPS, 'autumn_chase.webp', [
        *((chase.reveal_art(i), chase.reveal_bounds(i)) for i in chase.REVEAL_WINDOWS),
        (chase.SHORTCUT_ART, chase.pixel_bounds(chase.SHORTCUT_WINDOW)),
    ])
    width = 1280
    height = round(width * chase.HEIGHT / chase.WIDTH)
    gutter, margin, header = 24, 24, 68
    comparison = Image.new('RGB', (2 * width + gutter + 2 * margin, height + header + margin), '#272826')
    draw = ImageDraw.Draw(comparison)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
    for x, label, image in ((margin, 'F5 · The Autumn Chase', autumn_full),
                            (margin + width + gutter, 'F6 · Wineshop Rooftop Race', race_full)):
        draw.text((x, header // 2), label, font=font, fill='#fff0cc', anchor='lm')
        comparison.paste(image.resize((width, height), Image.Resampling.LANCZOS), (x, header))
    comparison.save(directory / 'autumn-chase-and-wineshop-race.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Render the Wineshop race with the Autumn chase painter.')
    parser.add_argument('--previews', type=Path)
    args = parser.parse_args()
    chase.render(chase.MAPS / race.ART, race)
    if args.previews:
        save_previews(args.previews)
