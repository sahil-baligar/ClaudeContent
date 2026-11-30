"""Optional headless Blender (4.x / 5.x) Cycles procedural liminal & planet still generator.

Usage:
  blender -b -P tools/blender_kits.py -- jobs.json stills_out_dir [samples]
where jobs.json = [{"name": "d01_o1c1", "kit": "poolroom", "variant": "wide", "seed": 11}, ...]
"""
import json
import math
import os
import random
import sys
import bpy
from mathutils import Vector


def reset_scene(w=1080, h=1920, samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "PNG"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.015, 0.018, 0.024, 1.0)
    bg.inputs[1].default_value = 1.0
    return sc


def make_mat(name, color, rough=0.45, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if emit > 0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def add_cam(sc, loc, target, lens=20.0):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam


def build_hall(sc, kit, variant, seed):
    rng = random.Random(seed)
    tints = {
        "poolroom": ((0.62, 0.85, 0.88), (0.14, 0.55, 0.65)),
        "corridor": ((0.76, 0.71, 0.44), (0.48, 0.42, 0.24)),
        "motel": ((0.18, 0.28, 0.40), (0.16, 0.18, 0.22)),
        "stairwell": ((0.62, 0.64, 0.67), (0.38, 0.40, 0.43)),
    }
    wall_c, floor_c = tints.get(kit, tints["corridor"])
    m_wall = make_mat("wall", wall_c, rough=0.55)
    m_floor = make_mat("floor", floor_c, rough=0.12 if kit == "poolroom" else 0.65)
    m_lamp = make_mat("lamp", (1.0, 0.96, 0.86), rough=0.2, emit=14.0)

    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 14, 0))
    bpy.context.active_object.data.materials.append(m_floor)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 14, 3.6), rotation=(math.pi, 0, 0))
    bpy.context.active_object.data.materials.append(m_wall)

    for side in (-1, 1):
        for i in range(7):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * 2.6, 2.0 + i * 3.4, 1.8))
            o = bpy.context.active_object
            o.scale = (0.35, 1.1, 1.8)
            o.data.materials.append(m_wall)
    for i in range(6):
        if variant == "outcome" and seed % 2 == 1 and i >= 3:
            continue
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 2.5 + i * 3.6, 3.55))
        o = bpy.context.active_object
        o.scale = (0.7, 0.25, 0.04)
        o.data.materials.append(m_lamp)

    cam_x = rng.uniform(-0.4, 0.4) if variant != "wide" else 0.0
    cam_y = 0.0 if variant == "wide" else (3.2 if variant == "detail" else 6.0)
    add_cam(sc, (cam_x, cam_y, 1.55), (0.0, cam_y + 12.0, 1.5), lens=22.0 if variant == "detail" else 18.0)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    jobs = json.load(open(argv[0], encoding="utf-8"))
    out_dir = argv[1]
    samples = int(argv[2]) if len(argv) > 2 else 64
    os.makedirs(out_dir, exist_ok=True)
    for j in jobs:
        sc = reset_scene(samples=samples)
        build_hall(sc, j.get("kit", "corridor"), j.get("variant", "wide"), int(j.get("seed", 1)))
        sc.render.filepath = os.path.join(out_dir, j["name"] + ".png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
