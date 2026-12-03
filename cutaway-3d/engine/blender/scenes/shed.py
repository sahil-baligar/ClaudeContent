"""Sample 1 - the false-floor shed (threat: enemy soldiers). Continuous cutaway world, brisk multi-angle cuts (ASL ~2.5s), word-locked upgrades."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import structures as st
from mathutils import Matrix

CAM = None
LIE = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0))).to_euler()   # head toward +x, face up
LIE_DEG = tuple(math.degrees(a) for a in LIE)


def build(k, T):
    global CAM
    P = k.palette()
    k.world_sky(rot_z=math.radians(200)); k.sun(rot=(50, 0, 30), energy=3.4)
    PIT = (-0.65, 1.35, 1.65); PZ = -1.75
    CEIL = -0.04   # underside of floorboards / trapdoor so hero never clips head or hands through wood
    k.yard(P, pits=[(PIT[0], PIT[1], -0.02, PIT[2], PZ)], exclude=[(-1.5, 1.5, 0, 2.3)])
    S = st.shed(P, pit=PIT)
    plug = k.box('pit_plug', (PIT[1] - PIT[0] + 0.03, PIT[2] + 0.02, -PZ - 0.06), ((PIT[0] + PIT[1]) / 2, PIT[2] / 2 - 0.004, (PZ - 0.08) / 2), P['soil'], bevel=0)
    mw = st.mower(P, (0.55, 0.78, 0.12))
    end = T.end + 0.45
    s = [T.sent(i) for i in range(8)]
    st0 = [0.0] + [s[i][0] - 0.04 for i in range(1, 8)] + [end]

    hero = k.human('hero', st.HERO, loc=(-3.2, 0.9, 0.0))
    sol = st.soldier(P, 'soldier', loc=(-5.2, 0.45, 0.0))
    sol2 = st.soldier(P, 'soldier2', loc=(-5.8, 3.1, 0.0))
    dog = k.quadruped('dog', st.DOG, loc=(-7.5, 1.0, 0.0), kind='dog')

    # Shovel stays invisible until the dig beat so hero never waves a shovel during the hook
    shovel = k.empty('shovel')
    k.cyl('shovel_shaft', 0.022, 0.95, (0, 0, -0.1), k.solid('handle', (0.5, 0.33, 0.18)), shovel)
    k.box('shovel_blade', (0.2, 0.03, 0.25), (0, 0, -0.64), P['steel'], shovel, bevel=0.01)
    k.attach(shovel, hero, 'hand.R', loc=(0, 0, -0.03), rot=(0, 0, 0))
    shovel.scale = (0, 0, 0); shovel.keyframe_insert('scale', frame=1)

    # -- 0: HOOK. Immediate sprint from frame 1 through swinging shed door -> dive behind mower as soldiers march in
    ts = T('shed')
    d0 = S['door'].rotation_euler[2]
    S['door'].rotation_euler[2] = d0 + math.radians(98); S['door'].keyframe_insert('rotation_euler', frame=k.F(0.0))
    S['door'].keyframe_insert('rotation_euler', frame=k.F(ts + 0.10))
    S['door'].rotation_euler[2] = d0; S['door'].keyframe_insert('rotation_euler', frame=k.F(ts + 0.38))
    k.walk_path(hero, 0.0, ts * 0.65, (-3.1, 0.9), (-1.25, 0.95), steps_per_s=3.6, amp=1.35)
    k.walk_path(hero, ts * 0.65, ts + 0.35, (-1.25, 0.95), (0.65, 1.42), steps_per_s=3.2, floor=0.12, amp=1.15)
    k.key(hero, ts + 0.65, 'crouch', loc=(0.75, 1.48), yaw=-15, floor=0.12)
    k.idle(hero, ts + 0.95, st0[1] - 0.05, 'crouch', loc=(0.75, 1.48), yaw=-15, floor=0.12)
    k.walk_path(sol, 0.0, st0[1], (-5.2, 0.45), (-2.05, 0.92), steps_per_s=2.3)
    k.walk_path(sol2, 0.0, st0[2], (-5.8, 3.1), (-2.1, 2.5), steps_per_s=2.1)
    k.sfx(ts + 0.35, 'thud')

    # -- 1: BREAK. Soldier kicks door wide open, marches inside and bends to spot your boots
    tk = T('kicks')
    ts_spot = T('spots')
    k.walk_path(sol, st0[1], tk - 0.22, (-2.05, 0.92), (-1.92, 0.95), steps_per_s=2.2)
    k.key(sol, tk - 0.04, 'kick', loc=(-1.90, 0.95), yaw=90)
    k.key(sol, tk + 0.30, 'stand', loc=(-1.82, 0.95), yaw=90)
    S['door'].keyframe_insert('rotation_euler', frame=k.F(tk - 0.02))
    S['door'].rotation_euler[2] = math.radians(106); S['door'].keyframe_insert('rotation_euler', frame=k.F(tk + 0.12))
    S['door'].rotation_euler[2] = math.radians(92); S['door'].keyframe_insert('rotation_euler', frame=k.F(tk + 0.32))
    k.walk_path(sol, tk + 0.34, ts_spot - 0.08, (-1.82, 0.95), (-0.85, 0.98), steps_per_s=2.4, floor=0.12)
    k.key(sol, ts_spot + 0.22, 'bend_peek', loc=(-0.78, 0.98), yaw=90, floor=0.12)
    k.idle(sol, ts_spot + 0.50, st0[2] - 0.05, 'bend_peek', loc=(-0.78, 0.98), yaw=90, floor=0.12)
    k.idle(hero, st0[1], T('boots') - 0.15, 'crouch', loc=(0.75, 1.48), yaw=-20, floor=0.12)
    k.key(hero, T('boots') + 0.05, 'panic_sit', loc=(0.78, 1.48), yaw=-30, floor=0.12)
    k.idle(hero, T('boots') + 0.38, st0[2] - 0.05, 'crouch', loc=(0.78, 1.48), yaw=-35, floor=0.12)

    # -- 2: FIX. Dig pit downward smoothly as soil plug lowers, then slide pine trapdoor flush overhead
    k.key(sol, st0[2], 'stand', loc=(-4.2, 2.8), yaw=180, cut=True)
    k.key(sol2, st0[2], 'stand', loc=(-5.0, 3.5), yaw=180, cut=True)
    k.vanish(S['panel'], st0[2] + 0.05)
    k.vanish(mw, st0[2])
    shovel.keyframe_insert('scale', frame=k.F(st0[2]) - 1)
    shovel.scale = (1, 1, 1); shovel.keyframe_insert('scale', frame=k.F(st0[2]))

    t_dig_end = T('slide') - 0.18
    # Soil plug lowers progressively as hero digs down into the pit (never buried inside dirt!)
    plug.keyframe_insert('location', frame=k.F(st0[2]))
    plug.location.z = PZ * 1.45; plug.keyframe_insert('location', frame=k.F(T('floorboards')))
    k.vanish(plug, T('floorboards') + 0.05)

    n_dig = 5
    for di in range(n_dig + 1):
        u_d = di / n_dig
        td = st0[2] + (t_dig_end - st0[2]) * u_d
        cur_fl = 0.08 * (1.0 - min(1.0, u_d * 1.35)) + PZ * min(1.0, u_d * 1.35)
        k.key(hero, td, 'dig_up' if di % 2 == 0 else 'dig_down', loc=(0.32, 0.85), yaw=-18, floor=cur_fl, cut=(di == 0))

    k.vanish(shovel, t_dig_end + 0.02)
    k.key(hero, T('trapdoor') - 0.22, 'kneel_push_low', loc=(0.30, 0.85), yaw=0, floor=PZ, ceiling=CEIL)
    trap = k.box('trapdoor', (PIT[1] - PIT[0], PIT[2], 0.12), ((PIT[0] + PIT[1]) / 2, PIT[2] / 2, 0.06), P['pine_floor'])
    k.hide_until(trap, T('trapdoor'), mode='slide', drop=1.8, dur=0.32)
    k.key(hero, T('trapdoor') + 0.35, 'sit', loc=(0.22, 0.85), yaw=0, floor=PZ, ceiling=CEIL)

    # -- 3 & 4: PROOF + NAME. Heavy boots stomp right over trapdoor while hero lies 2 ft below; soldier marches out
    k.key(hero, st0[3], 'lie', loc=(-0.42, 0.82, PZ + 0.17), rot=LIE_DEG, cut=True)
    k.idle(hero, st0[3] + 0.35, st0[5] - 0.06, 'lie', loc=(-0.42, 0.82, PZ + 0.17), rot=LIE_DEG)
    k.walk_path(sol, st0[3], T('head'), (-1.35, 0.88), (0.85, 0.82), steps_per_s=2.7, floor=0.12, amp=1.2, cut=True)
    k.alternate(sol, T('head'), T('below') - 0.15, 'kick', 'stand', period=0.46, loc=(0.85, 0.82), yaw=-90, floor=0.12)
    k.walk_path(sol, T('below'), st0[4], (0.85, 0.82), (-0.15, 1.15), steps_per_s=2.2, floor=0.12)
    k.walk_path(sol, st0[4], st0[5], (-0.15, 1.15), (-2.6, 0.95), steps_per_s=2.4, floor=0.12)

    # -- 5: NEED. Out of air -> push green garden hose up through floor corner & drop terracotta flower pot over tip
    t_air = T('air')
    t_push = T('push')
    t_hose = T('hose')
    t_pot = T('pot')
    k.key(hero, st0[5], 'sit', loc=(0.05, 0.85), yaw=0, floor=PZ, ceiling=CEIL, cut=True)
    k.alternate(hero, st0[5] + 0.22, t_push - 0.12, 'panic_sit', 'hug_knees', period=0.62, loc=(0.05, 0.85), yaw=0, floor=PZ, ceiling=CEIL)
    k.key(hero, t_push + 0.08, 'kneel_low', loc=(0.52, 0.92), yaw=-45, floor=PZ, ceiling=CEIL)
    k.key(hero, t_hose + 0.08, 'kneel_push_low', loc=(0.58, 0.95), yaw=-35, floor=PZ, ceiling=CEIL)
    k.key(hero, t_pot - 0.05, 'kneel_low', loc=(0.48, 0.92), yaw=-20, floor=PZ, ceiling=CEIL)
    # Clean physical hose path: from pit wall up through back-right corner plank directly into flower pot
    hose = k.tube('hose', [(0.82, 1.15, PZ + 0.82), (1.12, 1.55, PZ + 0.86), (1.12, 1.85, -0.02), (1.12, 1.85, 0.28)], 0.036, P['hose'])
    k.hide_until(hose, t_hose, mode='pop')
    pot = k.empty('pot', (1.12, 1.85, 0.12))
    k.cyl('pot_body', 0.20, 0.32, (0, 0, 0.16), P['terracotta'], pot, r2=0.25)
    for i in range(6):
        a = i * 1.05
        k.sphere(f'pot_leaf{i}', 0.09, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.40 + 0.05 * (i % 2)), P['leaves'], pot, scale=(1, 0.6, 1.4))
    k.sphere('pot_flower', 0.06, (0, 0, 0.50), P['red'], pot)
    k.hide_until(pot, t_pot, mode='drop', drop=1.2)
    k.idle(hero, t_pot + 0.32, st0[6] - 0.05, 'sit', loc=(0.30, 0.85), yaw=0, floor=PZ, ceiling=CEIL)

    # -- 6: ESCALATE. Soldiers bring sniffing dog onto shed planks -> scatter hot pepper flakes -> dog barks & backs off
    k.walk_path(sol, st0[6], st0[6] + 1.2, (-2.8, 0.65), (-1.85, 0.68), steps_per_s=2.0, cut=True)
    k.idle(sol, st0[6] + 1.25, st0[7] - 0.05, 'stand', loc=(-1.85, 0.68), yaw=85)
    k.idle(hero, st0[6], st0[7] - 0.05, 'sit', loc=(0.30, 0.85), yaw=0, floor=PZ, ceiling=CEIL)

    t_snf = T('sniffs')
    t_pep = T('pepper')
    t_flk = T('flakes')
    k.walk_path(dog, st0[6], t_snf, (-2.9, 0.95), (-0.35, 0.95), yaw=0, steps_per_s=2.8, floor=0.12, cut=True)
    k.alternate(dog, t_snf + 0.05, t_pep + 0.15, 'sniff', 'stand', period=0.45, loc=(-0.25, 0.95), yaw=0, floor=0.12)
    rnd = random.Random(4)
    for i in range(46):
        fl = k.box(f'pepper{i}', (0.036, 0.036, 0.016), (rnd.uniform(-1.15, 1.15), rnd.uniform(0.18, 1.95), 0.13), P['pepper'], rot=(0, 0, rnd.uniform(0, 90)), bevel=0)
        k.hide_until(fl, t_pep + rnd.uniform(0, 0.48), mode='drop', drop=0.55, dur=0.15)
    # Dog recoils backward smoothly while barking at the pepper flakes
    k.walk_path(dog, t_flk, st0[7] - 0.05, (-0.25, 0.95), (-1.15, 0.95), yaw=0, steps_per_s=2.6, floor=0.12, amp=1.1)

    # -- 7: CLIFF. Heavy truck reverses aggressively right up onto the shed
    tr, wheels = st.truck(P, (7.4, 1.1, 0.0))
    k.move(tr, st0[7] - 0.05, st0[7], loc=(7.4, 1.1, 0.0), rot=(0, 0, 0))
    t_up = T('right', after=st0[7])
    k.move(tr, st0[7], t_up, loc=(2.82, 1.1, 0.0), rot=(0, 0, 0))
    k.move(tr, t_up, end, loc=(2.55, 1.1, 0.18), rot=(0, 7, 0))
    for w_ob in wheels:
        k.move(w_ob, st0[7], end, rot=(90, 520, 0), start_rot=(90, 0, 0))
    k.key(dog, st0[7], 'stand', loc=(-4.5, 2.8), yaw=0, cut=True)
    k.walk_path(sol, st0[7], end, (4.4, -0.35), (3.4, -0.35), yaw=-90, steps_per_s=2.2, cut=True)
    k.key(hero, st0[7], 'sit', loc=(0.30, 0.85), yaw=0, floor=PZ, ceiling=CEIL, cut=True)
    k.alternate(hero, st0[7] + 0.18, end, 'kneel_push_low', 'panic_sit', period=0.65, loc=(0.30, 0.85), yaw=0, floor=PZ, ceiling=CEIL)

    k.sfx(tk, 'hit'); k.sfx(st0[4], 'shine')
    t = T('head')
    while t < T('below') - 0.2:
        k.sfx(t, 'thud', -4); t += 0.46
    t = st0[2]
    while t < t_dig_end:
        k.sfx(t + 0.22, 'tap', 2); t += 0.48
    k.sfx(st0[7], 'whoosh'); k.sfx(T('truck'), 'thud', 2)

    # 14 distinct camera setups (wide cutaway <-> tight interior <-> 3/4 action <-> high plank angle) -> ASL ~2.5s, 0 shake
    CAM = k.Cam(lens=30)
    C = CAM
    mid0 = ts + 0.22
    C.shot(st0[0], mid0, (-3.4, -4.4, 1.35), (-1.4, 0.95, 0.65), pos2=(-1.8, -3.9, 1.20), look2=(0.2, 1.2, 0.55))
    C.shot(mid0, st0[1], (-1.1, -8.8, 2.9), (-0.8, 1.2, 0.55), pos2=(-0.2, -7.4, 2.5), look2=(-0.2, 1.2, 0.45))

    mid1 = ts_spot - 0.10
    C.shot(st0[1], mid1, (-3.8, -5.2, 2.1), (-1.4, 0.95, 0.85), pos2=(-2.9, -4.4, 1.85), look2=(-1.1, 0.95, 0.75))
    C.shot(mid1, st0[2], (1.2, -4.6, 1.45), (0.0, 1.15, 0.55), pos2=(0.6, -3.8, 1.25), look2=(0.2, 1.20, 0.45))

    mid2 = T('slide') - 0.12
    C.shot(st0[2], mid2, (0.35, -5.6, 0.45), (0.32, 0.85, -0.65), pos2=(0.35, -4.5, 0.25), look2=(0.32, 0.85, -0.85))
    C.shot(mid2, st0[3], (1.8, -5.2, 1.55), (0.35, 0.85, -0.25), pos2=(1.2, -4.3, 1.25), look2=(0.30, 0.85, -0.35))

    C.shot(st0[3], st0[4], (0.85, -5.5, 0.85), (0.15, 0.90, -0.45), pos2=(-0.15, -4.6, 0.65), look2=(-0.05, 0.90, -0.50))
    C.shot(st0[4], st0[5], (-0.2, -6.8, 1.55), (0.0, 1.05, -0.15), pos2=(0.4, -8.2, 2.25), look2=(0.0, 1.10, 0.15))

    mid5a = t_push - 0.08
    mid5b = T('hide') - 0.08
    C.shot(st0[5], mid5a, (0.05, -2.9, -0.82), (0.05, 0.85, -1.15), pos2=(0.05, -2.15, -0.88), look2=(0.05, 0.85, -1.12), lens=32)
    C.shot(mid5a, mid5b, (1.65, -4.8, 0.35), (0.65, 1.15, -0.55), pos2=(1.25, -3.9, 0.20), look2=(0.75, 1.25, -0.45))
    C.shot(mid5b, st0[6], (2.1, -4.4, 1.35), (1.05, 1.65, 0.25), pos2=(1.55, -3.5, 1.10), look2=(1.10, 1.75, 0.28))

    mid6 = T('so', after=s[6][0])
    C.shot(st0[6], mid6, (-2.4, -5.8, 1.85), (-0.55, 0.95, 0.15), pos2=(-1.5, -4.8, 1.55), look2=(-0.20, 0.95, 0.05))
    C.shot(mid6, st0[7], (0.25, -4.5, 2.85), (-0.15, 1.05, 0.05), pos2=(-0.15, -3.6, 2.35), look2=(-0.35, 1.05, 0.10))

    C.shot(st0[7], end, (3.6, -10.8, 3.2), (1.6, 1.0, 0.75), pos2=(2.4, -8.8, 2.6), look2=(1.2, 1.0, 0.65))
    return end
