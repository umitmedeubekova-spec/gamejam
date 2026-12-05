"""Build the four closed doors and dressed stone stair flight. Run in Blender."""
from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)

def material(name, rgb, roughness, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    for prop, value in (("Base Color", (*rgb, 1)), ("Roughness", roughness), ("Metallic", metal)):
        node.inputs[prop].default_value = value
    return mat

def textured_stone():
    mat = material("Flamed grey granite", (.25, .25, .24), .78)
    rng = np.random.default_rng(18)
    grain = rng.normal(.58, .055, (512, 512))
    flecks = rng.normal(0, .045, (256, 256)).repeat(2, 0).repeat(2, 1)
    grain = np.clip(grain + flecks, .22, .83)
    pixels = np.ones((512, 512, 4), dtype=np.float32)
    pixels[:, :, :3] = grain[:, :, None] * [1.02, 1.0, .97]
    img = bpy.data.images.new("Granite aggregate", 512, 512)
    img.pixels.foreach_set(pixels.ravel())
    img.pack()
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return mat

def finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Eased edge", "BEVEL")
        edge.width = bevel
        edge.segments = 3
        edge.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj

def box(name, pos, size, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, bevel)

def rod(name, a, b, radius, mat):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=(a-b).length, location=(a+b)*.5)
    obj = bpy.context.object
    obj.rotation_euler = (b-a).to_track_quat('Z','Y').to_euler()
    return finish(obj, name, mat, .0015)

stone = textured_stone()
grey = material("Satin grey aluminium", (.37,.39,.40), .32, .42)
chrome = material("Satin stainless hardware", (.56,.58,.59), .24, .85)
rubber = material("Graphite EPDM", (.029,.033,.033), .84)
mark = material("Frosted safety dots", (.73,.76,.74), .56)
glass = material("Clear laminated glass", (.67,.82,.83), .10)
glass.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .17
glass.surface_render_method = 'BLENDED'

# Separate slabs have eased noses, proper thickness and staggered vertical joints.
run = .528125
for step in range(16):
    z = -(step+1)*.18125
    y = step*run
    joints = [-2.4,-1.2,0,1.2,2.4] if step%2==0 else [-2.4,-1.8,-.6,.6,1.8,2.4]
    for left,right in zip(joints,joints[1:]):
        box("Tread slab", ((left+right)/2, y+run/2, z-.084), (right-left-.003,run-.002,.17), stone,.005)
    for inset in (.045,.069,.093):
        box("Recessed traction rib",(0,y+inset,z+.001),(4.72,.009,.003),rubber)
box("Landing",(0,8.73,-2.95),(4.8,.56,.10),stone,.004)

# Outer jambs fill the full 4.30 m opening. Leaves meet at rubber seals.
y=9.08
floor=-2.9
reveal = material("Honed basalt door surround", (.21, .22, .22), .66)
for x in (-2.2875, 2.2875):
    box("Stone jamb lining", (x, y, floor+1.12), (.305, .34, 2.24), reveal, .007)
box("Stone lintel lining", (0, y, floor+2.277), (4.55, .30, .083), reveal, .006)
for x in (-2.11,2.11):
    box("Fixed jamb",(x,y,floor+1.12),(.08,.13,2.24),grey,.004)
box("Head jamb",(0,y,floor+2.212),(4.14,.13,.055),grey,.004)
box("Rebated sill",(0,y,floor+.008),(4.14,.17,.016),chrome,.003)
for i in range(4):
    x=(i-1.5)*1.035
    side=1 if i%2==0 else -1
    for edge in (-1,1):
        box("Leaf stile",(x+edge*.4825,y,floor+1.10),(.065,.072,2.16),grey,.003)
    for z,h in ((.14,.24),(2.132,.096)):
        box("Leaf rail",(x,y,floor+z),(.9,.072,h),grey,.003)
    box("Glass",(x,y,floor+1.172),(.90,.009,1.824),glass)
    for edge in (-1,1):
        box("Glazing bead",(x+edge*.446,y-.009,floor+1.172),(.009,.017,1.824),rubber,.002)
    for z in (.264,2.08):
        box("Glazing bead",(x,y-.009,floor+z),(.90,.017,.009),rubber,.002)
    box("Kick plate",(x,y-.039,floor+.133),(.88,.005,.206),chrome,.002)
    for z in (.33,1.78):
        hx=x-side*.49
        rod("Barrel hinge",(hx,y-.045,floor+z),(hx,y-.045,floor+z+.105),.017,chrome)
    hx=x+side*.455
    for z in (.89,1.27):
        rod("Handle mounting boss",(hx,y-.037,floor+z),(hx,y-.111,floor+z),.018,chrome)
    rod("Round pull",(hx,y-.111,floor+.865),(hx,y-.111,floor+1.295),.016,chrome)
    for j in range(-3,4):
        rod("Etched glass dot",(x+j*.104,y-.006,floor+1.49),(x+j*.104,y-.007,floor+1.49),.018,mark)

# Join static parts by material after bevels for a small number of draw calls.
for obj in list(bpy.context.scene.objects):
    bpy.context.view_layer.objects.active=obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
for mat in list(bpy.data.materials):
    parts=[obj for obj in bpy.context.scene.objects if obj.type=="MESH" and obj.data.materials[0]==mat]
    if parts:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in parts: obj.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        bpy.ops.object.join()
        parts[0].name=mat.name
bpy.ops.export_scene.gltf(filepath=str(ROOT/"assets/station_entrance.glb"), export_format='GLB')
