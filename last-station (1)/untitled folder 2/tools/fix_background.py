"""Rebuild the background panel houses in the saved scene."""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import background, materials, utils

coll = bpy.data.collections.get('Background')
if coll is None:
    raise RuntimeError('Background collection not found')
utils.COLLS['Background'] = coll

names = ('BG_PanelHouses', 'BG_PanelWindows', 'BG_PanelTrim',
         'BG_LowBlocks', 'BG_LowWindows')
for name in names:
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)

for key in ('bg_wall', 'bg_glass', 'plaster_brown'):
    materials.MATS[key] = bpy.data.materials[key]

background.build_background()
bpy.context.view_layer.update()
blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('BACKGROUND:', [n for n in names if bpy.data.objects.get(n)])
print('SAVED:', blend)
