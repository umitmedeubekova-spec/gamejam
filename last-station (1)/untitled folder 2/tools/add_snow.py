"""Add the snow cover to the saved scene and save it back in place."""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import snow

snow.build_snow()

blend = os.path.join(HERE, 'metro_pavilion.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('SAVED:', blend)
