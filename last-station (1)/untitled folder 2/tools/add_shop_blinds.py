"""Add shop-window blinds to the saved scene without rebuilding the building."""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import building, materials, params as P

coll = bpy.data.collections.get('Building')
if coll is None:
    raise RuntimeError('Building collection not found')

if bpy.data.materials.get('blind') is None:
    materials.make_mat('blind', '#CFC7B8', 0.78)
materials.MATS['blind'] = bpy.data.materials['blind']

ys, _ = building._axes(P.BLD_Y0, P.BLD_Y1, P.BLD_AXES)
shops = (('АПТЕКА', ys[1]), ('МАГАЗИН', ys[3]), ('КАФЕ', ys[6]))
for title, y in shops:
    ob = bpy.data.objects.get('Building_ShopBlinds_%s' % title)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)
    building._blinds(coll, y, title)

bpy.context.view_layer.update()
blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('BLINDS:', [o.name for o in coll.objects if o.name.startswith('Building_ShopBlinds')])
print('SAVED:', blend)
