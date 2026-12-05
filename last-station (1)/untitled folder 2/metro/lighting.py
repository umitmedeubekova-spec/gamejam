"""HDRI-небо с кучевыми облаками, тёплое солнце, мягкая подсветка спуска."""

import math
import os
import bpy
from mathutils import Vector

from . import params as P
from .utils import coll, hexcol, set_in

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HDRI = os.path.join(HERE, 'assets', 'sky', 'partly_cloudy_2k.hdr')


def _make_sky(nt):
    """Физическое небо Nishita (в 5.x -- Multiple Scattering)."""
    sky = nt.nodes.new('ShaderNodeTexSky')
    for kind in ('MULTIPLE_SCATTERING', 'NISHITA'):
        try:
            sky.sky_type = kind
            break
        except Exception:
            continue
    for name, val in (('sun_disc', False),
                      ('sun_elevation', math.radians(P.SUN_ELEV)),
                      ('sun_rotation', math.radians(P.SUN_AZIM)),
                      ('sun_size', P.SUN_ANGLE),
                      ('altitude', 400.0),
                      ('air_density', P.SKY_AIR),
                      ('aerosol_density', P.SKY_DUST),
                      ('ozone_density', 1.0)):
        if hasattr(sky, name):
            try:
                setattr(sky, name, val)
            except Exception:
                pass
    return sky


def _cloud_mask(nt):
    """Маска облаков из HDRI: яркие участки (облака) поверх неба Nishita."""
    if not os.path.exists(HDRI):
        return None
    try:
        img = bpy.data.images.load(HDRI, check_existing=True)
    except Exception:
        return None
    try:
        if not img.packed_file:
            img.pack()
    except Exception:
        pass

    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(P.HDRI_ROT))
    nt.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])

    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = img
    nt.links.new(mapping.outputs['Vector'], env.inputs['Vector'])

    lum = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(env.outputs['Color'], lum.inputs['Color'])

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = P.CLOUD_MASK_FROM[0]
    mr.inputs['From Max'].default_value = P.CLOUD_MASK_FROM[1]
    mr.inputs['To Min'].default_value = P.CLOUD_MASK_TO[0]
    mr.inputs['To Max'].default_value = P.CLOUD_MASK_TO[1]
    nt.links.new(lum.outputs['Val'], mr.inputs['Value'])
    return env, mr


def build_world():
    scene = bpy.context.scene
    world = bpy.data.worlds.new('W_Sky')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')

    sky = _make_sky(nt)
    color = sky.outputs['Color']

    clouds = _cloud_mask(nt)
    if clouds is not None:
        env, mask = clouds
        cloud_col = nt.nodes.new('ShaderNodeRGB')
        cloud_col.outputs[0].default_value = (1.0, 0.99, 0.97, 1.0)
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        nt.links.new(mask.outputs['Result'], mix.inputs['Fac'])
        nt.links.new(sky.outputs['Color'], mix.inputs['Color1'])
        nt.links.new(cloud_col.outputs[0], mix.inputs['Color2'])
        color = mix.outputs['Color']

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = P.SKY_STRENGTH
    nt.links.new(color, bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])


def build_sun():
    c = coll('Lighting')
    target = bpy.data.objects.new('Sun_Target', None)
    target.location = (0.0, 4.0, 0.0)
    c.objects.link(target)

    R = 90.0
    elev = math.radians(P.SUN_ELEV)
    azim = math.radians(P.SUN_AZIM)
    pos = Vector((R * math.cos(elev) * math.sin(azim),
                  -R * math.cos(elev) * math.cos(azim),
                  R * math.sin(elev)))
    ld = bpy.data.lights.new('L_Sun', 'SUN')
    ld.energy = P.SUN_ENERGY
    ld.angle = P.SUN_ANGLE
    ld.color = P.SUN_COLOR
    sun = bpy.data.objects.new('L_Sun', ld)
    sun.location = pos
    c.objects.link(sun)
    con = sun.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'


def build_fill():
    c = coll('Lighting')

    # мягкий отражённый свет под навесом
    ld = bpy.data.lights.new('L_CanopyFill', 'AREA')
    ld.energy = 55.0
    ld.size = 6.0
    ld.color = hexcol('#DCE7F2')[:3]
    ob = bpy.data.objects.new('L_CanopyFill', ld)
    ob.location = (0.0, 4.5, 4.90)
    c.objects.link(ob)

    # тусклый свет в глубине проёма
    ld2 = bpy.data.lights.new('L_Portal', 'AREA')
    ld2.energy = 25.0
    ld2.size = 2.4
    ld2.color = hexcol('#FFD9A6')[:3]
    ob2 = bpy.data.objects.new('L_Portal', ld2)
    ob2.location = (0.0, P.PIT_Y1 + 1.0, -1.15)
    c.objects.link(ob2)

    # подсветка нижних ступеней
    ld3 = bpy.data.lights.new('L_Stairs', 'AREA')
    ld3.energy = 55.0
    ld3.size = 4.0
    ld3.color = hexcol('#FFE0B2')[:3]
    ob3 = bpy.data.objects.new('L_Stairs', ld3)
    ob3.location = (0.0, 5.6, -0.15)
    c.objects.link(ob3)


def build_lighting():
    build_world()
    build_sun()
    build_fill()
