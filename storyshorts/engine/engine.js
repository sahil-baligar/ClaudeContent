// Stage engine: Studio contract  window.__duration, window.__seek(t), window.__ready.  Story is injected as window.__STORY before __init().
let TL, built = [], overEls = {}, subEls = [], grainCtx;
const F2 = (size, w = 800) => `font-family:Inter,Arial,sans-serif;font-weight:${w};font-size:${size}px`;
window.__init = function (story) {
  TL = story; window.__duration = TL.duration;
  const defs = document.getElementById('defs'), host = document.getElementById('scenes');
  TL.scenes.forEach((sc) => {
    const wrap = S('g'), cam = S('g'); wrap.append(cam); host.append(wrap);
    const b = SCENES[sc.type](sc, { defs }); cam.append(b.root);
    // vignette-free black base so cross-fades go through black
    built.push({ sc, wrap, cam, b });
  });
  const over = document.getElementById('over');
  // HUD
  const hud = S('g'); over.append(hud); overEls.hud = hud;
  // day card
  const card = S('g'); card.append(S('text', { x: 540, y: 650, 'text-anchor': 'middle', fill: '#fff', class: 'cd', style: F2(150, 800) + ';letter-spacing:-3px', filter: '' }, ''), S('rect', { x: 480, y: 702, width: 120, height: 4, fill: C.red }), S('text', { x: 540, y: 768, 'text-anchor': 'middle', fill: '#d9d9de', class: 'co', style: F2(38, 700) + ';letter-spacing:1px' }, 'OF 30')); over.append(card); overEls.card = card;
  // subs
  const subs = document.getElementById('subs');
  TL.subs.forEach((s) => { const d = document.createElement('div'); d.textContent = s.text; d.style.top = ((s.y ?? .72) * 1920 - 46) + 'px'; if (s.color) d.style.color = s.color; d.style.opacity = 0; subs.append(d); subEls.push(d); });
  // grain tile
  const cv = document.getElementById('grain'); grainCtx = cv.getContext('2d'); const id = grainCtx.createImageData(540, 960);
  for (let i = 0; i < id.data.length; i += 4) { const v = 128 + (rnd(i * .37) - .5) * 120; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } grainCtx.putImageData(id, 0, 0);
  window.__ready = document.fonts.ready.then(() => { window.__seek(0); return true; });
};
function drawHud(h, t) {
  hud = overEls.hud; hud.textContent = '';
  if (!h) return;
  if (h.money && window.drawMoney) return drawMoney(hud, h, t);   // heist/money serials (scenes_heist.js)
  const a = clamp((t - h.at) / .3) * (h.end != null ? clamp((h.end - t) / .3) : 1); if (a <= 0) return;
  const stats = h.stats || [], H0 = stats.length ? 330 : 110, g = S('g', { opacity: a });
  g.append(S('rect', { x: 40, y: 150, width: 470, height: H0, rx: 26, fill: C.hudBg }));
  g.append(S('text', { x: 68, y: 218, fill: '#fff', style: F2(40, 800) }, `DAY ${h.day}`), S('text', { x: 68 + (h.day > 9 ? 150 : 124), y: 218, fill: C.hudGrey, style: F2(30, 600) }, '/ ' + (h.of || 30)));
  const vxo = 112 + Math.max(110, Math.max(...stats.map((q) => (q.label || q.k).length)) * 14.6) + 10;
  stats.forEach((s, i) => {
    const y = 292 + i * 62, warn = s.warn;
    if (s.k === 'water') g.append(S('path', { d: `M80,${y - 22} q-14,18 -14,26 a14,14 0 0 0 28,0 q0,-8 -14,-26z`, fill: C.water }));
    else if (s.k === 'food') g.append(S('rect', { x: 64, y: y - 12, width: 32, height: 16, rx: 3, fill: C.food }));
    else if (s.k === 'phone') g.append(S('rect', { x: 62, y: y - 14, width: 32, height: 18, rx: 4, fill: 'none', stroke: warn ? C.redText : C.phoneG, 'stroke-width': 3 }), S('rect', { x: 65, y: y - 11, width: warn ? 4 : 14, height: 12, rx: 2, fill: warn ? C.redText : C.phoneG }));
    else if (s.k === 'items') g.append(S('rect', { x: 66, y: y - 22, width: 28, height: 24, rx: 3, fill: 'none', stroke: C.hudGrey, 'stroke-width': 3 }), S('line', { x1: 66, y1: y - 12, x2: 94, y2: y - 12, stroke: C.hudGrey, 'stroke-width': 3 }));
    else if (s.k === 'doors') g.append(S('rect', { x: 66, y: y - 14, width: 28, height: 20, rx: 3, fill: warn ? C.redText : C.hudGrey }), S('path', { d: `M72,${y - 14} v-8 a8,8 0 0 1 16,0 v8`, fill: 'none', stroke: warn ? C.redText : C.hudGrey, 'stroke-width': 3 }));
    else g.append(S('circle', { cx: 80, cy: y - 6, r: 10, fill: C.hudGrey }));
    g.append(S('text', { x: 112, y: y, fill: C.hudGrey, style: F2(19, 700) + ';letter-spacing:2px' }, (s.label || s.k).toUpperCase()), S('text', { x: Math.max(232, vxo), y: y + 2, fill: warn ? C.redText : '#fff', style: F2(26, 700) }, s.v));
  });
  hud.append(g);
}
function shakeAt(sc, t) { // absolute time t
  const s = sc.shake; if (!s || t < s.from || t > s.to) return [0, 0];
  const e = Math.min(1, (t - s.from) / .3) * Math.min(1, (s.to - t) / .6), a = (s.amp || 14) * e;
  return [Math.sin(t * 47.1) * a + Math.sin(t * 91.7) * a * .5, Math.cos(t * 53.3) * a + Math.sin(t * 77.7) * a * .4];
}
window.__seek = function (t) {
  t = Math.min(t, TL.duration - 1e-3);
  built.forEach(({ sc, wrap, cam, b }) => {
    const on = t >= sc.start && t < sc.end; wrap.style.display = on ? '' : 'none'; if (!on) return;
    const lt = t - sc.start, dur = sc.end - sc.start, k = eio(lt / dur), c = sc.cam || {};
    const z = lerp((c.z || [1, 1])[0], (c.z || [1, 1])[1], c.lin ? lt / dur : k), pan = c.pan || [[0, 0], [0, 0]], o = c.o || [540, 960];
    const px = lerp(pan[0][0], pan[1][0], k), py = lerp(pan[0][1], pan[1][1], k), [sx, sy] = shakeAt(sc, t);
    cam.setAttribute('transform', `translate(${o[0] + px + sx} ${o[1] + py + sy}) scale(${z}) translate(${-o[0]} ${-o[1]})`);
    b.update(lt, dur);
    let a = 1; if (sc.fadeIn) a = Math.min(a, clamp(lt / sc.fadeIn)); if (sc.fadeOut) a = Math.min(a, clamp((dur - lt) / sc.fadeOut));
    wrap.setAttribute('opacity', a);
  });
  // hud
  const h = TL.hud.find((x) => t >= x.at && (x.end == null || t < x.end)); drawHud(h, t);
  // day card
  const cd = TL.cards.find((x) => t >= x.at && t < x.at + x.dur), card = overEls.card;
  if (cd) { const a = clamp((t - cd.at) / .35) * clamp((cd.at + cd.dur - t) / .4); card.setAttribute('opacity', a); card.querySelector('.cd').textContent = cd.day; card.querySelector('.co').textContent = cd.of || 'OF 30'; card.setAttribute('transform', `translate(0 ${(1 - eo((t - cd.at) / .8)) * 10})`); } else card.setAttribute('opacity', 0);
  TL.subs.forEach((s, i) => { const a = clamp((t - s.at) / .12) * (t < s.end ? 1 : 0); subEls[i].style.opacity = a; subEls[i].style.transform = `translateY(${(1 - a) * 10}px)`; });
  document.getElementById('grain').style.transform = `translate(${Math.floor(rnd(Math.floor(t * 24)) * 40) - 20}px,${Math.floor(rnd(Math.floor(t * 24) + 77) * 40) - 20}px)`;
};
