#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPU setup helper for the "Sairan" station renders.

Imported by every render script.  It forces Cycles to use the DISCRETE GPU:
  - tries compute types in the order OPTIX, CUDA, HIP, ONEAPI, METAL;
  - keeps the first type that reports a real, non-integrated GPU;
  - enables only those devices and switches the CPU off;
  - enables adaptive sampling and the OptiX / OIDN denoiser;
  - prints the device list and writes renders/gpu_log.txt.

If no discrete GPU is found the function does NOT fall back to the CPU
silently: it writes the reason to the log and returns None.
"""

import os
import subprocess

import bpy

ORDER = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")
INTEGRATED_HINTS = (
    "intel(r) uhd", "intel(r) iris", "iris xe", "radeon(tm) graphics",
    "vega 8", "vega 11", "apple m1", "apple m2", "llvmpipe",
)


def _root():
    return os.path.dirname(os.path.abspath(__file__))


def _is_integrated(name):
    low = name.lower()
    return any(hint in low for hint in INTEGRATED_HINTS)


def _nvidia_smi():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10)
        return out.stdout.strip()
    except Exception as error:  # no driver / not NVIDIA
        return "nvidia-smi unavailable: %s" % error


def setup_gpu(scene=None, log_path=None, print_devices=True):
    """Configure Cycles for the discrete GPU and log the result."""
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    chosen_type = None
    chosen_devices = []
    attempts = []
    for compute in ORDER:
        try:
            prefs.compute_device_type = compute
            prefs.get_devices()
        except Exception as error:
            attempts.append("%s: unavailable (%s)" % (compute, error))
            continue
        devices = list(prefs.devices)
        usable = [d for d in devices if d.type == compute and not _is_integrated(d.name)]
        attempts.append("%s: %s" % (compute, ", ".join("%s [%s]" % (d.name, d.type) for d in devices) or "no devices"))
        if usable:
            chosen_type = compute
            chosen_devices = usable
            break

    lines = ["GPU LOG - station \"Sairan\"", "Blender %s" % bpy.app.version_string,
             "nvidia-smi: %s" % _nvidia_smi(), "-" * 70]
    lines.extend(attempts)

    if chosen_type is None:
        lines.append("RESULT: no discrete GPU found - rendering STOPPED (no CPU fallback)")
        text = "\n".join(lines) + "\n"
        print(text)
        with open(log_path or os.path.join(_root(), "renders", "gpu_log.txt"), "w",
                  encoding="utf-8") as handle:
            handle.write(text)
        return None

    for device in prefs.devices:
        device.use = device in chosen_devices
    scene.cycles.device = "GPU"
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    try:
        scene.cycles.denoiser = "OPTIX" if chosen_type == "OPTIX" else "OPENIMAGEDENOISE"
    except Exception:
        pass
    try:
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass

    lines.append("-" * 70)
    lines.append("CHOSEN COMPUTE TYPE: %s" % chosen_type)
    for device in chosen_devices:
        lines.append("CHOSEN DEVICE: %s [%s]" % (device.name, device.type))
    lines.append("CPU devices disabled: %d" % len([d for d in prefs.devices if not d.use]))
    lines.append("RESULT: GPU rendering enabled")
    text = "\n".join(lines) + "\n"
    print(text)
    with open(log_path or os.path.join(_root(), "renders", "gpu_log.txt"), "w",
              encoding="utf-8") as handle:
        handle.write(text)
    return chosen_type
