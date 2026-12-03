"""Sample 3 - the drawbridge treehouse (threat: a zombie horde). Brisk multi-angle cuts (ASL ~2.6s), ceiling-safe cabin, zero shake."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import structures as st

CAM = None


def build(k, T):
    global CAM
    P = k.palette()
    bg = k.world_sky(rot_z=math.radians(60)); sunob = k.sun(rot=(50, 0, 20), energy=3.4)
    k.yard(P, fence=False, exclude=[(-0.6, 0.6, 1.2, 2.4), (1.6, 3.6, 0.1, 1.5)])
    end = T.end + 0.45
    s = [T.sent(i) for i in range(8)]
    st0 = [0.0] + [s[i][0] - 0.04 for i in range(1, 8)] + [end]
    Z = 3.2
    CABIN_CEIL = Z + 1.68
    tree = st.big_tree(P, base=(0.0, 1.9), h=8.0)
    TH = st.treehouse(P, c=(0.0, 1.55), z=Z, w=2.8, d=2.3)
    k.simple_tree(P, (-4.6, 3.4, 0), h=6.5, r=0.3, name='treeL')
    k.simple_tree(P, (4.8, 3.6, 0), h=6.5, r=0.3, name='treeR')
    hx, hy = -1.15, 0.6
    lad = k.empty('ladder', (hx, hy, Z - 0.05))
    for sx in (-1, 1):
        k.tube(f'lad_rope{sx}', [(sx * 0.22, 0, 0), (sx * 0.22, 0, -Z + 0.05)], 0.022, P['rope'], lad)
    for i in range(9):
        k.box(f'lad_rung{i}', (0.5, 0.06, 0.045), (0, 0, -0.3 - i * 0.34), P['oak'], lad, bevel=0.01)
    hero = k.human('hero', st.HERO, loc=(3.2, 0.9, 0))
    Zs = [st.zombie(f'z{i}', (x, y, 0), seed=i) for i, (x, y) in enumerate(((-6.0, 1.0), (-7.2, 2.2), (6.5, 1.2), (7.5, 2.6), (-8.5, 0.6)))]

    # -- 0: HOOK. Immediate sprint to rope ladder & climb up into treehouse while horde closes in
    k.walk_path(hero, 0.0, 1.05, (3.2, 0.9), (hx + 0.1, hy - 0.25), steps_per_s=3.4, amp=1.35)
    t_c0, t_c1 = 1.05, T('spot') - 0.12
    for i in range(7):
        u = i / 6
        k.key(hero, t_c0 + (t_c1 - t_c0) * u, 'climb1' if i % 2 == 0 else 'climb2', loc=(hx, hy - 0.22, (Z - 0.4) * u), yaw=180, ground=False)
    k.key(hero, t_c1 + 0.28, 'crouch', loc=(0.6, 1.0), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL)
    k.idle(hero, t_c1 + 0.55, st0[1] - 0.05, 'crouch', loc=(0.6, 1.0), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL)
    tz = [(-1.6, 0.4), (-2.4, 1.6), (1.4, 0.5), (2.3, 1.5), (-3.2, 0.2)]
    for A, (x, y), p0 in zip(Zs, tz, ((-6.0, 1.0), (-7.2, 2.2), (6.5, 1.2), (7.5, 2.6), (-8.5, 0.6))):
        k.walk_path(A, 0.0, st0[1], p0, (x, y), steps_per_s=1.8, zombie=True, amp=0.8)

    # -- 1: BREAK. Zombie grabs rope ladder and climbs toward open deck
    climber = Zs[0]
    for i in range(7):
        u = i / 6; t = st0[1] + (T('door') - st0[1]) * u
        k.key(climber, t, 'climb1' if i % 2 == 0 else 'climb2', loc=(hx, hy - 0.24, 0.05 + 1.95 * u), yaw=180, ground=False, cut=(i == 0))
    for A, (x, y) in zip(Zs[1:], tz[1:]):
        k.alternate(A, st0[1], st0[2] - 0.05, 'claw', 'claw2', period=0.52, loc=(x, y), yaw=(90 if x < 0 else -90))
    k.alternate(hero, st0[1], st0[2] - 0.05, 'panic_sit', 'crouch', period=0.6, loc=(0.45, 1.0), yaw=-30, floor=Z + 0.07, ceiling=CABIN_CEIL)

    # -- 2: FIX. Pull rope ladder up & drop steel hatch
    k.key(climber, T('pull') - 0.05, 'climb2', loc=(hx, hy - 0.24, 1.95), yaw=180, ground=False)
    k.key(climber, T('pull') + 0.42, 'panic', loc=(hx - 0.2, hy - 0.4, 0.0), rot=(70, 0, 180), ground=False)
    k.key(climber, T('pull') + 1.05, 'stand', loc=(-1.7, 0.3), yaw=150)
    k.key(hero, st0[2], 'kneel_reach', loc=(hx + 0.35, hy + 0.1), yaw=90, floor=Z + 0.07, ceiling=CABIN_CEIL, cut=True)
    k.alternate(hero, T('pull'), T('hatch') - 0.18, 'kneel_pull', 'kneel_reach', period=0.38, loc=(hx + 0.4, hy + 0.1), yaw=90, floor=Z + 0.07, ceiling=CABIN_CEIL)
    lad.keyframe_insert('scale', frame=k.F(T('pull')))
    lad.scale = (1, 1, 0.04); lad.keyframe_insert('scale', frame=k.F(T.after('pull', 'up') + 0.2))
    hatch = k.box('hatch', (0.85, 0.75, 0.06), (hx, hy + 0.05, Z + 0.1), P['dark_steel'], bevel=0.01)
    k.box('hatch_bolt', (0.3, 0.06, 0.05), (0.1, -0.3, 0.05), P['steel'], hatch)
    k.hide_until(hatch, T('hatch'), mode='drop', drop=1.0)
    k.key(hero, T('hatch') + 0.28, 'sit', loc=(0.55, 1.05), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL)

    # -- 3 & 4: PROOF + NAME. Zombies claw trunk below while hero sits 10 ft up
    ring = [(-0.75, 1.1), (0.75, 1.1), (-0.55, 0.75), (0.6, 0.7), (0.0, 0.85)]
    for A, (x, y), p0 in zip(Zs, ring, [(-1.7, 0.3)] + tz[1:]):
        k.walk_path(A, st0[3], st0[3] + 0.8, p0, (x, y), steps_per_s=1.8, zombie=True, amp=0.75, cut=True)
        yaw = math.degrees(math.atan2(0.0 - x, -(1.9 - y)))
        k.alternate(A, st0[3] + 0.85, st0[5] - 0.05, 'claw', 'claw2', period=0.50, loc=(x, y), yaw=yaw + 180)
    k.idle(hero, st0[3], st0[5] - 0.05, 'sit', loc=(0.65, 1.05), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL, cut=True)

    # -- 5: NEED. Night falls -> out of food -> bucket on pulley down to vegetable garden
    tn0, tn1 = st0[5], st0[6]
    for t, e, sc in ((tn0 - 0.04, 3.4, 1.0), (tn0, 0.9, 0.2), (tn1 - 0.04, 0.9, 0.2), (tn1, 3.4, 1.0)):
        sunob.data.energy = e; sunob.data.keyframe_insert('energy', frame=k.F(t))
        bg.inputs['Strength'].default_value = sc; bg.inputs['Strength'].keyframe_insert('default_value', frame=k.F(t))
    sunob.data.color = (1.0, 0.96, 0.9); sunob.data.keyframe_insert('color', frame=k.F(tn0 - 0.04))
    sunob.data.color = (0.45, 0.55, 1.0); sunob.data.keyframe_insert('color', frame=k.F(tn0)); sunob.data.keyframe_insert('color', frame=k.F(tn1 - 0.04))
    sunob.data.color = (1.0, 0.96, 0.9); sunob.data.keyframe_insert('color', frame=k.F(tn1))
    lamp = st.lantern(P, 'th_lamp'); lamp.location = (-0.4, 2.2, Z + 1.3)
    k.alternate(hero, tn0, T('lower') - 0.1, 'panic_sit', 'hug_knees', period=0.6, loc=(0.6, 1.05), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL, cut=True)
    k.key(hero, T('lower'), 'kneel_low', loc=(1.0, 0.75), yaw=-90, floor=Z + 0.07, ceiling=CABIN_CEIL)
    k.idle(hero, T('lower') + 0.35, st0[6] - 0.05, 'kneel_low', loc=(1.0, 0.75), yaw=-90, floor=Z + 0.07, ceiling=CABIN_CEIL)
    arm = k.empty('pulley_arm', (1.4, 0.75, Z + 1.75))
    k.box('pulley_beam', (1.3, 0.12, 0.12), (0.6, 0, 0), P['oak'], arm)
    k.cyl('pulley_wheel', 0.14, 0.05, (1.2, 0, -0.12), P['dark_steel'], arm, rot=(90, 0, 0))
    k.hide_until(arm, T('pulley'), mode='pop')
    bucket = k.empty('bucket', (2.6, 0.75, Z + 0.9))
    k.cyl('bucket_body', 0.16, 0.3, (0, 0, -0.15), P['steel'], bucket, r2=0.2)
    rope = k.tube('bucket_rope', [(0, 0, 0.0), (0, 0, 0.9)], 0.012, P['rope'], bucket)
    k.hide_until(bucket, T('bucket'), mode='pop')
    k.move(bucket, T('pulley'), T('garden'), loc=(2.6, 0.75, 0.32))
    rope.scale = (1, 1, 1); rope.keyframe_insert('scale', frame=k.F(T('pulley')))
    rope.scale = (1, 1, (Z + 0.6) / 0.9); rope.keyframe_insert('scale', frame=k.F(T('garden')))
    garden = k.empty('garden', (2.6, 0.75, 0))
    for r_ in range(3):
        k.box(f'bed{r_}', (1.5, 0.28, 0.08), (0, -0.25 + r_ * 0.4, 0.04), P['soil'], garden, bevel=0.03)
        for c_ in range(4):
            k.sphere(f'veg{r_}{c_}', 0.09, (-0.55 + c_ * 0.37, -0.25 + r_ * 0.4, 0.13), P['veg'] if (r_ + c_) % 2 else P['red'], garden, scale=(1, 1, 0.8))
            k.cyl(f'stem{r_}{c_}', 0.02, 0.16, (-0.55 + c_ * 0.37, -0.25 + r_ * 0.4, 0.25), P['leaves'], garden)
    k.hide_until(garden, T('vegetable'), mode='pop')

    # -- 6: ESCALATE. Horde shakes tree -> bolt steel cables to neighboring trees
    tz6 = [(-0.75, 1.1), (0.75, 1.1), (-0.55, 0.75), (0.6, 0.7), (0.0, 0.85)]
    for A, (x, y) in zip(Zs, tz6):
        yaw = math.degrees(math.atan2(0.0 - x, -(1.9 - y))) + 180
        k.alternate(A, st0[6], st0[7] - 0.05, 'shake', 'claw', period=0.32, loc=(x, y), yaw=yaw)
    root = TH['root']
    tilt0, tilt1 = T('shake') - 0.05, T('tilt') + 0.3
    for ob in (root, tree):
        ob.keyframe_insert('rotation_euler', frame=k.F(tilt0))
        for j, t in enumerate([tilt0 + (tilt1 - tilt0) * u for u in (0.25, 0.5, 0.75, 1.0)]):
            ob.rotation_euler[1] = math.radians((-1) ** j * 2.5 + (6 if j == 3 and ob is root else 0))
            ob.keyframe_insert('rotation_euler', frame=k.F(t))
        ob.keyframe_insert('rotation_euler', frame=k.F(T('cables') - 0.05))
        ob.rotation_euler[1] = 0; ob.keyframe_insert('rotation_euler', frame=k.F(T('cables') + 0.3))
    k.key(hero, st0[6], 'panic_sit', loc=(0.6, 1.05), yaw=0, floor=Z + 0.07, ceiling=CABIN_CEIL, cut=True)
    k.alternate(hero, T('bolt') - 0.08, st0[7] - 0.05, 'hammer_up', 'hammer_down', period=0.36, loc=(-0.85, 1.0), yaw=90, floor=Z + 0.07, ceiling=CABIN_CEIL)
    for i, (a, b) in enumerate((((-1.5, 0.8, Z), (-4.6, 3.4, 4.6)), ((-1.5, 2.3, Z), (-4.6, 3.4, 4.0)), ((1.5, 0.8, Z), (4.8, 3.6, 4.6)), ((1.5, 2.3, Z), (4.8, 3.6, 4.0)))):
        c = k.tube(f'cable{i}', [a, b], 0.025, P['steel'])
        k.hide_until(c, T('cables') + 0.1 * i, mode='pop')

    # -- 7: CLIFF. Zombies stack on shoulders to claw at hatch
    base_z, top_z = Zs[1], Zs[2]
    k.key(base_z, st0[7], 'stand', loc=(hx, hy - 0.15), yaw=0, cut=True)
    k.idle(base_z, st0[7] + 0.25, end, 'shoulders', loc=(hx, hy - 0.15), yaw=0)
    k.key(top_z, st0[7], 'climb1', loc=(hx + 0.3, hy - 0.5, 0.6), yaw=180, ground=False, cut=True)
    k.key(top_z, T('shoulders') - 0.1, 'climb2', loc=(hx, hy - 0.2, 1.2), yaw=180, ground=False)
    k.key(top_z, T('shoulders') + 0.35, 'claw', loc=(hx, hy - 0.12, 1.55), yaw=0, ground=False)
    k.alternate(top_z, T('reach'), end, 'push_up', 'claw', period=0.45, loc=(hx, hy - 0.12, 1.55), yaw=0, ground=False)
    for A, (x, y) in zip([Zs[0], Zs[3], Zs[4]], ((-2.0, 0.4), (-0.3, 0.3), (-2.5, 1.2))):
        k.alternate(A, st0[7], end, 'claw', 'claw2', period=0.52, loc=(x, y), yaw=(90 if x < hx else -90), cut=True)
    k.key(hero, st0[7], 'kneel_low', loc=(hx + 0.6, hy + 0.2), yaw=90, floor=Z + 0.07, ceiling=CABIN_CEIL, cut=True)
    k.alternate(hero, T('hatch', 2) - 0.1, end, 'panic_sit', 'kneel_push_low', period=0.6, loc=(hx + 0.75, hy + 0.25), yaw=65, floor=Z + 0.07, ceiling=CABIN_CEIL)

    k.sfx(st0[1], 'growl', -6); k.sfx(T('pull'), 'rope'); k.sfx(T('hatch'), 'hit'); k.sfx(st0[4], 'shine')
    k.sfx(T('pulley'), 'rope', -2); k.sfx(T('shake'), 'growl', -4); k.sfx(T('shoulders'), 'growl', -3)

    # 13 distinct camera setups -> ASL ~2.6s, linear glide, 0 shake
    CAM = k.Cam(lens=28)
    C = CAM
    mid0 = 1.65
    C.shot(st0[0], mid0, (2.2, -7.2, 1.8), (0.2, 0.9, 1.1), pos2=(0.8, -5.8, 2.2), look2=(-0.6, 0.8, 1.8))
    C.shot(mid0, st0[1], (0.5, -12.2, 3.6), (0.0, 1.6, 2.3), pos2=(-0.3, -10.4, 3.3), look2=(0.0, 1.6, 2.2))

    mid1 = st0[1] + (st0[2] - st0[1]) * 0.52
    C.shot(st0[1], mid1, (-3.6, -6.6, 1.4), (-1.1, 0.8, 1.5), pos2=(-2.7, -5.6, 1.6), look2=(-1.0, 0.8, 1.8))
    C.shot(mid1, st0[2], (1.2, -5.8, 3.8), (-0.3, 0.9, 3.4), pos2=(0.5, -4.8, 3.7), look2=(-0.5, 0.9, 3.3))

    mid2 = T('hatch') - 0.12
    C.shot(st0[2], mid2, (-0.7, -5.6, 3.9), (-0.6, 1.0, 3.6), pos2=(-0.7, -4.5, 3.8), look2=(-0.6, 1.0, 3.5))
    C.shot(mid2, st0[3], (-2.4, -7.2, 2.8), (-0.6, 1.0, 2.6), pos2=(-1.6, -6.0, 2.9), look2=(-0.5, 1.0, 2.8))

    C.shot(st0[3], st0[4], (0.8, -7.8, 1.1), (0.1, 1.4, 2.0), pos2=(0.1, -6.6, 1.4), look2=(0.1, 1.4, 2.1))
    C.shot(st0[4], st0[5], (-0.4, -9.2, 2.2), (0.1, 1.5, 2.3), pos2=(0.4, -11.0, 2.8), look2=(0.1, 1.5, 2.4))

    mid5 = T('so', after=s[5][0])
    C.shot(st0[5], mid5, (0.6, -3.8, 4.0), (0.6, 1.1, 3.7), pos2=(0.6, -2.9, 3.95), look2=(0.6, 1.1, 3.7), lens=32)
    C.shot(mid5, st0[6], (2.8, -8.4, 2.4), (1.6, 1.0, 2.1), pos2=(1.9, -7.0, 2.2), look2=(1.8, 1.0, 1.8))

    mid6 = T('so', after=s[6][0])
    C.shot(st0[6], mid6, (0.0, -10.2, 2.3), (0.0, 1.6, 2.4), pos2=(0.8, -8.8, 2.1), look2=(0.0, 1.6, 2.4))
    C.shot(mid6, st0[7], (0.0, -12.4, 4.9), (0.0, 2.0, 3.0), pos2=(-0.8, -10.8, 4.4), look2=(0.0, 2.0, 3.0))

    C.shot(st0[7], end, (-3.0, -6.6, 0.7), (-1.1, 0.8, 2.2), pos2=(-2.1, -5.4, 0.95), look2=(-1.0, 0.8, 2.3))
    return end
