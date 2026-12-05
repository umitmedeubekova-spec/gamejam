"""Камера (широкоугольная, чуть снизу вверх) и параметры рендера."""

import bpy
from mathutils import Vector

from . import params as P
from .utils import coll


def build_camera():
    c = coll('Lighting')
    cd = bpy.data.cameras.new('Cam_Main')
    cd.lens = P.LENS
    cd.sensor_width = P.SENSOR
    cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = P.CLIP_START
    cd.clip_end = P.CLIP_END
    cam = bpy.data.objects.new('Cam_Main', cd)
    cam.location = P.CAM_POS
    direction = Vector(P.CAM_TARGET) - Vector(P.CAM_POS)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    c.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def _gpu_available():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except Exception:
        return False
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if [d for d in prefs.devices if d.type != 'CPU']:
                for d in prefs.devices:
                    d.use = True
                return True
        except Exception:
            continue
    return False


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = P.RES_X
    scene.render.resolution_y = P.RES_Y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'

    cy = scene.cycles
    cy.samples = P.SAMPLES
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    for attr, val in (('max_bounces', 8), ('diffuse_bounces', 4),
                      ('glossy_bounces', 5), ('transmission_bounces', 8),
                      ('transparent_max_bounces', 8), ('volume_bounces', 0),
                      ('caustics_reflective', False), ('caustics_refractive', False),
                      ('blur_glossy', 1.0)):
        if hasattr(cy, attr):
            try:
                setattr(cy, attr, val)
            except Exception:
                pass
    cy.device = 'GPU' if _gpu_available() else 'CPU'

    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    for look in ('AgX - Medium High Contrast', 'AgX - Base Contrast', 'None'):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = P.EXPOSURE
