"""Процедурные PBR-материалы сцены."""

import bpy

from . import params as P
from .utils import hexcol, set_in

MATS = {}


def make_mat(name, color_hex, rough=0.5, metal=0.0, spec=0.5,
             emis_str=0.0, emis_hex=None, noise=None, bump=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = nt.nodes.get('Material Output')
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    set_in(bsdf, 'Base Color', hexcol(color_hex))
    set_in(bsdf, 'Roughness', rough)
    set_in(bsdf, 'Metallic', metal)
    set_in(bsdf, 'Specular IOR Level', spec)
    if emis_str > 0.0:
        set_in(bsdf, 'Emission Color', hexcol(emis_hex or color_hex))
        set_in(bsdf, 'Emission Strength', emis_str)
    if noise is not None:
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = noise[0]
        tex.inputs['Detail'].default_value = noise[1]
        coord = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(coord.outputs['Object'], tex.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = hexcol(noise[2])
        ramp.color_ramp.elements[1].color = hexcol(noise[3])
        nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        if bump > 0.0:
            bmp = nt.nodes.new('ShaderNodeBump')
            bmp.inputs['Strength'].default_value = bump
            nt.links.new(tex.outputs['Fac'], bmp.inputs['Height'])
            nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    MATS[name] = mat
    return mat


def make_glass(name, color_hex, transmission=0.9, rough=0.05, ior=1.45, alpha=0.5,
               spec=0.5):
    """Стекло по ТЗ: Transmission 0.9, Roughness 0.05, IOR 1.45, Alpha 0.5."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Base Color', hexcol(color_hex))
    set_in(bsdf, 'Roughness', rough)
    set_in(bsdf, 'IOR', ior)
    set_in(bsdf, 'Transmission Weight', transmission)
    set_in(bsdf, 'Alpha', alpha)
    set_in(bsdf, 'Specular IOR Level', spec)
    set_in(bsdf, 'Metallic', 0.0)
    for attr, val in (('use_backface_culling', False),
                      ('surface_render_method', 'DITHERED')):
        if hasattr(mat, attr):
            try:
                setattr(mat, attr, val)
            except Exception:
                pass
    MATS[name] = mat
    return mat


def make_paver_mat():
    """Серая тротуарная плитка 0.6 м со швами."""
    mat = bpy.data.materials.new('M_Paver')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Roughness', 0.84)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.inputs['Scale'].default_value = (1.0 / P.PAVER, 1.0 / P.PAVER, 1.0)
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.offset_frequency = 1
    brick.inputs['Color1'].default_value = hexcol('#ADABA6')
    brick.inputs['Color2'].default_value = hexcol('#A19F9A')
    brick.inputs['Mortar'].default_value = hexcol('#85837E')
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = P.PAVER_MORTAR / P.PAVER
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.0
    nt.links.new(coord.outputs['Object'], mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'], brick.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.10
    nt.links.new(brick.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    MATS['paver'] = mat
    return mat


def make_window_grid_mat():
    """Сетка окон для дальних панельных домов."""
    mat = bpy.data.materials.new('M_PanelWindow')
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Roughness', 0.7)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0
    brick.inputs['Color1'].default_value = hexcol('#4E5A63')
    brick.inputs['Color2'].default_value = hexcol('#CDC4B4')
    brick.inputs['Mortar'].default_value = hexcol('#C7BEAF')
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.32
    brick.inputs['Brick Width'].default_value = 1.5
    brick.inputs['Row Height'].default_value = 1.4
    nt.links.new(coord.outputs['Object'], brick.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
    MATS['panel'] = mat
    return mat


def make_truss_graphite():
    """Тёмно-серый графит фермы: 0.08/0.08/0.09, Metallic 0.8, Roughness 0.45."""
    mat = bpy.data.materials.new('M_truss_graphite')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    set_in(bsdf, 'Base Color', (0.08, 0.08, 0.09, 1.0))
    set_in(bsdf, 'Metallic', 0.8)
    set_in(bsdf, 'Roughness', 0.45)
    MATS['truss_graphite'] = mat
    return mat


def build_materials():
    MATS.clear()

    # --- земля и улица ---
    make_paver_mat()
    make_mat('asphalt', '#4B4B4E', 0.92,
             noise=(1.8, 6.0, '#4E4E51', '#414144'), bump=0.12)
    make_mat('grass', '#64823F', 0.88,
             noise=(3.0, 5.0, '#6A8A45', '#567434'), bump=0.3)
    make_mat('curb', '#B3B0A7', 0.74)
    make_mat('paint', '#E8E5DC', 0.62)
    # --- снег: холодный белый, шероховатый, с мягкими неровностями ---
    make_mat('snow', '#F1F4F7', 0.74,
             noise=(1.7, 3.0, '#F6F8FB', '#DFE5EC'), bump=0.10)
    make_mat('snow_shade', '#E4EAF0', 0.78,
             noise=(2.4, 4.0, '#EAEFF4', '#D8DFE6'), bump=0.16)

    # --- спуск ---
    make_mat('stairs', '#C4C0B6', 0.76,
             noise=(6.0, 4.0, '#C8C4BA', '#B9B5AB'), bump=0.07)
    make_mat('nosing', '#4A4740', 0.62)
    make_mat('concrete', '#ABA79E', 0.86,
             noise=(2.6, 6.0, '#B1ADA4', '#9A968D'), bump=0.30)
    make_mat('concrete_light', '#C9C5BC', 0.8,
             noise=(2.0, 4.0, '#CCC8BF', '#BFBBB2'), bump=0.15)
    make_mat('tunnel_dark', '#201D1A', 0.9)
    make_mat('lamp_warm', '#FFCE92', 0.4, emis_str=2.6)
    make_mat('rail', '#BCC1C6', 0.22, metal=0.95)
    make_mat('metal_dark', '#3A3D40', 0.55, metal=0.7)

    # --- навес ---
    make_mat('graphite', '#34383C', 0.52, metal=0.85)
    make_truss_graphite()
    make_mat('steel_post', '#3A3E42', 0.46, metal=0.85)
    make_mat('steel_light', '#B4B9BE', 0.32, metal=0.9)
    make_glass('glass_roof', '#C9EFEA', transmission=1.0, rough=0.08,
               ior=1.45, alpha=1.0, spec=0.3)
    make_glass('glass_side', '#9FD8D4', transmission=0.85, alpha=0.45)
    make_glass('shop_glass', '#7FA6A2', transmission=0.55, rough=0.12, alpha=0.40)
    make_mat('shop_glow', '#F0D3A0', 0.5, emis_str=1.1)

    # --- знак метро ---
    make_mat('sign_blue', '#1E4FA3', 0.4, emis_str=0.12)
    make_mat('sign_red', '#C21F27', 0.4, emis_str=0.12)
    make_mat('sign_white', '#F2F1EC', 0.45)

    # --- дом ---
    make_mat('plaster', '#C6B298', 0.86,
             noise=(2.4, 5.0, '#CBB69C', '#BBA68C'), bump=0.06)
    make_mat('plaster_brown', '#8A684E', 0.82,
             noise=(2.0, 5.0, '#947156', '#856349'), bump=0.07)
    make_mat('plinth', '#77685C', 0.82)
    make_mat('frame_white', '#E7E4DC', 0.55)
    make_mat('glass_win', '#36444C', 0.09, metal=0.25, spec=0.8)
    make_mat('bg_glass', '#4C5A60', 0.5, metal=0.1)
    make_mat('bg_wall', '#AC9E86', 0.9,
             noise=(2.0, 5.0, '#B1A38B', '#A2957D'), bump=0.05)
    make_mat('bars', '#3F3F42', 0.55, metal=0.5)
    make_mat('cladding', '#6E4C38', 0.72)
    make_mat('ac', '#E2E2DC', 0.6)
    make_mat('shop_frame', '#4E3826', 0.6)
    make_mat('blind', '#CFC7B8', 0.78)
    make_mat('shop_sign_a', '#1F5FA8', 0.45, emis_str=0.15)
    make_mat('shop_sign_b', '#A82A2A', 0.45, emis_str=0.15)
    make_mat('shop_sign_c', '#2C6E4F', 0.45, emis_str=0.15)
    make_mat('awning', '#B9532F', 0.7)

    # --- растительность ---
    make_mat('trunk', '#5B4A3A', 0.86,
             noise=(16.0, 5.0, '#5B4A3A', '#463829'), bump=0.3)
    make_mat('leaf_young', '#5E7040', 0.84,
             noise=(4.0, 6.0, '#657748', '#52643A'), bump=0.30)
    make_mat('leaf_bg', '#3F5A32', 0.84,
             noise=(2.0, 5.0, '#446035', '#36502A'), bump=0.18)
    make_mat('leaf_bush', '#556B36', 0.82,
             noise=(4.0, 5.0, '#5A713B', '#4A5F2E'), bump=0.22)

    # --- фон / улица ---
    make_window_grid_mat()
    make_mat('billboard', '#D9D4C8', 0.5)
    make_mat('concrete_pole', '#9C9992', 0.8)
    return MATS
