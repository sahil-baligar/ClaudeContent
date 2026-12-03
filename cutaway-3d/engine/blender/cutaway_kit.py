"""cutaway_kit.py - Blender 5.2 kit for "3D cutaway hideout" shorts (procedural 9:16 3D cutaway look).

The world: a yard slab cut open at y=0 (soil cross-section facing the camera), grass on top, a partly cloudy sky HDRI,
trees and a fence behind. Structures are built as cutaways (no front wall) so the camera sees inside.
Actors are segmented toy-figure humans and quadrupeds driven by empties (no weights, so poses never break).
Everything is keyframed on the timeline, so one `render(animation=True)` call renders the whole film.

Conventions
- metres, Z up, camera looks toward +Y, the cut plane is y = 0. Actors face -Y (the camera) at yaw 0.
- time is in seconds; `F(t)` converts to frames at FPS.
- limb joints hang along -Z; a NEGATIVE x rotation swings a limb forward (toward -Y).
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get('CUTAWAY_ASSETS', os.path.join(HERE, 'assets'))


SFX = []   # (seconds, cue name, gain dB) - written next to the frames as sfx.json and mixed by post.py


def sfx(t, name, gain=0.0):
    SFX.append((round(float(t), 3), name, gain))


def F(t):
    return int(round(t * FPS)) + 1


# ----------------------------------------------------------------------------- scene
def reset_scene(res=(1080, 1920), samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
    except Exception:
        pass
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    try:
        sc.eevee.taa_render_samples = samples
    except Exception:
        pass
    for attr, val in (('use_shadows', True), ('use_raytracing', False), ('use_gtao', True), ('gtao_distance', 0.6)):
        try:
            setattr(sc.eevee, attr, val)
        except Exception:
            pass
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    return sc


def world_sky(hdr=None, strength=1.0, rot_z=0.0):
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    hdr = hdr or os.path.join(ASSETS, 'sky.hdr')
    if os.path.exists(hdr):
        env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
        mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
        mp.inputs['Rotation'].default_value[2] = rot_z
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
        nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (0.45, 0.62, 0.9, 1)
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return bg


def sun(rot=(52, 0, 35), energy=3.2, color=(1.0, 0.96, 0.9)):
    d = bpy.data.lights.new('sun', 'SUN'); d.energy = energy; d.color = color; d.angle = math.radians(3)
    o = bpy.data.objects.new('sun', d); bpy.context.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


# ----------------------------------------------------------------------------- materials
_M = {}


def _bsdf(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    return m, nt, b


def solid(name, color, rough=0.6, metal=0.0, emit=None):
    if name in _M: return _M[name]
    m, nt, b = _bsdf(name)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 1.2
    _M[name] = m
    return m


def _ramp(nt, fac, c0, c1):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(fac, r.inputs['Fac'])
    return r


def _bump(nt, b, h, strength=0.25, dist=0.02):
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
    nt.links.new(h, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])


def noisy(name, c0, c1, scale=6.0, detail=6.0, rough=0.8, bump=0.3, coord='Object'):
    """organic surfaces: grass, soil, hay, skin variation"""
    if name in _M: return _M[name]
    m, nt, b = _bsdf(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs[coord], n.inputs['Vector'])
    r = _ramp(nt, n.outputs['Fac'], c0, c1)
    nt.links.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if bump: _bump(nt, b, n.outputs['Fac'], bump)
    _M[name] = m
    return m


def planks(name, c0, c1, width=0.12, axis='Z', rough=0.7, gap=0.06):
    """wood boards: bands along `axis` (Z = horizontal boards, X = vertical boards / floor boards along y)"""
    if name in _M: return _M[name]
    m, nt, b = _bsdf(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    # board index -> per-board tint, grain noise stretched along the board
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'DIVIDE'; mul.inputs[1].default_value = width
    nt.links.new(sep.outputs[axis], mul.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(mul.outputs[0], fr.inputs[0])
    fl = nt.nodes.new('ShaderNodeMath'); fl.operation = 'FLOOR'; nt.links.new(mul.outputs[0], fl.inputs[0])
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; nt.links.new(fl.outputs[0], wn.inputs['W'])
    grain = nt.nodes.new('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 14; grain.inputs['Detail'].default_value = 8
    sc = nt.nodes.new('ShaderNodeMapping'); sc.inputs['Scale'].default_value = (0.15, 0.15, 3.0) if axis == 'Z' else (3.0, 0.15, 0.15) if axis == 'X' else (0.15, 3.0, 0.15)
    nt.links.new(tc.outputs['Object'], sc.inputs['Vector']); nt.links.new(sc.outputs['Vector'], grain.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = 0.55
    nt.links.new(grain.outputs['Fac'], mix.inputs[0]); nt.links.new(wn.outputs['Value'], mix.inputs[2])
    r = _ramp(nt, mix.outputs[0], c0, c1)
    # dark seam between boards
    seam = nt.nodes.new('ShaderNodeMath'); seam.operation = 'LESS_THAN'; seam.inputs[1].default_value = gap
    nt.links.new(fr.outputs[0], seam.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(seam.outputs[0], mx.inputs['Factor']); nt.links.new(r.outputs['Color'], mx.inputs['A'])
    mx.inputs['B'].default_value = (c0[0] * 0.35, c0[1] * 0.35, c0[2] * 0.35, 1)
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(seam.outputs[0], inv.inputs[1]); _bump(nt, b, inv.outputs[0], 0.4, 0.01)
    _M[name] = m
    return m


def shingles(name, color, scale=9.0):
    if name in _M: return _M[name]
    m, nt, b = _bsdf(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale
    br.inputs['Color1'].default_value = (*color, 1); br.inputs['Color2'].default_value = tuple(c * 0.8 for c in color) + (1,)
    br.inputs['Mortar'].default_value = tuple(c * 0.45 for c in color) + (1,); br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Brick Width'].default_value = 0.35; br.inputs['Row Height'].default_value = 0.16
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75
    _bump(nt, b, br.outputs['Fac'], 0.35, 0.01)
    _M[name] = m
    return m


def palette():
    return dict(
        grass=noisy('grass', (0.09, 0.25, 0.04), (0.36, 0.55, 0.13), scale=7.0, detail=10, rough=0.9, bump=0.35),
        soil=noisy('soil', (0.13, 0.065, 0.03), (0.30, 0.16, 0.08), scale=5.0, rough=0.95, bump=0.6),
        soil_dark=noisy('soil_dark', (0.06, 0.03, 0.015), (0.16, 0.085, 0.04), scale=5.0, rough=0.95, bump=0.6),
        wood=planks('wood', (0.36, 0.22, 0.11), (0.62, 0.42, 0.24), width=0.14, axis='Z'),
        wood_v=planks('wood_v', (0.36, 0.22, 0.11), (0.62, 0.42, 0.24), width=0.14, axis='X'),
        floor=planks('floor', (0.30, 0.19, 0.11), (0.55, 0.38, 0.24), width=0.13, axis='X'),
        oak=planks('oak', (0.55, 0.36, 0.17), (0.82, 0.62, 0.36), width=0.2, axis='Z', gap=0.03),
        pine=planks('pine', (0.70, 0.52, 0.30), (0.88, 0.72, 0.48), width=0.16, axis='Z', gap=0.03),
        pine_floor=planks('pine_floor', (0.62, 0.45, 0.25), (0.85, 0.68, 0.44), width=0.16, axis='X', gap=0.04),
        roof=shingles('roof', (0.70, 0.08, 0.05)),
        roof_green=shingles('roof_green', (0.18, 0.32, 0.22)),
        hay=noisy('hay', (0.50, 0.30, 0.04), (0.88, 0.64, 0.16), scale=40.0, detail=4, rough=0.9, bump=0.5),
        bark=noisy('bark', (0.16, 0.10, 0.06), (0.36, 0.25, 0.15), scale=14.0, rough=0.95, bump=0.7),
        leaves=noisy('leaves', (0.10, 0.25, 0.05), (0.30, 0.48, 0.12), scale=8.0, rough=0.8, bump=0.3),
        steel=solid('steel', (0.55, 0.57, 0.6), rough=0.35, metal=1.0),
        dark_steel=solid('dark_steel', (0.18, 0.19, 0.2), rough=0.45, metal=1.0),
        copper=solid('copper', (0.85, 0.42, 0.22), rough=0.3, metal=1.0),
        rope=noisy('rope', (0.45, 0.34, 0.18), (0.66, 0.52, 0.3), scale=60, rough=0.9, bump=0.2),
        hose=solid('hose', (0.08, 0.45, 0.16), rough=0.4),
        terracotta=solid('terracotta', (0.62, 0.25, 0.12), rough=0.8),
        red=solid('red', (0.75, 0.05, 0.04), rough=0.5),
        white=solid('white', (0.85, 0.85, 0.82), rough=0.6),
        black=solid('black', (0.02, 0.02, 0.02), rough=0.4),
        pepper=solid('pepper', (0.85, 0.12, 0.04), rough=0.7),
        flame=solid('flame', (1.0, 0.28, 0.02), rough=0.5, emit=(1.0, 0.22, 0.0)),
        flame_core=solid('flame_core', (1.0, 0.75, 0.1), rough=0.5, emit=(1.0, 0.6, 0.05)),
        glass=solid('glassy', (0.9, 0.85, 0.6), rough=0.1, emit=(1.0, 0.75, 0.35)),
        veg=solid('veg', (0.9, 0.35, 0.05), rough=0.6),
        truck=solid('truck', (0.24, 0.30, 0.20), rough=0.6),
        tyre=solid('tyre', (0.04, 0.04, 0.04), rough=0.8),
        water=solid('water', (0.2, 0.5, 0.9), rough=0.1),
    )


# ----------------------------------------------------------------------------- geometry
def link(ob, parent=None):
    bpy.context.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def mesh_ob(name, bm, mat, parent=None, smooth=False, bevel=0.0, subsurf=0):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob, parent)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    if subsurf:
        md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
    return ob


def box(name, size, loc, mat, parent=None, rot=(0, 0, 0), bevel=0.01):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = mesh_ob(name, bm, mat, parent, bevel=bevel)
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def cyl(name, r, h, loc, mat, parent=None, rot=(0, 0, 0), seg=20, r2=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_ob(name, bm, mat, parent, smooth=smooth)
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    ob = mesh_ob(name, bm, mat, parent, smooth=True)
    ob.location = loc; ob.scale = scale
    return ob


def capsule(name, r, length, mat, parent=None, r_end=None, seg=16):
    """capsule hanging DOWN from the origin (top cap centre at 0, bottom cap centre at -length)"""
    r_end = r if r_end is None else r_end
    bm = bmesh.new(); rings = []
    prof = []
    for i in range(5):  # top hemisphere
        a = math.pi / 2 * (1 - i / 4)
        prof.append((r * math.cos(a), r * math.sin(a)))
    for i in range(5):  # bottom hemisphere
        a = -math.pi / 2 * (i / 4)
        prof.append((r_end * math.cos(a), -length + r_end * math.sin(a)))
    for rr, z in prof:
        ring = []
        for k in range(seg):
            t = 2 * math.pi * k / seg
            ring.append(bm.verts.new((max(rr, 1e-4) * math.cos(t), max(rr, 1e-4) * math.sin(t), z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_ob(name, bm, mat, parent, smooth=True)


def tube(name, pts, r, mat, parent=None):
    """bevelled poly curve through pts (hoses, cables, ropes, pipes)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1)
    ob = bpy.data.objects.new(name, cu); link(ob, parent); cu.materials.append(mat)
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.1; link(e, parent); e.location = loc
    return e


def import_glb(path, loc=(0, 0, 0), scale=1.0, rot_z=0.0, name=None):
    """import a glb, parent its roots to one empty; returns the empty"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = empty(name or os.path.basename(path), loc)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.scale = (scale, scale, scale); root.rotation_euler[2] = math.radians(rot_z)
    return root


# ----------------------------------------------------------------------------- the yard
def yard(P, w=26.0, depth=40.0, soil=9.0, pits=(), fence=True, trees=True, seed=3, blades=9000, exclude=()):
    """grass slab cut at y=0. pits: [(x0, x1, y0, y1, z0)] dug out of the soil (boolean) - visible in the cross-section"""
    top = box('grass_top', (w, depth, 0.08), (0, depth / 2, -0.04), P['grass'], bevel=0)
    s = box('soil', (w, depth, soil), (0, depth / 2, -0.08 - soil / 2), P['soil'], bevel=0)
    for i, (x0, x1, y0, y1, z0) in enumerate(pits):
        cut = box(f'pitcut{i}', (x1 - x0, y1 - y0 + 0.02, -z0 + 0.4), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.01, z0 / 2 + 0.2), None, bevel=0)
        cut.hide_render = True; cut.display_type = 'WIRE'
        for tgt in (s, top):
            md = tgt.modifiers.new('pit', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
    # darker band lower in the soil (strata) just behind the cut face
    box('strata', (w, 0.02, soil * 0.8), (0, -0.0005, -0.08 - 2.4 - soil * 0.4), P['soil_dark'], bevel=0)
    if blades:
        grass_blades(P, blades, (-w / 2, w / 2, 0.02, 14.0), exclude=exclude, seed=seed)
    far = box('grass_far', (400, 400, 0.02), (0, depth + 200 - 0.5, -0.03), P['grass'], bevel=0)
    rnd = random.Random(seed)
    if fence:
        fp = os.path.join(ASSETS, 'fence.glb')
        for i in range(-3, 4):
            if os.path.exists(fp):
                import_glb(fp, loc=(i * 4.0, 12.0, 0), scale=1.0, name=f'fence{i}')
            else:
                for k in range(26):
                    box(f'fb{i}_{k}', (0.14, 0.03, 1.8), (i * 4.0 - 2 + k * 0.155, 12.0, 0.9), P['wood_v'])
    if trees:
        names = ['canopy.glb', 'pine.glb', 'canopy.glb', 'canopy.glb']
        for i, x in enumerate((-9, -4.5, 3.5, 8.5, -13, 12)):
            fp = os.path.join(ASSETS, names[i % len(names)])
            y = 16 + rnd.uniform(0, 8)
            if os.path.exists(fp):
                import_glb(fp, loc=(x + rnd.uniform(-1, 1), y, 0), scale=rnd.uniform(1.0, 1.4), rot_z=rnd.uniform(0, 360), name=f'tree{i}')
            else:
                simple_tree(P, (x, y, 0), h=rnd.uniform(5, 7))
    return s


def grass_blades(P, n, region, exclude=(), seed=3):
    """one mesh of n small blade triangles (cheap fake grass) on the top surface; exclude = [(x0, x1, y0, y1)]"""
    rnd = random.Random(seed); bm = bmesh.new()
    x0, x1, y0, y1 = region
    for _ in range(n):
        x = rnd.uniform(x0, x1); y = y0 + (y1 - y0) * rnd.random() ** 1.6
        if any(a <= x <= b and c <= y <= d for a, b, c, d in exclude):
            continue
        h = rnd.uniform(0.05, 0.13); a = rnd.uniform(0, math.pi); wd = 0.018
        dx, dy = math.cos(a) * wd, math.sin(a) * wd
        lx, ly = rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03)
        v = [bm.verts.new((x - dx, y - dy, 0.0)), bm.verts.new((x + dx, y + dy, 0.0)), bm.verts.new((x + lx, y + ly, h))]
        bm.faces.new(v)
    ob = mesh_ob('grass_blades', bm, noisy('blade', (0.10, 0.30, 0.04), (0.38, 0.58, 0.14), scale=2.0, rough=0.8, bump=0))
    return ob


def simple_tree(P, loc, h=6.0, r=0.25, crown=2.2, name='tree'):
    root = empty(name, loc)
    cyl(name + '_trunk', r, h, (0, 0, h / 2), P['bark'], root, r2=r * 0.6)
    rnd = random.Random(int(loc[0] * 10 + loc[1]))
    for k in range(7):
        sphere(name + f'_leaf{k}', crown * rnd.uniform(0.55, 0.8), (rnd.uniform(-1, 1) * crown * 0.6, rnd.uniform(-1, 1) * crown * 0.5, h + rnd.uniform(-0.6, 0.9)), P['leaves'], root)
    return root


# ----------------------------------------------------------------------------- actors
HUMAN = dict(hip=0.93, thigh=0.44, shin=0.43, torso=0.50, neck=0.08, head=0.12, uarm=0.29, farm=0.27, shoulder=0.19, hipw=0.10)


def human(name, pal, loc=(0, 0.6, 0), yaw=0.0, hat=None, extra=None, scale=1.0):
    """segmented figure. pal: skin, top, legs, shoes, hair (+ optional eyes). Returns actor dict with joint empties."""
    D = HUMAN
    M = {k: (v if isinstance(v, bpy.types.Material) else solid(f'{name}_{k}', v, rough=0.65)) for k, v in pal.items()}
    root = empty(name, loc); root.rotation_euler[2] = math.radians(yaw); root.scale = (scale,) * 3
    pelvis = empty(name + '_pelvis', (0, 0, D['hip']), root)
    J = dict(root=root, pelvis=pelvis)
    box(name + '_hips', (0.32, 0.2, 0.16), (0, 0, -0.02), M['legs'], pelvis, bevel=0.05)
    spine = empty(name + '_spine', (0, 0, 0.04), pelvis); J['spine'] = spine
    torso = capsule(name + '_torso', 0.17, 0.30, M['top'], spine, r_end=0.15)
    torso.rotation_euler[0] = math.pi; torso.location = (0, 0, 0.12); torso.scale = (1.05, 0.72, 1)
    chest = empty(name + '_chest', (0, 0, D['torso'] - 0.08), spine); J['chest'] = chest
    neck = empty(name + '_neck', (0, 0, 0.06), chest); J['neck'] = neck
    cyl(name + '_neckm', 0.05, 0.1, (0, 0, 0.02), M['skin'], neck)
    head = empty(name + '_head', (0, 0, 0.08), neck); J['head'] = head
    sphere(name + '_skull', D['head'], (0, 0, 0.11), M['skin'], head, scale=(0.9, 1.0, 1.12))
    hair_ob = sphere(name + '_hair', D['head'] * 1.06, (0, 0.018, 0.142), M['hair'], head)
    hair_ob.scale = (0.95, 1.02, 0.94)
    eye = M.get('eyes') or solid('eye_black', (0.02, 0.02, 0.02), rough=0.2)
    for sx in (-1, 1):
        sphere(name + f'_eye{sx}', 0.016, (sx * 0.042, -0.103, 0.12), eye, head)
        box(name + f'_brow{sx}', (0.045, 0.01, 0.01), (sx * 0.042, -0.106, 0.152), M['hair'], head, bevel=0.003)
    sphere(name + '_nose', 0.022, (0, -0.118, 0.095), M['skin'], head, scale=(0.8, 1.0, 1.0))
    box(name + '_mouth', (0.04, 0.008, 0.008), (0, -0.112, 0.055), solid('mouth', (0.35, 0.08, 0.07)), head, bevel=0.003)
    for sx in (-1, 1):
        sphere(name + f'_ear{sx}', 0.03, (sx * 0.108, -0.0, 0.11), M['skin'], head, scale=(0.5, 1.0, 1.2))
    if hat == 'helmet':
        sphere(name + '_helmet', 0.16, (0, 0, 0.16), M.get('hat', solid('helmet', (0.25, 0.3, 0.18))), head, scale=(1.0, 1.05, 0.7))
        cyl(name + '_brim', 0.2, 0.015, (0, 0, 0.14), M.get('hat', solid('helmet', (0.25, 0.3, 0.18))), head)
    elif hat == 'straw':
        cyl(name + '_brim', 0.26, 0.02, (0, 0, 0.19), solid('straw', (0.85, 0.7, 0.35)), head)
        cyl(name + '_crown', 0.12, 0.1, (0, 0, 0.24), solid('straw', (0.85, 0.7, 0.35)), head, r2=0.1)
    elif hat == 'cap':
        sphere(name + '_cap', 0.128, (0, 0.005, 0.15), M.get('hat', M['top']), head, scale=(1, 1, 0.75))
        box(name + '_peak', (0.16, 0.12, 0.015), (0, -0.12, 0.15), M.get('hat', M['top']), head, bevel=0.005)
    for side, sx in (('L', 1), ('R', -1)):
        sh = empty(f'{name}_shoulder.{side}', (sx * D['shoulder'], 0, -0.02), chest); J['uarm.' + side] = sh
        capsule(f'{name}_uarm.{side}', 0.058, D['uarm'] - 0.03, M['top'], sh, r_end=0.05)
        el = empty(f'{name}_elbow.{side}', (0, 0, -D['uarm']), sh); J['farm.' + side] = el
        capsule(f'{name}_farm.{side}', 0.05, D['farm'] - 0.05, M.get('sleeve', M['top']), el, r_end=0.042)
        hd = empty(f'{name}_hand.{side}', (0, 0, -D['farm']), el); J['hand.' + side] = hd
        sphere(f'{name}_handm.{side}', 0.05, (0, 0, -0.03), M['skin'], hd, scale=(0.75, 0.9, 1.1))
        hp = empty(f'{name}_hip.{side}', (sx * D['hipw'], 0, -0.04), pelvis); J['thigh.' + side] = hp
        capsule(f'{name}_thigh.{side}', 0.085, D['thigh'] - 0.02, M['legs'], hp, r_end=0.065)
        kn = empty(f'{name}_knee.{side}', (0, 0, -D['thigh']), hp); J['shin.' + side] = kn
        capsule(f'{name}_shin.{side}', 0.065, D['shin'] - 0.06, M['legs'], kn, r_end=0.052)
        ft = empty(f'{name}_foot.{side}', (0, 0, -D['shin']), kn); J['foot.' + side] = ft
        box(f'{name}_shoe.{side}', (0.11, 0.26, 0.09), (0, -0.06, -0.04), M['shoes'], ft, bevel=0.035)
        toe = empty(f'{name}_toe.{side}', (0, -0.18, -0.085), ft); J['toe.' + side] = toe
        heel = empty(f'{name}_heel.{side}', (0, 0.06, -0.085), ft); J['heel.' + side] = heel
    if extra:
        extra(J, M)
    A = dict(name=name, kind='human', J=J, M=M, base_z=loc[2], last=None)
    return A


def quadruped(name, pal, loc=(0, 0.6, 0), yaw=0.0, size=1.0, kind='dog'):
    """dog (size 1 = German shepherd) or bear (kind='bear'). Faces +X at yaw 0 (side-on to the camera)."""
    M = {k: solid(f'{name}_{k}', v, rough=0.8) for k, v in pal.items()}
    if kind == 'bear':
        body_l, body_r, leg, hipz, head_r = 1.25, 0.42, 0.55, 0.85, 0.24
    else:
        body_l, body_r, leg, hipz, head_r = 0.75, 0.17, 0.42, 0.52, 0.12
    root = empty(name, loc); root.rotation_euler[2] = math.radians(yaw); root.scale = (size,) * 3
    body = empty(name + '_body', (0, 0, hipz), root)
    torso = capsule(name + '_torso', body_r, body_l, M['body'], body, r_end=body_r * 0.92)
    torso.rotation_euler[1] = math.radians(-90); torso.location = (-body_l / 2, 0, 0)
    J = dict(root=root, body=body)
    if kind == 'dog':
        sphere(name + '_saddle', body_r * 1.02, (-0.05, 0, 0.05), M['dark'], body, scale=(2.2, 1.0, 0.75))
    neck = empty(name + '_neck', (body_l / 2 + 0.05, 0, 0.08), body); J['neck'] = neck
    head = empty(name + '_head', (0.12, 0, 0.14 if kind == 'dog' else 0.05), neck); J['head'] = head
    sphere(name + '_skull', head_r, (0, 0, 0), M['body'], head, scale=(1.1, 0.95, 0.95))
    sphere(name + '_snout', head_r * 0.55, (head_r * 0.95, 0, -head_r * 0.25), M.get('snout', M['body']), head, scale=(1.5, 0.9, 0.8))
    sphere(name + '_nosetip', head_r * 0.18, (head_r * 1.75, 0, -head_r * 0.2), solid('eye_black', (0.02, 0.02, 0.02), rough=0.2), head)
    jaw = empty(name + '_jaw', (head_r * 0.4, 0, -head_r * 0.45), head); J['jaw'] = jaw
    box(name + '_jawm', (head_r * 1.4, head_r * 0.7, head_r * 0.25), (head_r * 0.55, 0, 0), M.get('snout', M['body']), jaw, bevel=0.01)
    for sy in (-1, 1):
        sphere(name + f'_eye{sy}', head_r * 0.13, (head_r * 0.7, sy * head_r * 0.55, head_r * 0.3), solid('eye_black', (0.02, 0.02, 0.02), rough=0.2), head)
        if kind == 'dog':
            e = cyl(name + f'_ear{sy}', head_r * 0.35, head_r * 1.1, (-head_r * 0.1, sy * head_r * 0.5, head_r * 1.1), M['dark'], head, r2=0.005, seg=4)
        else:
            sphere(name + f'_ear{sy}', head_r * 0.3, (-head_r * 0.1, sy * head_r * 0.7, head_r * 0.8), M['body'], head)
    if kind == 'dog':
        tail = empty(name + '_tailj', (-body_l / 2 - 0.05, 0, 0.05), body); J['tail'] = tail
        t = capsule(name + '_tail', 0.045, 0.38, M['dark'], tail, r_end=0.03); t.rotation_euler[1] = math.radians(-50)
    for fb, x in (('F', body_l / 2 - 0.06), ('B', -body_l / 2 + 0.06)):
        for sy, side in ((1, 'L'), (-1, 'R')):
            hp = empty(f'{name}_leg{fb}{side}', (x, sy * body_r * 0.6, -body_r * 0.3), body); J[f'leg{fb}{side}'] = hp
            capsule(f'{name}_legm{fb}{side}', body_r * (0.42 if kind == 'dog' else 0.45), leg * 0.92, M['body'] if fb == 'F' or kind == 'bear' else M['dark'], hp, r_end=body_r * 0.32)
            pw = empty(f'{name}_paw{fb}{side}', (0, 0, -leg), hp); J[f'paw{fb}{side}'] = pw
            sphere(f'{name}_pawm{fb}{side}', body_r * 0.36, (0.03, 0, 0.02), M.get('paw', M['body']), pw, scale=(1.4, 1, 0.7))
    return dict(name=name, kind=kind, J=J, M=M, base_z=loc[2], leg=leg, hipz=hipz, last=None)


# ----------------------------------------------------------------------------- poses (degrees, local XYZ euler per joint)
def mirror(p):
    out = {}
    for k, v in p.items():
        if k.endswith('.L'): out[k[:-2] + '.R'] = (v[0], -v[1], -v[2])
        elif k.endswith('.R'): out[k[:-2] + '.L'] = (v[0], -v[1], -v[2])
        else: out[k] = (v[0], -v[1], -v[2])
    return out


ARMS_DOWN = {'uarm.L': (0, 0, 8), 'uarm.R': (0, 0, -8), 'farm.L': (-10, 0, 0), 'farm.R': (-10, 0, 0)}
POSES = {
    'stand': dict(ARMS_DOWN),
    'crouch': {'thigh.L': (-115, 0, 10), 'thigh.R': (-115, 0, -10), 'shin.L': (130, 0, 0), 'shin.R': (130, 0, 0), 'foot.L': (-15, 0, 0), 'foot.R': (-15, 0, 0),
               'spine': (-30, 0, 0), 'neck': (20, 0, 0), 'uarm.L': (-40, 0, 12), 'uarm.R': (-40, 0, -12), 'farm.L': (-50, 0, 0), 'farm.R': (-50, 0, 0)},
    'kneel': {'thigh.L': (-90, 0, 6), 'shin.L': (90, 0, 0), 'thigh.R': (-5, 0, -6), 'shin.R': (95, 0, 0), 'foot.R': (40, 0, 0),
              'spine': (-8, 0, 0), 'uarm.L': (-30, 0, 10), 'uarm.R': (-20, 0, -10), 'farm.L': (-40, 0, 0), 'farm.R': (-40, 0, 0)},
    'kneel_both': {'thigh.L': (-5, 0, 6), 'thigh.R': (-5, 0, -6), 'shin.L': (95, 0, 0), 'shin.R': (95, 0, 0), 'foot.L': (40, 0, 0), 'foot.R': (40, 0, 0),
                   'spine': (-10, 0, 0), 'uarm.L': (-35, 0, 10), 'uarm.R': (-35, 0, -10), 'farm.L': (-45, 0, 0), 'farm.R': (-45, 0, 0)},
    'crawl': {'spine': (-75, 0, 0), 'neck': (55, 0, 0), 'thigh.L': (-80, 0, 5), 'thigh.R': (-60, 0, -5), 'shin.L': (95, 0, 0), 'shin.R': (100, 0, 0),
              'uarm.L': (-95, 0, 8), 'uarm.R': (-70, 0, -8), 'farm.L': (-5, 0, 0), 'farm.R': (-15, 0, 0)},
    'sit': {'thigh.L': (-122, 0, 10), 'thigh.R': (-122, 0, -10), 'shin.L': (130, 0, 0), 'shin.R': (130, 0, 0),
            'foot.L': (-8, 0, 0), 'foot.R': (-8, 0, 0), 'spine': (-8, 0, 0),
            'uarm.L': (-32, 0, 12), 'uarm.R': (-32, 0, -12), 'farm.L': (-62, 0, 0), 'farm.R': (-62, 0, 0)},
    'kneel_low': {'thigh.L': (-112, 0, 8), 'thigh.R': (-112, 0, -8), 'shin.L': (128, 0, 0), 'shin.R': (128, 0, 0),
                  'foot.L': (-12, 0, 0), 'foot.R': (-12, 0, 0), 'spine': (-24, 0, 0), 'neck': (16, 0, 0),
                  'uarm.L': (-48, 0, 10), 'uarm.R': (-48, 0, -10), 'farm.L': (-45, 0, 0), 'farm.R': (-45, 0, 0)},
    'kneel_push_low': {'thigh.L': (-114, 0, 8), 'thigh.R': (-114, 0, -8), 'shin.L': (130, 0, 0), 'shin.R': (130, 0, 0),
                       'foot.L': (-12, 0, 0), 'foot.R': (-12, 0, 0), 'spine': (-14, 0, 0), 'neck': (24, 0, 0),
                       'uarm.L': (-132, 0, 14), 'uarm.R': (-132, 0, -14), 'farm.L': (-42, 0, 0), 'farm.R': (-42, 0, 0)},
    'hug_knees': {'thigh.L': (-130, 0, 8), 'thigh.R': (-130, 0, -8), 'shin.L': (140, 0, 0), 'shin.R': (140, 0, 0), 'spine': (-15, 0, 0), 'neck': (10, 0, 0),
                  'uarm.L': (-60, 0, 15), 'uarm.R': (-60, 0, -15), 'farm.L': (-80, 0, -30), 'farm.R': (-80, 0, 30)},
    'lie': {'uarm.L': (0, 0, 10), 'uarm.R': (0, 0, -10), 'farm.L': (-80, 0, 0), 'farm.R': (-80, 0, 0), 'thigh.L': (-10, 0, 4), 'shin.L': (20, 0, 0)},
    'hammer_up': {'thigh.L': (-90, 0, 6), 'shin.L': (90, 0, 0), 'thigh.R': (-5, 0, -6), 'shin.R': (95, 0, 0), 'foot.R': (40, 0, 0),
                  'spine': (-10, 0, 0), 'uarm.R': (-160, 0, -10), 'farm.R': (-40, 0, 0), 'uarm.L': (-70, 0, 10), 'farm.L': (-30, 0, 0)},
    'hammer_down': {'thigh.L': (-90, 0, 6), 'shin.L': (90, 0, 0), 'thigh.R': (-5, 0, -6), 'shin.R': (95, 0, 0), 'foot.R': (40, 0, 0),
                    'spine': (-25, 0, 0), 'uarm.R': (-75, 0, -10), 'farm.R': (-20, 0, 0), 'uarm.L': (-70, 0, 10), 'farm.L': (-30, 0, 0)},
    'dig_up': {'spine': (-20, 0, 0), 'uarm.L': (-110, 0, 10), 'uarm.R': (-120, 0, -10), 'farm.L': (-40, 0, 0), 'farm.R': (-40, 0, 0),
               'thigh.L': (-30, 0, 4), 'shin.L': (40, 0, 0), 'thigh.R': (-5, 0, -4), 'shin.R': (20, 0, 0)},
    'dig_down': {'spine': (-50, 0, 0), 'uarm.L': (-60, 0, 10), 'uarm.R': (-70, 0, -10), 'farm.L': (-10, 0, 0), 'farm.R': (-10, 0, 0),
                 'thigh.L': (-45, 0, 4), 'shin.L': (60, 0, 0), 'thigh.R': (-10, 0, -4), 'shin.R': (30, 0, 0)},
    'push_up': {'uarm.L': (-170, 0, 12), 'uarm.R': (-170, 0, -12), 'farm.L': (-15, 0, 0), 'farm.R': (-15, 0, 0), 'neck': (20, 0, 0)},
    'reach_fwd': {'uarm.L': (-85, 0, 6), 'uarm.R': (-85, 0, -6), 'farm.L': (-10, 0, 0), 'farm.R': (-10, 0, 0), 'spine': (-10, 0, 0)},
    'pull': {'uarm.L': (-60, 0, 6), 'uarm.R': (-60, 0, -6), 'farm.L': (-90, 0, 0), 'farm.R': (-90, 0, 0), 'spine': (12, 0, 0),
             'thigh.L': (-25, 0, 4), 'shin.L': (25, 0, 0)},
    'panic': {'uarm.L': (-40, 0, 40), 'uarm.R': (-40, 0, -40), 'farm.L': (-110, 0, 0), 'farm.R': (-110, 0, 0), 'neck': (-8, 0, 0)},
    'sniff_air': {'neck': (25, 0, 0), 'uarm.L': (0, 0, 8), 'uarm.R': (0, 0, -8)},
    'bend_peek': {'spine': (-70, 0, 0), 'neck': (40, 0, 0), 'thigh.L': (-30, 0, 5), 'thigh.R': (-30, 0, -5), 'shin.L': (35, 0, 0), 'shin.R': (35, 0, 0),
                  'uarm.L': (-30, 0, 10), 'uarm.R': (-50, 0, -10), 'farm.L': (-30, 0, 0), 'farm.R': (-30, 0, 0)},
    'kick': {'thigh.R': (-80, 0, -4), 'shin.R': (10, 0, 0), 'spine': (15, 0, 0), 'uarm.L': (-30, 0, 30), 'uarm.R': (20, 0, -30), 'farm.L': (-40, 0, 0)},
    'thrust': {'uarm.R': (-90, 0, -5), 'farm.R': (0, 0, 0), 'uarm.L': (-70, 0, 15), 'farm.L': (-20, 0, 0), 'spine': (-15, 0, 0), 'thigh.L': (-30, 0, 0), 'shin.L': (30, 0, 0)},
    'claw': {'uarm.L': (-95, 0, 10), 'uarm.R': (-75, 0, -10), 'farm.L': (-25, 0, 0), 'farm.R': (-10, 0, 0), 'neck': (-10, 0, 0), 'spine': (-12, 0, 6)},
    'claw2': {'uarm.L': (-70, 0, 10), 'uarm.R': (-100, 0, -10), 'farm.L': (-10, 0, 0), 'farm.R': (-25, 0, 0), 'neck': (-5, 0, 0), 'spine': (-12, 0, -6)},
    'climb1': {'uarm.L': (-170, 0, 10), 'uarm.R': (-120, 0, -10), 'farm.L': (-20, 0, 0), 'farm.R': (-50, 0, 0), 'thigh.L': (-70, 0, 5), 'shin.L': (90, 0, 0)},
    'climb2': {'uarm.L': (-120, 0, 10), 'uarm.R': (-170, 0, -10), 'farm.L': (-50, 0, 0), 'farm.R': (-20, 0, 0), 'thigh.R': (-70, 0, -5), 'shin.R': (90, 0, 0)},
    'shake': {'uarm.L': (-80, 0, 25), 'uarm.R': (-80, 0, -25), 'farm.L': (-30, 0, 0), 'farm.R': (-30, 0, 0), 'spine': (-15, 0, 0), 'thigh.L': (-25, 0, 0), 'shin.L': (30, 0, 0)},
    'carry_lantern': {'uarm.R': (-30, 0, -10), 'farm.R': (-50, 0, 0), 'uarm.L': (0, 0, 8), 'farm.L': (-10, 0, 0)},
    'trip': {'spine': (-50, 0, 0), 'uarm.L': (-140, 0, 30), 'uarm.R': (-120, 0, -40), 'thigh.R': (30, 0, 0), 'shin.R': (60, 0, 0), 'thigh.L': (-60, 0, 0), 'shin.L': (40, 0, 0)},
    'panic_sit': {'thigh.L': (-130, 0, 8), 'thigh.R': (-130, 0, -8), 'shin.L': (140, 0, 0), 'shin.R': (140, 0, 0), 'spine': (-10, 0, 0),
                  'uarm.L': (-40, 0, 40), 'uarm.R': (-40, 0, -40), 'farm.L': (-110, 0, 0), 'farm.R': (-110, 0, 0)},
    'kneel_push': {'thigh.L': (-5, 0, 6), 'thigh.R': (-5, 0, -6), 'shin.L': (95, 0, 0), 'shin.R': (95, 0, 0), 'foot.L': (40, 0, 0), 'foot.R': (40, 0, 0),
                   'uarm.L': (-170, 0, 12), 'uarm.R': (-170, 0, -12), 'farm.L': (-15, 0, 0), 'farm.R': (-15, 0, 0), 'neck': (20, 0, 0)},
    'kneel_pull': {'thigh.L': (-90, 0, 6), 'shin.L': (90, 0, 0), 'thigh.R': (-5, 0, -6), 'shin.R': (95, 0, 0), 'foot.R': (40, 0, 0), 'spine': (10, 0, 0),
                   'uarm.L': (-60, 0, 6), 'uarm.R': (-60, 0, -6), 'farm.L': (-90, 0, 0), 'farm.R': (-90, 0, 0)},
    'kneel_reach': {'thigh.L': (-90, 0, 6), 'shin.L': (90, 0, 0), 'thigh.R': (-5, 0, -6), 'shin.R': (95, 0, 0), 'foot.R': (40, 0, 0), 'spine': (-25, 0, 0),
                    'uarm.L': (-100, 0, 6), 'uarm.R': (-100, 0, -6), 'farm.L': (-10, 0, 0), 'farm.R': (-10, 0, 0)},
    'shoulders': {'thigh.L': (-60, 0, 25), 'thigh.R': (-60, 0, -25), 'shin.L': (90, 0, 0), 'shin.R': (90, 0, 0), 'uarm.L': (-150, 0, 15), 'uarm.R': (-150, 0, -15)},
}


def walk(phase, amp=1.0, arms=1.0, zombie=False):
    s = math.sin(2 * math.pi * phase)
    p = {'thigh.L': (-28 * s * amp, 0, 3), 'thigh.R': (28 * s * amp, 0, -3),
         'shin.L': (max(0, 40 * math.sin(2 * math.pi * phase + 1.6)) * amp + 5, 0, 0), 'shin.R': (max(0, 40 * math.sin(2 * math.pi * phase + 1.6 + math.pi)) * amp + 5, 0, 0),
         'spine': (-4, 6 * s * amp, 0)}
    if zombie:
        p.update({'uarm.L': (-85, 0, 8), 'uarm.R': (-85, 0, -8), 'farm.L': (-5, 0, 0), 'farm.R': (-5, 0, 0), 'neck': (-15, 0, 8), 'spine': (-12, 0, 6 * s)})
    else:
        p.update({'uarm.L': (24 * s * arms, 0, 8), 'uarm.R': (-24 * s * arms, 0, -8), 'farm.L': (-20 * arms, 0, 0), 'farm.R': (-20 * arms, 0, 0)})
    return p


def _set_pose(A, pose, add=None):
    J = A['J']
    for k, j in J.items():
        if k in ('root', 'pelvis') or k.startswith(('toe', 'heel', 'hand', 'paw')):
            continue
        v = pose.get(k, (0, 0, 0))
        if add and k in add:
            v = tuple(a + b for a, b in zip(v, add[k]))
        if A['kind'] == 'human' and k in ('spine', 'chest', 'neck', 'head'):
            v = (-v[0], v[1], v[2])   # upward chain: keep 'negative x = lean forward' for every joint
        j.rotation_euler = [math.radians(a) for a in v]


def _ground_offset(A):
    """height of the lowest contact point above the actor's floor (after the pose is set)"""
    bpy.context.view_layer.update()
    J = A['J']; pts = []
    if A['kind'] == 'human':
        for k in ('toe.L', 'toe.R', 'heel.L', 'heel.R', 'shin.L', 'shin.R'):
            pts.append(J[k].matrix_world.translation.z - (0.06 if k.startswith('shin') else 0.0))
        pts.append(J['pelvis'].matrix_world.translation.z - 0.12)
        pts.append(J['head'].matrix_world.translation.z - 0.02)
    return min(pts)


def _top_extent_z(A):
    """highest world Z of head top or raised hands (for ceiling clearance inside pits and crates)"""
    bpy.context.view_layer.update()
    J = A['J']
    zs = [J['head'].matrix_world.translation.z + 0.25 * J['root'].scale.z]
    for side in ('L', 'R'):
        if f'hand.{side}' in J:
            zs.append(J[f'hand.{side}'].matrix_world.translation.z + 0.08 * J['root'].scale.z)
    return max(zs)


def key(A, t, pose='stand', loc=None, yaw=None, rot=None, ground=True, floor=None, ceiling=None, add=None, cut=False, interp=None):
    """key a full pose at time t. loc = root (x, y) or (x, y, z); floor = floor height under the actor (default base_z).
    ceiling = optional max world Z so heads/hands never clip through trapdoors or crate roofs.
    cut = True holds previous pose until F(t)-1 so hard cuts never cause actors to slide across the floor before the cut."""
    J = A['J']; root = J['root']; fr = F(t)
    if A['kind'] != 'human':
        return key_quad(A, t, pose, loc=loc, yaw=yaw, rot=rot, floor=floor, cut=cut)
    if cut and A.get('last_state') is not None and fr > A['last_state']['fr'] + 1:
        st_prev = A['last_state']
        hold_fr = fr - 1
        root.location = st_prev['root_loc']
        root.rotation_euler = st_prev['root_rot']
        J['pelvis'].location = st_prev['pelvis_loc']
        for k_n, rot_v in st_prev['joints'].items():
            J[k_n].rotation_euler = rot_v
            J[k_n].keyframe_insert('rotation_euler', frame=hold_fr)
        J['pelvis'].keyframe_insert('location', frame=hold_fr)
        root.keyframe_insert('location', frame=hold_fr); root.keyframe_insert('rotation_euler', frame=hold_fr)

    p = POSES[pose] if isinstance(pose, str) else pose
    if loc is not None:
        root.location.x, root.location.y = loc[0], loc[1]
        if len(loc) > 2: root.location.z = loc[2]
        elif floor is not None: root.location.z = floor
    elif floor is not None:
        root.location.z = floor
    if rot is not None:
        root.rotation_euler = [math.radians(a) for a in rot]
    elif yaw is not None:
        root.rotation_euler = (0, 0, math.radians(yaw))
    _set_pose(A, p, add)
    J['pelvis'].location.z = HUMAN['hip']
    if ground and rot is None:
        bpy.context.view_layer.update()
        off = _ground_offset(A) - root.location.z
        J['pelvis'].location.z = HUMAN['hip'] - off / root.scale.z
    if ceiling is not None and rot is None:
        top_z = _top_extent_z(A)
        if top_z > ceiling - 0.05:
            J['pelvis'].location.z -= (top_z - (ceiling - 0.05)) / root.scale.z
    for k, j in J.items():
        if k.startswith(('toe', 'heel', 'hand')):
            continue
        j.keyframe_insert('rotation_euler', frame=fr)
    J['pelvis'].keyframe_insert('location', frame=fr)
    root.keyframe_insert('location', frame=fr); root.keyframe_insert('rotation_euler', frame=fr)
    A['last'] = (t, p)
    A['last_state'] = {
        'fr': fr,
        'root_loc': tuple(root.location),
        'root_rot': tuple(root.rotation_euler),
        'pelvis_loc': tuple(J['pelvis'].location),
        'joints': {k_n: tuple(j_o.rotation_euler) for k_n, j_o in J.items() if not k_n.startswith(('toe', 'heel', 'hand'))},
    }


QPOSE = {
    'stand': {},
    'sit': {'body': (0, 25, 0), 'legBL': (0, -70, 0), 'legBR': (0, -70, 0), 'legFL': (0, -20, 0), 'legFR': (0, -20, 0)},
    'lie': {'legFL': (0, -80, 0), 'legFR': (0, -80, 0), 'legBL': (0, 80, 0), 'legBR': (0, 80, 0)},
    'bark': {'neck': (0, -25, 0), 'jaw': (0, 30, 0), 'body': (0, -10, 0), 'legFL': (0, -18, 0), 'legFR': (0, 12, 0)},
    'sniff': {'neck': (0, 45, 0), 'head': (0, 15, 0), 'legFL': (0, -15, 0), 'legFR': (0, 10, 0), 'tail': (0, 0, 18)},
    'rear': {'body': (0, -55, 0), 'legFL': (0, -60, 0), 'legFR': (0, -40, 0), 'legBL': (0, 55, 0), 'legBR': (0, 55, 0), 'neck': (0, 35, 0), 'jaw': (0, 25, 0)},
    'swipe': {'body': (0, -30, 0), 'legFL': (0, -110, 0), 'legFR': (0, -20, 0), 'legBL': (0, 30, 0), 'legBR': (0, 30, 0), 'neck': (0, 15, 0), 'jaw': (0, 30, 0)},
    'push': {'body': (0, 12, 0), 'legFL': (0, -40, 0), 'legFR': (0, -35, 0), 'legBL': (0, 35, 0), 'legBR': (0, 40, 0), 'neck': (0, 25, 0)},
}


def qwalk(phase, amp=1.0):
    s = math.sin(2 * math.pi * phase)
    return {'legFL': (0, 28 * s * amp, 0), 'legBR': (0, 28 * s * amp, 0), 'legFR': (0, -28 * s * amp, 0), 'legBL': (0, -28 * s * amp, 0),
            'tail': (0, 0, 22 * s), 'head': (0, 6 * s, 0)}


def key_quad(A, t, p, loc=None, yaw=None, rot=None, floor=None, cut=False):
    J = A['J']; root = J['root']; fr = F(t)
    if cut and A.get('last_state') is not None and fr > A['last_state']['fr'] + 1:
        st_prev = A['last_state']
        hold_fr = fr - 1
        root.location = st_prev['root_loc']; root.rotation_euler = st_prev['root_rot']
        J['body'].location = st_prev['body_loc']
        for k_n, rot_v in st_prev['joints'].items():
            J[k_n].rotation_euler = rot_v; J[k_n].keyframe_insert('rotation_euler', frame=hold_fr)
        J['body'].keyframe_insert('location', frame=hold_fr)
        root.keyframe_insert('location', frame=hold_fr); root.keyframe_insert('rotation_euler', frame=hold_fr)

    if isinstance(p, str): p = QPOSE[p]
    if loc is not None:
        root.location.x, root.location.y = loc[0], loc[1]
        if len(loc) > 2: root.location.z = loc[2]
    if floor is not None: root.location.z = floor
    if yaw is not None: root.rotation_euler = (0, 0, math.radians(yaw))
    for k, j in J.items():
        if k in ('root',) or k.startswith('paw'):
            continue
        v = p.get(k, (0, 0, 0))
        j.rotation_euler = [math.radians(a) for a in v]
        j.keyframe_insert('rotation_euler', frame=fr)
    bz = A['hipz']
    pitch = p.get('body', (0, 0, 0))[1]
    if pitch < 0:
        bz += abs(math.sin(math.radians(pitch))) * 0.35 * (2.0 if A['kind'] == 'bear' else 1.0)
    if 'legBL' in p and p is QPOSE.get('lie'):
        bz *= 0.45
    J['body'].location.z = bz; J['body'].keyframe_insert('location', frame=fr)
    root.keyframe_insert('location', frame=fr); root.keyframe_insert('rotation_euler', frame=fr)
    A['last_state'] = {
        'fr': fr,
        'root_loc': tuple(root.location),
        'root_rot': tuple(root.rotation_euler),
        'body_loc': tuple(J['body'].location),
        'joints': {k_n: tuple(j_o.rotation_euler) for k_n, j_o in J.items() if k_n != 'root' and not k_n.startswith('paw')},
    }


def walk_path(A, t0, t1, p0, p1, yaw=None, steps_per_s=2.2, zombie=False, floor=None, amp=1.0, cut=False):
    """walk from p0 to p1 (x, y) between t0 and t1, keyed every quarter step"""
    if yaw is None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        yaw = math.degrees(math.atan2(dx, -dy)) if A['kind'] == 'human' else math.degrees(math.atan2(dy, dx))
    n = max(2, int((t1 - t0) * steps_per_s * 4))
    for i in range(n + 1):
        u = i / n; t = t0 + (t1 - t0) * u
        pos = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
        if A['kind'] == 'human':
            key(A, t, walk(u * (t1 - t0) * steps_per_s / 2, amp=amp, zombie=zombie), loc=pos, yaw=yaw, floor=floor, cut=(cut and i == 0))
        else:
            key_quad(A, t, qwalk(u * (t1 - t0) * steps_per_s / 2, amp=amp), loc=pos, yaw=yaw, floor=floor, cut=(cut and i == 0))


def alternate(A, t0, t1, a, b, period=0.4, **kw):
    """loop between two poses (hammering, digging, clawing, barking)"""
    t = t0; i = 0
    while t <= t1 + 1e-6:
        kw_step = dict(kw)
        if i > 0:
            kw_step['cut'] = False
        if A['kind'] == 'human':
            key(A, t, a if i % 2 == 0 else b, **kw_step)
        else:
            key_quad(A, t, a if i % 2 == 0 else b, **{k: v for k, v in kw_step.items() if k in ('loc', 'yaw', 'floor', 'cut')})
        t += period / 2; i += 1


def idle(A, t0, t1, pose='stand', **kw):
    """hold a pose with continuous lively breathing, head gaze, and subtle arm motion (never frozen)"""
    t = t0; i = 0
    base = POSES[pose] if isinstance(pose, str) and A['kind'] == 'human' else pose
    while t <= t1 + 1e-6:
        kw_step = dict(kw)
        if i > 0:
            kw_step['cut'] = False
        if A['kind'] == 'human':
            add = {
                'spine': (3.5 * math.sin(i * 1.4), 2.0 * math.cos(i * 1.1), 0),
                'neck': (4.0 * math.cos(i * 1.2), 0, 9.0 * math.sin(i * 0.9)),
                'uarm.L': (6.0 * math.sin(i * 1.5), 0, 2.5 * math.cos(i * 1.2)),
                'uarm.R': (-6.0 * math.sin(i * 1.5), 0, -2.5 * math.cos(i * 1.2)),
            }
            key(A, t, base, add=add, **kw_step)
        else:
            qbase = dict(base if isinstance(base, dict) else QPOSE[base])
            qbase['tail'] = (0, 0, 18 * math.sin(i * 1.8))
            qbase['head'] = (0, 6 * math.cos(i * 1.3), 0)
            key_quad(A, t, qbase, **{k: v for k, v in kw_step.items() if k in ('loc', 'yaw', 'floor', 'cut')})
        t += 0.38; i += 1


# ----------------------------------------------------------------------------- props on the word
def hide_until(ob, t, mode='pop', drop=1.6, dur=0.22, final=None):
    """part lands on the word at time t: 'pop' = scale 0 -> 1.12 -> 1, 'drop' = falls from above with a small bounce,
    'slide' = slides in from +x. Scale-0 before t keeps it (and its shadow) out of frame."""
    f = F(t); d = max(2, int(dur * FPS))
    sfx(t, 'pop' if mode == 'pop' else 'thud')
    sc = tuple(ob.scale); loc = tuple(ob.location) if final is None else final
    ob.scale = (0, 0, 0); ob.keyframe_insert('scale', frame=max(1, f - d - 1))
    if mode == 'pop':
        ob.scale = (0.001,) * 3; ob.keyframe_insert('scale', frame=f - d)
        ob.scale = tuple(s * 1.12 for s in sc); ob.keyframe_insert('scale', frame=f)
        ob.scale = sc; ob.keyframe_insert('scale', frame=f + 3)
    else:
        ob.scale = sc; ob.keyframe_insert('scale', frame=f - d)
        off = Vector((0, 0, drop)) if mode == 'drop' else Vector((drop, 0, 0))
        ob.location = Vector(loc) + off; ob.keyframe_insert('location', frame=f - d)
        ob.location = loc; ob.keyframe_insert('location', frame=f)
        ob.location = Vector(loc) + off * 0.06; ob.keyframe_insert('location', frame=f + 2)
        ob.location = loc; ob.keyframe_insert('location', frame=f + 4)


def vanish(ob, t):
    sc = tuple(ob.scale)
    ob.keyframe_insert('scale', frame=F(t) - 1)
    ob.scale = (0, 0, 0); ob.keyframe_insert('scale', frame=F(t))
    ob.scale = sc


def move(ob, t0, t1, loc=None, rot=None, start_loc=None, start_rot=None):
    if start_loc is not None: ob.location = start_loc
    if start_rot is not None: ob.rotation_euler = [math.radians(a) for a in start_rot]
    ob.keyframe_insert('location', frame=F(t0)); ob.keyframe_insert('rotation_euler', frame=F(t0))
    if loc is not None: ob.location = loc
    if rot is not None: ob.rotation_euler = [math.radians(a) for a in rot]
    ob.keyframe_insert('location', frame=F(t1)); ob.keyframe_insert('rotation_euler', frame=F(t1))


def attach(ob, A, joint='hand.R', loc=(0, 0, -0.05), rot=(0, 0, 0)):
    ob.parent = A['J'][joint]; ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


# ----------------------------------------------------------------------------- camera
class Cam:
    """shots = hard cuts between camera setups; inside a shot the camera glides continuously (zero endpoint stall, zero fake shake)."""

    def __init__(self, lens=28):
        self.tgt = empty('cam_target')
        d = bpy.data.cameras.new('cam'); d.lens = lens; d.clip_end = 600; d.sensor_fit = 'VERTICAL'; d.sensor_height = 24
        self.cam = bpy.data.objects.new('cam', d); link(self.cam); bpy.context.scene.camera = self.cam
        c = self.cam.constraints.new('TRACK_TO'); c.target = self.tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        self.cuts = []

    def shot(self, t0, t1, pos, look, pos2=None, look2=None, lens=None, lens2=None, shake=0.0):
        f0, f1 = F(t0), max(F(t0) + 1, F(t1) - 1)
        d = self.cam.data
        vp0 = Vector(pos)
        vl0 = Vector(look)
        vp1 = Vector(pos2) if pos2 is not None else vp0.lerp(vl0, 0.16)
        vl1 = Vector(look2) if look2 is not None else vl0
        # Guarantee meaningful camera glide so no shot ever registers as static/idle
        if (vp1 - vp0).length < 0.85:
            to_tgt = (vl0 - vp0)
            if to_tgt.length > 0.2:
                vp1 = vp0 + to_tgt.normalized() * 0.95
        for fr, p, l, ln in ((f0, tuple(vp0), tuple(vl0), lens), (f1, tuple(vp1), tuple(vl1), lens2 or lens)):
            self.cam.location = p; self.cam.keyframe_insert('location', frame=fr)
            self.tgt.location = l; self.tgt.keyframe_insert('location', frame=fr)
            if ln: d.lens = ln; d.keyframe_insert('lens', frame=fr)
        self.cuts.append(t0)
        if t0 > 0.1:
            sfx(t0, 'cut', -6)

    def finish(self):
        """linear motion inside each shot keeps optical flow brisk from first to last frame; CONSTANT at cut boundaries."""
        for ob in (self.cam, self.tgt, self.cam.data):
            ad = ob.animation_data
            if not ad or not ad.action:
                continue
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
                fc.update()
                pts = fc.keyframe_points
                for i in range(len(pts) - 1):
                    if pts[i + 1].co.x - pts[i].co.x <= 1.05:
                        pts[i].interpolation = 'CONSTANT'
                fc.update()


def _fcurves(action):
    """Compatible across Blender 3.x/4.x (action.fcurves) and Blender 4.4+/5.x slotted actions (channelbags / channelbag(slot))."""
    try:
        fcs = list(action.fcurves)
        if fcs:
            return fcs
    except Exception:
        pass
    out = []
    seen = set()
    slots = list(getattr(action, 'slots', ()))
    for layer in getattr(action, 'layers', ()):
        for strip in getattr(layer, 'strips', ()):
            for cb in getattr(strip, 'channelbags', ()):
                for fc in getattr(cb, 'fcurves', ()):
                    if id(fc) not in seen:
                        seen.add(id(fc)); out.append(fc)
            cb_fn = getattr(strip, 'channelbag', None)
            if callable(cb_fn):
                for sl in slots:
                    try:
                        cb = cb_fn(sl)
                        if cb:
                            for fc in getattr(cb, 'fcurves', ()):
                                if id(fc) not in seen:
                                    seen.add(id(fc)); out.append(fc)
                    except Exception:
                        pass
    return out


def smooth_all():
    """actors: auto-clamped bezier so keyed poses flow; hold-keys before hard cuts use CONSTANT."""
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if not ad or not ad.action or ob.name in ('cam', 'cam_target'):
            continue
        for fc in _fcurves(ad.action):
            pts = fc.keyframe_points
            for kp in pts:
                if kp.interpolation != 'CONSTANT':
                    kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
            for i in range(len(pts) - 1):
                if pts[i + 1].co.x - pts[i].co.x <= 1.05 and abs(pts[i + 1].co.y - pts[i].co.y) > 0.25:
                    pts[i].interpolation = 'CONSTANT'
            fc.update()


# ----------------------------------------------------------------------------- render
def render(out_dir, t_end, frames=None, preview_scale=None):
    sc = bpy.context.scene
    sc.frame_start = 1; sc.frame_end = F(t_end)
    if preview_scale:
        sc.render.resolution_percentage = int(preview_scale * 100)
    os.makedirs(out_dir, exist_ok=True)
    if frames:
        for fr in frames:
            sc.frame_set(fr); sc.render.filepath = os.path.join(out_dir, f'f_{fr:05d}.jpg')
            bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = os.path.join(out_dir, 'f_')
        bpy.ops.render.render(animation=True)
