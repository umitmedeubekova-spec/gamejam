"""Generate the same preview set as the babushka asset from the shipped atlas."""
from PIL import Image, ImageDraw, ImageFont

from build_baby import ANIMATIONS, ROOT
from draw_model import PALETTE, SIZE, VIEWS

PREVIEW = ROOT / 'preview'
SHEET_BG = (73, 83, 96)
GIF_BG = (113, 117, 124)


def read_frames(atlas):
    return {
        name: [atlas.crop((col * SIZE, row * SIZE, (col + 1) * SIZE, (row + 1) * SIZE))
               for col in range(count)]
        for row, (name, count, _, _) in enumerate(ANIMATIONS)
    }


def place(canvas, frame, at, scale=1):
    if scale != 1:
        frame = frame.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    canvas.paste(frame, at, frame)


def contact_sheet(frames):
    cell = SIZE * 4
    row_height = cell + 26
    canvas = Image.new('RGB', (8 * cell, len(frames) * row_height), SHEET_BG)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('DejaVuSans.ttf', 13)
    for row, (name, clip) in enumerate(frames.items()):
        for col, frame in enumerate(clip):
            x, y = col * cell, row * row_height
            place(canvas, frame, (x, y + 26), 4)
            draw.text((x + 5, y + 5), f'{name}  {col}', fill=(237, 225, 200), font=font)
    return canvas


def model_sheet(frames):
    cell = SIZE * 6
    canvas = Image.new('RGB', (len(VIEWS) * cell, cell + 32), SHEET_BG)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('DejaVuSans.ttf', 18)
    for col, direction in enumerate(VIEWS):
        place(canvas, frames[f'idle_{direction}'][0], (col * cell, 32), 6)
        draw.text((col * cell + 12, 8), direction, fill=(239, 220, 190), font=font)
    return canvas


def crowd_sheet(frames):
    canvas = Image.new('RGB', (640, 192), SHEET_BG)
    directions = ('back', 'left', 'front', 'right')
    for index in range(25):
        direction = directions[index % len(directions)]
        action = 'walk' if index % 3 else 'idle'
        clip = frames[f'{action}_{direction}']
        place(canvas, clip[index % len(clip)], (5 + (index % 10) * 61, (index // 10) * 58))
    return canvas


def write_gifs(frames):
    colors = [GIF_BG] + [rgba[:3] for rgba in PALETTE.values()]
    rgb_bytes = [channel for color in colors for channel in color]
    palette = Image.new('P', (1, 1))
    palette.putpalette(rgb_bytes + [0] * (768 - len(rgb_bytes)))
    for name, count, fps, loop in ANIMATIONS:
        previews = []
        for frame in frames[name]:
            background = Image.new('RGB', (SIZE * 6, SIZE * 6), GIF_BG)
            place(background, frame, (0, 0), 6)
            previews.append(background.quantize(palette=palette, dither=Image.Dither.NONE))
        # GIF stores centiseconds. Round the cumulative time to avoid drift.
        endpoints = [round(i * 100 / fps) * 10 for i in range(count + 1)]
        durations = [end - start for start, end in zip(endpoints, endpoints[1:])]
        options = {'loop': 0} if loop else {}
        previews[0].save(PREVIEW / f'{name}.gif', save_all=True, append_images=previews[1:],
                         duration=durations, optimize=False, disposal=2, **options)


def build():
    PREVIEW.mkdir(exist_ok=True)
    (PREVIEW / '.gdignore').touch()
    with Image.open(ROOT / 'baby_spritesheet.png') as atlas:
        frames = read_frames(atlas)
    contact_sheet(frames).save(PREVIEW / 'contact_sheet_x4.png', optimize=True)
    movement = {name: clip for name, clip in frames.items() if name.startswith(('idle_', 'walk_'))}
    contact_sheet(movement).save(PREVIEW / 'idle_walk_contact_sheet_x4.png')
    model_sheet(frames).save(PREVIEW / 'model_sheet_x6.png')
    crowd_sheet(frames).save(PREVIEW / 'readability_100_percent.png')
    write_gifs(frames)
    print(f'Generated 4 preview sheets and {len(frames)} GIFs in {PREVIEW}')


if __name__ == '__main__':
    build()
