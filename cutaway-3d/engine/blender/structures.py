"""structures.py - cutaway shelters, props and casts shared by the scenes (all procedural, open toward the camera at y=0)."""
import math, random
from mathutils import Vector, Matrix
import bmesh
import cutaway_kit as k

# ------------------------------------------------------------------ casts
HERO = dict(skin=(0.80, 0.48, 0.30), top=(0.95, 0.38, 0.05), legs=(0.12, 0.20, 0.38), shoes=(0.08, 0.08, 0.08), hair=(0.09, 0.06, 0.04))
SOLDIER = dict(skin=(0.60, 0.38, 0.24), top=(0.30, 0.34, 0.18), legs=(0.26, 0.30, 0.16), shoes=(0.06, 0.05, 0.04), hair=(0.05, 0.04, 0.03), hat=(0.22, 0.27, 0.14))
ZOMBIE = dict(skin=(0.42, 0.55, 0.32), top=(0.38, 0.36, 0.33), legs=(0.20, 0.18, 0.16), shoes=(0.10, 0.08, 0.06), hair=(0.08, 0.07, 0.05), eyes=(0.9, 0.85, 0.3))
FARMER = dict(skin=(0.80, 0.50, 0.34), top=(0.62, 0.12, 0.10), legs=(0.20, 0.30, 0.50), shoes=(0.18, 0.11, 0.06), hair=(0.35, 0.33, 0.30))
DOG = dict(body=(0.62, 0.40, 0.18), dark=(0.06, 0.05, 0.04), snout=(0.12, 0.09, 0.06), paw=(0.55, 0.36, 0.16))
BEAR = dict(body=(0.24, 0.14, 0.07), snout=(0.42, 0.30, 0.18), dark=(0.18, 0.10, 0.05), paw=(0.14, 0.08, 0.04))


def rifle(P, name):
    root = k.empty(name)
    k.box(name + '_stock', (0.06, 0.75, 0.09), (0, -0.2, 0), k.solid('rifle_wood', (0.35, 0.2, 0.1)), root)
    k.cyl(name + '_barrel', 0.016, 0.5, (0, -0.75, 0.02), P['dark_steel'], root, rot=(90, 0, 0), seg=8)
    return root


def soldier(P, name, loc, yaw=0.0):
    A = k.human(name, SOLDIER, loc=loc, yaw=yaw, hat='helmet')
    r = rifle(P, name + '_rifle'); k.attach(r, A, 'hand.R', loc=(0, 0, -0.06), rot=(-90, 0, 0))
    return A


def zombie(name, loc, yaw=0.0, seed=0):
    rnd = random.Random(seed)
    pal = dict(ZOMBIE); pal['top'] = (rnd.uniform(0.25, 0.5), rnd.uniform(0.22, 0.4), rnd.uniform(0.2, 0.35))
    pal['legs'] = (rnd.uniform(0.12, 0.3), rnd.uniform(0.12, 0.25), rnd.uniform(0.15, 0.3))

    def torn(J, M):
        for i in range(3):
            k.box(f'{name}_rag{i}', (0.08, 0.02, 0.1), (rnd.uniform(-0.12, 0.12), -0.16, -0.1 - i * 0.08), k.solid('blood', (0.35, 0.05, 0.04)), J['spine'], bevel=0.004)
    return k.human(name, pal, loc=loc, yaw=yaw, extra=torn)


# ------------------------------------------------------------------ helpers
def gable(name, w, y0, y1, z0, z1, mat, x, parent=None):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z0)), bm.verts.new((x, y1, z0)), bm.verts.new((x, (y0 + y1) / 2, z1))]
    bm.faces.new(vs)
    sol = bmesh.ops.solidify if hasattr(bmesh.ops, 'solidify') else None
    ob = k.mesh_ob(name, bm, mat, parent)
    md = ob.modifiers.new('sol', 'SOLIDIFY'); md.thickness = w
    return ob


def roof(P, name, x0, x1, y0, y1, z_eave, z_ridge, mat, parent=None, over=0.25):
    yc = (y0 + y1) / 2; dy = yc - y0 + over; dz = z_ridge - z_eave + over * (z_ridge - z_eave) / (yc - y0)
    ang = math.degrees(math.atan2(z_ridge - z_eave, yc - y0)); L = math.hypot(dy, dz)
    w = x1 - x0 + 2 * over
    zc = z_ridge - dz / 2 + 0.03
    f = k.box(name + '_front', (w, L, 0.07), ((x0 + x1) / 2, yc - dy / 2, zc), mat, parent, rot=(ang, 0, 0), bevel=0.01)
    b = k.box(name + '_back', (w, L, 0.07), ((x0 + x1) / 2, yc + dy / 2, zc), mat, parent, rot=(-ang, 0, 0), bevel=0.01)
    k.box(name + '_ridge', (w, 0.12, 0.08), ((x0 + x1) / 2, yc, z_ridge + 0.06), mat, parent)
    return f, b


# ------------------------------------------------------------------ the garden shed (sample 1)
def shed(P, x0=-1.4, x1=1.4, depth=2.2, h=2.1, door=(0.45, 1.35), pit=(-0.6, 1.3, 1.6)):
    """returns dict of parts. the floor over `pit` (x0, x1, y1) is a separate panel so it can vanish / be replaced."""
    S = {}
    px0, px1, py1 = pit
    fz = 0.06
    S['floor_l'] = k.box('floor_l', (px0 - x0, depth, 0.12), ((x0 + px0) / 2, depth / 2, fz), P['floor'])
    S['floor_r'] = k.box('floor_r', (x1 - px1, depth, 0.12), ((px1 + x1) / 2, depth / 2, fz), P['floor'])
    S['floor_b'] = k.box('floor_b', (px1 - px0, depth - py1, 0.12), ((px0 + px1) / 2, (py1 + depth) / 2, fz), P['floor'])
    S['panel'] = k.box('floor_panel', (px1 - px0, py1, 0.12), ((px0 + px1) / 2, py1 / 2, fz), P['floor'])
    S['back'] = k.box('wall_back', (x1 - x0, 0.1, h), ((x0 + x1) / 2, depth - 0.05, h / 2 + 0.12), P['wood'])
    S['right'] = k.box('wall_right', (0.1, depth, h), (x1 - 0.05, depth / 2, h / 2 + 0.12), P['wood'])
    d0, d1 = door
    S['left_a'] = k.box('wall_left_a', (0.1, d0, h), (x0 + 0.05, d0 / 2, h / 2 + 0.12), P['wood'])
    S['left_b'] = k.box('wall_left_b', (0.1, depth - d1, h), (x0 + 0.05, (d1 + depth) / 2, h / 2 + 0.12), P['wood'])
    S['left_top'] = k.box('wall_left_top', (0.1, d1 - d0, 0.35), (x0 + 0.05, (d0 + d1) / 2, h - 0.05), P['wood'])
    hinge = k.empty('door_hinge', (x0 + 0.05, d1, 0.12))
    k.box('door', (0.07, d1 - d0 - 0.04, h - 0.42), (0, -(d1 - d0) / 2, (h - 0.42) / 2 + 0.02), P['wood_v'], hinge)
    k.sphere('door_knob', 0.035, (-0.06, -(d1 - d0) + 0.12, 0.95), P['steel'], hinge)
    S['door'] = hinge
    for x in (x0 + 0.05, x1 - 0.05):
        k.box(f'post{x:.1f}', (0.12, 0.12, h + 0.05), (x, 0.06, h / 2 + 0.12), P['oak'])
    k.box('beam_front', (x1 - x0, 0.12, 0.14), ((x0 + x1) / 2, 0.06, h + 0.12), P['oak'])
    roof(P, 'roof', x0, x1, 0.0, depth, h + 0.16, h + 0.95, P['roof'])
    gable('gable_l', 0.08, 0.0, depth, h + 0.12, h + 0.92, P['wood'], x0)
    gable('gable_r', -0.08, 0.0, depth, h + 0.12, h + 0.92, P['wood'], x1)
    # window on the back wall
    k.box('window', (0.6, 0.04, 0.45), (-0.6, depth - 0.11, 1.55), k.solid('win', (0.55, 0.7, 0.8), rough=0.1))
    k.box('window_frame', (0.7, 0.03, 0.55), (-0.6, depth - 0.09, 1.55), P['white'])
    return S


def mower(P, loc):
    r = k.empty('mower', loc)
    k.box('mower_deck', (0.55, 0.5, 0.2), (0, 0, 0.2), P['red'], r, bevel=0.05)
    k.box('mower_motor', (0.25, 0.25, 0.2), (0, 0, 0.38), P['dark_steel'], r, bevel=0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(f'mower_w{sx}{sy}', 0.09, 0.06, (sx * 0.3, sy * 0.2, 0.09), P['tyre'], r, rot=(0, 90, 0))
    k.tube('mower_handle', [(-0.2, 0.25, 0.3), (-0.2, 0.75, 0.95), (0.2, 0.75, 0.95), (0.2, 0.25, 0.3)], 0.018, P['dark_steel'], r)
    return r


def truck(P, loc):
    r = k.empty('truck', loc)
    k.box('truck_box', (2.6, 1.9, 1.9), (0, 0, 1.45), P['truck'], r, bevel=0.04)
    k.box('truck_cab', (1.3, 1.9, 1.5), (1.95, 0, 1.25), P['truck'], r, bevel=0.08)
    k.box('truck_glass', (0.05, 1.6, 0.6), (2.61, 0, 1.6), k.solid('win', (0.55, 0.7, 0.8), rough=0.1), r)
    k.box('truck_chassis', (4.2, 1.6, 0.25), (0.6, 0, 0.45), P['dark_steel'], r)
    W = []
    for x in (-0.9, 0.0, 2.0):
        for sy in (-1, 1):
            w = k.cyl(f'truck_w{x}{sy}', 0.42, 0.3, (x, sy * 0.85, 0.42), P['tyre'], r, rot=(90, 0, 0), seg=24, smooth=False)
            k.cyl(f'truck_hub{x}{sy}', 0.2, 0.32, (x, sy * 0.85, 0.42), P['steel'], r, rot=(90, 0, 0), seg=16, smooth=False)
            W.append(w)
    k.box('truck_light', (0.04, 1.7, 0.12), (-1.31, 0, 0.75), P['red'], r)
    return r, W


# ------------------------------------------------------------------ haystack (sample 2)
def haystack(P, c=(0.0, 1.6), r=2.0, h=2.4, name='hay'):
    """half dome of hay cut open at y=0 (front half removed). returns the object"""
    bm = bmesh.new(); seg = 32; rings = 12
    cx, cy = c
    grid = []
    for i in range(rings + 1):
        phi = (math.pi / 2) * i / rings  # 0 = equator, pi/2 = top
        row = []
        for j in range(seg + 1):
            th = math.pi * j / seg  # 0..pi covers the back half (y >= cy)
            rr = r * math.cos(phi) * (1 + 0.05 * math.sin(7 * th + i))
            x = cx + rr * math.cos(th); y = cy + rr * math.sin(th)
            z = h * math.sin(phi) ** 0.8
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(rings):
        for j in range(seg):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    ob = k.mesh_ob(name, bm, P['hay'], smooth=True)
    md = ob.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.55; md.offset = -1
    return ob


def hay_front(P, c=(0.0, 1.6), r=2.0, h=2.4, name='hay_front'):
    """front half (covers the cutaway until it is torn away)"""
    ob = haystack(P, c=c, r=r, h=h, name=name)
    ob.rotation_euler[2] = math.pi
    ob.location = (2 * c[0], 2 * c[1], 0)
    return ob


def crate(P, c, size=(1.5, 1.4, 1.25), name='crate', mat=None):
    r = k.empty(name, (c[0], c[1], 0))
    w, d, h = size; m = mat or P['oak']
    k.box(name + '_floor', (w, d, 0.08), (0, 0, 0.04), m, r)
    k.box(name + '_back', (w, 0.08, h), (0, d / 2 - 0.04, h / 2), m, r)
    k.box(name + '_l', (0.08, d, h), (-w / 2 + 0.04, 0, h / 2), m, r)
    k.box(name + '_r', (0.08, d, h), (w / 2 - 0.04, 0, h / 2), m, r)
    k.box(name + '_top', (w, d, 0.08), (0, 0, h - 0.04), m, r)
    for sx in (-1, 1):
        k.box(name + f'_post{sx}', (0.1, 0.1, h), (sx * (w / 2 - 0.05), -d / 2 + 0.05, h / 2), P['dark_steel'] if mat else P['oak'], r)
    return r


def lantern(P, name='lantern'):
    r = k.empty(name)
    k.cyl(name + '_base', 0.07, 0.04, (0, 0, -0.2), P['dark_steel'], r)
    k.cyl(name + '_glass', 0.06, 0.16, (0, 0, -0.1), P['glass'], r)
    k.cyl(name + '_top', 0.075, 0.04, (0, 0, 0.0), P['dark_steel'], r, r2=0.03)
    L = k.bpy.data.lights.new(name + '_light', 'POINT'); L.energy = 90; L.color = (1.0, 0.6, 0.25); L.shadow_soft_size = 0.05
    lo = k.bpy.data.objects.new(name + '_light', L); k.link(lo, r); lo.location = (0, 0, -0.1)
    return r


def flame(P, name, loc, s=0.3):
    r = k.empty(name, loc)
    for i in range(5):   # tongues of flame: tall cones, a yellow core in front
        h = s * (1.6 + 0.9 * (i % 2)) * (1.2 - abs(i - 2) * 0.2)
        k.cyl(f'{name}_{i}', s * 0.45, h, ((i - 2) * s * 0.4, 0, h / 2), P['flame'], r, r2=0.0, seg=10)
    for i in range(3):
        h = s * (1.0 + 0.4 * (i % 2))
        k.cyl(f'{name}_c{i}', s * 0.3, h, ((i - 1) * s * 0.4, -s * 0.35, h / 2), P['flame_core'], r, r2=0.0, seg=10)
    L = k.bpy.data.lights.new(name + '_light', 'POINT'); L.energy = 120; L.color = (1.0, 0.5, 0.15)
    lo = k.bpy.data.objects.new(name + '_light', L); k.link(lo, r); lo.location = (0, -0.3, s)
    return r


# ------------------------------------------------------------------ treehouse (sample 3)
def big_tree(P, base=(0.0, 1.6), trunk_r=0.45, h=7.5, name='bigtree'):
    r = k.empty(name, (base[0], base[1], 0))
    k.cyl(name + '_trunk', trunk_r, h, (0, 0, h / 2), P['bark'], r, r2=trunk_r * 0.6, seg=16)
    rnd = random.Random(7)
    for i in range(12):
        a = rnd.uniform(0, 2 * math.pi)
        k.sphere(f'{name}_leaf{i}', rnd.uniform(1.0, 1.5), (math.cos(a) * rnd.uniform(0.6, 1.8), abs(math.sin(a)) * rnd.uniform(0.6, 1.6) + 0.6, h - 0.5 + rnd.uniform(-0.4, 1.2)), P['leaves'], r)
    for sx in (-1, 1):
        k.cyl(f'{name}_branch{sx}', 0.12, 1.6, (sx * 0.8, 0.2, h - 1.6), P['bark'], r, rot=(0, sx * 60, 0), r2=0.06)
    return r


def treehouse(P, c=(0.0, 1.6), z=3.2, w=2.6, d=2.4, h=1.7, name='th'):
    """platform + cutaway cabin at height z around the trunk. returns dict; root empty 'th' (tilt this)"""
    pivot = k.empty(name, (c[0], c[1], z))
    S = dict(root=pivot)
    S['deck'] = k.box(name + '_deck', (w + 0.6, d, 0.14), (0, 0, 0), P['floor'], pivot)
    for sx in (-1, 1):
        k.box(f'{name}_joist{sx}', (0.12, d, 0.22), (sx * (w / 2), 0, -0.16), P['oak'], pivot)
        k.tube(f'{name}_brace{sx}', [(sx * w / 2, -d / 2 + 0.2, -0.2), (sx * 0.4, -d / 2 + 0.2, -1.4)], 0.06, P['oak'], pivot)
    k.box(name + '_back', (w, 0.1, h), (0, d / 2 - 0.05, h / 2 + 0.07), P['wood'], pivot)
    k.box(name + '_left', (0.1, d, h), (-w / 2 + 0.05, 0, h / 2 + 0.07), P['wood'], pivot)
    k.box(name + '_right', (0.1, d, h), (w / 2 - 0.05, 0, h / 2 + 0.07), P['wood'], pivot)
    roof(P, name + '_roof', -w / 2, w / 2, -d / 2, d / 2, h + 0.1, h + 0.85, P['roof_green'], pivot, over=0.2)
    gable(name + '_gl', 0.08, -d / 2, d / 2, h + 0.06, h + 0.8, P['wood'], -w / 2, pivot)
    gable(name + '_gr', -0.08, -d / 2, d / 2, h + 0.06, h + 0.8, P['wood'], w / 2, pivot)
    # floor hatch opening on the left side of the deck
    S['hatch_pos'] = (-w / 2 + 0.55, -0.2)
    return S
