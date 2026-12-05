# -*- coding: utf-8 -*-
"""GPU configuration for Cycles on the NVIDIA RTX GPU.

Only the NVIDIA device is enabled. The Intel iGPU and the CPU are always
switched off. Rendering on CPU is not allowed, so a missing GPU is an error.
"""

import bpy
import addon_utils

GPU_TYPES = ("OPTIX", "CUDA")


def setup_gpu():
    """Enable the NVIDIA compute device and switch Cycles to GPU.

    Returns the compute device type that was selected ("OPTIX" or "CUDA").
    """
    addon_utils.enable("cycles", default_set=True)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = None

    # Try OptiX first, then CUDA. For each type check that a device exists.
    for device_type in GPU_TYPES:
        try:
            prefs.compute_device_type = device_type
        except Exception:
            print("Compute device type not available: " + device_type)
            continue
        prefs.get_devices()
        found = False
        for device in prefs.devices:
            if device.type == device_type:
                found = True
                break
        if found:
            chosen = device_type
            break
        print("No device found for compute type: " + device_type)

    if chosen is None:
        message = (
            "Не найден GPU NVIDIA (OPTIX или CUDA). Рендер на CPU запрещён.\n"
            "Проверьте nvidia-smi и установку пакета cuda, затем запускайте\n"
            "Blender через prime-run: prime-run blender --background --python ..."
        )
        print(message)
        raise RuntimeError(message)

    # Keep only devices of the chosen type. CPU and Intel iGPU stay off.
    prefs.compute_device_type = chosen
    prefs.get_devices()
    for device in prefs.devices:
        if device.type == chosen:
            device.use = True
        else:
            device.use = False

    scene = bpy.context.scene
    scene.cycles.device = "GPU"

    # OptiX denoiser when OptiX is used, OpenImageDenoise otherwise.
    if chosen == "OPTIX":
        try:
            scene.cycles.denoiser = "OPTIX"
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_denoising = True

    print("Compute device type: " + chosen)
    print("Cycles device list:")
    for device in prefs.devices:
        print("  %s  type=%s  use=%s" % (device.name, device.type, device.use))
    return chosen
