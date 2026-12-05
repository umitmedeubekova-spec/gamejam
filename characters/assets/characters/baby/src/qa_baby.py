"""Validate the delivered art and exercise the real Godot scene."""
import os
from pathlib import Path
import re
import shutil
import subprocess
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory

from PIL import Image

from build_baby import ANIMATIONS, RES_BASE, ROOT
from build_previews import GIF_BG, PREVIEW, place, read_frames
from draw_model import PALETTE

RUNTIME_FILES = ('baby_spritesheet.png', 'baby_spritesheet.png.import',
                 'baby_frames.tres', 'baby.tscn', 'baby_anim.gd')


def check_pixels():
    atlas = Image.open(ROOT / 'baby_spritesheet.png')
    assert atlas.mode == 'RGBA' and atlas.size == (512, 896)
    allowed = set(PALETTE.values()) | {(0, 0, 0, 0)}
    total = 0
    for row, (name, count, _, loop) in enumerate(ANIMATIONS):
        frames = []
        for col in range(8):
            frame = atlas.crop((col * 64, row * 64, (col + 1) * 64, (row + 1) * 64))
            if col >= count:
                assert frame.getbbox() is None, (name, col)
                continue
            colors = frame.getcolors(4096)
            assert {color for _, color in colors} <= allowed, (name, col)
            x0, y0, x1, y1 = frame.getbbox()
            assert 0 < x0 < x1 < 64 and 0 < y0 < y1 == 58, (name, col)
            # One connected character, allowing diagonal joins at pixel corners.
            opaque = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if frame.getpixel((x, y))[3]}
            stack = [opaque.pop()]
            while stack:
                x, y = stack.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        point = (x + dx, y + dy)
                        if point in opaque:
                            opaque.remove(point)
                            stack.append(point)
            assert not opaque, (name, col, opaque)
            frames.append(frame.tobytes())
        assert len(set(frames)) == count, name
        if loop:
            assert frames[-1] != frames[0], name
        total += count
    assert len(ANIMATIONS) == 14 and total == 74
    assert Image.open(ROOT / 'preview.png').size == (2048, 3892)
    print(f'PASS PNG 512×896 RGBA, {total} connected 64×64 frames, transparent margins and padding, soles at y=57')


def check_previews():
    sheets = {
        'contact_sheet_x4.png': (2048, 3948),
        'idle_walk_contact_sheet_x4.png': (2048, 2256),
        'model_sheet_x6.png': (1536, 416),
        'readability_100_percent.png': (640, 192),
    }
    for name, size in sheets.items():
        with Image.open(PREVIEW / name) as sheet:
            assert sheet.size == size, name
    with Image.open(ROOT / 'baby_spritesheet.png') as atlas:
        frames = read_frames(atlas)
    for name, count, fps, loop in ANIMATIONS:
        with Image.open(PREVIEW / f'{name}.gif') as gif:
            assert gif.size == (384, 384) and gif.n_frames == count, name
            assert gif.info.get('loop') == (0 if loop else None), name
            duration = 0
            for i, frame in enumerate(frames[name]):
                gif.seek(i)
                duration += gif.info['duration']
                expected = Image.new('RGB', gif.size, GIF_BG)
                place(expected, frame, (0, 0), 6)
                assert gif.convert('RGB').tobytes() == expected.tobytes(), (name, i)
            assert abs(duration - count * 1000 / fps) <= 5, name
    print('PASS 4 preview sheets and 14 GIFs: all 74 frames match the atlas, correct timing and loops')


GODOT_SCRIPT = '''extends SceneTree

var errors := 0

func check(condition: bool, description: String) -> void:
    if not condition:
        errors += 1
        push_error(description)

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var scene = load("%s/baby.tscn") as PackedScene
    var baby = scene.instantiate()
    root.add_child(baby)
    var art: AnimatedSprite2D = baby.get_node("AnimatedSprite2D")
    var feet: CollisionShape2D = baby.get_node("Feet/CollisionShape2D")
    var expected = %s
    check(art.sprite_frames.get_animation_names().size() == 14, "Wrong number of animations")
    var total := 0
    for row in expected.size():
        var spec: Array = expected[row]
        var name: StringName = spec[0]
        check(art.sprite_frames.has_animation(name), "Missing " + name)
        check(art.sprite_frames.get_frame_count(name) == spec[1], "Wrong frame count " + name)
        check(art.sprite_frames.get_animation_speed(name) == spec[2], "Wrong FPS " + name)
        check(art.sprite_frames.get_animation_loop(name) == spec[3], "Wrong loop " + name)
        for frame in art.sprite_frames.get_frame_count(name):
            total += 1
            var region = art.sprite_frames.get_frame_texture(name, frame) as AtlasTexture
            check(region != null and region.atlas != null and region.atlas.get_size() == Vector2(512, 896) and region.region == Rect2(frame * 64, row * 64, 64, 64), "Wrong texture region " + name)
    check(total == 74, "Wrong number of frames")
    check(art.centered and art.offset == Vector2(0, -26), "Wrong sprite anchor")
    check(art.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "Wrong texture filter")
    check(feet.shape is CircleShape2D and feet.shape.radius == 5.0 and feet.global_position == baby.global_position, "Wrong feet shape")
    check(art.animation == &"idle_front" and art.is_playing(), "Idle autoplay failed")
    baby.update_motion(Vector2.UP)
    check(art.animation == &"walk_back", "Walk up failed")
    baby.update_motion(Vector2.LEFT)
    check(art.animation == &"walk_left", "Walk left failed")
    baby.update_motion(Vector2.RIGHT)
    check(art.animation == &"walk_right", "Walk right failed")
    baby.update_motion(Vector2.DOWN)
    check(art.animation == &"walk_front", "Walk down failed")
    baby.update_motion(Vector2.ZERO)
    check(art.animation == &"idle_front", "Stop failed")
    baby.set_direction(Vector2.UP)
    baby.set_state(2)
    check(art.animation == &"sit_back", "Rear sit failed")
    baby.set_direction(Vector2.RIGHT)
    check(art.animation == &"sit_front", "Sit side fallback failed")
    baby.set_crying(true)
    baby.update_motion(Vector2.LEFT)
    check(art.animation == &"cry_sit", "Seated cry was interrupted by movement update")
    baby.play_calm_down()
    check(art.animation == &"sit_front", "Seated settle failed")
    baby.set_crying()
    check(art.animation == &"cry_stand", "Standing cry failed")
    baby.play_pushed()
    check(art.animation == &"pushed", "Push reaction failed")
    await create_timer(0.55).timeout
    check(art.animation == &"cry_stand", "Push did not restore prior state")
    baby.play_calm_down()
    check(art.animation == &"calm_down", "Calm down failed")
    await create_timer(1.15).timeout
    check(art.animation == &"idle_front", "Calm down did not restore idle")
    baby.queue_free()
    if errors == 0:
        print("GODOT_PASS 14 animations, 74 textures, directional moves, sit, cry, push, calm down")
    quit(errors)
'''


def check_godot():
    import json
    godot = shutil.which('godot') or shutil.which('godot4')
    if not godot:
        raise RuntimeError('Godot executable unavailable')
    with TemporaryDirectory(prefix='baby-godot-') as tmp:
        path = Path(tmp)
        target = path / RES_BASE.removeprefix('res://')
        target.mkdir(parents=True)
        for name in RUNTIME_FILES:
            shutil.copy2(ROOT / name, target / name)
        (path / 'project.godot').write_text('config_version=5\n\n[application]\nconfig/name="Bope QA"\n\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
        (path / 'verify.gd').write_text(GODOT_SCRIPT % (RES_BASE, json.dumps(ANIMATIONS)))
        env = os.environ.copy()
        for key in ('XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
            directory = path / key
            directory.mkdir()
            env[key] = str(directory)
        base = [godot, '--headless', '--path', tmp]
        imported = subprocess.run(base + ['--import'], capture_output=True, text=True, env=env, timeout=45)
        errors = [line for line in imported.stderr.splitlines() if 'ERROR:' in line]
        optional_socket_errors = {
            'ERROR: Condition "_sock == -1" is true. Returning: FAILED',
            'ERROR: Condition "err != OK" is true. Returning: ERR_CANT_CREATE',
        }
        assert imported.returncode == 0 and set(errors) <= optional_socket_errors, imported.stdout + imported.stderr
        imported_settings = (target / 'baby_spritesheet.png.import').read_text()
        assert 'compress/mode=0' in imported_settings and 'mipmaps/generate=false' in imported_settings
        if errors:
            print('NOTE Optional editor debugger sockets are unavailable in this sandbox.')
        loaded = subprocess.run(base + ['--script', 'res://verify.gd'], capture_output=True, text=True, env=env, timeout=20)
        log = loaded.stdout + loaded.stderr
        (PREVIEW / 'godot_validation.log').write_text(imported.stdout + imported.stderr + '\n' + log)
        assert loaded.returncode == 0 and 'GODOT_PASS' in log and not re.search(r'ERROR:', log), log
        print(log.strip())


if __name__ == '__main__':
    report = StringIO()
    with redirect_stdout(report):
        check_pixels()
        check_previews()
        check_godot()
    (PREVIEW / 'qa_report.txt').write_text(report.getvalue())
    print(report.getvalue(), end='')
