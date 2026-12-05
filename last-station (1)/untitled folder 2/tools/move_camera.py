"""Move the saved Blender camera slightly left, keeping the entry as its target."""

import os
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cam = bpy.data.objects.get('Cam_Main')
if cam is None:
    raise RuntimeError('Cam_Main not found')

cam.location = (-2.70, -8.00, 1.62)
direction = Vector((0.50, 3.40, 3.00)) - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

bpy.context.view_layer.update()
blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('CAMERA', tuple(round(v, 3) for v in cam.location))
print('SAVED:', blend)
