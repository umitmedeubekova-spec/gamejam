"""Сборка сцены, рендер preview.png и сохранение .blend.

Запуск:  blender -b -P main.py
"""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy

from metro import params as P
from metro import utils, materials, canopy, pit, ground, building
from metro import vegetation, street, background, lighting, camera, validate
from metro import snow


def build_scene():
    utils.purge_all()
    materials.build_materials()
    utils.build_collections()

    steps = (
        ('ground', ground.build_ground),
        ('pit', pit.build_pit),
        ('canopy', canopy.build_canopy),
        ('building', building.build_building),
        ('vegetation', vegetation.build_vegetation),
        ('street', street.build_street),
        ('background', background.build_background),
        ('snow', snow.build_snow),
        ('lighting', lighting.build_lighting),
        ('camera', camera.build_camera),
    )
    for name, fn in steps:
        try:
            fn()
            print('OK:', name)
        except Exception as exc:
            print('FAIL:', name, exc)

    try:
        camera.setup_render()
        if os.environ.get('METRO_QUICK') == '1':
            scene = bpy.context.scene
            scene.render.resolution_percentage = 50
            scene.cycles.samples = 32
        print('OK: render-settings')
    except Exception as exc:
        print('FAIL: render-settings', exc)


def main():
    t0 = time.time()
    build_scene()

    try:
        bpy.context.view_layer.update()
        print('OBJECTS:', len(bpy.data.objects))
        validate.table()
    except Exception as exc:
        print('FAIL: validate', exc)

    bpy.context.scene.render.filepath = '//preview.png'
    blend = os.path.join(HERE, 'metro_pavilion.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print('SAVED:', blend)

    name = 'preview_quick.png' if os.environ.get('METRO_QUICK') == '1' else 'preview.png'
    bpy.context.scene.render.filepath = os.path.join(HERE, name)
    try:
        bpy.ops.render.render(write_still=True)
        print('RENDERED:', bpy.context.scene.render.filepath)
    except Exception as exc:
        print('FAIL: render', exc)
    print('TIME: %.1f s' % (time.time() - t0))


main()
