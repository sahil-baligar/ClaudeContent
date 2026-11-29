// Vector scene library for the lastoneleft style. Each builder(p) -> {root, update(lt, dur)}; lt = seconds since scene start.
// p comes straight from the story JSON (type + params). Add a scene type by adding a key to SCENES.
const SCENES = {};
const F = (size, w = 800) => `font-family:Inter,Arial,sans-serif;font-weight:${w};font-size:${size}px`;

// ---------------------------------------------------------------- 3D-ish carriage corridor (one-point perspective)
function corridor(p, defs) {
  const vx = p.vx ?? 540, vy = p.vy ?? 640, f = 900, root = S('g');
  const P = (X, Y, z) => [vx + X * f / z, vy + Y * f / z];
  const zEnd = 8.5, z0 = 0.35;
  const lit = p.mode !== 'dark'; const theme = p.theme || '';
  let col = lit ? { wall: '#cdd0d7', ceil: '#dfe1e6', floor: '#4a4a52', seat: '#2b52a0', seatT: '#3b6cc2', win: '#0d1017', strip: '#ffffff' } : { wall: '#a8a6ad', ceil: '#b9b7bd', floor: '#3a3940', seat: '#243f78', seatT: '#2e55a0', win: '#0a0c12', strip: '#ffd9d0' };
  if (theme === 'aisle') col = { wall: '#d9d5c9', ceil: '#ecebe4', floor: '#8b8e94', seat: '#aaa', seatT: '#ccc', win: '#222', strip: '#ffffff' };
  if (theme === 'room') col = { wall: lit ? '#bfae93' : '#8a7a66', ceil: lit ? '#d6cebf' : '#9b9285', floor: lit ? '#6a4a35' : '#3d2b20', seat: '#000', seatT: '#000', win: '#000', strip: '#fff3d0' };
  const R = (a, b) => poly([a[0], a[1], b[1], b[0]]);
  root.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#111' }));
  const quad = (a, b, c, d, fill, extra = {}) => poly([a, b, c, d], { fill, ...extra });
  // faces
  root.append(quad(P(-1, -1.1, zEnd), P(1, -1.1, zEnd), P(1, 1.5, zEnd), P(-1, 1.5, zEnd), '#b8bbc4'));
  root.append(quad(P(-1, -1.1, z0), P(1, -1.1, z0), P(1, -1.1, zEnd), P(-1, -1.1, zEnd), col.ceil));
  root.append(quad(P(-1, 1.5, z0), P(1, 1.5, z0), P(1, 1.5, zEnd), P(-1, 1.5, zEnd), col.floor));
  for (const sx of [-1, 1]) root.append(quad(P(sx, -1.1, z0), P(sx, 1.5, z0), P(sx, 1.5, zEnd), P(sx, -1.1, zEnd), col.wall));
  // floor centre lane shading
  root.append(quad(P(-.3, 1.5, z0), P(.3, 1.5, z0), P(.3, 1.5, zEnd), P(-.3, 1.5, zEnd), '#fff', { opacity: .05 }));
  // ceiling light strips
  for (const sx of [-1, 1]) root.append(quad(P(sx * .68, -1.1, z0), P(sx * .5, -1.1, z0), P(sx * .5, -1.1, zEnd), P(sx * .68, -1.1, zEnd), col.strip, { opacity: lit ? .95 : .55 }));
  const zs = []; for (let z = .5; z < zEnd; z *= 1.3) zs.push(z);
  const signCols = ['#e9c13c', '#3c7fc9', '#d9473a', '#4aa86a', '#e9c13c'];
  zs.forEach((z, i) => {
    const z2 = Math.min(zEnd, z * 1.3), za = z + (z2 - z) * .12, zb = z2 - (z2 - z) * .12;
    for (const sx of [-1, 1]) {
      if (theme === 'aisle') {
        const pal = ['#e84a3c', '#f2c02e', '#3b86d6', '#3fae6a', '#f4f0e6', '#8a5ac8', '#e8863a'];
        [-.62, -.08, .46, 1.0].forEach((yy, r) => {
          root.append(quad(P(sx, yy + .02, z), P(sx * .55, yy + .02, z), P(sx * .55, yy + .02, z2), P(sx, yy + .02, z2), '#7e8088'));
          for (let j = 0; j < 3; j++) { const zj0 = z + (z2 - z) * (j / 3 + .04), zj1 = z + (z2 - z) * ((j + 1) / 3 - .04), c = pal[Math.floor(rnd(i * 31 + r * 7 + j * 3 + (sx > 0 ? 5 : 0)) * pal.length)]; const hh = .34 + .1 * rnd(i + r + j); root.append(quad(P(sx * .97, yy - hh, zj0), P(sx * .97, yy, zj0), P(sx * .97, yy, zj1), P(sx * .97, yy - hh, zj1), c)); }
        });
        root.append(quad(P(sx, -.72, z), P(sx, -.58, z), P(sx, -.58, z2), P(sx, -.72, z2), i % 2 ? '#d9473a' : '#3b86d6'));
      } else if (theme === 'room') {
        root.append(quad(P(sx, 1.2, z), P(sx, 1.5, z), P(sx, 1.5, z2), P(sx, 1.2, z2), '#2a1d14', { opacity: .6 }));
        if (i % 3 === 1) root.append(quad(P(sx, -.5, za), P(sx, .1, za), P(sx, .1, zb), P(sx, -.5, zb), '#ded2bd', { opacity: .55 }));
        if (i % 3 === 0) root.append(quad(P(sx, .3, za), P(sx, 1.2, za), P(sx, 1.2, zb), P(sx, .3, zb), '#d3c6ae', { opacity: .45 }));
        if (i === 4 && sx > 0) root.append(quad(P(sx, -.2, za), P(sx, .55, za), P(sx, .55, zb), P(sx, -.2, zb), '#0d1017'));
      } else {
      // lower blue seat band + top
      root.append(quad(P(sx, .5, z), P(sx, 1.05, z), P(sx, 1.05, z2), P(sx, .5, z2), col.seat));
      root.append(quad(P(sx, .5, z), P(sx * .62, .5, z), P(sx * .62, .5, z2), P(sx, .5, z2), col.seatT));
      root.append(quad(P(sx * .62, .5, z), P(sx * .62, 1.1, z), P(sx * .62, 1.1, z2), P(sx * .62, .5, z2), '#16223a', { opacity: .85 }));
      // window
      root.append(quad(P(sx, -.38, za), P(sx, .3, za), P(sx, .3, zb), P(sx, -.38, zb), col.win));
      root.append(quad(P(sx, -.38, za), P(sx, -.1, za), P(sx, -.1, zb), P(sx, -.38, zb), '#fff', { opacity: .06 }));
      // sign above window
      root.append(quad(P(sx, -.78, za), P(sx, -.58, za), P(sx, -.58, zb), P(sx, -.78, zb), signCols[(i + (sx > 0 ? 2 : 0)) % 5], { opacity: .9 }));
      }
      if (theme) continue;
      // pole + strap
      const a = P(sx * .86, -1.1, z), b = P(sx * .86, .55, z); root.append(S('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: '#fff', 'stroke-width': Math.max(1, 6 / z), opacity: .8 }));
      const s0 = P(sx * .9, -1.1, z * 1.1), s1 = P(sx * .9, -.55, z * 1.1); root.append(S('line', { x1: s0[0], y1: s0[1], x2: s1[0], y2: s1[1], stroke: '#222', 'stroke-width': Math.max(1.5, 5 / z) }));
    }
    const v0 = P(-.2, -1.1, z), v1 = P(.2, -1.1, z), v2 = P(.2, -1.1, z * 1.07), v3 = P(-.2, -1.1, z * 1.07);
    root.append(poly([v0, v1, v2, v3], { fill: '#9a9ca5', opacity: .9 }));
  });
  // end door
  root.append(quad(P(-.28, -.5, zEnd), P(.28, -.5, zEnd), P(.28, 1.4, zEnd), P(-.28, 1.4, zEnd), '#d8dae0'));
  root.append(quad(P(-.12, -.52, zEnd), P(.12, -.52, zEnd), P(.12, -.35, zEnd), P(-.12, -.35, zEnd), '#d23a30'));
  // depth haze toward the vanishing point
  const hz = grad(defs, uid('hz'), 'r', [[0, '#e8eaee', .55], [1, '#e8eaee', 0]], { cx: vx / W, cy: vy / H, r: .22 });
  if (lit) root.append(S('ellipse', { cx: vx, cy: vy, rx: 260, ry: 330, fill: hz }));
  // floor perspective fade
  const fl = grad(defs, uid('fl'), 'l', [[0, '#000', 0], [1, '#000', .55]], { x1: 0, y1: 0, x2: 0, y2: 1 });
  root.append(S('rect', { x: 0, y: 1200, width: W, height: 800, fill: fl }));
  return root;
}
SCENES.corridor = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(corridor(p, defs));
  const figs = (p.figs || []).map((f) => { const fg = figure({ fill: f.fill || (p.red ? '#d9c9c6' : C.head), eyes: f.eyes, brows: f.brows, sw: f.sw }); g.appendChild(fg.g); return { ...f, fg }; });
  const dd = dust(p.dust || 0, 3); g.appendChild(dd.g);
  let rl = null; if (p.red) { rl = redLight(defs, p.red.x ?? 540, p.red.y ?? 520, { k: p.red.k ?? 1, outer: p.red.outer, mid: p.red.mid, r: p.red.r }); g.appendChild(rl); }
  let dl = null; if (p.doorLight) { dl = S('g'); const d = p.doorLight; const gid = grad(defs, uid('dl'), 'r', [[0, '#dfeaff', 1], [1, '#7aa6ff', 0]], {}); dl.append(S('rect', { x: d.x - 70, y: d.y - 40, width: d.w + 140, height: d.h + 80, fill: gid, opacity: .6 }), S('rect', { x: d.x, y: d.y, width: d.w, height: d.h, fill: '#e6efff', rx: 4 })); g.appendChild(dl); }
  if (p.dim) g.appendChild(tint('#000', p.dim, 'normal'));
  return {
    root: g, update(t, dur) {
      figs.forEach((f, i) => {
        const vis = (f.from == null || t >= f.from) && (f.to == null || t < f.to);
        f.fg.g.style.display = vis ? '' : 'none'; if (!vis) return;
        const sway = Math.sin(t * 1.3 + i) * .04;
        let pose = POSES[f.pose || 'stand'];
        if (f.pose2) pose = mixPose(pose, POSES[f.pose2], .5 + .5 * Math.sin(t * (f.rate || 2)));
        let x = f.x + (f.vx || 0) * t, y = f.y + (f.vy || 0) * t;
        f.fg.draw(pose, x, y + Math.sin(t * 1.7 + i) * 2, f.s, { rot: sway * 4, brows: f.brows, look: f.look });
        if (f.opacity != null) f.fg.g.setAttribute('opacity', f.opacity);
      });
      dd.update(t, p.dust ? .8 : 0);
      if (rl) { const fl = p.red.flicker ? 1 - .12 * Math.abs(Math.sin(t * 17)) * Math.sin(t * 5.3) : 1; rl.glow.setAttribute('opacity', fl); }
      if (dl) dl.setAttribute('opacity', clamp((t - (p.doorLight.at || 0)) / .8));
    }
  };
};

// ---------------------------------------------------------------- train exterior in a tunnel (side view)
SCENES.train_ext = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#1a191b' }));
  g.append(S('rect', { x: -200, y: 520, width: W + 400, height: 14, fill: '#6a6a2c', opacity: .55 }));
  const bg = grad(defs, uid('tb'), 'l', [[0, '#2c2b2d'], [.5, '#262527'], [1, '#09090a']], { x1: 0, y1: 0, x2: 0, y2: 1 });
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: bg, opacity: .9 }));
  // tunnel ceiling bands + lamps
  const lamps = S('g'); for (let i = 0; i < 6; i++) lamps.append(S('ellipse', { cx: 0, cy: 480, rx: 70, ry: 12, fill: '#fff1b0', opacity: .9 }), S('ellipse', { cx: 0, cy: 480, rx: 180, ry: 40, fill: '#fff1b0', opacity: .12 }));
  g.append(lamps);
  const lampEls = [...lamps.children];
  // carriage
  const tr = S('g');
  tr.append(S('rect', { x: -300, y: 740, width: 1700, height: 640, rx: 22, fill: '#cfc9bf' }), S('rect', { x: -300, y: 740, width: 1700, height: 120, fill: '#e3ded4' }), S('rect', { x: -300, y: 1230, width: 1700, height: 48, fill: '#c3232b' }), S('rect', { x: -300, y: 1280, width: 1700, height: 100, fill: '#a9a398' }));
  const win = (x0, x1, figs) => { tr.append(S('rect', { x: x0, y: 900, width: x1 - x0, height: 230, rx: 14, fill: '#f6e4ab' }), S('rect', { x: x0, y: 900, width: x1 - x0, height: 230, rx: 14, fill: 'none', stroke: '#e7e2d8', 'stroke-width': 10 })); figs.forEach(([cx, cy, r, tw]) => { const fg = figure({ stroke: '#d78a36', fill: '#e9a95a', sw: .22 }); tr.append(fg.g); fg.draw({ ...POSES.stand, lL: [[-.4, 5.4], [-.5, 6.6]], lR: [[.4, 5.4], [.5, 6.6]] }, cx, cy, r, { eyes: 'dots' }); fg.head.setAttribute('fill', '#f1b86a'); fg.g.firstChild.setAttribute('stroke', '#d78a36'); }); };
  win(-100, 160, []);
  win(472, 752, [[560, 1004, 26], [650, 1020, 24]]);
  win(788, 968, [[880, 1008, 26]]);
  tr.append(S('rect', { x: 236, y: 840, width: 190, height: 480, rx: 12, fill: '#d9d4ca', stroke: '#8c877d', 'stroke-width': 8 }), S('rect', { x: 330, y: 840, width: 6, height: 480, fill: '#77726a' }), S('rect', { x: 256, y: 880, width: 60, height: 210, fill: '#efe3c0' }), S('rect', { x: 350, y: 880, width: 60, height: 210, fill: '#efe3c0' }));
  g.append(tr);
  const tail = grad(defs, uid('tl'), 'r', [[0, '#ff3a2a', 1], [1, '#ff3a2a', 0]], {});
  g.append(S('ellipse', { cx: 1056, cy: 1186, rx: 60, ry: 80, fill: tail, opacity: .85 }), S('ellipse', { cx: 1060, cy: 1186, rx: 10, ry: 22, fill: '#ff5040' }));
  // underframe / floor dark
  g.append(S('rect', { x: -200, y: 1380, width: W + 400, height: 700, fill: '#050505', opacity: .9 }));
  for (const x of [120, 640, 940]) g.append(S('ellipse', { cx: x, cy: 1400, rx: 60, ry: 22, fill: '#1c1b1c' }));
  const dd = dust(p.dust || 0, 8); g.append(dd.g);
  return {
    root: g, update(t, dur) {
      const stop = eio(clamp(t / 4));  // train decelerates to a stop; lamps drift
      lampEls.forEach((e, i) => { const k = Math.floor(i / 2), base = 20 + k * 230; const x = (base + (1 - stop) * -300 + t * 6) ; e.setAttribute('cx', x); });
      tr.setAttribute('transform', `translate(${(1 - stop) * -30} 0)`);
      dd.update(t, p.dust ? .7 : 0);
    }
  };
};

// ---------------------------------------------------------------- black frame with faint phone-lit crowd
SCENES.blackout = (p, ctx) => {
  const g = S('g'); g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#000' }));
  const crowd = S('g'), figs = [];
  if (p.crowd) {
    g.append(S('rect', { x: -200, y: 300, width: W + 400, height: 900, fill: grad(ctx.defs, uid('bk'), 'r', [[0, '#101a38', 1], [1, '#000', 0]], { cx: .5, cy: .5, r: .6 }), opacity: .8 }));
    [[252, 700, 56, .6], [440, 700, 28, .5], [572, 700, 40, .7], [700, 700, 28, .5], [800, 725, 30, .5]].forEach(([x, y, s, a]) => { const fg = figure({ stroke: '#05060c', fill: '#15213f', sw: .22 }); crowd.append(fg.g); fg.draw(POSES.phone, x, y, s, {}); fg.g.setAttribute('opacity', a); figs.push([x, y, s]); const gl = S('circle', { cx: x + s * .2, cy: y + s * 2.2, r: s * .6, fill: '#7fb8ff', opacity: .55 }); crowd.append(gl, S('rect', { x: x + s * .05, y: y + s * 2.0, width: s * .35, height: s * .35, fill: '#c8e3ff' })); });
    g.append(crowd);
  }
  return { root: g, update(t, dur) { crowd.setAttribute('opacity', clamp((t - (p.crowdAt ?? 1.5)) / 1.1) * (.8 + .2 * Math.sin(t * 6))); } };
};

// ---------------------------------------------------------------- phone with an emergency-alert push
function phoneShell(w, h, fill = '#0f1523') { return S('rect', { x: 0, y: 0, width: w, height: h, rx: 62, fill, stroke: '#2a3144', 'stroke-width': 8 }); }
SCENES.phone_alert = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#1a0405' }));
  const ph = S('g', { transform: 'translate(240 260)' });
  ph.append(phoneShell(600, 1180, '#10131d'));
  ph.append(S('text', { x: 40, y: 56, fill: '#e8e8ee', style: F(20, 600) }, p.time || '5:57'));
  ph.append(S('text', { x: 300, y: 270, fill: '#8a8d99', 'text-anchor': 'middle', style: F(120, 600), opacity: .85 }, p.time || '5:57'));
  const card = S('g', { transform: 'translate(40 430)' });
  card.append(S('rect', { x: 0, y: 0, width: 520, height: 520, rx: 18, fill: '#f6f4f2' }), S('path', { d: 'M0 18 a18 18 0 0 1 18 -18 h484 a18 18 0 0 1 18 18 v56 h-520z', fill: C.alertRed }), S('rect', { x: 22, y: 22, width: 26, height: 26, rx: 5, fill: '#fff' }), S('text', { x: 36, y: 42, fill: C.alertRed, 'text-anchor': 'middle', style: F(22, 800) }, '!'), S('text', { x: 62, y: 44, fill: '#fff', style: F(21, 800) }, p.head || 'EMERGENCY ALERT'));
  (p.title || ['NUCLEAR ATTACK', 'WARNING']).forEach((l, i) => card.append(S('text', { x: 28, y: 132 + i * 50, fill: C.alertRed, style: F(40, 800) }, l)));
  (p.body || ['Take shelter underground', 'immediately. Do NOT go', 'outside. Await further', 'instructions.']).forEach((l, i) => card.append(S('text', { x: 28, y: 250 + i * 34, fill: '#33363d', style: F(24, 500) }, l)));
  ph.append(card);
  const rl = redLight(defs, 540, 800, { k: .5, outer: '#1c0303', mid: '#8a1d1b', r: 1 }); g.append(rl); g.append(S('g', { transform: 'translate(0 0)' })); g.append(ph);
  g.append(S('ellipse', { cx: 540, cy: 860, rx: 520, ry: 760, fill: grad(defs, uid('pgl'), 'r', [[0.6, '#ff3a2a', 0], [1, '#000', .4]], {}) }));
  return { root: g, update(t, dur) { const a = eo((t - (p.cardAt ?? 0)) / .5); card.setAttribute('transform', `translate(40 ${430 + (1 - a) * 60})`); card.setAttribute('opacity', a); card.setAttribute('opacity', clamp(a)); } };
};

// ---------------------------------------------------------------- speaker grille with red LED
SCENES.speaker = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#5a1613' }));
  g.append(S('rect', { x: 0, y: 0, width: W, height: H, fill: '#8a2320', opacity: .5 }));
  for (const [x, y] of [[60, 280], [1020, 280], [60, 1580], [1020, 1580]]) g.append(S('circle', { cx: x, cy: y, r: 7, fill: '#3a0b0a', opacity: .7 }));
  const sp = S('g', { transform: 'translate(540 840)' });
  sp.append(S('circle', { r: 292, fill: '#7a1d1a', opacity: .7 }), S('circle', { r: 276, fill: '#2a0807' }), S('circle', { r: 262, fill: '#160403' }));
  for (let r = 20; r < 250; r += 24) { const n = Math.round(2 * Math.PI * r / 24); for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI + r; sp.append(S('circle', { cx: Math.cos(a) * r, cy: Math.sin(a) * r, r: 5.5, fill: '#4a1210', opacity: .9 })); } }
  sp.append(S('circle', { cx: 210, cy: 210, r: 46, fill: grad(defs, uid('led'), 'r', [[0, '#ff6a50', .95], [1, '#ff3a2a', 0]], {}) }));
  const led = S('circle', { cx: 210, cy: 210, r: 9, fill: '#ff5a45' }); sp.append(led);
  g.append(sp);
  g.append(S('text', { x: 540, y: 1230, 'text-anchor': 'middle', fill: '#3a0b0a', opacity: .55, style: F(15, 600) + ';letter-spacing:4px' }, 'PASSENGER INFORMATION'));
  g.append(tint('#000', .25, 'multiply'));
  return { root: g, update(t, dur) { const talk = .5 + .5 * Math.sin(t * 9) * Math.sin(t * 2.3); sp.setAttribute('transform', `translate(540 840) scale(${1 + .006 * talk})`); led.setAttribute('r', 8 + 2.5 * (.5 + .5 * Math.sin(t * 5))); led.setAttribute('opacity', .7 + .3 * Math.sin(t * 5)); } };
};

// ---------------------------------------------------------------- inventory table-top (blue vignette bg)
function bottle(x, y, rot, label = 'PURE', sub = '2 LITRES') {
  const b = S('g', { transform: `translate(${x} ${y}) rotate(${rot})` });
  b.append(S('path', { d: 'M-250,-50 q-10,0 -40,40 q-30,10 -30,50 q0,40 30,50 q30,40 40,40 h520 q22,0 22,-22 v-136 q0,-22 -22,-22z', fill: '#9fb6d2', opacity: .85 }),
    S('rect', { x: -170, y: -48, width: 420, height: 136, fill: '#5d86c0', opacity: .55 }), S('rect', { x: -330, y: -20, width: 56, height: 100, rx: 10, fill: '#3b6fd0' }),
    S('text', { x: 40, y: 8, 'text-anchor': 'middle', fill: '#e8f0ff', style: F(26, 800) }, label), S('text', { x: 40, y: 38, 'text-anchor': 'middle', fill: '#cfe0ff', style: F(13, 600) }, sub));
  for (let i = 0; i < 7; i++) b.append(S('line', { x1: -170 + i * 60, y1: -48, x2: -170 + i * 60, y2: 88, stroke: '#fff', opacity: .15, 'stroke-width': 3 }));
  return b;
}
function proteinBar(x, y, rot = -2) { const b = S('g', { transform: `translate(${x} ${y}) rotate(${rot})` }); b.append(S('rect', { x: -240, y: -50, width: 480, height: 100, rx: 8, fill: '#241a14' }), S('rect', { x: -224, y: -36, width: 140, height: 72, rx: 4, fill: '#d8832a' }), S('text', { x: -154, y: -4, 'text-anchor': 'middle', fill: '#3a1d08', style: F(16, 800) }, 'PROTEIN'), S('text', { x: -154, y: 22, 'text-anchor': 'middle', fill: '#3a1d08', style: F(14, 700) }, '20g'), S('text', { x: 60, y: 8, 'text-anchor': 'middle', fill: '#8a7a6c', style: F(20, 700) }, 'CHOC')); return b; }
function phoneObj(x, y, pct, time = '10:41', warn = false) {
  const g = S('g', { transform: `translate(${x} ${y})` });
  g.append(S('rect', { width: 280, height: 480, rx: 38, fill: '#10131d', stroke: '#2b3042', 'stroke-width': 6 }), S('text', { x: 140, y: 150, 'text-anchor': 'middle', fill: '#cfd3e0', style: F(52, 600) }, time),
    S('rect', { x: 100, y: 214, width: 60, height: 28, rx: 6, fill: 'none', stroke: '#dcdce4', 'stroke-width': 4 }), S('rect', { x: 164, y: 222, width: 7, height: 12, fill: '#dcdce4' }), S('rect', { x: 106, y: 220, width: 18 + 30 * pct / 100, height: 16, rx: 3, fill: warn ? '#e8453a' : '#f4d03c' }),
    S('text', { x: 140, y: 296, 'text-anchor': 'middle', fill: '#a9aebd', style: F(40, 600) }, pct + '%'));
  return g;
}
SCENES.inventory = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: grad(defs, uid('iv'), 'r', [[0, C.invBlue0], [1, C.invBlue1]], { cx: .5, cy: .55, r: .85 }) }));
  const items = S('g'); g.append(items);
  const mk = (it) => {
    if (it.k === 'bottle') return bottle(it.x, it.y, it.rot ?? -2, it.label, it.sub);
    if (it.k === 'bar') return proteinBar(it.x, it.y, it.rot ?? -2);
    if (it.k === 'phone') return phoneObj(it.x, it.y, it.pct ?? 31, it.time, it.warn);
    if (it.k === 'crisps') { const c = S('g', { transform: `translate(${it.x} ${it.y}) rotate(${it.rot ?? -6})` }); c.append(S('path', { d: 'M-130,-150 q130,-26 260,0 l12,300 q-142,28 -284,0z', fill: '#c3262a' }), S('ellipse', { cx: 0, cy: 0, rx: 84, ry: 50, fill: '#f2c235' }), S('text', { y: 8, 'text-anchor': 'middle', fill: '#9a1a1d', style: F(22, 800) }, 'CRISPS')); return c; }
    if (it.k === 'juice') { const c = S('g', { transform: `translate(${it.x} ${it.y})` }); c.append(S('line', { x1: 40, y1: -190, x2: 40, y2: -150, stroke: '#eee', 'stroke-width': 6 }), S('rect', { x: -70, y: -150, width: 140, height: 270, fill: '#e8a21f' }), S('rect', { x: -70, y: -150, width: 140, height: 30, fill: '#f4be4a' }), S('circle', { cx: 0, cy: -20, r: 38, fill: '#f6cd55' }), S('text', { y: 80, 'text-anchor': 'middle', fill: '#8a5a10', style: F(11, 800) }, 'ORANGE')); return c; }
    if (it.k === 'pills') { const c = S('g', { transform: `translate(${it.x} ${it.y})` }); c.append(S('rect', { x: -70, y: -150, width: 140, height: 300, rx: 6, fill: '#c9ccd1' })); for (let r = 0; r < 4; r++) for (let q = 0; q < 2; q++) c.append(S('circle', { cx: -34 + q * 68, cy: -96 + r * 66, r: 22, fill: (r + q) % 5 === 3 ? '#4a4d55' : '#9a9ea8' })); return c; }
    return S('g');
  };
  const els = (p.items || []).map((it) => { const e = mk(it); items.append(e); return { e, it }; });
  g.append(vignette(defs, .55));
  return { root: g, update(t, dur) { els.forEach(({ e, it }, i) => { const a = eo((t - (it.at ?? 0) - i * .12) / .5); e.setAttribute('opacity', a); e.style.transform = ''; }); } };
};

// ---------------------------------------------------------------- huge worried face (+ phone light)
SCENES.face = (p, ctx) => {
  const g = S('g'), defs = ctx.defs, cx = 540, cy = p.cy ?? 740, r = p.r ?? 296;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: p.bg || '#07070b' }));
  g.append(S('rect', { x: -200, y: 700, width: W + 400, height: 400, fill: grad(defs, uid('fb'), 'r', [[0, '#1a2140', .8], [1, '#000', 0]], { cx: .5, cy: .5, r: .6 }) }));
  const body = S('g');
  body.append(S('line', { x1: cx, y1: cy + r, x2: cx, y2: cy + r + 200, stroke: '#05050a', 'stroke-width': 20, 'stroke-linecap': 'round' }));
  body.append(S('path', { d: `M${cx - 330},1900 L${cx - 300},1560 q60,-50 120,-30 h360 q60,-20 120,30 L${cx + 330},1900z`, fill: '#0c1124' }));
  body.append(S('line', { x1: cx - 180, y1: 1620, x2: cx - 340, y2: 1450, stroke: '#04040a', 'stroke-width': 24, 'stroke-linecap': 'round' }), S('line', { x1: cx + 180, y1: 1620, x2: cx + 340, y2: 1450, stroke: '#04040a', 'stroke-width': 24, 'stroke-linecap': 'round' }));
  g.append(body);
  // phone back with light strip
  const ph = S('g', { transform: 'translate(430 1470)' });
  ph.append(S('rect', { x: -20, y: 40, width: 460, height: 460, rx: 40, fill: '#0e1530' }), S('rect', { x: 56, y: 74, width: 76, height: 76, rx: 22, fill: '#1b2347' }));
  [[78, 96], [108, 96], [78, 126], [108, 126]].forEach(([x, y]) => ph.append(S('circle', { cx: x, cy: y, r: 9, fill: '#05070f' })));
  ph.append(S('rect', { x: -26, y: 20, width: 472, height: 12, rx: 6, fill: '#b9dcff' }), S('rect', { x: -60, y: 10, width: 540, height: 70, fill: grad(defs, uid('pg'), 'l', [[0, '#8cc7ff', .6], [1, '#8cc7ff', 0]], { x1: 0, y1: 0, x2: 0, y2: 1 }) }));
  g.append(ph);
  const head = S('circle', { cx, cy, r, fill: grad(defs, uid('hd'), 'r', [[0, '#9a9de6'], [.7, '#7377c4'], [1, '#4b4f95']], { cx: .5, cy: .45, r: .6 }), stroke: '#0a0a14', 'stroke-width': 10 });
  g.append(head, S('circle', { cx, cy, r: r + 20, fill: 'none', stroke: '#7aa6ff', 'stroke-width': 3, opacity: .18 }));
  const eyes = S('g'); for (const sx of [-1, 1]) eyes.append(S('circle', { cx: cx + sx * 110, cy: cy + 84, r: 34, fill: '#050507' }), S('line', { x1: cx + sx * 215, y1: cy + 14, x2: cx + sx * 60, y2: cy - 36, stroke: '#0a0a12', 'stroke-width': 14, 'stroke-linecap': 'round' }));
  g.append(eyes);
  g.append(vignette(defs, .7));
  return { root: g, update(t, dur) { const b = Math.sin(t * 1.2) * 4; eyes.setAttribute('transform', `translate(${Math.sin(t * .7) * 5} ${b * .3})`); head.setAttribute('transform', `translate(0 ${b})`); } };
};

// ---------------------------------------------------------------- paper note on a control panel
SCENES.note = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#050507' }));
  g.append(S('rect', { x: -200, y: 480, width: W + 400, height: 1500, fill: grad(defs, uid('np'), 'l', [[0, '#3b3f48'], [1, '#101216']], { x1: 0, y1: 0, x2: 1, y2: 1 }) }));
  g.append(S('circle', { cx: 540, cy: 1440, r: 34, fill: '#c8261f' }), S('circle', { cx: 540, cy: 1420, r: 22, fill: '#ff5a45', opacity: .5 }), S('circle', { cx: 360, cy: 1560, r: 16, fill: '#3f8a4d' }), S('circle', { cx: 420, cy: 1590, r: 14, fill: '#d6a52c' }), S('circle', { cx: 300, cy: 1500, r: 16, fill: '#8a2320' }));
  const paper = S('g', { transform: 'translate(540 1000) rotate(-1.5)' });
  paper.append(S('rect', { x: -420, y: -300, width: 840, height: 620, fill: '#00000066', transform: 'translate(10 16)', filter: '' }), S('rect', { x: -400, y: -290, width: 800, height: 600, fill: '#e9e4dc' }), S('rect', { x: -400, y: -290, width: 800, height: 80, fill: '#fff', opacity: .25 }), S('rect', { x: -400, y: 240, width: 800, height: 70, fill: '#000', opacity: .06 }));
  const NL = p.lines || [{ t: 'IF YOU HEAR' }, { t: 'KNOCKING' }, { t: "IT ISN'T US.", c: '#b2272c', u: 1 }];
  NL.forEach((l, i) => { const y = -110 + i * 110; paper.append(S('text', { x: -330, y, fill: l.c || '#2c3550', style: F(l.size || 76, 800) + ';letter-spacing:4px' }, l.t)); if (l.u) paper.append(S('rect', { x: -330, y: y + 18, width: l.uw || 640, height: 6, fill: l.c || '#b2272c' })); });
  g.append(paper);
  const sh = grad(defs, uid('nh'), 'l', [[0, '#fff', .12], [.5, '#fff', 0]], { x1: 0, y1: 0, x2: 1, y2: .6 });
  g.append(S('rect', { x: 0, y: 0, width: W, height: H, fill: sh }), vignette(defs, .6));
  return { root: g, update() { } };
};

// ---------------------------------------------------------------- the door at the end of the carriage
SCENES.door = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -400, y: -400, width: W + 800, height: H + 800, fill: '#3a0c0b' }));
  g.append(poly([[-300, 200], [200, 520], [200, 1500], [-300, 1900]], { fill: '#1a0706' }), poly([[1380, 200], [880, 520], [880, 1500], [1380, 1900]], { fill: '#1a0706' }));
  g.append(S('rect', { x: 200, y: 400, width: 680, height: 1250, fill: '#8d2421' }), S('rect', { x: 250, y: 470, width: 580, height: 1180, fill: '#a22a27' }));
  g.append(S('rect', { x: 400, y: 330, width: 280, height: 56, rx: 10, fill: '#ffdad0', opacity: .55 }), S('rect', { x: 400, y: 330, width: 280, height: 56, rx: 10, fill: '#ff7a68', opacity: .5 }));
  const win = S('g'); win.append(S('rect', { x: 330, y: 560, width: 420, height: 620, rx: 10, fill: '#600f0e', stroke: '#7a1a18', 'stroke-width': 14 }), S('rect', { x: 340, y: 570, width: 400, height: 600, fill: '#7b1816' }));
  const sil = S('g'); sil.append(S('path', { d: 'M360,1170 q10,-130 130,-150 h100 q120,20 130,150z', fill: '#080202' }), S('ellipse', { cx: 540, cy: 880, rx: 100, ry: 130, fill: '#080202' }), S('circle', { cx: 505, cy: 870, r: 5, fill: '#e9e0d0' }), S('circle', { cx: 575, cy: 870, r: 5, fill: '#e9e0d0' }));
  win.append(sil); g.append(win);
  g.append(S('rect', { x: 420, y: 1340, width: 240, height: 76, rx: 6, fill: '#071b10', stroke: '#1d3d2a', 'stroke-width': 6 }), S('text', { x: 540, y: 1394, 'text-anchor': 'middle', fill: '#2f8a52', style: F(46, 800) }, 'EXIT'), S('rect', { x: 700, y: 1330, width: 34, height: 100, rx: 6, fill: '#2a0a09' }));
  const handprint = S('path', { d: 'M440,640 l6,-40 m10,40 l4,-50 m10,52 l2,-44 m12,48 l8,-30', stroke: '#c64a44', 'stroke-width': 8, 'stroke-linecap': 'round', opacity: .0 }); win.append(handprint);
  const fg = figure({ stroke: '#050101', fill: '#2a0807', sw: .14 }); g.append(fg.g);
  g.append(redLight(defs, 540, 820, { k: .6, outer: '#2a0403', mid: '#b22a24', inner: '#ff6a58', r: .95 }));
  g.append(vignette(defs, .55));
  return {
    root: g, update(t, dur) {
      const at = p.faceAt ?? 8, to = p.faceTo ?? 99;
      const rise = eo((t - at) / .9), out = t > to ? 1 - clamp((t - to) / .25) : 1;
      sil.setAttribute('transform', `translate(0 ${(1 - rise) * 200})`); sil.setAttribute('opacity', rise * out);
      handprint.setAttribute('opacity', clamp((t - (at + 4)) / 2) * .5 * out);
      fg.draw(POSES.stand, p.fx ?? 130, p.fy ?? 1400, p.fs ?? 130, { eyes: 'none', rot: Math.sin(t * .9) * 1.2 });
      g.setAttribute('opacity', 1);
    }
  };
};

// ---------------------------------------------------------------- tunnel with a many-legged creature
function creature(fill = '#07040a') {
  const c = S('g'), rim = '#a8554a';
  for (let i = 0; i < 8; i++) { const sx = i < 4 ? -1 : 1, k = i % 4; const d = `M${sx * 14},${80 + k * 20} Q${sx * (90 + k * 34)},${40 + k * 10} ${sx * (130 + k * 46)},${300 + k * 40}`; c.append(S('path', { d, fill: 'none', stroke: rim, 'stroke-width': 11 - k, 'stroke-linecap': 'round', opacity: .55 }), S('path', { d, fill: 'none', stroke: fill, 'stroke-width': 7 - k, 'stroke-linecap': 'round' })); }
  c.append(S('rect', { x: -22, y: 30, width: 44, height: 200, rx: 14, fill, stroke: rim, 'stroke-width': 3 }));
  for (let i = 0; i < 7; i++) c.append(S('path', { d: `M-34,${48 + i * 22} q34,-14 68,0`, fill: 'none', stroke: '#d9b8a8', 'stroke-width': 4, opacity: .8 }));
  c.append(S('ellipse', { cx: 0, cy: -10, rx: 34, ry: 46, fill, stroke: rim, 'stroke-width': 3 }));
  return c;
}
SCENES.tunnel = (p, ctx) => {
  const g = S('g'), defs = ctx.defs, vx = 540, vy = p.vy ?? 900;
  g.append(S('rect', { x: -300, y: -300, width: W + 600, height: H + 600, fill: '#120304' }));
  for (let i = 18; i > 0; i--) { const k = i / 18; g.append(S('ellipse', { cx: vx, cy: vy, rx: 120 + 900 * Math.pow(k, 1.6), ry: 140 + 1100 * Math.pow(k, 1.6), fill: 'none', stroke: '#6a1210', 'stroke-width': 2 + 14 * k * k, opacity: .35 + .5 * k })); }
  g.append(S('path', { d: `M-100,2000 L${vx - 12},${vy} L${vx + 12},${vy} L1180,2000`, fill: '#050202' }));
  [[-60, 2000, vx - 10, vy], [1140, 2000, vx + 10, vy], [200, 2000, vx - 6, vy], [880, 2000, vx + 6, vy]].forEach(([a, b, c, d]) => g.append(S('line', { x1: a, y1: b, x2: c, y2: d, stroke: '#ff3a2a', 'stroke-width': 4, opacity: .5 })));
  for (const sy of [-1, 1]) { g.append(S('line', { x1: -100, y1: 840 + sy * 6, x2: 1180, y2: 840 + sy * 6, stroke: '#1a0505', 'stroke-width': 3 })); }
  for (let i = 0; i < 10; i++) g.append(S('circle', { cx: 80 + i * 100, cy: 846 - Math.abs(i - 4.5) * 3, r: 7, fill: '#ff3a2a' }));
  const cr = creature(); const cg = S('g'); cg.append(cr); g.append(cg);
  g.append(redLight(defs, vx, vy, { k: .4, outer: '#120202', mid: '#7a1816', r: 1 }), vignette(defs, .6));
  return {
    root: g, update(t, dur) {
      const a = p.walkFrom ?? 0, b = p.walkTo ?? dur, k = clamp((t - a) / (b - a)), s = lerp(p.s0 ?? 1.5, p.s1 ?? .22, eio(k));
      const x = lerp(540, vx, eio(k)), y = lerp(p.y0 ?? 900, vy - 30, eio(k));
      cg.setAttribute('transform', `translate(${x} ${y + Math.sin(t * 7) * 6 * s}) scale(${s})`);
      cg.setAttribute('opacity', t < (p.showAt ?? 0) ? 0 : 1);
    }
  };
};

// ---------------------------------------------------------------- text-message screen
SCENES.textmsg = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#060608' }));
  const ph = S('g', { transform: 'translate(220 220)' }); ph.append(S('rect', { x: 0, y: 0, width: 640, height: 1260, rx: 56, fill: '#0d0d10', stroke: '#1d1d22', 'stroke-width': 8 }));
  ph.append(S('text', { x: 50, y: 66, fill: '#ececf0', style: F(21, 600) }, p.time || '3:12'), S('text', { x: 558, y: 66, 'text-anchor': 'end', fill: C.redText, style: F(19, 600) }, p.pct || '4%'), S('rect', { x: 568, y: 50, width: 34, height: 18, rx: 4, fill: 'none', stroke: C.redText, 'stroke-width': 2.5 }));
  ph.append(S('rect', { x: 20, y: 150, width: 600, height: 130, fill: '#1a1a1d' }), S('circle', { cx: 320, cy: 190, r: 22, fill: '#3a3a40' }), S('text', { x: 320, y: 198, 'text-anchor': 'middle', fill: '#aaa', style: F(22, 700) }, '?'), S('text', { x: 320, y: 252, 'text-anchor': 'middle', fill: '#9a9aa2', style: F(17, 500) }, p.from || 'Unknown number'));
  const msgs = (p.msgs || []).map((m, i) => { const w = Math.max(...m.text.split('\n').map((l) => l.length)) * 17.5 + 56, h = 56 + (m.text.split('\n').length - 1) * 38; const y = 330 + (p.msgs.slice(0, i).reduce((a, q) => a + 56 + (q.text.split('\n').length - 1) * 38 + 36, 0)); const e = S('g', { transform: `translate(50 ${y})` }); e.append(S('rect', { width: w, height: h, rx: 26, fill: '#2b2b30' })); m.text.split('\n').forEach((l, j) => e.append(S('text', { x: 28, y: 37 + j * 38, fill: '#f2f2f5', style: F(25, 500) }, l))); ph.append(e); return { e, at: m.at }; });
  g.append(ph);
  return { root: g, update(t) { msgs.forEach(({ e, at }) => e.setAttribute('opacity', eo((t - at) / .35))); } };
};

// ---------------------------------------------------------------- torch beam on a cracked ceiling
SCENES.ceiling = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: '#070a14' }));
  const beam = S('g'); const bg = grad(defs, uid('bm'), 'l', [[0, '#ffffff', .95], [1, '#cfe0ff', .2]], { x1: 0, y1: 1, x2: 0, y2: 0 });
  beam.append(poly([[700, 900], [180, -100], [760, -100]], { fill: bg }));
  for (let i = 0; i < 12; i++) { const x = 280 + (i % 4) * 130, y = 40 + Math.floor(i / 4) * 150; beam.append(poly([[x, y], [x + 112, y + 6], [x + 106, y + 120], [x - 4, y + 112]], { fill: 'none', stroke: '#6a7080', 'stroke-width': 3, opacity: .6 })); }
  beam.append(S('path', { d: 'M360,160 l60,40 l-20,60 l50,50 M520,60 l-30,70 l60,40', stroke: '#3a3f4c', 'stroke-width': 4, fill: 'none' }), S('ellipse', { cx: 470, cy: 250, rx: 70, ry: 40, fill: '#2b2f3a', opacity: .8 }));
  g.append(beam);
  const dd = dust(40, 11); g.append(dd.g);
  const fg = figure({ stroke: '#03050a', fill: '#16203b', sw: .2 }); g.append(fg.g);
  const lamp = S('circle', { cx: 700, cy: 900, r: 14, fill: '#cfe6ff' }); g.append(lamp, S('circle', { cx: 700, cy: 900, r: 60, fill: grad(defs, uid('lp'), 'r', [[0, '#8cc7ff', .7], [1, '#8cc7ff', 0]], {}) }));
  g.append(vignette(defs, .5));
  return { root: g, update(t) { fg.draw({ ...POSES.stand, aR: [[1.9, 2.4], [2.4, 1.0]], lL: [[-.5, 5.5], [-.7, 7]] }, 520, 1000, 78, { eyes: 'dots' }); beam.setAttribute('opacity', .85 + .1 * Math.sin(t * 9)); dd.update(t, .6); } };
};

// ---------------------------------------------------------------- spider thing walking on the carriage roof
SCENES.roof = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -300, y: -300, width: W + 600, height: H + 600, fill: grad(defs, uid('rf'), 'l', [[0, '#1b2a4a'], [1, '#080d1c']], { x1: 0, y1: 0, x2: 0, y2: 1 }) }));
  for (let y = 0; y < 900; y += 38) g.append(S('line', { x1: -100, y1: 100 + y, x2: 1180, y2: 100 + y, stroke: '#2b3a5c', 'stroke-width': 3, opacity: .5 }));
  g.append(S('rect', { x: -100, y: 1080, width: 1280, height: 6, fill: '#7a7a38', opacity: .8 }), S('rect', { x: -100, y: 1130, width: 1280, height: 6, fill: '#7a7a38', opacity: .6 }));
  g.append(S('rect', { x: 740, y: 470, width: 70, height: 40, rx: 6, fill: '#f4f8ff' }), S('rect', { x: 710, y: 450, width: 130, height: 80, rx: 20, fill: '#bcd2ff', opacity: .2 }));
  g.append(S('rect', { x: -100, y: 1180, width: 1280, height: 620, rx: 20, fill: '#1a2540' }), S('rect', { x: -100, y: 1180, width: 1280, height: 40, fill: '#2b3a5c' }));
  [[60, 300], [420, 300], [760, 300]].forEach(([x, w]) => g.append(S('rect', { x, y: 1280, width: w, height: 160, rx: 10, fill: '#0e1426' })));
  g.append(S('rect', { x: 800, y: 1280, width: 150, height: 250, rx: 10, fill: '#9aa6bd', opacity: .8 }));
  g.append(S('ellipse', { cx: 1062, cy: 1250, rx: 50, ry: 80, fill: grad(defs, uid('rt'), 'r', [[0, '#ff3a2a', 1], [1, '#ff3a2a', 0]], {}), opacity: .9 }));
  const sp = S('g'); g.append(sp);
  const legs = []; for (let i = 0; i < 8; i++) { const l = S('path', { fill: 'none', stroke: '#040308', 'stroke-width': 8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }); sp.append(l); legs.push(l); }
  const body = S('g'); body.append(S('ellipse', { rx: 80, ry: 34, fill: '#050409' })); for (let i = -3; i <= 3; i++) body.append(S('path', { d: `M${i * 20},-28 q4,28 0,56`, stroke: '#cfc9bd', 'stroke-width': 5, fill: 'none', opacity: .8 })); body.append(S('circle', { cx: 100, cy: -4, r: 22, fill: '#08060b' }), S('circle', { cx: 108, cy: -10, r: 4, fill: '#fff' }), S('circle', { cx: 108, cy: 2, r: 4, fill: '#fff' })); sp.append(body);
  g.append(vignette(defs, .6));
  return {
    root: g, update(t, dur) {
      const x = 380 + t * 40, y = 780;
      sp.setAttribute('transform', `translate(${x} ${y}) scale(1.6)`);
      legs.forEach((l, i) => { const side = i < 4 ? -1 : 1, k = i % 4, ph = Math.sin(t * 5 + k * 1.6 + (side > 0 ? Math.PI : 0)), bx = -56 + k * 38, kx = bx + side * (70 + k * 6), ky = -130 - Math.max(0, ph) * 30, fx = bx + side * (118 + k * 10) + ph * 14, fy = 100; l.setAttribute('d', `M${bx},-4 Q${kx},${ky} ${fx},${fy}`); });
      body.setAttribute('transform', `translate(0 ${Math.sin(t * 10) * 2})`);
    }
  };
};

// ---------------------------------------------------------------- end card
SCENES.endcard = (p, ctx) => {
  const g = S('g'); g.append(S('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: grad(ctx.defs, uid('ec'), 'l', [[0, '#0d0809'], [1, '#07070b']], { x1: 0, y1: 0, x2: 0, y2: 1 }) }));
  const t1 = S('text', { x: 540, y: 900, 'text-anchor': 'middle', fill: '#fff', style: F(112, 800) + ';letter-spacing:-2px' }, p.l1 || 'FOLLOW'), t2 = S('text', { x: 540, y: 1010, 'text-anchor': 'middle', fill: '#fff', style: F(78, 800) }, p.l2 || 'FOR MORE'), ln = S('rect', { x: 440, y: 1068, width: 200, height: 4, fill: C.red }), t3 = S('text', { x: 540, y: 1150, 'text-anchor': 'middle', fill: '#9a9a9e', style: F(31, 700) + ';letter-spacing:3px' }, p.l3 || 'LAST ONE LEFT');
  g.append(t1, t2, ln, t3); return { root: g, update(t) { const a = eo(t / .5); g.setAttribute('opacity', a); } };
};
window.SCENES = SCENES;
