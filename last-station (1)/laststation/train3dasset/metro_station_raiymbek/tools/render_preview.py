#!/usr/bin/env python3
"""Software preview renderer for the generated station.

This is only for eyeballing the level without Blender: it flattens the same
node tree the GLB uses, projects the textured triangles and shades them with a
simple baked-style approximation.  Transparent reflection decals and the
invisible collision meshes are skipped.

Run:  python tools/render_preview.py
"""

from __future__ import annotations

import math
import os
import struct
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import atlas  # noqa: E402
import build_station as bs  # noqa: E402

TEX = os.path.join(ROOT, "textures")
OUT = os.path.join(ROOT, "previews")


def load_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    idat = bytearray()
    w = h = ct = bd = None
    while pos < len(data):
        ln = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, bd, ct, _, _, inter = struct.unpack(">IIBBBBB", chunk)
            assert bd == 8 and inter == 0
        elif tag == b"IDAT":
            idat += chunk
        elif tag == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    ch = {2: 3, 6: 4}[ct]
    stride = w * ch
    img = np.zeros((h, w, ch), np.float32)
    for y in range(h):
        f = raw[y * (stride + 1)]
        assert f == 0, "only filter 0 expected"
        line = np.frombuffer(raw, dtype=np.uint8, count=stride,
                             offset=y * (stride + 1) + 1)
        img[y] = line.reshape(w, ch) / 255.0
    return img


def quat_matrix(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], np.float64)


def collect(parts, root):
    chunks = {}
    count = 0

    def walk(node, parent):
        nonlocal count
        M = np.array(parent, np.float64, copy=True)
        if "translation" in node:
            T = np.eye(4)
            T[:3, 3] = node["translation"]
            M = M @ T
        if "rotation" in node:
            R = np.eye(4)
            R[:3, :3] = quat_matrix(node["rotation"])
            M = M @ R
        mesh_name = node.get("mesh")
        if mesh_name and mesh_name in parts:
            part = parts[mesh_name]
            for mat, g in part.groups.items():
                if mat in ("collision", "arch_sheen"):
                    continue
                if not g["idx"]:
                    continue
                posv = np.array(g["pos"], np.float64).reshape(-1, 3)
                nrmv = np.array(g["nrm"], np.float64).reshape(-1, 3)
                uvv = np.array(g["uv"], np.float64).reshape(-1, 2)
                tri = np.array(g["idx"], np.int64).reshape(-1, 3)
                pos = posv[tri]
                nrm = nrmv[tri]
                uv = uvv[tri]
                pos = pos @ M[:3, :3].T + M[:3, 3]
                nrm = nrm @ M[:3, :3].T
                cnt = len(pos)
                chunks.setdefault(mat, []).append((pos, nrm, uv))
                count += cnt
        for kid in node.get("children", []):
            walk(kid, M)

    walk(root, np.eye(4))
    out = {}
    for mat, items in chunks.items():
        out[mat] = (
            np.concatenate([i[0] for i in items], 0),
            np.concatenate([i[1] for i in items], 0),
            np.concatenate([i[2] for i in items], 0),
        )
    return out, count


def normalise(v):
    n = np.linalg.norm(v)
    return v / max(n, 1e-9)


def render(scene, width, height, cam, target, hfov, fname, title):
    cam = np.asarray(cam, np.float64)
    target = np.asarray(target, np.float64)
    fwd = normalise(target - cam)
    world_up = np.array([0.0, 1.0, 0.0])
    right = normalise(np.cross(fwd, world_up))
    up = np.cross(right, fwd)
    focal = 0.5 * width / math.tan(math.radians(hfov) * 0.5)

    img = np.zeros((height, width, 3), np.float32)
    # warm underground background with a soft vertical gradient
    yy = (np.arange(height) / height)[:, None, None]
    img[:] = np.array([0.055, 0.043, 0.034], np.float32) * (1.0 - yy * 0.5)
    img = img + np.array([0.035, 0.028, 0.022], np.float32) * yy
    depth = np.full((height, width), np.inf, np.float32)

    tex = {
        "arch": (TEX_ARCH, TEX_ARCH_EM, 1.0, False),
        "arch_light": (TEX_ARCH, TEX_ARCH_EM, 2.4, True),
        "arch_emergency": (TEX_ARCH, TEX_ARCH_EM, 2.8, True),
        "props": (TEX_PROPS, TEX_PROPS_EM, 1.5, False),
    }

    key = normalise(np.array([0.36, 1.0, -0.28]))
    fill = normalise(np.array([-0.10, 0.25, -1.0]))
    amb = np.array([0.62, 0.62, 0.66], np.float64)
    warm = np.array([1.0, 0.78, 0.56], np.float64)

    t0 = time.time()
    tri_done = 0
    for mat, (pos, nrm, uv) in scene.items():
        if mat not in tex:
            continue
        base_tex, emis_tex, em_strength, unlit = tex[mat]
        rel = pos - cam
        cx = rel @ right
        cy = rel @ up
        cz = rel @ fwd
        valid = (cz > 0.12).all(axis=1)
        if not valid.any():
            continue
        sx = width * 0.5 + focal * cx / cz
        sy = height * 0.5 - focal * cy / cz
        centroid = pos.mean(axis=1)
        tri_n = nrm[:, 0, :]
        facing = np.einsum("ij,ij->i", tri_n, cam - centroid)
        valid &= facing > 1e-6
        idxs = np.nonzero(valid)[0]
        light = (amb[None, :]
                 + np.clip(tri_n @ key, 0, 1)[:, None] * 0.58
                 * np.array([0.98, 0.94, 0.86])[None, :]
                 + np.clip(tri_n @ fill, 0, 1)[:, None] * 0.20
                 * warm[None, :]
                 + np.clip(-tri_n[:, 1], 0, 1)[:, None] * 0.34
                 * np.array([1.0, 0.94, 0.86])[None, :])
        # cheap vertical occlusion, darker down in the track pit / wall base
        ao = 0.80 + 0.20 * np.clip((centroid[:, 1] + 1.2) / 4.4, 0, 1)
        light = light * ao[:, None]
        for i in idxs:
            tri_done += 1
            x = sx[i]
            y = sy[i]
            z = cz[i]
            x0 = max(0, int(np.floor(x.min())))
            x1 = min(width, int(np.ceil(x.max())) + 1)
            y0 = max(0, int(np.floor(y.min())))
            y1 = min(height, int(np.ceil(y.max())) + 1)
            if x1 - x0 < 1 or y1 - y0 < 1:
                continue
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-9:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1) + 0.5,
                               np.arange(y0, y1) + 0.5)
            l1 = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) *
                  (Y - y[2])) / den
            l2 = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) *
                  (Y - y[2])) / den
            l3 = 1.0 - l1 - l2
            inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not inside.any():
                continue
            iz = 1.0 / z
            w = l1 * iz[0] + l2 * iz[1] + l3 * iz[2]
            zz = 1.0 / w
            sub_depth = depth[y0:y1, x0:x1]
            mask = inside & (zz < sub_depth)
            if not mask.any():
                continue
            uu = (l1 * uv[i, 0, 0] * iz[0] + l2 * uv[i, 1, 0] * iz[1] +
                  l3 * uv[i, 2, 0] * iz[2]) / w
            vv = (l1 * uv[i, 0, 1] * iz[0] + l2 * uv[i, 1, 1] * iz[1] +
                  l3 * uv[i, 2, 1] * iz[2]) / w
            u = uu[mask]
            v = vv[mask]
            xi = np.clip((u * base_tex.shape[1]).astype(np.int32), 0,
                         base_tex.shape[1] - 1)
            yi = np.clip((v * base_tex.shape[0]).astype(np.int32), 0,
                         base_tex.shape[0] - 1)
            base = base_tex[yi, xi, :3]
            if unlit:
                col = base * 0.65 + emis_tex[yi, xi, :3] * (em_strength * 0.75)
            else:
                col = base * light[i] + emis_tex[yi, xi, :3] * em_strength
            col = np.clip(col, 0.0, 8.0)
            # filmic-ish tone curve
            col = 1.0 - np.exp(-col * 1.05)
            sub = img[y0:y1, x0:x1]
            sub[mask] = np.clip(col, 0.0, 1.0)
            sub_depth[mask] = zz[mask]

    # vignette + gentle lift
    xs = (np.arange(width) / width - 0.5)[None, :]
    ys = (np.arange(height) / height - 0.5)[:, None]
    vig = np.clip(1.0 - 0.85 * (xs * xs + ys * ys), 0.45, 1.0)
    img = img * vig[..., None]
    img = np.clip(img ** (1 / 1.02) * 1.03, 0, 1)
    atlas.save_png(os.path.join(OUT, fname), img)
    print("  %-12s %5d tris  %5.1fs" % (title, tri_done, time.time() - t0))


TEX_ARCH = None
TEX_ARCH_EM = None
TEX_PROPS = None
TEX_PROPS_EM = None


def main():
    global TEX_ARCH, TEX_ARCH_EM, TEX_PROPS, TEX_PROPS_EM
    os.makedirs(OUT, exist_ok=True)
    TEX_ARCH = load_png(os.path.join(TEX, "architecture_basecolor.png"))
    TEX_ARCH_EM = load_png(os.path.join(TEX, "architecture_emissive.png"))
    TEX_PROPS = load_png(os.path.join(TEX, "props_basecolor.png"))
    TEX_PROPS_EM = load_png(os.path.join(TEX, "props_emissive.png"))

    print("building scene ...")
    parts, root = bs.build_scene()
    scene, n = collect(parts, root)
    print("  %d unique meshes, %d rendered triangles" % (len(parts), n))

    W, H = 1080, 608
    print("rendering previews ...")
    render(scene, W, H, (2.4, 1.75, -36.0), (-0.5, 2.4, 24.0), 78,
           "view_hall.png", "hall")
    render(scene, W, H, (3.2, 1.70, 12.0), (-1.8, 1.85, -8.0), 70,
           "view_pillars.png", "pillars")
    render(scene, W, H, (2.0, 1.80, -30.0), (-0.3, 2.00, -40.3), 64,
           "view_mural.png", "mural end")
    render(scene, W, H, (0.2, 1.75, 31.0), (0.0, 2.35, 42.0), 76,
           "view_exits.png", "exits")
    render(scene, W, H, (0.0, 1.45, 4.0), (0.0, 6.8, 7.0), 80,
           "view_vault.png", "vault")
    print("wrote previews to %s" % OUT)


if __name__ == "__main__":
    main()
