"""Sample 2 - the haystack bunker (threat: a hungry bear). Brisk multi-angle cuts (ASL ~2.5s), ceiling-safe oak crate, zero shake."""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import structures as st

CAM = None


def build(k, T):
    global CAM
    P = k.palette()
    k.world_sky(rot_z=math.radians(120)); k.sun(rot=(48, 0, -35), energy=3.4)
    k.yard(P, fence=True, exclude=[(-2.2, 2.2, 0, 3.8)])
    end = T.end + 0.45
    s = [T.sent(i) for i in range(8)]
    st0 = [0.0] + [s[i][0] - 0.04 for i in range(1, 8)] + [end]
    C0 = (0.0, 1.7)
    CRATE_CEIL = 1.42
    stack = k.empty('stack')
    hay = st.haystack(P, c=C0, r=2.05, h=2.5); hay.parent = stack
    k.cyl('hay_floor', 1.6, 0.12, (C0[0], C0[1], 0.06), P['hay'], stack, seg=28)
    rnd = random.Random(2)
    hero = k.human('hero', st.HERO, loc=(-3.4, 0.9, 0.0))
    bear = k.quadruped('bear', st.BEAR, loc=(5.8, 2.5, 0.0), yaw=180, kind='bear')
    farmer = k.human('farmer', st.FARMER, loc=(-6.5, 1.0, 0.0), hat='straw')
    lamp = st.lantern(P); k.attach(lamp, farmer, 'hand.R', loc=(0, 0, -0.08))

    # -- 0: HOOK. Immediate sprint into haystack from frame 1; bear lumbers in from right
    t_hay = T('haystack')
    k.walk_path(hero, 0.0, t_hay + 0.25, (-3.4, 0.9), (-0.15, 1.35), steps_per_s=3.4, amp=1.35)
    k.key(hero, t_hay + 0.55, 'crawl', loc=(0.0, 1.40), yaw=-20, floor=0.12)
    k.key(hero, T('bear') - 0.15, 'hug_knees', loc=(0.0, 1.48), yaw=0, floor=0.12)
    k.idle(hero, T('bear') + 0.1, st0[1] - 0.05, 'hug_knees', loc=(0.0, 1.48), yaw=0, floor=0.12)
    k.walk_path(bear, 0.0, st0[1], (5.8, 2.5), (3.1, 1.55), steps_per_s=2.0)

    # -- 1: BREAK. Bear smells through straw & rips hay apart with flying clumps
    t_rips = T('rips')
    k.alternate(bear, st0[1], t_rips - 0.08, 'sniff', 'stand', period=0.52, loc=(2.85, 1.52), yaw=180)
    k.alternate(bear, t_rips, st0[2] - 0.05, 'swipe', 'rear', period=0.44, loc=(2.70, 1.52), yaw=180)
    k.idle(hero, st0[1], t_rips - 0.1, 'hug_knees', loc=(0.0, 1.48), yaw=15, floor=0.12)
    k.alternate(hero, t_rips, st0[2] - 0.05, 'panic_sit', 'hug_knees', period=0.58, loc=(-0.1, 1.48), yaw=25, floor=0.12)
    for i in range(14):
        cl = k.sphere(f'clump{i}', rnd.uniform(0.12, 0.22), (1.85, 1.4 + rnd.uniform(-0.4, 0.6), rnd.uniform(0.4, 1.6)), P['hay'], scale=(1.3, 1, 0.7))
        t0_c = T('apart') + rnd.uniform(-0.25, 0.35)
        k.hide_until(cl, t0_c, mode='pop')
        k.move(cl, t0_c, t0_c + 0.75, loc=(cl.location.x + rnd.uniform(0.8, 2.2), cl.location.y + rnd.uniform(-1.0, -0.2), 0.08), rot=(rnd.uniform(0, 180), 0, rnd.uniform(0, 180)))

    # -- 2: FIX. Build solid oak crate & pile hay back over it
    k.key(bear, st0[2], 'stand', loc=(4.6, 3.2), yaw=200, cut=True)
    box = st.crate(P, (0.0, 1.55), size=(1.7, 1.4, 1.5))
    k.hide_until(box, T('crate'), mode='drop', drop=2.5, dur=0.28)
    k.key(hero, st0[2], 'kneel_low', loc=(0.0, 1.48), yaw=0, floor=0.12, cut=True)
    k.alternate(hero, T('build') - 0.1, T('crate') - 0.25, 'hammer_up', 'hammer_down', period=0.38, loc=(0.0, 1.48), yaw=0, floor=0.12, ceiling=1.48)
    k.key(hero, T('crate') + 0.18, 'sit', loc=(0.0, 1.55), yaw=0, floor=0.20, ceiling=CRATE_CEIL)
    hay.scale = (1, 1, 1); hay.keyframe_insert('scale', frame=k.F(T('pile') - 0.05))
    hay.scale = (1.06, 1.06, 1.12); hay.keyframe_insert('scale', frame=k.F(T('pile') + 0.22))
    hay.scale = (1, 1, 1); hay.keyframe_insert('scale', frame=k.F(T('pile') + 0.48))

    # -- 3 & 4: PROOF + NAME. Bear claws scrape oak wall while hero sits safely inside crate; bear paces back
    k.alternate(bear, st0[3], st0[4], 'swipe', 'rear', period=0.46, loc=(2.55, 1.52), yaw=180, cut=True)
    k.walk_path(bear, st0[4], st0[5], (2.55, 1.52), (3.5, 2.0), yaw=195, steps_per_s=1.9)
    k.idle(hero, st0[3], st0[5] - 0.05, 'sit', loc=(0.0, 1.55), yaw=0, floor=0.20, ceiling=CRATE_CEIL)

    # -- 5: NEED. Boiling hot inside -> push copper air pipe out top of haystack
    t_pipe = T('pipe')
    k.key(hero, st0[5], 'sit', loc=(0.0, 1.55), yaw=0, floor=0.20, ceiling=CRATE_CEIL, cut=True)
    k.alternate(hero, st0[5] + 0.2, T('push') - 0.1, 'panic_sit', 'hug_knees', period=0.6, loc=(0.0, 1.55), yaw=0, floor=0.20, ceiling=CRATE_CEIL)
    k.key(hero, T('push') + 0.05, 'kneel_push_low', loc=(0.12, 1.55), yaw=0, floor=0.20, ceiling=CRATE_CEIL)
    pipe = k.tube('pipe', [(0.28, 1.6, 1.32), (0.28, 1.6, 2.2), (0.28, 1.6, 2.9), (0.55, 1.6, 3.05)], 0.05, P['copper'])
    k.hide_until(pipe, t_pipe, mode='pop')
    k.idle(hero, t_pipe + 0.28, st0[6] - 0.05, 'sit', loc=(0.0, 1.52), yaw=0, floor=0.20, ceiling=CRATE_CEIL)

    # -- 6: ESCALATE. Bear shoves stack -> hammer 4 steel stakes + tie ropes
    sh0, sh1 = T('shoving') - 0.08, T('field') + 0.42
    k.alternate(bear, st0[6], T('stakes') - 0.15, 'push', 'stand', period=0.45, loc=(2.35, 1.52), yaw=180, cut=True)
    for ob in (stack, box, pipe):
        ob.keyframe_insert('location', frame=k.F(sh0))
        ob.location.x -= 0.35; ob.keyframe_insert('location', frame=k.F(sh1))
    k.key(hero, st0[6], 'panic_sit', loc=(0.0, 1.52), yaw=0, floor=0.20, ceiling=CRATE_CEIL, cut=True)
    k.key(hero, sh1, 'kneel_low', loc=(-0.35, 1.52), yaw=0, floor=0.20, ceiling=CRATE_CEIL)
    k.alternate(hero, T('hammer') - 0.08, st0[7] - 0.06, 'hammer_up', 'hammer_down', period=0.36, loc=(-0.35, 1.52), yaw=0, floor=0.20, ceiling=CRATE_CEIL)
    for i, (x, y) in enumerate(((-1.6, 0.03), (1.25, 0.03), (-2.2, 3.1), (1.5, 3.1))):
        stake = k.empty(f'stake{i}', (x, y, 0.0))
        k.cyl(f'stake{i}_rod', 0.05, 1.9, (0, 0, -0.75), P['steel'], stake, seg=10)
        k.cyl(f'stake{i}_tip', 0.002, 0.25, (0, 0, -1.82), P['steel'], stake, seg=10, r2=0.05)
        k.cyl(f'stake{i}_head', 0.09, 0.06, (0, 0, 0.22), P['dark_steel'], stake)
        k.hide_until(stake, T('stakes') + i * 0.10, mode='drop', drop=1.8, dur=0.2)
        rope = k.tube(f'stake{i}_rope', [(x, y, 0.2), ((x - 0.35) / 2, (y + 1.7) / 2, 2.2), (-0.35, 1.7, 2.6)], 0.022, P['rope'])
        k.hide_until(rope, T('deep') + i * 0.08, mode='pop')
    k.walk_path(bear, T('stakes'), st0[7] - 0.05, (2.35, 1.52), (3.4, 2.1), yaw=0, steps_per_s=2.0)

    # -- 7: CLIFF. Farmer walks up with burning lantern and trips beside the dry hay
    k.walk_path(bear, st0[7], end, (4.8, 3.4), (7.6, 5.2), steps_per_s=2.4, cut=True)
    k.walk_path(farmer, st0[7], T('trips') - 0.08, (-4.8, 0.75), (-2.65, 0.78), steps_per_s=2.4, cut=True)
    k.key(farmer, T('trips') + 0.14, 'trip', loc=(-2.50, 0.78), yaw=90)
    k.key(farmer, T('trips') + 0.45, 'crawl', loc=(-2.30, 0.78), yaw=90)
    k.idle(farmer, T('trips') + 0.70, end, 'crawl', loc=(-2.30, 0.78), yaw=90)
    fire = st.flame(P, 'fire', (-1.65, 0.38, 0.05), s=0.22)
    tf = T.after('trips', 'dry') - 0.15
    k.hide_until(fire, tf, mode='pop')
    fire.scale = (1.85, 1.85, 2.25); fire.keyframe_insert('scale', frame=k.F(end) - 2)
    k.key(hero, st0[7], 'sit', loc=(-0.35, 1.52), yaw=0, floor=0.20, ceiling=CRATE_CEIL, cut=True)
    k.alternate(hero, T('trips'), end, 'panic_sit', 'hug_knees', period=0.62, loc=(-0.35, 1.52), yaw=-20, floor=0.20, ceiling=CRATE_CEIL)

    k.sfx(t_rips, 'growl'); k.sfx(st0[3], 'growl', -4); k.sfx(st0[4], 'shine'); k.sfx(T('shoving'), 'growl', -2)
    k.sfx(T('trips') + 0.1, 'hit'); k.sfx(tf, 'whoosh', 2)

    # 13 distinct camera setups -> ASL ~2.6s, linear intra-shot glide, 0 shake
    CAM = k.Cam(lens=30)
    C = CAM
    mid0 = t_hay + 0.30
    C.shot(st0[0], mid0, (-2.8, -5.2, 1.6), (-1.2, 1.2, 0.75), pos2=(-1.4, -4.4, 1.45), look2=(-0.1, 1.4, 0.65))
    C.shot(mid0, st0[1], (1.2, -9.8, 3.1), (0.8, 1.6, 0.85), pos2=(0.5, -8.2, 2.7), look2=(0.4, 1.6, 0.75))

    mid1 = t_rips - 0.06
    C.shot(st0[1], mid1, (3.8, -6.2, 1.95), (1.6, 1.55, 0.90), pos2=(2.9, -5.2, 1.75), look2=(1.3, 1.55, 0.85))
    C.shot(mid1, st0[2], (1.8, -5.4, 1.65), (0.8, 1.50, 0.80), pos2=(0.9, -4.4, 1.45), look2=(0.4, 1.50, 0.75))

    mid2 = T('crate') - 0.12
    C.shot(st0[2], mid2, (-0.4, -5.2, 1.60), (0.0, 1.50, 0.75), pos2=(0.2, -4.2, 1.40), look2=(0.0, 1.50, 0.70))
    C.shot(mid2, st0[3], (-1.6, -6.8, 2.35), (0.0, 1.55, 0.95), pos2=(-0.8, -5.6, 1.95), look2=(0.0, 1.55, 0.85))

    C.shot(st0[3], st0[4], (2.1, -6.0, 1.55), (0.9, 1.55, 0.80), pos2=(1.2, -5.0, 1.35), look2=(0.6, 1.55, 0.75))
    C.shot(st0[4], st0[5], (0.4, -7.2, 1.95), (0.3, 1.55, 0.85), pos2=(-0.4, -8.8, 2.55), look2=(0.1, 1.60, 0.95))

    mid5 = T('so', after=s[5][0])
    C.shot(st0[5], mid5, (0.0, -3.2, 0.95), (0.0, 1.55, 0.65), pos2=(0.0, -2.3, 0.88), look2=(0.0, 1.55, 0.65), lens=32)
    C.shot(mid5, st0[6], (1.2, -7.2, 2.75), (0.25, 1.60, 1.65), pos2=(0.5, -5.9, 2.40), look2=(0.25, 1.60, 1.75))

    mid6 = T('so', after=s[6][0])
    C.shot(st0[6], mid6, (3.4, -7.8, 2.30), (0.85, 1.55, 0.90), pos2=(2.3, -6.6, 2.00), look2=(0.55, 1.55, 0.85))
    C.shot(mid6, st0[7], (-0.6, -8.8, 0.85), (-0.35, 1.55, -0.35), pos2=(0.2, -7.4, 0.65), look2=(-0.35, 1.55, -0.25))

    C.shot(st0[7], end, (-3.6, -8.2, 2.35), (-1.4, 1.20, 0.75), pos2=(-2.4, -6.6, 1.85), look2=(-1.1, 1.20, 0.65))
    return end
