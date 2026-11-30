"""Optional headless Blender (4.x / 5.x) Cycles procedural liminal & planet still generator.

Usage:
  blender -b -P tools/blender_kits.py -- jobs.json stills_out_dir [samples]
where jobs.json = [{"name": "o1c1", "kit": "poolroom", "variant": "wide", "seed": 11, "ext": ".jpg"}, ...]
"""
import json
import math
import os
import random
import sys
import bpy
from mathutils import Vector

PLANET_KITS = {"amber_grass", "ice_rings", "cobalt_sea", "glass_dunes", "monolith_fog", "biolum_forest"}


def reset_scene(w=720, h=1280, samples=48, world_rgb=(0.012, 0.015, 0.022), world_str=1.0, fmt="JPEG"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for ct in ("OPTIX", "CUDA", "HIP", "METAL"):
            try:
                prefs.compute_device_type = ct
                prefs.get_devices()
                if any(d.type != "CPU" for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = True
                    sc.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = fmt
    if fmt == "JPEG":
        sc.render.image_settings.quality = 94
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*world_rgb, 1.0)
    bg.inputs[1].default_value = world_str
    return sc


def make_mat(name, color, rough=0.45, emit=0.0, metallic=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if emit > 0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def box(loc, scale, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    o.data.materials.append(mat)
    return o


def cyl(loc, r, depth, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.data.materials.append(mat)
    return o


def add_cam(sc, loc, target, lens=20.0):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam


def build_liminal(sc, kit, variant, seed):
    rng = random.Random(seed)
    danger = variant == "outcome" and (seed % 2 == 1)
    if kit == "poolroom":
        m_tile = make_mat("tile", (0.72, 0.90, 0.92), rough=0.22)
        m_water = make_mat("water", (0.09, 0.56, 0.66), rough=0.04, spec=0.9)
        m_chrome = make_mat("chrome", (0.82, 0.88, 0.92), rough=0.12, metallic=0.92)
        m_sky = make_mat("sky", (0.85, 0.98, 1.0), rough=0.2, emit=11.0)
        m_safe = make_mat("safe", (0.32, 0.95, 0.55) if variant == "outcome" else (0.95, 0.96, 0.98),
                          rough=0.35, emit=8.0 if variant == "outcome" else 0.0)
        # Sunken pool floor + deck ledges
        box((0, 13, -0.45), (10.0, 30.0, 0.2), m_tile)
        box((0, 13, -0.08), (4.6, 28.0, 0.06), m_water)
        box((-3.5, 13, 0.22), (2.4, 30.0, 0.65), m_tile)
        box((3.5, 13, 0.22), (2.4, 30.0, 0.65), m_tile)
        box((0, 26.5, 2.0), (10.0, 0.5, 4.4), m_tile)
        box((0, 13, 4.1), (10.0, 30.0, 0.2), m_tile)
        # Arched columns & skylight panels
        for i in range(6):
            y = 3.0 + i * 3.8
            for sx in (-2.4, 2.4):
                cyl((sx, y, 2.1), 0.28, 3.9, m_tile)
            box((0, y, 3.98), (2.1, 1.6, 0.06), m_sky)
        # Chrome pool ladder + tile bench with towel stack
        for lx in (-2.15, -1.75):
            cyl((lx, 5.2, 0.65), 0.035, 1.45, m_chrome)
        for rz in (0.15, 0.42, 0.69):
            box((-1.95, 5.2, rz), (0.42, 0.05, 0.04), m_chrome)
        box((2.9, 6.4, 0.72), (0.75, 1.8, 0.35), m_tile)
        box((2.9, 6.2, 0.98), (0.48, 0.55, 0.18), make_mat("towel", (0.96, 0.96, 0.94), rough=0.8))
        # Exit door with green latch at far wall
        box((0, 26.15, 1.45), (1.35, 0.15, 2.3), make_mat("edoor", (0.20, 0.42, 0.48), rough=0.35))
        box((0.48, 26.02, 1.45), (0.14, 0.12, 0.14), m_safe)
        if variant == "wide":
            add_cam(sc, (0.0, 0.4, 1.65), (0.0, 14.0, 1.15), lens=19.0)
        elif variant == "detail":
            add_cam(sc, (-0.4, 3.2, 1.45), (2.2, 6.5, 0.85), lens=24.0)
        else:
            add_cam(sc, (0.0, 9.5, 1.55), (0.0, 26.0, 1.40), lens=22.0)
        return

    if kit == "motel":
        m_wall = make_mat("mwall", (0.14, 0.23, 0.34), rough=0.65)
        m_conc = make_mat("conc", (0.20, 0.22, 0.26), rough=0.75)
        m_awn = make_mat("awn", (0.06, 0.36, 0.58), rough=0.45)
        m_rail = make_mat("rail", (0.42, 0.48, 0.55), rough=0.35, metallic=0.7)
        m_door = make_mat("mdoor", (0.12, 0.48, 0.50), rough=0.45)
        m_warm = make_mat("warm", (1.0, 0.72, 0.34), rough=0.2, emit=16.0)
        m_red = make_mat("red9", (1.0, 0.24, 0.16), rough=0.2, emit=22.0)
        # Parking lot + 2nd floor exterior balcony walkway
        box((2.0, 14, -2.6), (24.0, 34.0, 0.2), make_mat("lot", (0.05, 0.06, 0.08), rough=0.55))
        box((-1.2, 14, 0.0), (3.4, 30.0, 0.22), m_conc)
        box((-3.0, 14, 1.8), (0.4, 30.0, 3.6), m_wall)
        box((-1.1, 14, 3.35), (3.6, 30.0, 0.22), m_awn)
        # Guardrail along right side of balcony
        box((0.42, 14, 1.02), (0.07, 28.0, 0.07), m_rail)
        for i in range(18):
            box((0.42, 1.5 + i * 1.55, 0.52), (0.04, 0.04, 1.0), m_rail)
        # Brass key on railing for detail shot
        box((0.42, 4.65, 1.08), (0.14, 0.22, 0.03), make_mat("brass", (0.92, 0.74, 0.26), rough=0.18, metallic=0.9))
        # Numbered motel doors + lamps along left wall
        for i in range(6):
            dy = 3.2 + i * 3.8
            is_room9 = (i == 4)
            box((-2.76, dy, 1.25), (0.12, 1.05, 2.25), m_red if (danger and is_room9) else m_door)
            if (not danger) or is_room9:
                box((-2.72, dy + 0.85, 2.25), (0.14, 0.22, 0.32), m_red if (danger and is_room9) else m_warm)
        if variant == "wide":
            add_cam(sc, (-0.35, 0.4, 1.55), (-1.4, 14.0, 1.35), lens=19.0)
        elif variant == "detail":
            add_cam(sc, (-0.35, 3.3, 1.42), (0.42, 4.75, 1.08), lens=28.0)
        else:
            add_cam(sc, (-0.5, 7.5, 1.52), (-2.5, 19.0, 1.35), lens=22.0)
        return

    if kit == "arcade":
        m_wall = make_mat("awall", (0.08, 0.05, 0.16), rough=0.6)
        m_fl = make_mat("afl", (0.11, 0.07, 0.22), rough=0.42)
        m_cab = make_mat("cab", (0.05, 0.04, 0.10), rough=0.35)
        m_pink = make_mat("npink", (1.0, 0.24, 0.68), rough=0.2, emit=15.0)
        m_cyan = make_mat("ncyan", (0.22, 0.88, 1.0), rough=0.2, emit=15.0)
        m_gold = make_mat("ngold", (1.0, 0.82, 0.28), rough=0.2, emit=14.0)
        box((0, 13, 0), (8.0, 28.0, 0.15), m_fl)
        box((0, 13, 3.6), (8.0, 28.0, 0.15), m_wall)
        box((-3.4, 13, 1.8), (0.3, 28.0, 3.6), m_wall)
        box((3.4, 13, 1.8), (0.3, 28.0, 3.6), m_wall)
        box((0, 25.0, 1.8), (7.0, 0.4, 3.6), m_wall)
        for i in range(6):
            y = 3.0 + i * 3.2
            box((0, y, 3.48), (2.4, 0.14, 0.08), m_pink if i % 2 == 0 else m_cyan)
            for sx in (-2.25, 2.25):
                box((sx, y, 1.05), (0.85, 0.95, 2.1), m_cab)
                scr_m = m_gold if (variant != "wide" and i == 1 and sx < 0) else (m_cyan if (i + (sx > 0)) % 2 == 0 else m_pink)
                box((sx - 0.44 * (1 if sx > 0 else -1), y, 1.32), (0.06, 0.72, 0.58), scr_m)
                box((sx - 0.44 * (1 if sx > 0 else -1), y, 1.92), (0.08, 0.76, 0.22), m_pink if sx < 0 else m_cyan)
        # Prize counter at far end
        box((0, 23.2, 0.65), (3.2, 0.9, 1.1), m_cab)
        box((0, 23.2, 2.55), (2.8, 0.15, 0.42), m_gold if variant == "outcome" else m_cyan)
        if variant == "wide":
            add_cam(sc, (0.0, 0.3, 1.55), (0.0, 14.0, 1.35), lens=19.0)
        elif variant == "detail":
            add_cam(sc, (-0.45, 4.4, 1.48), (-2.1, 6.2, 1.32), lens=25.0)
        else:
            add_cam(sc, (0.0, 11.0, 1.52), (0.0, 23.2, 1.35), lens=22.0)
        return

    if kit == "stairwell":
        m_conc = make_mat("sconc", (0.52, 0.55, 0.58), rough=0.78)
        m_step = make_mat("sstep", (0.36, 0.39, 0.43), rough=0.72)
        m_red = make_mat("sred", (0.72, 0.18, 0.16), rough=0.38, metallic=0.4)
        m_lamp = make_mat("slamp", (0.88, 0.94, 1.0), rough=0.2, emit=14.0)
        m_danger = make_mat("sdang", (1.0, 0.20, 0.14), rough=0.2, emit=18.0)
        # Shaft walls
        box((-2.4, 9, 0), (0.35, 22.0, 14.0), m_conc)
        box((2.4, 9, 0), (0.35, 22.0, 14.0), m_conc)
        box((0, 18.5, 0), (5.0, 0.4, 14.0), m_conc)
        box((0, 9, 5.2), (5.0, 22.0, 0.3), m_conc)
        # Descending concrete steps + landings
        for s_i in range(14):
            box((0, 2.2 + s_i * 0.95, 1.2 - s_i * 0.24), (3.8, 0.92, 0.24), m_step)
        box((0, 16.2, -2.15), (4.6, 3.6, 0.3), m_conc)
        # Red tubular steel handrails + heavy fire door
        box((-1.75, 8.5, 0.45), (0.08, 13.5, 0.08), m_red, rot=(0.245, 0, 0))
        box((1.75, 8.5, 0.45), (0.08, 13.5, 0.08), m_red, rot=(0.245, 0, 0))
        box((0, 18.22, -0.85), (1.55, 0.14, 2.45), m_red)
        # Fluorescent tube fixtures (bottom ones cut out on outcome danger)
        for i in range(4):
            if danger and i >= 2:
                continue
            lm = m_danger if (danger and i == 1) else m_lamp
            box((0, 3.5 + i * 3.8, 4.4 - i * 0.65), (1.3, 0.16, 0.08), lm)
        if variant == "wide":
            add_cam(sc, (0.0, 0.5, 2.35), (0.0, 13.0, -0.8), lens=19.0)
        elif variant == "detail":
            add_cam(sc, (-0.6, 4.2, 1.35), (0.4, 11.5, -1.2), lens=23.0)
        else:
            add_cam(sc, (0.0, 6.8, 0.75), (0.0, 18.0, -1.0), lens=21.0)
        return

    # Additional kits: corridor, subway, greenhouse, library
    tints = {
        "corridor":   ((0.76, 0.71, 0.44), (0.48, 0.42, 0.24), (1.0, 0.96, 0.82)),
        "subway":     ((0.78, 0.84, 0.80), (0.26, 0.28, 0.30), (0.82, 1.0, 0.88)),
        "greenhouse": ((0.52, 0.72, 0.56), (0.32, 0.42, 0.28), (0.94, 1.0, 0.84)),
        "library":    ((0.46, 0.28, 0.16), (0.34, 0.20, 0.12), (1.0, 0.84, 0.58)),
    }
    wall_c, floor_c, lamp_c = tints.get(kit, tints["corridor"])
    m_wall = make_mat("wall", wall_c, rough=0.55)
    m_floor = make_mat("floor", floor_c, rough=0.48)
    m_lamp = make_mat("lamp", lamp_c, rough=0.2, emit=14.0)
    box((0, 14, -0.05), (9.0, 30.0, 0.1), m_floor)
    box((0, 14, 3.7), (9.0, 30.0, 0.15), m_wall)
    box((0, 26, 1.8), (9.0, 0.4, 3.8), m_wall)
    for side in (-1, 1):
        for i in range(7):
            box((side * 2.6, 2.2 + i * 3.3, 1.8), (0.65 if kit == "library" else 0.4, 1.35, 3.5), m_wall)
    for i in range(6):
        if danger and i >= 3:
            continue
        box((0, 2.6 + i * 3.6, 3.55), (1.4, 0.25, 0.06), m_lamp)
    cam_x = rng.uniform(-0.35, 0.35) if variant != "wide" else 0.0
    cam_y = 0.2 if variant == "wide" else (3.4 if variant == "detail" else 6.2)
    add_cam(sc, (cam_x, cam_y, 1.58), (0.0, cam_y + 13.0, 1.45), lens=22.0 if variant == "detail" else 19.0)


def build_planet(sc, kit, variant, seed):
    rng = random.Random(seed)
    themes = {
        "amber_grass":   ((0.10, 0.06, 0.18), (0.78, 0.52, 0.16), (1.0, 0.84, 0.54), (0.95, 0.68, 0.32)),
        "ice_rings":     ((0.03, 0.07, 0.16), (0.68, 0.86, 0.96), (0.88, 0.96, 1.00), (0.52, 0.82, 1.00)),
        "cobalt_sea":    ((0.03, 0.08, 0.22), (0.08, 0.30, 0.68), (1.0, 0.74, 0.42), (0.42, 0.68, 1.00)),
        "glass_dunes":   ((0.14, 0.05, 0.15), (0.84, 0.54, 0.64), (1.0, 0.90, 0.80), (1.0, 0.55, 0.68)),
        "monolith_fog":  ((0.05, 0.07, 0.08), (0.26, 0.32, 0.30), (0.88, 0.22, 0.18), (0.58, 0.68, 0.64)),
        "biolum_forest": ((0.03, 0.10, 0.12), (0.10, 0.54, 0.42), (0.58, 1.00, 0.84), (0.28, 0.92, 0.74)),
    }
    sky_c, gnd_c, moon_c, ring_c = themes.get(kit, themes["amber_grass"])
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value = (*sky_c, 1.0)
    sc.world.node_tree.nodes.get("Background").inputs[1].default_value = 1.35

    m_gnd = make_mat("pgnd", gnd_c, rough=0.14 if kit == "cobalt_sea" else 0.72)
    m_moon = make_mat("pmoon", moon_c, rough=0.55, emit=2.6)
    m_ring = make_mat("pring", ring_c, rough=0.35, emit=3.2)
    m_spire = make_mat("pspire", tuple(v * 0.45 for v in gnd_c), rough=0.45, metallic=0.35)
    m_glow = make_mat("pglow", ring_c, rough=0.2, emit=10.0)

    # Displaced low-poly alien terrain
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=42, y_subdivisions=42, size=60.0, location=(0, 22, 0))
    grid = bpy.context.active_object
    for v in grid.data.vertices:
        vx, vy = v.co.x, v.co.y
        dist = max(0.0, (vy + 18.0) / 40.0)
        v.co.z = (math.sin(vx * 0.24 + seed) * math.cos(vy * 0.19 - seed) * 1.65
                  + math.sin(vx * 0.55 - vy * 0.35) * 0.55) * (0.25 + 1.15 * dist)
    grid.data.materials.append(m_gnd)

    # Sun / key light
    ld = bpy.data.lights.new("sun", type="SUN")
    ld.energy = 3.8
    ld.color = moon_c
    lo = bpy.data.objects.new("sun", ld)
    sc.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(58), math.radians(-22), math.radians(18))

    # Giant ringed planet / moon in sky
    mx = 7.5 if seed % 2 == 0 else -7.5
    mz = 15.5 if variant != "outcome" else 13.5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=6.4 if variant != "outcome" else 7.8, location=(mx, 44.0, mz))
    bpy.context.active_object.data.materials.append(m_moon)
    bpy.ops.mesh.primitive_torus_add(major_radius=10.8, minor_radius=0.38, location=(mx, 44.0, mz), rotation=(math.radians(72), math.radians(16), 0))
    bpy.context.active_object.data.materials.append(m_ring)

    # Monolith spires / shelter beacon
    n_sp = 5 if variant != "detail" else 2
    for i in range(n_sp):
        sx = -7.0 + 14.0 * (i / max(1, n_sp - 1)) + rng.uniform(-1.2, 1.2)
        sy = 10.0 + i * 3.6 + rng.uniform(-1.0, 1.0)
        sh = 3.2 + (i % 3) * 1.4
        box((sx, sy, sh * 0.45), (0.65, 0.65, sh), m_spire, rot=(0, 0, rng.uniform(-0.4, 0.4)))
        if kit in ("biolum_forest", "amber_grass") and i == 1:
            box((sx, sy - 0.38, 1.1), (0.18, 0.08, 0.38), m_glow)

    if variant == "wide":
        add_cam(sc, (0.0, -2.0, 2.3), (mx * 0.28, 30.0, 5.2), lens=20.0)
    elif variant == "detail":
        add_cam(sc, (-1.2, 3.0, 1.85), (mx * 0.22, 24.0, 4.0), lens=25.0)
    else:
        add_cam(sc, (0.6, 1.5, 2.1), (mx * 0.35, 34.0, 6.2), lens=19.0)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    jobs = json.load(open(argv[0], encoding="utf-8"))
    out_dir = argv[1]
    samples = int(argv[2]) if len(argv) > 2 else 48
    os.makedirs(out_dir, exist_ok=True)
    for j in jobs:
        kit = j.get("kit", "corridor")
        variant = j.get("variant", "wide")
        seed = int(j.get("seed", 1))
        ext = j.get("ext", ".png")
        fmt = "JPEG" if ext.lower() in (".jpg", ".jpeg") else "PNG"
        w, h = j.get("size", [720, 1280])
        sc = reset_scene(w=w, h=h, samples=samples, fmt=fmt)
        if kit in PLANET_KITS:
            build_planet(sc, kit, variant, seed)
        else:
            build_liminal(sc, kit, variant, seed)
        sc.render.filepath = os.path.join(out_dir, j["name"] + ext)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
