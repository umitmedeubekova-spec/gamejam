"""Lower the shop signs into the free band below the first-floor sills.

The 0.62 m banners used to reach z 3.73 and cut into the 3.655..3.725 sill
band, so the white sills visually merged with the sign tops.  The signs now
sit at 2.96..3.46 with a clear gap, and the snow caps that sat right above
them are rebuilt away.
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import snow

OLD_CENTER = 3.42
OLD_HEIGHT = 0.62
NEW_CENTER = 3.21
NEW_HEIGHT = 0.50

for title in ('АПТЕКА', 'МАГАЗИН', 'КАФЕ'):
    sign = bpy.data.objects.get('Building_ShopSign_%s' % title)
    if sign is not None:
        for vertex in sign.data.vertices:
            vertex.co.z = NEW_CENTER + (vertex.co.z - OLD_CENTER) * (
                NEW_HEIGHT / OLD_HEIGHT
            )
        sign.data.update()
    text = bpy.data.objects.get('Building_ShopText_%s' % title)
    if text is not None:
        text.location.z = NEW_CENTER

snow.build_snow()
bpy.context.view_layer.update()

blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('SIGNS_FIXED:', [
    (name, round(min(v.co.z for v in bpy.data.objects[name].data.vertices), 3),
     round(max(v.co.z for v in bpy.data.objects[name].data.vertices), 3))
    for name in ('Building_ShopSign_АПТЕКА', 'Building_ShopSign_МАГАЗИН',
                 'Building_ShopSign_КАФЕ')
    if bpy.data.objects.get(name)
])
print('SAVED:', blend)
