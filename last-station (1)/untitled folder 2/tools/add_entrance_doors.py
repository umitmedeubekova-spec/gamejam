"""Add the glass entrance doors to the saved pavilion scene in place.

Run:
    flatpak run org.blender.Blender -b "$PWD/metro_pavilion.blend" \
        -P "$PWD/tools/add_entrance_doors.py"
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from metro import pit

pit.build_entrance_doors()

added = [ob.name for ob in bpy.data.objects if ob.name.startswith(pit.DOOR_PREFIX)]
print('DOOR_OBJECTS:', added)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'metro_pavilion.blend'))
print('SAVED:', bpy.data.filepath)
