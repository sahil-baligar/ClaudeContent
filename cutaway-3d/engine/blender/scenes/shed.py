"""Sample 1 - the false-floor shed (threat: enemy soldiers). One continuous world, a hard cut per sentence, every part lands on its word."""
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
    PIT = (-0.6, 1.3, 1.6); PZ = -1.6
    k.yard(P, pits=[(PIT[0], PIT[1], -0.02, PIT[2], PZ)], exclude=[(-1.5, 1.5, 0, 2.3)])
    S = st.shed(P, pit=PIT)
    plug = k.box('pit_plug', (PIT[1] - PIT[0] + 0.03, PIT[2] + 0.02, -PZ - 0.06), ((PIT[0] + PIT[1]) / 2, PIT[2] / 2 - 0.004, (PZ - 0.08) / 2), P['soil'], bevel=0)
    mw = st.mower(P, (0.5, 0.75, 0.12))
    end = T.end + 1.4
    s = [T.sent(i) for i in range(8)]
    st0 = [0.0] + [s[i][0] - 0.05 for i in range(1, 8)] + [end]   # shot boundaries

    hero = k.human('hero', st.HERO, loc=(-0.9, 0.9, 0.12))
    sol = st.soldier(P, 'soldier', loc=(-2.6, 0.5, 0))
    sol2 = st.soldier(P, 'soldier2', loc=(-3.0, 3.2, 0))
    dog = k.quadruped('dog', st.DOG, loc=(-6, 1.0, 0), kind='dog')
    shovel = k.empty('shovel')
    k.cyl('shovel_shaft', 0.022, 1.0, (0, 0, -0.1), k.solid('handle', (0.5, 0.33, 0.18)), shovel)
    k.box('shovel_blade', (0.2, 0.03, 0.26), (0, 0, -0.68), P['steel'], shovel, bevel=0.01)
    k.attach(shovel, hero, 'hand.R', loc=(0, 0, -0.03), rot=(0, 0, 0))
    shovel.scale = (1, 1, 1)

    # -- 0: hook. you sprint into the shed and crouch behind the mower; soldiers march in from the left
    k.key(hero, 0.0, 'crawl', loc=(-0.9, 0.9), yaw=-100, floor=0.12)
    k.key(hero, 0.5, 'crawl', loc=(-0.5, 1.0), yaw=-95, floor=0.12, add={'uarm.R': (30, 0, 0), 'thigh.L': (20, 0, 0)})
    k.key(hero, 1.0, 'crawl', loc=(-0.1, 1.2), yaw=-90, floor=0.12)
    k.key(hero, T('shed') + 0.4, 'crawl', loc=(0.5, 1.4), yaw=-80, floor=0.12, add={'uarm.L': (30, 0, 0)})
    k.key(hero, T('shed') + 0.75, 'crouch', loc=(0.75, 1.5), yaw=0, floor=0.12)
    k.idle(hero, T('shed') + 1.2, st0[2] - 0.1, 'crouch', loc=(0.75, 1.5), yaw=0, floor=0.12)
    k.walk_path(sol, 0.0, st0[1], (-2.6, 0.45), (-2.05, 0.9), steps_per_s=1.6)
    k.walk_path(sol2, 0.0, st0[2], (-3.0, 3.2), (-2.0, 2.6), steps_per_s=1.6)
    # -- 1: the kick. door flies open, he bends to peek at your boots
    tk = T('kicks')
    k.walk_path(sol, st0[1], tk - 0.25, (-2.05, 0.9), (-1.95, 0.95), steps_per_s=2.0)
    k.key(sol, tk - 0.05, 'kick', loc=(-1.95, 0.95), yaw=90)
    k.key(sol, tk + 0.35, 'stand', loc=(-1.9, 0.95), yaw=90)
    S['door'].keyframe_insert('rotation_euler', frame=k.F(tk))
    S['door'].rotation_euler[2] = math.radians(105); S['door'].keyframe_insert('rotation_euler', frame=k.F(tk + 0.12))
    S['door'].rotation_euler[2] = math.radians(92); S['door'].keyframe_insert('rotation_euler', frame=k.F(tk + 0.3))
    k.walk_path(sol, tk + 0.4, T('spots') - 0.1, (-1.9, 0.95), (-1.05, 0.95), steps_per_s=2.0, floor=0.12)
    k.key(sol, T('spots') + 0.2, 'bend_peek', loc=(-1.0, 0.95), yaw=90, floor=0.12)
    k.idle(sol, T('spots') + 0.6, st0[2] - 0.1, 'bend_peek', loc=(-1.0, 0.95), yaw=90, floor=0.12)
    k.key(hero, T('boots'), 'panic', loc=(0.75, 1.5), yaw=0, floor=0.12)
    k.key(hero, T('boots') + 0.4, 'crouch', loc=(0.75, 1.5), yaw=-30, floor=0.12)
    # -- 2: so you dig a pit, trapdoor slides over
    k.key(sol, st0[2], 'stand', loc=(-3.6, 2.6), yaw=180)        # soldiers off searching the far yard
    k.key(sol2, st0[2], 'stand', loc=(-4.6, 3.4), yaw=180)
    k.vanish(S['panel'], T('dig'))
    k.vanish(plug, T('pit'))
    k.vanish(mw, st0[2])
    k.key(hero, st0[2], 'dig_up', loc=(0.4, 0.9), yaw=-20, floor=0.12)
    k.alternate(hero, T('dig'), T('trapdoor') - 0.5, 'dig_up', 'dig_down', period=0.55, loc=(0.4, 0.8), yaw=-20, floor=PZ)
    k.vanish(shovel, T('trapdoor') - 0.3)
    k.key(hero, T('trapdoor') - 0.25, 'push_up', loc=(0.4, 0.8), yaw=0, floor=PZ)
    trap = k.box('trapdoor', (PIT[1] - PIT[0], PIT[2], 0.12), ((PIT[0] + PIT[1]) / 2, PIT[2] / 2, 0.06), P['pine_floor'])
    k.hide_until(trap, T('trapdoor'), mode='slide', drop=1.6, dur=0.35)
    k.key(hero, T('trapdoor') + 0.45, 'sit', loc=(0.2, 0.8), yaw=0, floor=PZ)
    # -- 3: boots stomp over your head while you lie below
    k.key(hero, st0[3], LIE_DEG and 'lie', loc=(-0.45, 0.8, PZ + 0.17), rot=LIE_DEG)
    k.idle(hero, st0[3] + 0.4, st0[5] - 0.1, 'lie', loc=(-0.45, 0.8, PZ + 0.17), rot=LIE_DEG)
    k.walk_path(sol, st0[3], T('head'), (-1.2, 0.85), (0.9, 0.8), steps_per_s=2.6, floor=0.12, amp=1.2)
    k.alternate(sol, T('head'), T('below') - 0.2, 'kick', 'stand', period=0.5, loc=(0.9, 0.8), yaw=-90, floor=0.12)
    k.walk_path(sol, T('below'), st0[5], (0.9, 0.8), (-0.2, 1.3), steps_per_s=2.0, floor=0.12)
    # -- 4: title line. soldier gives up and wanders out
    k.walk_path(sol, st0[4], st0[5], (-0.2, 1.3), (-2.4, 1.0), steps_per_s=2.0, floor=0.12)
    # -- 5: out of air -> hose up through the floor into a flower pot
    k.key(hero, st0[5], 'hug_knees', loc=(0.0, 0.8), yaw=0, floor=PZ)
    k.key(hero, T('air') - 0.1, 'panic_sit', loc=(0.0, 0.8), yaw=0, floor=PZ)
    k.key(hero, T('air') + 0.6, 'hug_knees', loc=(0.0, 0.8), yaw=0, floor=PZ, add={'neck': (25, 0, 0)})
    k.key(hero, T('push') + 0.1, 'kneel', loc=(0.5, 0.9), yaw=-60, floor=PZ)
    k.key(hero, T('hose') + 0.1, 'kneel_push', loc=(0.6, 0.9), yaw=-40, floor=PZ)
    k.key(hero, T('pot'), 'kneel', loc=(0.5, 0.9), yaw=-20, floor=PZ, add={'neck': (35, 0, 0)})
    hose = k.tube('hose', [(0.75, 1.0, PZ + 0.9), (1.05, 1.3, PZ + 0.85), (1.05, 1.85, PZ + 0.8), (1.05, 1.85, 0.25)], 0.035, P['hose'])
    k.hide_until(hose, T('hose'), mode='pop')
    pot = k.empty('pot', (1.05, 1.85, 0.12))
    k.cyl('pot_body', 0.2, 0.32, (0, 0, 0.16), P['terracotta'], pot, r2=0.25)
    for i in range(6):
        a = i * 1.05
        k.sphere(f'pot_leaf{i}', 0.09, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.4 + 0.05 * (i % 2)), P['leaves'], pot, scale=(1, 0.6, 1.4))
    k.sphere('pot_flower', 0.06, (0, 0, 0.5), P['red'], pot)
    k.hide_until(pot, T('pot'), mode='drop', drop=1.2)
    k.idle(hero, T('pot') + 0.5, st0[7] - 0.1, 'sit', loc=(0.3, 0.85), yaw=0, floor=PZ)
    # -- 6: the dog sniffs the planks -> pepper flakes
    k.key(sol, st0[6], 'stand', loc=(-2.0, 0.6), yaw=90)
    k.idle(sol, st0[6] + 0.3, st0[7], 'stand', loc=(-2.0, 0.6), yaw=90)
    k.walk_path(dog, st0[6], T('sniffs'), (-3.4, 0.95), (-0.9, 0.95), steps_per_s=3.0)
    k.alternate(dog, T('sniffs'), T('pepper') + 0.2, 'sniff', 'stand', period=0.5, loc=(-0.2, 0.95), yaw=0, floor=0.12)
    rnd = random.Random(4)
    for i in range(46):
        fl = k.box(f'pepper{i}', (0.035, 0.035, 0.015), (rnd.uniform(-1.2, 1.2), rnd.uniform(0.15, 2.0), 0.13), P['pepper'], rot=(0, 0, rnd.uniform(0, 90)), bevel=0)
        k.hide_until(fl, T('pepper') + rnd.uniform(0, 0.55), mode='drop', drop=0.5, dur=0.15)
    k.alternate(dog, T('flakes'), st0[7], 'bark', 'stand', period=0.3, loc=(-0.6, 0.95), yaw=180, floor=0.12)
    # -- 7: cliffhanger. a truck reverses onto the shed
    tr, wheels = st.truck(P, (7.5, 1.1, 0))
    k.move(tr, st0[7] - 0.1, st0[7], loc=(7.5, 1.1, 0.0), rot=(0, 0, 0))
    k.move(tr, st0[7], T('right', after=st0[7]), loc=(2.85, 1.1, 0.0), rot=(0, 0, 0))
    k.move(tr, T('right', after=st0[7]), end - 0.3, loc=(2.95, 1.1, 0.2), rot=(0, 8, 0))
    k.key(dog, st0[7], 'stand', loc=(-4, 3), yaw=0)
    k.key(sol, st0[7], 'stand', loc=(4.2, -0.3), yaw=-90)
    k.alternate(sol, st0[7] + 0.3, end, 'panic', 'stand', period=0.9, loc=(4.2, -0.3), yaw=-60)
    k.key(hero, st0[7], 'sit', loc=(0.3, 0.85), yaw=0, floor=PZ)
    k.key(hero, T('truck') + 0.2, 'kneel_push', loc=(0.3, 0.85), yaw=0, floor=PZ)
    k.alternate(hero, T('truck') + 0.5, end, 'kneel_push', 'panic_sit', period=0.8, loc=(0.3, 0.85), yaw=0, floor=PZ)

    # -- camera: one setup per sentence, slow drift inside each
    # sound cues beyond the automatic part-landing pops
    k.sfx(tk, 'hit'); k.sfx(st0[4], 'shine')
    t = T('head')
    while t < T('below') - 0.2:
        k.sfx(t, 'thud', -4); t += 0.5
    t = T('dig')
    while t < T('trapdoor') - 0.5:
        k.sfx(t + 0.27, 'tap', 2); t += 0.55
    k.sfx(st0[7], 'whoosh'); k.sfx(T('truck'), 'thud', 2)

    CAM = k.Cam(lens=30)
    C = CAM
    C.shot(st0[0], st0[1], (-0.6, -9.0, 3.0), (-0.5, 1.2, 0.5), pos2=(-0.4, -8.0, 2.8), look2=(-0.3, 1.2, 0.5))
    C.shot(st0[1], st0[2], (-3.6, -5.6, 2.2), (-0.7, 1.0, 0.7), pos2=(-3.3, -5.0, 2.0))
    C.shot(st0[2], st0[3], (0.35, -5.9, 0.6), (0.35, 0.8, -0.55), pos2=(0.35, -5.3, 0.5))
    C.shot(st0[3], st0[5], (1.0, -5.8, 1.0), (0.2, 1.0, -0.35), pos2=(0.6, -7.8, 2.1), look2=(0.1, 1.1, 0.1))
    mid5 = T('so', after=s[5][0]) if True else st0[6]
    C.shot(st0[5], mid5, (0.1, -3.0, -0.7), (0.1, 0.8, -1.05), pos2=(0.1, -2.7, -0.75), lens=32)
    C.shot(mid5, st0[6], (1.9, -5.0, 0.8), (0.7, 1.2, -0.4), pos2=(1.6, -4.6, 0.7))
    mid6 = T('so', after=s[6][0])
    C.shot(st0[6], mid6, (-2.2, -6.0, 2.0), (-0.6, 1.0, 0.3), pos2=(-1.8, -5.6, 1.9))
    C.shot(mid6, st0[7], (0.2, -4.4, 3.4), (0.0, 1.1, 0.0), pos2=(0.1, -4.1, 3.2))
    C.shot(st0[7], end, (3.4, -11.0, 3.4), (1.8, 1.0, 0.9), pos2=(3.1, -9.6, 3.1), shake=0.035)
    return end
