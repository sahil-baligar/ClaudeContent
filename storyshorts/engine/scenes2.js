// Second asset pack (home / street / shopping): car from behind, house front door, grocery items.
// Same contract as scenes.js: builder(p, ctx) -> {root, update(lt, dur)}.

// ---------------------------------------------------------------- grocery item icons for the inventory scene
const _inv = SCENES.inventory;
function groceryItem(it) {
  const g = S('g', { transform: `translate(${it.x} ${it.y}) rotate(${it.rot ?? 0}) scale(${it.s ?? 1})` });
  if (it.k === 'milk') { g.append(poly([[-80, -120], [80, -120], [80, 150], [-80, 150]], { fill: '#f1f3f7' }), poly([[-80, -120], [-50, -190], [50, -190], [80, -120]], { fill: '#d9dde6' }), S('rect', { x: -80, y: -40, width: 160, height: 90, fill: '#3b78d0' }), S('text', { y: 20, 'text-anchor': 'middle', fill: '#fff', style: F(34, 800) }, 'MILK'), S('rect', { x: -26, y: -190, width: 52, height: 14, fill: '#3b78d0' })); }
  else if (it.k === 'bread') { g.append(S('path', { d: 'M-160,60 q-20,-110 60,-130 q90,-50 200,0 q80,20 60,130 q0,40 -40,40 h-240 q-40,0 -40,-40z', fill: '#c88a4a' }), S('path', { d: 'M-90,-50 l30,60 M-20,-62 l30,70 M50,-50 l30,60', stroke: '#9a6428', 'stroke-width': 10, 'stroke-linecap': 'round' }), S('rect', { x: -170, y: 20, width: 340, height: 70, rx: 30, fill: '#b87a3a' })); }
  else if (it.k === 'eggs') { g.append(S('rect', { x: -170, y: -70, width: 340, height: 150, rx: 20, fill: '#b4b0a6' })); for (let r = 0; r < 2; r++) for (let q = 0; q < 3; q++) g.append(S('ellipse', { cx: -100 + q * 100, cy: -20 + r * 66, rx: 38, ry: 30, fill: '#f4ecdc', stroke: '#d8cdb4', 'stroke-width': 3 })); }
  else if (it.k === 'apples') { for (const [x, y, r] of [[-90, 20, 70], [70, 30, 74], [-10, -70, 66]]) g.append(S('circle', { cx: x, cy: y, r, fill: '#c8302a' }), S('circle', { cx: x - 20, cy: y - 22, r: r * .28, fill: '#fff', opacity: .25 }), S('path', { d: `M${x},${y - r} q8,-30 24,-34`, stroke: '#4a3a1a', 'stroke-width': 7, fill: 'none', 'stroke-linecap': 'round' }), S('ellipse', { cx: x + 24, cy: y - r - 20, rx: 22, ry: 10, fill: '#4aa84a', transform: `rotate(-25 ${x + 24} ${y - r - 20})` })); }
  else if (it.k === 'bag') { g.append(poly([[-130, -130], [130, -130], [150, 160], [-150, 160]], { fill: '#c89a62' }), S('rect', { x: -130, y: -150, width: 260, height: 26, fill: '#b58650' }), S('path', { d: 'M-130,-130 l150,100 l130,-100', fill: 'none', stroke: '#9a6e3c', 'stroke-width': 5 })); }
  else if (it.k === 'receipt') { g.append(S('path', { d: 'M-110,-200 h220 v400 l-22,-14 l-22,14 l-22,-14 l-22,14 l-22,-14 l-22,14 l-22,-14 l-22,14 l-22,-14 l-22,14z', fill: '#f2efe6' })); [['TUESDAY 6:40PM', -150], ['MILK  1', -100], ['BREAD  1', -64], ['EGGS  1', -28], ['APPLES  1', 8]].forEach(([t, y]) => g.append(S('text', { x: -90, y, fill: '#444', style: F(22, 600) }, t))); g.append(S('text', { x: -90, y: 90, fill: '#b2272c', style: F(26, 800) }, 'NEXT TUESDAY')); }
  return g;
}
SCENES.inventory = (p, ctx) => {
  const ex = (p.items || []).filter((i) => ['milk', 'bread', 'eggs', 'apples', 'bag', 'receipt'].includes(i.k));
  const rest = { ...p, items: (p.items || []).filter((i) => !ex.includes(i)) };
  const base = _inv(rest, ctx); const g = base.root; const els = ex.map((it) => { const e = groceryItem(it); g.insertBefore(e, g.lastChild); return { e, it }; });
  return { root: g, update(t, dur) { base.update(t, dur); els.forEach(({ e, it }, i) => { const a = eo((t - (it.at ?? 0) - i * .18) / .5); e.setAttribute('opacity', a); }); } };
};

// ---------------------------------------------------------------- car seen from behind at dusk, road streaming toward us
SCENES.car = (p, ctx) => {
  const g = S('g'), defs = ctx.defs, vy = 880;
  g.append(S('rect', { x: -300, y: -300, width: W + 600, height: H + 600, fill: grad(defs, uid('sky'), 'l', [[0, '#1d1530'], [.35, '#5a2e4a'], [.5, '#c8623a'], [.5001, '#17110f'], [1, '#07060a']], { x1: 0, y1: 0, x2: 0, y2: 1 }) }));
  for (let i = 0; i < 14; i++) g.append(S('rect', { x: i * 90 - 20, y: vy - 40 - rnd(i) * 90, width: 70 + rnd(i + 3) * 30, height: 150, fill: '#120d14' }));
  g.append(poly([[-600, 1920], [540 - 18, vy], [540 + 18, vy], [1680, 1920]], { fill: '#1b1a1f' }));
  g.append(poly([[-600, 1920], [540 - 18, vy], [540 - 8, vy], [-300, 1920]], { fill: '#2a2a31', opacity: .6 }));
  const dashes = S('g'); g.append(dashes); const dEls = []; for (let i = 0; i < 9; i++) { const d = poly([[0, 0], [1, 0], [1, 1], [0, 1]], { fill: '#d8c46a' }); dashes.append(d); dEls.push(d); }
  const lamps = S('g'); g.append(lamps); const lEls = []; for (let i = 0; i < 6; i++) { const l = S('g'); l.append(S('rect', { x: -4, y: -380, width: 8, height: 380, fill: '#0b0a0d' }), S('circle', { cx: 0, cy: -380, r: 26, fill: '#ffd28a' }), S('circle', { cx: 0, cy: -380, r: 90, fill: grad(defs, uid('lg'), 'r', [[0, '#ffd28a', .55], [1, '#ffd28a', 0]], {}) })); lamps.append(l); lEls.push(l); }
  const car = S('g'); g.append(car);
  car.append(S('ellipse', { cx: 0, cy: 250, rx: 330, ry: 36, fill: '#000', opacity: .6 }), S('rect', { x: -300, y: 20, width: 600, height: 210, rx: 50, fill: '#a9302a' }), poly([[-220, 20], [-170, -150], [170, -150], [220, 20]], { fill: '#8f2822' }), poly([[-190, 10], [-150, -125], [150, -125], [190, 10]], { fill: '#150f16' }), S('rect', { x: -330, y: 110, width: 660, height: 56, rx: 18, fill: '#7a1f1a' }));
  const hd = figure({ fill: '#e9e7e6', stroke: '#0b0b0d', eyes: 'none', sw: .16 }); car.append(hd.g); hd.draw(POSES.stand, 0, -52, 40, {}); hd.g.removeChild(hd.g.firstChild);
  hd.g.children[1] && 0;
  car.append(S('rect', { x: -285, y: 60, width: 90, height: 38, rx: 10, fill: '#ff3a2a' }), S('rect', { x: 195, y: 60, width: 90, height: 38, rx: 10, fill: '#ff3a2a' }), S('rect', { x: -70, y: 150, width: 140, height: 44, rx: 6, fill: '#e8e4d8' }), S('rect', { x: -330, y: 196, width: 90, height: 60, rx: 14, fill: '#050507' }), S('rect', { x: 240, y: 196, width: 90, height: 60, rx: 14, fill: '#050507' }));
  const gl = grad(defs, uid('tg'), 'r', [[0, '#ff3a2a', .8], [1, '#ff3a2a', 0]], {}); car.append(S('ellipse', { cx: -240, cy: 80, rx: 180, ry: 90, fill: gl }), S('ellipse', { cx: 240, cy: 80, rx: 180, ry: 90, fill: gl }));
  g.append(vignette(defs, .6));
  return {
    root: g, update(t, dur) {
      const sp = (t * .5) % 1;
      dEls.forEach((d, i) => { const k = ((i / 9) + sp) % 1, z = 1 / (1 - k * .93), y = vy + (1920 - vy) * Math.pow(k, 2.2), w = 5 + 34 * Math.pow(k, 2.2), h = 10 + 150 * Math.pow(k, 2.6); d.setAttribute('points', `${540 - w / 2},${y} ${540 + w / 2},${y} ${540 + w / 2},${y + h} ${540 - w / 2},${y + h}`); d.setAttribute('opacity', Math.min(1, k * 4)); });
      lEls.forEach((l, i) => { const k = ((i / 6) + (t * .22)) % 1, side = i % 2 ? 1 : -1, sc = .08 + 1.5 * Math.pow(k, 2.2), x = 540 + side * (30 + 880 * Math.pow(k, 1.9)), y = vy + (1100 - vy) * Math.pow(k, 2.0); l.setAttribute('transform', `translate(${x} ${y}) scale(${sc})`); l.setAttribute('opacity', Math.min(1, k * 5)); });
      car.setAttribute('transform', `translate(540 ${1300 + Math.sin(t * 9) * 3}) scale(1.0)`);
    }
  };
};

// ---------------------------------------------------------------- house front door at night (ajar), groceries in hand
SCENES.housedoor = (p, ctx) => {
  const g = S('g'), defs = ctx.defs;
  g.append(S('rect', { x: -300, y: -300, width: W + 600, height: H + 600, fill: grad(defs, uid('hw'), 'l', [[0, '#0c1224'], [1, '#161c2e']], { x1: 0, y1: 0, x2: 0, y2: 1 }) }));
  for (let y = 0; y < 1500; y += 46) g.append(S('line', { x1: -100, y1: y, x2: 1180, y2: y, stroke: '#232b44', 'stroke-width': 3, opacity: .7 }));
  g.append(S('rect', { x: 330, y: 380, width: 420, height: 800, fill: '#2b3350' }), S('rect', { x: 350, y: 400, width: 380, height: 780, fill: '#05060b' }));
  const door = S('g'); g.append(door);
  const lampOff = S('g'); lampOff.append(S('rect', { x: 770, y: 480, width: 50, height: 90, rx: 8, fill: '#1c2236', stroke: '#2a3150', 'stroke-width': 4 })); g.append(lampOff);
  g.append(S('rect', { x: 250, y: 1180, width: 580, height: 40, fill: '#2d3248' }), S('rect', { x: 200, y: 1220, width: 680, height: 40, fill: '#262b3f' }), S('rect', { x: -100, y: 1260, width: 1280, height: 700, fill: '#0b0c12' }));
  const light = S('g'); g.append(light); light.append(S('rect', { x: 350, y: 400, width: 380, height: 780, fill: grad(defs, uid('hl'), 'l', [[0, '#ffcf8a', .0], [1, '#ffcf8a', .0]], {}) }));
  const fg = figure({ stroke: '#030305', fill: '#c9c7cf', eyes: 'none', sw: .18 }); g.append(fg.g);
  const bags = S('g'); g.append(bags); [[-1, 0], [1, 0]].forEach(([sx]) => { const b = groceryItem({ k: 'bag', x: 0, y: 0 }); b.setAttribute('transform', `translate(${sx * 150} 0) scale(.55)`); bags.append(b); });
  const beam = S('g'); g.append(beam); beam.append(poly([[-200, 1500], [1100, 1200], [1100, 1900], [-200, 1900]], { fill: grad(defs, uid('hb'), 'l', [[0, '#fff3c8', .5], [1, '#fff3c8', 0]], { x1: 0, y1: 0, x2: 1, y2: 0 }), opacity: p.headlights ? 1 : 0 }));
  g.append(vignette(defs, .6));
  return {
    root: g, update(t, dur) {
      const a = clamp((t - (p.openAt ?? .8)) / 1.6) , ang = (p.angle ?? 55) * eio(a) * Math.PI / 180;
      door.textContent = '';
      const hx = 350, top = 400, bot = 1180, w = 380, fw = w * Math.cos(ang), pers = 1 + .12 * Math.sin(ang);
      door.append(poly([[hx, top], [hx + fw, top + 40 * Math.sin(ang) * -1 * 0 + (1 - pers) * 300 * -1 * 0], [hx + fw, bot - (pers - 1) * 0], [hx, bot]], { fill: '#6a2a2a' }));
      door.append(poly([[hx + 12, top + 40], [hx + 12 + (fw - 24) * 1, top + 40], [hx + 12 + (fw - 24), top + 380], [hx + 12, top + 380]], { fill: '#7a3434', opacity: .7 }), S('circle', { cx: hx + fw - 30, cy: 800, r: 12, fill: '#d6b25a' }));
      const dx = (p.stand ?? 190) + Math.sin(t * .9) * 3;
      fg.draw({ ...POSES.stand, aL: [[-.9, 3.0], [-1.1, 4.2]], aR: [[.9, 3.0], [1.1, 4.2]] }, dx, 760, 70, {});
      bags.setAttribute('transform', `translate(${dx} 1120)`); bags.setAttribute('opacity', p.bags === false ? 0 : 1);
      fg.g.setAttribute('opacity', p.noFigure ? 0 : 1);
    }
  };
};
