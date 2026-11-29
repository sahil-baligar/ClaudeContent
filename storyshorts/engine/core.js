// lastoneleft generator core: SVG helpers, easing, stick-figure builder, light/tint overlays.
// Canvas is 1080x1920 (9:16). Everything is code-drawn vector; scenes are built once and updated per seek.
const W = 1080, H = 1920, NS = 'http://www.w3.org/2000/svg';
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const eio = (t) => { t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const eo = (t) => 1 - Math.pow(1 - clamp(t), 3);
const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }; // deterministic noise
function S(tag, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
  for (const c of kids.flat()) if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  return e;
}
const poly = (pts, attrs = {}) => S('polygon', { points: pts.map((p) => p.join(',')).join(' '), ...attrs });
function grad(defs, id, type, stops, a = {}) {
  const g = S(type === 'r' ? 'radialGradient' : 'linearGradient', { id, ...a });
  stops.forEach(([o, c, op]) => g.appendChild(S('stop', { offset: o, 'stop-color': c, 'stop-opacity': op ?? 1 })));
  defs.appendChild(g); return `url(#${id})`;
}
let _uid = 0; const uid = (p) => `${p}${_uid++}`;

// ---------------------------------------------------------------- palette (sampled from the reference)
const C = {
  ink: '#0b0b0d', head: '#e9e7e6', headDark: '#8d8b8c', wallLit: '#cfd2d9', ceilLit: '#e0e2e7', floorLit: '#4b4b53',
  seat: '#2b52a0', seatTop: '#3a6bc0', seatDark: '#16223a', win: '#0d1017',
  red: '#c8261f', redText: '#ff4a3d', yellow: '#f6c453', alertRed: '#c8202a',
  hudBg: 'rgba(52,51,54,.80)', hudGrey: '#9a9aa2', water: '#4a9be8', food: '#f0a030', phoneG: '#4cd964',
  invBlue0: '#33538a', invBlue1: '#0b1529',
};

// ---------------------------------------------------------------- stick figure (big round head, thick round-capped limbs)
// pose joints in head-radius units; origin = head centre. y down. total height ~ 8 units.
const POSES = {
  stand: { sh: [0, 1.7], hip: [0, 3.9], aL: [[-.75, 2.9], [-.95, 3.9]], aR: [[.75, 2.9], [.95, 3.9]], lL: [[-.55, 5.5], [-.8, 7.0]], lR: [[.55, 5.5], [.8, 7.0]] },
  phone: { sh: [0, 1.7], hip: [0, 3.9], aL: [[-.75, 2.9], [-.95, 3.9]], aR: [[.9, 2.4], [.2, 2.1]], lL: [[-.5, 5.5], [-.7, 7.0]], lR: [[.5, 5.5], [.7, 7.0]] },
  walk: { sh: [0, 1.7], hip: [0, 3.9], aL: [[-.9, 2.9], [-1.4, 3.7]], aR: [[.9, 2.9], [1.4, 3.7]], lL: [[-.9, 5.4], [-1.5, 7.0]], lR: [[.9, 5.4], [1.3, 7.0]] },
  walkB: { sh: [0, 1.7], hip: [0, 3.9], aL: [[.9, 2.9], [1.4, 3.7]], aR: [[-.9, 2.9], [-1.4, 3.7]], lL: [[.9, 5.4], [1.3, 7.0]], lR: [[-.9, 5.4], [-1.5, 7.0]] },
  drink: { sh: [0, 1.7], hip: [0, 3.9], aL: [[-.75, 2.9], [-.95, 3.9]], aR: [[1.1, 2.0], [.3, .9]], lL: [[-.5, 5.5], [-.7, 7.0]], lR: [[.5, 5.5], [.7, 7.0]] },
  search: { sh: [.3, 1.8], hip: [-.4, 3.9], aL: [[1.2, 2.7], [2.0, 3.4]], aR: [[1.0, 3.1], [1.9, 3.9]], lL: [[-1.3, 5.2], [-1.0, 7.0]], lR: [[.4, 5.5], [-.1, 7.0]] },
  handsUp: { sh: [0, 1.7], hip: [0, 3.9], aL: [[-1.3, 1.2], [-1.0, .2]], aR: [[1.3, 1.2], [1.0, .2]], lL: [[-.5, 5.5], [-.7, 7.0]], lR: [[.5, 5.5], [.7, 7.0]] },
};
function mixPose(a, b, t) {
  const m = (p, q) => Array.isArray(p[0]) ? p.map((v, i) => m(v, q[i])) : [lerp(p[0], q[0], t), lerp(p[1], q[1], t)];
  const o = {}; for (const k in a) o[k] = m(a[k], b[k]); return o;
}
// returns {g, draw(pose, ox, oy, scale)}.
function figure(o = {}) {
  const g = S('g'); const st = o.stroke || C.ink, fill = o.fill || C.head, sw = o.sw ?? .2;
  const limbs = S('path', { fill: 'none', stroke: st, 'stroke-width': 0, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  const head = S('circle', { r: 1, fill, stroke: st });
  const face = S('g');
  g.append(limbs, head, face);
  let faceKey = '';
  function draw(pose, x, y, s, extra = {}) {
    const P = (p) => `${p[0]} ${p[1]}`;
    const d = [`M${P([0, 1])} L${P(pose.sh)} L${P(pose.hip)}`, `M${P(pose.sh)} L${P(pose.aL[0])} L${P(pose.aL[1])}`, `M${P(pose.sh)} L${P(pose.aR[0])} L${P(pose.aR[1])}`,
      `M${P(pose.hip)} L${P(pose.lL[0])} L${P(pose.lL[1])}`, `M${P(pose.hip)} L${P(pose.lR[0])} L${P(pose.lR[1])}`].join(' ');
    limbs.setAttribute('d', d); limbs.setAttribute('stroke-width', sw);
    head.setAttribute('stroke-width', sw);
    const fk = (extra.eyes ?? o.eyes ?? 'dots') + (extra.brows ?? o.brows ?? '') + (extra.look ?? 0);
    if (fk !== faceKey) {
      faceKey = fk; face.textContent = '';
      const look = extra.look ?? 0, ey = (extra.eyes ?? o.eyes ?? 'dots');
      if (ey !== 'none') {
        for (const sx of [-1, 1]) face.appendChild(S('circle', { cx: sx * .36 + look * .12, cy: .0, r: .1, fill: st }));
        const br = extra.brows ?? o.brows;
        if (br === 'worry') for (const sx of [-1, 1]) face.appendChild(S('line', { x1: sx * .62, y1: -.22, x2: sx * .12, y2: -.42, stroke: st, 'stroke-width': .07, 'stroke-linecap': 'round' }));
      }
    }
    g.setAttribute('transform', `translate(${x} ${y}) scale(${s}) rotate(${extra.rot || 0})`);
  }
  return { g, draw, head };
}

// ---------------------------------------------------------------- shared overlays
function vignette(defs, strength = .6) {
  const id = grad(defs, uid('vg'), 'r', [[.35, '#000', 0], [1, '#000', strength]], { cx: .5, cy: .5, r: .75 });
  return S('rect', { x: 0, y: 0, width: W, height: H, fill: id });
}
// red radial light: multiply tint + additive glow
function redLight(defs, cx, cy, o = {}) {
  const k = o.k ?? 1;
  const mul = grad(defs, uid('rm'), 'r', [[0, o.inner || '#ff5a46'], [.55, o.mid || '#a3201c'], [1, o.outer || '#220404']], { cx: cx / W, cy: cy / H, r: o.r || .85 });
  const glow = grad(defs, uid('rg'), 'r', [[0, '#ff3a2a', .55 * k], [1, '#ff3a2a', 0]], { cx: cx / W, cy: cy / H, r: o.gr || .5 });
  const g = S('g');
  const m = S('rect', { x: -50, y: -50, width: W + 100, height: H + 100, fill: mul, style: 'mix-blend-mode:multiply' });
  const gl = S('rect', { x: -50, y: -50, width: W + 100, height: H + 100, fill: glow, style: 'mix-blend-mode:screen' });
  g.append(m, gl); g.mul = m; g.glow = gl; return g;
}
function tint(color, opacity, mode = 'multiply') { return S('rect', { x: -50, y: -50, width: W + 100, height: H + 100, fill: color, opacity, style: `mix-blend-mode:${mode}` }); }
function dust(n, seed = 1) { // falling motes, returns {g, update(t, a)}
  const g = S('g'), dots = [];
  for (let i = 0; i < n; i++) { const c = S('circle', { r: 1.5 + rnd(i + seed) * 3, fill: '#fff', opacity: .0 }); g.appendChild(c); dots.push(c); }
  return { g, update(t, a = 1) { dots.forEach((c, i) => { const sp = 80 + rnd(i * 3 + seed) * 220, y = ((rnd(i + 9 + seed) * H + t * sp) % (H + 40)) - 20; c.setAttribute('cx', rnd(i * 7 + seed) * W + Math.sin(t * 2 + i) * 14); c.setAttribute('cy', y); c.setAttribute('opacity', a * (.25 + rnd(i + 5) * .55)); }); } };
}
Object.assign(window, { W, H, NS, clamp, lerp, eio, eo, rnd, S, poly, grad, uid, C, POSES, mixPose, figure, vignette, redLight, tint, dust });
