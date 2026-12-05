"""Export metro_pavilion.blend to glTF for the Godot menu project.

Run:
    flatpak run org.blender.Blender -b metro_pavilion.blend -P tools/export_glb.py
"""

import os
import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'game', 'assets', 'metro_pavilion.glb')


def upstream_colors(sock, seen, out, depth=0):
    if depth > 6:
        return
    for link in sock.links:
        node = link.from_node
        if node.name in seen:
            continue
        seen.add(node.name)
        if node.type == 'VALTORGB':
            for el in node.color_ramp.elements:
                out.append(tuple(el.color)[:3])
        elif node.type == 'TEX_BRICK':
            for name in ('Color1', 'Color2', 'Mortar'):
                if name in node.inputs:
                    out.append(tuple(node.inputs[name].default_value)[:3])
        elif node.type == 'RGB':
            out.append(tuple(node.outputs[0].default_value)[:3])
        else:
            for i in node.inputs:
                upstream_colors(i, seen, out, depth + 1)


def flatten_procedural_base_colors():
    """glTF cannot carry procedural node trees; bake a solid fallback colour."""
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type != 'BSDF_PRINCIPLED':
                continue
            base = node.inputs.get('Base Color')
            if base is None or not base.is_linked:
                continue
            colors = []
            upstream_colors(base, set(), colors)
            if not colors:
                continue
            n = float(len(colors))
            fallback = tuple(sum(c[i] for c in colors) / n for i in range(3))
            # keep a floor so a nearly black average does not swallow detail
            fallback = tuple(max(0.02, min(1.0, c)) for c in fallback)
            for link in list(base.links):
                mat.node_tree.links.remove(link)
            base.default_value = (*fallback, 1.0)


def report():
    cam = bpy.data.objects.get('Cam_Main')
    if cam:
        print('CAMERA_MATRIX', [list(row) for row in cam.matrix_world])
        print('CAMERA_LENS', cam.data.lens, cam.data.sensor_width)
    else:
        print('CAMERA_MATRIX none')
    print('OBJECTS', len(bpy.data.objects))


flatten_procedural_base_colors()
report()

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format='GLB',
    export_apply=True,
    export_cameras=False,
    export_lights=True,
    export_yup=True,
    use_selection=False,
    export_animations=False,
    export_skins=False,
    export_morph=False,
)
print('EXPORTED', OUT, os.path.getsize(OUT))
