#!/usr/bin/env python3
"""Tiny mesh builder + glTF 2.0 (.glb) writer for the station asset.

No Blender, no third-party glTF library: the whole scene is generated as
triangle soup here and written into one self-contained GLB with the two
hand-painted atlases embedded as PNG images.

Coordinates are authored directly in glTF space: metres, +Y up, the platform
centre at the origin and the hall running along Z.
"""

from __future__ import annotations

import json
import math
import os
import struct

import numpy as np


# ---------------------------------------------------------------------------
# mesh container
# ---------------------------------------------------------------------------
class MeshPart:
    """One named node's geometry, split into one primitive per material."""

    def __init__(self, name):
        self.name = name
        self.groups = {}   # material -> dict(pos, nrm, uv, idx)

    def _g(self, material):
        if material not in self.groups:
            self.groups[material] = {
                "pos": [], "nrm": [], "uv": [], "idx": [], "count": 0,
            }
        return self.groups[material]

    # -- primitives -------------------------------------------------------
    def quad(self, p0, p1, p2, p3, uv0, uv1, uv2, uv3, material,
             normal=None):
        g = self._g(material)
        p0, p1, p2, p3 = (np.asarray(p, np.float64) for p in (p0, p1, p2, p3))
        if normal is None:
            n = np.cross(p1 - p0, p2 - p0)
            if np.linalg.norm(n) < 1e-12:
                n = np.cross(p2 - p0, p3 - p0)
            n = n / max(np.linalg.norm(n), 1e-12)
        else:
            n = np.asarray(normal, np.float64)
        base = g["count"]
        for p, uv in ((p0, uv0), (p1, uv1), (p2, uv2), (p3, uv3)):
            g["pos"].append(tuple(float(v) for v in p))
            g["nrm"].append(tuple(float(v) for v in n))
            g["uv"].append((float(uv[0]), float(uv[1])))
        g["idx"].extend((base, base + 1, base + 2, base, base + 2, base + 3))
        g["count"] += 4

    def tri(self, p0, p1, p2, uv0, uv1, uv2, material, normal=None):
        g = self._g(material)
        p0, p1, p2 = (np.asarray(p, np.float64) for p in (p0, p1, p2))
        if normal is None:
            n = np.cross(p1 - p0, p2 - p0)
            n = n / max(np.linalg.norm(n), 1e-12)
        else:
            n = np.asarray(normal, np.float64)
        base = g["count"]
        for p, uv in ((p0, uv0), (p1, uv1), (p2, uv2)):
            g["pos"].append(tuple(float(v) for v in p))
            g["nrm"].append(tuple(float(v) for v in n))
            g["uv"].append((float(uv[0]), float(uv[1])))
        g["idx"].extend((base, base + 1, base + 2))
        g["count"] += 3

    # -- boxes ------------------------------------------------------------
    @staticmethod
    def _frame(rot):
        if rot is None:
            return np.eye(3)
        return np.asarray(rot, np.float64)

    def box(self, center, size, rect, material, rot=None, faces=None,
            skip=()):
        """Axis-aligned (optionally rotated) box; UVs stretched per face.

        faces: optional dict face-name -> uv rect, overriding `rect`.
        face names: px nx py ny pz nz.
        """
        c = np.asarray(center, np.float64)
        s = np.asarray(size, np.float64) * 0.5
        R = self._frame(rot)
        faces = faces or {}

        def uv_for(name):
            r = faces.get(name, rect)
            if r is None:
                return None
            return r

        specs = {
            "px": ((1, 0, 0), (0, 0, -1), (0, 1, 0), s[2], s[1]),
            "nx": ((-1, 0, 0), (0, 0, 1), (0, 1, 0), s[2], s[1]),
            "py": ((0, 1, 0), (1, 0, 0), (0, 0, -1), s[0], s[2]),
            "ny": ((0, -1, 0), (1, 0, 0), (0, 0, 1), s[0], s[2]),
            "pz": ((0, 0, 1), (1, 0, 0), (0, 1, 0), s[0], s[1]),
            "nz": ((0, 0, -1), (-1, 0, 0), (0, 1, 0), s[0], s[1]),
        }
        for name, (n, u, v, hu, hv) in specs.items():
            if name in skip:
                continue
            r = uv_for(name)
            if r is None:
                continue
            n = R @ np.array(n, np.float64)
            u = R @ np.array(u, np.float64)
            v = R @ np.array(v, np.float64)
            f = c + n * (s[0] if name in ("px", "nx") else
                         s[1] if name in ("py", "ny") else s[2])
            u = u * hu
            v = v * hv
            self.quad(f - u - v, f + u - v, f + u + v, f - u + v,
                      uv_rect(r, 0, 0), uv_rect(r, 1, 0),
                      uv_rect(r, 1, 1), uv_rect(r, 0, 1), material, normal=n)

    def tiled_box(self, center, size, rect, material, tile_u=2.0,
                  tile_v=2.0, rot=None, skip=()):
        """Four side faces, subdivided so every UV cell sits inside the atlas
        region (no atlas bleeding) and the stone texture keeps its scale."""
        c = np.asarray(center, np.float64)
        s = np.asarray(size, np.float64) * 0.5
        R = self._frame(rot)
        specs = {
            "px": ((1, 0, 0), (0, 0, -1), (0, 1, 0), 2 * s[2], 2 * s[1]),
            "nx": ((-1, 0, 0), (0, 0, 1), (0, 1, 0), 2 * s[2], 2 * s[1]),
            "pz": ((0, 0, 1), (1, 0, 0), (0, 1, 0), 2 * s[0], 2 * s[1]),
            "nz": ((0, 0, -1), (-1, 0, 0), (0, 1, 0), 2 * s[0], 2 * s[1]),
        }
        for name, (n, u, v, lu, lv) in specs.items():
            if name in skip:
                continue
            n = R @ np.array(n, np.float64)
            u = R @ np.array(u, np.float64)
            v = R @ np.array(v, np.float64)
            f = c + n * (s[0] if name in ("px", "nx") else s[2])
            nu = max(1, int(round(lu / tile_u)))
            nv = max(1, int(round(lv / tile_v)))
            for i in range(nu):
                for j in range(nv):
                    u0, u1 = i / nu, (i + 1) / nu
                    v0, v1 = j / nv, (j + 1) / nv
                    p00 = f - u * lu / 2 + u * lu * u0 - v * lv / 2 + v * lv * v0
                    p10 = f - u * lu / 2 + u * lu * u1 - v * lv / 2 + v * lv * v0
                    p11 = f - u * lu / 2 + u * lu * u1 - v * lv / 2 + v * lv * v1
                    p01 = f - u * lu / 2 + u * lu * u0 - v * lv / 2 + v * lv * v1
                    self.quad(p00, p10, p11, p01,
                              uv_rect(rect, u0, v0), uv_rect(rect, u1, v0),
                              uv_rect(rect, u1, v1), uv_rect(rect, u0, v1),
                              material, normal=n)

    def tiled_box_world(self, center, size, rect, material, tile=2.0,
                        rot=None, skip=()):
        """Box side faces with one constant, world-space texel density.

        ``rect`` covers ``tile`` metres in both axes.  A face shorter than a
        tile samples the corresponding sub-rect of the atlas instead of
        squeezing the whole tile into it, so narrow trims keep the same block
        size as the wide wall and never smear.  Longer faces are split into
        full tiles plus a cropped remainder.
        """
        c = np.asarray(center, np.float64)
        s = np.asarray(size, np.float64) * 0.5
        R = self._frame(rot)
        specs = {
            "px": ((1, 0, 0), (0, 0, -1), (0, 1, 0), 2 * s[2], 2 * s[1]),
            "nx": ((-1, 0, 0), (0, 0, 1), (0, 1, 0), 2 * s[2], 2 * s[1]),
            "pz": ((0, 0, 1), (1, 0, 0), (0, 1, 0), 2 * s[0], 2 * s[1]),
            "nz": ((0, 0, -1), (-1, 0, 0), (0, 1, 0), 2 * s[0], 2 * s[1]),
        }

        def spans(length):
            out = []
            done = 0.0
            while done < length - 1e-9:
                step = min(tile, length - done)
                out.append((done / length, (done + step) / length, step / tile))
                done += step
            return out

        for name, (n, u, v, lu, lv) in specs.items():
            if name in skip:
                continue
            n = R @ np.array(n, np.float64)
            u = R @ np.array(u, np.float64)
            v = R @ np.array(v, np.float64)
            f = c + n * (s[0] if name in ("px", "nx") else s[2])
            for ua, ub, uvu in spans(lu):
                for va, vb, uvv in spans(lv):
                    p00 = f - u * lu / 2 + u * lu * ua - v * lv / 2 + v * lv * va
                    p10 = f - u * lu / 2 + u * lu * ub - v * lv / 2 + v * lv * va
                    p11 = f - u * lu / 2 + u * lu * ub - v * lv / 2 + v * lv * vb
                    p01 = f - u * lu / 2 + u * lu * ua - v * lv / 2 + v * lv * vb
                    self.quad(p00, p10, p11, p01,
                              uv_rect(rect, 0.0, 0.0),
                              uv_rect(rect, uvu, 0.0),
                              uv_rect(rect, uvu, uvv),
                              uv_rect(rect, 0.0, uvv),
                              material, normal=n)

    # -- curved things ----------------------------------------------------
    def cylinder(self, center, radius, height, segments, rect, material,
                 cap_rect=None, axis="y", taper=1.0):
        c = np.asarray(center, np.float64)
        if axis == "y":
            ax, a1, a2 = np.array((0, 1, 0)), np.array((1, 0, 0)), np.array((0, 0, 1))
        elif axis == "x":
            ax, a1, a2 = np.array((1, 0, 0)), np.array((0, 0, 1)), np.array((0, 1, 0))
        else:
            ax, a1, a2 = np.array((0, 0, 1)), np.array((1, 0, 0)), np.array((0, 1, 0))
        h = height / 2.0
        top_r = radius * taper
        for i in range(segments):
            a0 = 2 * math.pi * i / segments
            a1v = 2 * math.pi * (i + 1) / segments
            d0 = a1 * math.cos(a0) + a2 * math.sin(a0)
            d1 = a1 * math.cos(a1v) + a2 * math.sin(a1v)
            p0 = c - ax * h + d0 * radius
            p1 = c - ax * h + d1 * radius
            p2 = c + ax * h + d1 * top_r
            p3 = c + ax * h + d0 * top_r
            n0 = d0
            n1 = d1
            self.quad(p0, p1, p2, p3,
                      uv_rect(rect, i / segments, 0),
                      uv_rect(rect, (i + 1) / segments, 0),
                      uv_rect(rect, (i + 1) / segments, 1),
                      uv_rect(rect, i / segments, 1),
                      material, normal=(n0 + n1) / 2)
        if cap_rect is not None:
            for sign in (-1, 1):
                cc = c + ax * h * sign
                n = ax * sign
                for i in range(segments):
                    a0 = 2 * math.pi * i / segments
                    a1v = 2 * math.pi * (i + 1) / segments
                    r = top_r if sign > 0 else radius
                    d0 = a1 * math.cos(a0) + a2 * math.sin(a0)
                    d1 = a1 * math.cos(a1v) + a2 * math.sin(a1v)
                    self.tri(cc, cc + d0 * r, cc + d1 * r,
                             uv_rect(cap_rect, 0.5, 0.5),
                             uv_rect(cap_rect, 0.5 + 0.5 * math.cos(a0),
                                     0.5 + 0.5 * math.sin(a0)),
                             uv_rect(cap_rect, 0.5 + 0.5 * math.cos(a1v),
                                     0.5 + 0.5 * math.sin(a1v)),
                             material, normal=n)

    def sphere(self, center, radius, rings, segments, rect, material,
               scale=(1, 1, 1)):
        c = np.asarray(center, np.float64)
        sc = np.asarray(scale, np.float64)
        for j in range(rings):
            phi0 = math.pi * j / rings
            phi1 = math.pi * (j + 1) / rings
            for i in range(segments):
                th0 = 2 * math.pi * i / segments
                th1 = 2 * math.pi * (i + 1) / segments
                def pt(phi, th):
                    return c + np.array([
                        math.sin(phi) * math.cos(th) * radius * sc[0],
                        math.cos(phi) * radius * sc[1],
                        math.sin(phi) * math.sin(th) * radius * sc[2]])
                p00 = pt(phi0, th0)
                p10 = pt(phi0, th1)
                p11 = pt(phi1, th1)
                p01 = pt(phi1, th0)
                u0, u1 = i / segments, (i + 1) / segments
                v0, v1 = 1 - j / rings, 1 - (j + 1) / rings
                if j == 0:
                    self.tri(p00, p11, p01,
                             uv_rect(rect, (u0 + u1) * 0.5, 1),
                             uv_rect(rect, u1, v1), uv_rect(rect, u0, v1),
                             material)
                elif j == rings - 1:
                    self.tri(p00, p10, p01,
                             uv_rect(rect, u0, v0), uv_rect(rect, u1, v0),
                             uv_rect(rect, (u0 + u1) * 0.5, 0), material)
                else:
                    self.quad(p00, p10, p11, p01,
                              uv_rect(rect, u0, v0), uv_rect(rect, u1, v0),
                              uv_rect(rect, u1, v1), uv_rect(rect, u0, v1),
                              material)

    # -- stats ------------------------------------------------------------
    def triangles(self):
        return sum(len(g["idx"]) // 3 for g in self.groups.values())


def uv_rect(rect, u, v):
    """Map local uv (v up) into an atlas rect given in image coordinates
    (top-left origin), which is how the texture atlases are laid out."""
    x0, y0, x1, y1 = rect
    return (x0 + u * (x1 - x0), y0 + (1.0 - v) * (y1 - y0))


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float64)


def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float64)


def quat_y(deg):
    a = math.radians(deg) / 2.0
    return (0.0, math.sin(a), 0.0, math.cos(a))


# ---------------------------------------------------------------------------
# GLB writer
# ---------------------------------------------------------------------------
class GLB:
    def __init__(self):
        self.bin = bytearray()
        self.views = []
        self.accessors = []
        self.images = []
        self.textures = []
        self.materials = []
        self.meshes = []
        self.nodes = []

    def _align(self):
        while len(self.bin) % 4:
            self.bin.append(0)

    def view(self, data, target=None):
        self._align()
        off = len(self.bin)
        self.bin.extend(data)
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
        if target is not None:
            v["target"] = target
        self.views.append(v)
        return len(self.views) - 1

    def accessor(self, arr, kind, component=5126, target=None,
                 minmax=False):
        data = np.ascontiguousarray(arr)
        if component == 5126:
            data = data.astype(np.float32)
        elif component == 5125:
            data = data.astype(np.uint32)
        raw = data.tobytes()
        bv = self.view(raw, target)
        counts = {5126: 4, 5125: 4}[component]
        comps = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[kind]
        acc = {
            "bufferView": bv,
            "componentType": component,
            "count": int(data.shape[0]),
            "type": kind,
        }
        if minmax:
            acc["min"] = [float(x) for x in np.min(data, axis=0)]
            acc["max"] = [float(x) for x in np.max(data, axis=0)]
        self.accessors.append(acc)
        return len(self.accessors) - 1

    def image(self, path):
        with open(path, "rb") as f:
            data = f.read()
        bv = self.view(data)
        self.images.append({
            "bufferView": bv,
            "mimeType": "image/png",
            "name": os.path.splitext(os.path.basename(path))[0],
        })
        return len(self.images) - 1


def _mat(spec):
    pbr = {
        "baseColorFactor": spec.get("base_color", [1, 1, 1, 1]),
        "metallicFactor": spec.get("metallic", 1.0),
        "roughnessFactor": spec.get("roughness", 1.0),
    }
    if spec.get("base") is not None:
        pbr["baseColorTexture"] = {"index": spec["base"]}
    if spec.get("orm") is not None:
        pbr["metallicRoughnessTexture"] = {"index": spec["orm"]}
    m = {"name": spec["name"], "pbrMetallicRoughness": pbr}
    if spec.get("normal") is not None:
        m["normalTexture"] = {"index": spec["normal"], "scale": 1.0}
    if spec.get("orm") is not None:
        m["occlusionTexture"] = {"index": spec["orm"], "strength": 1.0}
    if spec.get("emissive") is not None:
        m["emissiveTexture"] = {"index": spec["emissive"]}
        m["emissiveFactor"] = spec.get("emissive_factor", [1, 1, 1])
    elif spec.get("emissive_factor") is not None:
        m["emissiveFactor"] = spec["emissive_factor"]
    if spec.get("alpha_mode"):
        m["alphaMode"] = spec["alpha_mode"]
    if spec.get("double_sided"):
        m["doubleSided"] = True
    if spec.get("unlit"):
        m.setdefault("extensions", {})["KHR_materials_unlit"] = {}
    if spec.get("emissive_strength"):
        m.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {
            "emissiveStrength": spec["emissive_strength"]}
    return m


def export_glb(path, parts, nodes, textures, materials, root_extras=None):
    """parts: dict mesh-name -> MeshPart (all meshes that may be referenced).
    nodes: nested list of dicts: name, mesh?, translation?, rotation?,
           scale?, children?.
    textures: list of (image path) in texture-index order.
    materials: dict material-key -> spec with base/normal/orm/emissive
               indices already resolved.
    """
    g = GLB()
    tex_indices = [g.image(p) for p in textures]
    g.textures = [{"sampler": 0, "source": i} for i in range(len(tex_indices))]
    g.materials = [_mat(materials[k]) for k in materials]
    mat_index = {k: i for i, k in enumerate(materials)}

    mesh_index = {}
    for name, part in parts.items():
        prims = []
        for mat_key, data in part.groups.items():
            if not data["idx"]:
                continue
            pos = np.array(data["pos"], np.float32)
            nrm = np.array(data["nrm"], np.float32)
            uv = np.array(data["uv"], np.float32)
            idx = np.array(data["idx"], np.uint32)
            a_pos = g.accessor(pos, "VEC3", 5126, 34962, minmax=True)
            a_nrm = g.accessor(nrm, "VEC3", 5126, 34962)
            a_uv = g.accessor(uv, "VEC2", 5126, 34962)
            a_idx = g.accessor(idx, "SCALAR", 5125, 34963)
            prims.append({
                "attributes": {"POSITION": a_pos, "NORMAL": a_nrm,
                               "TEXCOORD_0": a_uv},
                "indices": a_idx,
                "material": mat_index[mat_key],
                "mode": 4,
            })
        if not prims:
            continue
        g.meshes.append({"name": name, "primitives": prims})
        mesh_index[name] = len(g.meshes) - 1

    def emit(node):
        out = {"name": node["name"]}
        if node.get("mesh"):
            out["mesh"] = mesh_index[node["mesh"]]
        if "translation" in node:
            out["translation"] = [float(v) for v in node["translation"]]
        if "rotation" in node:
            out["rotation"] = [float(v) for v in node["rotation"]]
        if "scale" in node:
            out["scale"] = [float(v) for v in node["scale"]]
        if node.get("extras"):
            out["extras"] = node["extras"]
        kids = node.get("children")
        if kids:
            idxs = [emit(k) for k in kids]
            out["children"] = idxs
        g.nodes.append(out)
        return len(g.nodes) - 1

    scene_roots = [emit(n) for n in nodes]

    doc = {
        "asset": {"version": "2.0", "generator":
                  "Raiymbek Batyr station generator (numpy glTF writer)"},
        "scene": 0,
        "scenes": [{"name": "RaiymbekBatyrStation", "nodes": scene_roots}],
        "nodes": g.nodes,
        "meshes": g.meshes,
        "materials": g.materials,
        "textures": g.textures,
        "images": g.images,
        "samplers": [{
            "magFilter": 9729, "minFilter": 9987,
            "wrapS": 10497, "wrapT": 10497,
        }],
        "accessors": g.accessors,
        "bufferViews": g.views,
        "buffers": [{"byteLength": 0}],
        "extensionsUsed": ["KHR_materials_emissive_strength",
                            "KHR_materials_unlit"],
    }
    if root_extras:
        doc["scenes"][0]["extras"] = root_extras

    g._align()
    doc["buffers"][0]["byteLength"] = len(g.bin)
    js = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    while len(js) % 4:
        js += b" "
    bin_data = bytes(g.bin)
    while len(bin_data) % 4:
        bin_data += b"\x00"

    total = 12 + 8 + len(js) + 8 + len(bin_data)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(bin_data), 0x004E4942))
        f.write(bin_data)
    return total
