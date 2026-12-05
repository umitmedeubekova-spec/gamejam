"""Rebuild only the apartment-building windows and balconies in the saved scene."""

import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import building, materials, params as P

coll = bpy.data.collections.get('Building')
if coll is None:
    raise RuntimeError('Building collection not found')

for ob in list(coll.objects):
    if ob.name.startswith(('Building_Window', 'Building_Balcony')):
        bpy.data.objects.remove(ob, do_unlink=True)

# Fresh Blender process: repopulate just the material keys the building needs.
for key in ('frame_white', 'glass_win', 'concrete_light', 'bars', 'cladding'):
    materials.MATS[key] = bpy.data.materials[key]

random.seed(P.SEED)
ys, _ = building._axes(P.BLD_Y0, P.BLD_Y1, P.BLD_AXES)
building._windows(coll, ys, P.BLD_FLOORS)
building._balconies(coll, ys, P.BLD_FLOORS)

bpy.context.view_layer.update()
blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('BUILDING_FIXED:', [o.name for o in coll.objects if o.name.startswith(('Building_Window', 'Building_Balcony'))])
print('SAVED:', blend)
