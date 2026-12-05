"""Check the exported atlas, previews and AnimatedSprite2D scene in Godot."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageColor

from build_couple import CLIPS, GIF_BG, PALETTE, PREVIEW, RES, ROOT, SIZE, place

RUNTIME_FILES = ('couple_spritesheet.png', 'couple_spritesheet.png.import',
                 'couple_frames.tres', 'couple.tscn', 'couple_anim.gd')


def connected(mask):
    pixels = {(i % SIZE, i // SIZE) for i, value in enumerate(mask.tobytes()) if value}
    remaining = [pixels.pop()]
    while remaining:
        x, y = remaining.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                point = x + dx, y + dy
                if point in pixels:
                    pixels.remove(point)
                    remaining.append(point)
    return not pixels


def check_art():
    allowed = {(*ImageColor.getrgb(color), 255) for color in PALETTE.values()} | {(0, 0, 0, 0)}
    with Image.open(ROOT / 'couple_spritesheet.png') as atlas:
        assert atlas.mode == 'RGBA' and atlas.size == (512, 1216)
        for row, clip in enumerate(CLIPS):
            frames = []
            for col in range(8):
                frame = atlas.crop((col * SIZE, row * SIZE, (col + 1) * SIZE, (row + 1) * SIZE))
                bounds = frame.getbbox()
                if col >= clip.frames:
                    assert bounds is None, (clip.name, col)
                    continue
                assert bounds is not None and 0 < bounds[0] < bounds[2] < SIZE, (clip.name, col)
                assert 0 < bounds[1] < bounds[3] == 58, (clip.name, col, bounds)
                assert {color for _, color in frame.getcolors(4096)} <= allowed, (clip.name, col)
                assert connected(frame.getchannel('A')), (clip.name, col, 'disconnected pixels')
                frames.append(frame)
            assert len({frame.tobytes() for frame in frames}) >= clip.frames - 1, clip.name
            if clip.loop:
                assert frames[0].tobytes() != frames[-1].tobytes(), clip.name
            with Image.open(PREVIEW / f'{clip.name}.gif') as gif:
                assert gif.size == (384, 384), clip.name
                assert gif.info.get('loop') == (0 if clip.loop else None), clip.name
                expected_frames = []
                for frame in frames:
                    background = Image.new('RGB', gif.size, GIF_BG)
                    place(background, frame, (0, 0), 6)
                    pixels = background.tobytes()
                    if not expected_frames or expected_frames[-1] != pixels:
                        expected_frames.append(pixels)
                assert gif.n_frames == len(expected_frames), clip.name
                duration = 0
                for i, expected in enumerate(expected_frames):
                    gif.seek(i)
                    assert gif.convert('RGB').tobytes() == expected, (clip.name, i)
                    duration += gif.info['duration']
                assert abs(duration - clip.frames * 1000 / clip.fps) <= 5, clip.name
    for name, size in (('model_sheet_x6.png', (1536, 416)),
                       ('contact_sheet_x4.png', (2048, 5358)),
                       ('idle_walk_contact_sheet_x4.png', (2048, 2256)),
                       ('readability_100_percent.png', (640, 192))):
        with Image.open(PREVIEW / name) as sheet:
            assert sheet.size == size, name
    return 'PASS atlas 512×1216 / 114 RGBA frames / sole y=57 / 19 GIFs / 4 preview sheets'


VERIFY = '''extends SceneTree

const Controller = preload("%s/couple_anim.gd")
var errors := 0

func check(condition: bool, description: String) -> void:
    if not condition:
        errors += 1
        push_error(description)

func _initialize() -> void:
    call_deferred("verify")

func verify() -> void:
    var packed = load("%s/couple.tscn") as PackedScene
    var npc = packed.instantiate() as Controller
    root.add_child(npc)
    var art = npc.sprite
    var contact: CollisionShape2D = npc.get_node("Feet/CollisionShape2D")
    var specs: Array = %s
    var count := 0
    check(art.sprite_frames.get_animation_names().size() == specs.size(), "wrong clip count")
    for row in range(specs.size()):
        var spec: Array = specs[row]
        var name: StringName = spec[0]
        check(art.sprite_frames.get_frame_count(name) == spec[1], "frames: " + name)
        check(art.sprite_frames.get_animation_speed(name) == spec[2], "fps: " + name)
        check(art.sprite_frames.get_animation_loop(name) == spec[3], "loop: " + name)
        for col in art.sprite_frames.get_frame_count(name):
            var tex = art.sprite_frames.get_frame_texture(name, col) as AtlasTexture
            check(tex != null and tex.atlas != null and tex.atlas.get_size() == Vector2(512, 1216) and tex.region == Rect2(col * 64, row * 64, 64, 64), "atlas: " + name)
            count += 1
    check(count == 114, "wrong texture count")
    check(art.centered and art.offset == Vector2(0, -26), "wrong anchor")
    check(art.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "wrong filter")
    check(contact.shape is CapsuleShape2D and contact.shape.radius == 6 and contact.shape.height == 36 and is_equal_approx(contact.rotation, PI / 2.0) and contact.position == Vector2.ZERO, "wrong feet shape")
    check(art.animation == &"idle_front" and art.is_playing(), "autoplay")
    for direction in [[Vector2.DOWN, &"front"], [Vector2.UP, &"back"], [Vector2.LEFT, &"left"], [Vector2.RIGHT, &"right"]]:
        npc.set_state(Controller.State.IDLE)
        npc.update_motion(direction[0])
        check(art.animation == StringName("walk_" + direction[1]), "walk selection")
        npc.update_motion(Vector2.ZERO)
        check(art.animation == StringName("idle_" + direction[1]), "last facing")
        npc.set_state(Controller.State.GLANCE)
        check(art.animation == StringName("glance_" + direction[1]), "glance selection")
        npc.play_shoved()
        check(art.animation == StringName("shoved_" + direction[1]), "shoved selection")
        npc.update_motion(direction[0])
        await create_timer(0.55).timeout
        check(art.animation == StringName("glance_" + direction[1]), "glance restore")
    npc.set_direction(Vector2.UP)
    npc.set_state(Controller.State.SIT)
    check(art.animation == &"sit_back", "sit back")
    npc.set_direction(Vector2.DOWN)
    npc.play_shoved()
    check(art.animation == &"sit_front", "sit front")
    npc.set_state(Controller.State.SMUG)
    check(art.animation == &"smug_front", "result screen pose")
    npc.queue_free()
    if not errors:
        print("GODOT_PASS 19 clips / 114 textures / all states and directions")
    quit(errors)
'''


def check_godot():
    binary = shutil.which('godot') or shutil.which('godot4')
    if not binary:
        return 'SKIP Godot executable unavailable'
    with TemporaryDirectory(prefix='couple-godot-') as temporary:
        project = Path(temporary)
        assets = project / RES.removeprefix('res://')
        assets.mkdir(parents=True)
        for name in RUNTIME_FILES:
            shutil.copy2(ROOT / name, assets / name)
        (project / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="Couple QA"\n'
                                               '[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
        spec = json.dumps([[clip.name, clip.frames, clip.fps, clip.loop] for clip in CLIPS])
        (project / 'verify.gd').write_text(VERIFY % (RES, RES, spec))
        env = os.environ.copy()
        for key in ('XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
            directory = project / key
            directory.mkdir()
            env[key] = str(directory)
        args = [binary, '--headless', '--path', temporary]
        imported = subprocess.run(args + ['--import'], env=env, capture_output=True, text=True, timeout=45)
        loaded = subprocess.run(args + ['--script', 'res://verify.gd'], env=env, capture_output=True, text=True, timeout=20)
        (PREVIEW / 'godot_validation.log').write_text(imported.stdout + imported.stderr + '\n' + loaded.stdout + loaded.stderr)
        allowed = {'ERROR: Condition "_sock == -1" is true. Returning: FAILED',
                   'ERROR: Condition "err != OK" is true. Returning: ERR_CANT_CREATE'}
        errors = {line for line in imported.stderr.splitlines() if 'ERROR:' in line}
        assert imported.returncode == 0 and errors <= allowed, imported.stdout + imported.stderr
        settings = (assets / 'couple_spritesheet.png.import').read_text()
        assert 'compress/mode=0' in settings and 'mipmaps/generate=false' in settings
        log = loaded.stdout + loaded.stderr
        assert loaded.returncode == 0 and 'GODOT_PASS' in log and not re.search(r'ERROR:', log), log
        return log.strip()


if __name__ == '__main__':
    report = check_art() + '\n' + check_godot() + '\n'
    (PREVIEW / 'qa_report.txt').write_text(report)
    print(report, end='')
