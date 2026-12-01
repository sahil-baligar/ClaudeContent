"""Sample 2 - the haystack bunker (threat: a hungry bear)."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import structures as st

CAM = None


def build(k, T):
    global CAM
    P = k.palette()
    k.world_sky(rot_z=math.radians(120)); k.sun(rot=(48, 0, -35), energy=3.4)
    k.yard(P, fence=True, exclude=[(-2.2, 2.2, 0, 3.8)])
    end = T.end + 1.4
    s = [T.sent(i) for i in range(8)]
    st0 = [0.0] + [s[i][0] - 0.05 for i in range(1, 8)] + [end]
    C0 = (0.0, 1.7)
    stack = k.empty('stack')
    hay = st.haystack(P, c=C0, r=2.05, h=2.5); hay.parent = stack
    # loose hay floor inside + a few tufts on the ground
    k.cyl('hay_floor', 1.6, 0.12, (C0[0], C0[1], 0.06), P['hay'], stack, seg=28)
    rnd = random.Random(2)
    hero = k.human('hero', st.HERO, loc=(-3.5, 0.9, 0))
    bear = k.quadruped('bear', st.BEAR, loc=(6.0, 2.6, 0), yaw=180, kind='bear')
    farmer = k.human('farmer', st.FARMER, loc=(-6, 1.0, 0), hat='straw')
    lamp = st.lantern(P); k.attach(lamp, farmer, 'hand.R', loc=(0, 0, -0.08))

    # 0: hook - you sprint into the haystack; the bear lumbers in
    k.walk_path(hero, 0.0, T('haystack') + 0.3, (-3.5, 0.9), (-0.2, 1.3), steps_per_s=3.2, amp=1.3)
    k.key(hero, T('haystack') + 0.6, 'crawl', loc=(0.0, 1.35), yaw=-20, floor=0.12)
    k.key(hero, T('bear') - 0.2, 'hug_knees', loc=(0.0, 1.45), yaw=0, floor=0.12)
    k.idle(hero, T('bear'), st0[1], 'hug_knees', loc=(0.0, 1.45), yaw=0, floor=0.12)
    k.walk_path(bear, 0.0, st0[1], (6.0, 2.6), (3.4, 1.6), steps_per_s=1.6)
    # 1: he smells you, rips the hay apart
    k.alternate(bear, st0[1], T('rips') - 0.1, 'sniff', 'stand', period=0.6, loc=(2.9, 1.5), yaw=180)
    k.alternate(bear, T('rips'), st0[2], 'swipe', 'rear', period=0.45, loc=(2.75, 1.5), yaw=180)
    k.key(hero, T('rips'), 'panic_sit', loc=(0.0, 1.45), yaw=20, floor=0.12)
    k.idle(hero, T('rips') + 0.3, st0[2] - 0.1, 'panic_sit', loc=(0.0, 1.45), yaw=20, floor=0.12)
    for i in range(14):   # hay clumps fly off the right side
        cl = k.sphere(f'clump{i}', rnd.uniform(0.12, 0.22), (1.9, 1.4 + rnd.uniform(-0.4, 0.6), rnd.uniform(0.4, 1.6)), P['hay'], scale=(1.3, 1, 0.7))
        t0 = T('apart') + rnd.uniform(-0.3, 0.4)
        k.hide_until(cl, t0, mode='pop')
        k.move(cl, t0, t0 + 0.8, loc=(cl.location.x + rnd.uniform(0.8, 2.2), cl.location.y + rnd.uniform(-1.0, -0.2), 0.08), rot=(rnd.uniform(0, 180), 0, rnd.uniform(0, 180)))
    # 2: so you build an oak crate and pile the hay back over it
    k.key(bear, st0[2], 'stand', loc=(4.4, 3.2), yaw=200)
    box = st.crate(P, (0.0, 1.55), size=(1.7, 1.4, 1.5))
    k.hide_until(box, T('crate'), mode='drop', drop=2.6, dur=0.3)
    k.key(hero, st0[2], 'kneel', loc=(0.0, 1.45), yaw=0, floor=0.12)
    k.alternate(hero, T('build') - 0.1, T('crate') - 0.3, 'hammer_up', 'hammer_down', period=0.4, loc=(0.0, 1.45), yaw=0, floor=0.12)
    k.key(hero, T('crate') + 0.2, 'hug_knees', loc=(0.0, 1.55), yaw=0, floor=0.2)
    hay.scale = (1, 1, 1)
    hay.keyframe_insert('scale', frame=k.F(T('pile') - 0.05))
    hay.scale = (1.06, 1.06, 1.12); hay.keyframe_insert('scale', frame=k.F(T('pile') + 0.25))
    hay.scale = (1, 1, 1); hay.keyframe_insert('scale', frame=k.F(T('pile') + 0.5))
    # 3: his claws scrape the wood while you sit inside the box
    k.alternate(bear, st0[3], st0[4], 'swipe', 'rear', period=0.5, loc=(2.6, 1.5), yaw=180)
    k.idle(hero, st0[3], st0[5], 'hug_knees', loc=(0.0, 1.55), yaw=0, floor=0.2)
    # 4: title line
    k.key(bear, st0[4], 'sit', loc=(3.2, 1.9), yaw=200)
    k.idle(bear, st0[4] + 0.4, st0[5], 'sit', loc=(3.2, 1.9), yaw=200)
    # 5: pitch black and boiling hot -> copper pipe out the top
    k.key(hero, st0[5], 'hug_knees', loc=(0.0, 1.55), yaw=0, floor=0.2)
    k.key(hero, T('hot') - 0.1, 'panic_sit', loc=(0.0, 1.55), yaw=0, floor=0.2)
    k.key(hero, T('push'), 'kneel', loc=(0.1, 1.55), yaw=0, floor=0.2)
    k.key(hero, T('pipe') + 0.1, 'kneel', loc=(0.15, 1.55), yaw=0, floor=0.2, add={'uarm.R': (-120, 0, 0), 'neck': (25, 0, 0)})
    pipe = k.tube('pipe', [(0.3, 1.6, 1.35), (0.3, 1.6, 2.2), (0.3, 1.6, 2.9), (0.55, 1.6, 3.05)], 0.05, P['copper'])
    k.hide_until(pipe, T('pipe'), mode='pop')
    k.key(hero, T('cool'), 'sit', loc=(0.0, 1.5), yaw=0, floor=0.2, add={'neck': (20, 0, 0)})
    k.idle(hero, T('cool') + 0.4, st0[6], 'sit', loc=(0.0, 1.5), yaw=0, floor=0.2)
    # 6: he shoves the whole stack -> four steel stakes
    sh0, sh1 = T('shoving') - 0.1, T('field') + 0.5
    k.alternate(bear, sh0, T('stakes') - 0.2, 'push', 'push', period=0.5, loc=(2.35, 1.5), yaw=180)
    for ob in (stack, box):
        ob.keyframe_insert('location', frame=k.F(sh0))
        ob.location.x -= 0.35; ob.keyframe_insert('location', frame=k.F(sh1))
    pipe.keyframe_insert('location', frame=k.F(sh0)); pipe.location.x -= 0.35; pipe.keyframe_insert('location', frame=k.F(sh1))
    k.key(hero, sh0, 'panic_sit', loc=(0.0, 1.5), yaw=0, floor=0.2)
    k.key(hero, sh1, 'kneel', loc=(-0.35, 1.5), yaw=0, floor=0.2)
    k.alternate(hero, T('hammer') - 0.1, st0[7] - 0.1, 'hammer_up', 'hammer_down', period=0.36, loc=(-0.35, 1.5), yaw=0, floor=0.2)
    for i, (x, y) in enumerate(((-1.6, 0.03), (1.25, 0.03), (-2.2, 3.1), (1.5, 3.1))):
        stake = k.empty(f'stake{i}', (x, y, 0.0))
        k.cyl(f'stake{i}_rod', 0.05, 1.9, (0, 0, -0.75), P['steel'], stake, seg=10)
        k.cyl(f'stake{i}_tip', 0.002, 0.25, (0, 0, -1.82), P['steel'], stake, seg=10, r2=0.05)
        k.cyl(f'stake{i}_head', 0.09, 0.06, (0, 0, 0.22), P['dark_steel'], stake)
        k.hide_until(stake, T('stakes') + i * 0.12, mode='drop', drop=1.8, dur=0.2)
        rope = k.tube(f'stake{i}_rope', [(x, y, 0.2), ((x + -0.35) / 2, (y + 1.7) / 2, 2.2), (-0.35, 1.7, 2.6)], 0.022, P['rope'])
        k.hide_until(rope, T('deep') + i * 0.08, mode='pop')
    # 7: cliffhanger - the farmer trips with a burning lantern beside the dry hay
    k.key(bear, st0[7], 'stand', loc=(5.5, 3.6), yaw=20)
    k.walk_path(bear, st0[7] + 0.1, end, (5.5, 3.6), (9, 6), steps_per_s=2.4)
    k.key(farmer, st0[7] - 0.05, 'stand', loc=(-5.0, 0.7), yaw=90)
    k.walk_path(farmer, st0[7], T('trips') - 0.1, (-5.0, 0.7), (-2.75, 0.75), steps_per_s=2.0)
    k.key(farmer, T('trips') + 0.15, 'trip', loc=(-2.6, 0.75), yaw=90)
    k.key(farmer, T('trips') + 0.5, 'crawl', loc=(-2.4, 0.75), yaw=90)
    k.idle(farmer, T('trips') + 0.8, end, 'crawl', loc=(-2.4, 0.75), yaw=90)
    fire = st.flame(P, 'fire', (-1.7, 0.35, 0.05), s=0.2)
    tf = T.after('trips', 'dry') - 0.15
    k.hide_until(fire, tf, mode='pop')
    fire.scale = (1.8, 1.8, 2.2); fire.keyframe_insert('scale', frame=k.F(end) - 2)
    k.sfx(tf, 'whoosh', 2)
    k.key(hero, st0[7], 'sit', loc=(-0.35, 1.5), yaw=0, floor=0.2)
    k.key(hero, T.after('trips', 'hay') + 0.2, 'panic_sit', loc=(-0.35, 1.5), yaw=0, floor=0.2)

    k.sfx(T('rips'), 'growl'); k.sfx(st0[3], 'growl', -4); k.sfx(st0[4], 'shine'); k.sfx(T('shoving'), 'growl', -2)
    t = T('build')
    while t < T('crate') - 0.3:
        k.sfx(t + 0.2, 'tap', 2); t += 0.4
    t = T('hammer')
    while t < st0[7] - 0.1:
        k.sfx(t + 0.18, 'tap', 3); t += 0.36
    k.sfx(T('trips') + 0.1, 'hit'); k.sfx(T.after('trips', 'hay'), 'whoosh', 2)

    CAM = k.Cam(lens=30)
    C = CAM
    C.shot(st0[0], st0[1], (0.6, -10.2, 3.4), (0.3, 1.6, 0.7), pos2=(0.4, -9.2, 3.2))
    C.shot(st0[1], st0[2], (3.6, -6.4, 2.0), (1.6, 1.6, 0.9), pos2=(3.2, -5.8, 1.9))
    C.shot(st0[2], st0[3], (0.0, -5.0, 1.6), (0.0, 1.5, 0.75), pos2=(0.0, -4.5, 1.5))
    C.shot(st0[3], st0[5], (1.8, -6.4, 1.6), (1.0, 1.5, 0.8), pos2=(1.0, -8.6, 2.5), look2=(0.6, 1.6, 0.8))
    mid5 = T('so', after=s[5][0])
    C.shot(st0[5], mid5, (0.0, -3.1, 1.0), (0.0, 1.5, 0.65), pos2=(0.0, -2.8, 0.95), lens=32)
    C.shot(mid5, st0[6], (0.8, -7.0, 2.6), (0.2, 1.6, 1.6), pos2=(0.6, -6.4, 2.5))
    mid6 = T('so', after=s[6][0])
    C.shot(st0[6], mid6, (3.4, -8.2, 2.4), (0.9, 1.6, 0.9), pos2=(3.0, -7.6, 2.3), shake=0.03)
    C.shot(mid6, st0[7], (-0.4, -9.0, 0.6), (-0.3, 1.6, -0.5), pos2=(-0.3, -8.4, 0.5))
    C.shot(st0[7], end, (-3.4, -8.4, 2.4), (-1.4, 1.2, 0.7), pos2=(-3.0, -7.4, 2.1))
    return end
