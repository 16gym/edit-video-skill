// The stage, and seven graphics already drawn in the look. plan.json says which, when and with what words.
// Layers, back to front: #room, #wall (behind the speaker), #speaker, #front (over the speaker), #hand.
// HyperFrames pieces go in the #wall-html or #front-html slot of index.html. FINGER(t) = [x, y] of the fingertip, or null.
const W = 1920, H = 1080, WHITE = '#fff', TAU = Math.PI * 2;
const canvas = (w = W, h = H) => Object.assign(document.createElement('canvas'), { width: w, height: h });
const layer = Object.fromEntries(['room', 'wall', 'speaker', 'front', 'hand'].map(id => [id, document.getElementById(id).getContext('2d')])), all = canvas(), under = all.getContext('2d'); // `under` = what the glass bends
let x = layer.wall; const tmp = canvas(), y = tmp.getContext('2d', { willReadFrequently: true });
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, k) => a + (b - a) * k, ramp = (t, a, d) => clamp((t - a) / d);
const out = k => 1 - (1 - k) ** 4, io = k => k < .5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2, soft = k => k * k * (3 - 2 * k);
const spring = k => k <= 0 ? 0 : 1 - Math.exp(-6.2 * k) * Math.cos(5.2 * k); // one soft settle, about 6% over
const { fps: FPS, frames: FRAMES, points: tip, scenes: SCENES } = window.TRACK; let P, O, L0 = 985, R0 = 1880; // the open wall runs from x = L0 to R0: "wall" in plan.json
const mix = k => `rgb(${O.map(v => Math.round(lerp(255, v, k)))})`; // white to accent
const font = (px, ls = -.035, wt = 800) => { x.font = `${wt} ${px}px Manrope8`; x.letterSpacing = `${px * ls}px`; x.textBaseline = 'alphabetic'; x.textAlign = 'left'; };
const width = (s, px, ls) => { font(px, ls); return x.measureText(s).width; };
const shade = on => { x.shadowColor = on ? 'rgba(40,18,0,.30)' : 'transparent'; x.shadowBlur = on ? 30 : 0; x.shadowOffsetY = on ? 6 : 0; };
const stay = (t, a, b, fade = .35) => 1 - io(ramp(t, a ?? 1e9, fade)); // 1 while up, 0 once gone
const finger = t => { const p = t * FPS, i = Math.floor(p), a = tip[i], b = tip[i + 1]; return a && b ? [lerp(a[0], b[0], p - i), lerp(a[1], b[1], p - i)] : a || b || null; };

const cache = new Map();
function img(dir, f) { const k = `assets/${dir}/${String(f).padStart(6, '0')}.jpg`; if (!cache.has(k)) { const i = new Image(); i.src = k; cache.set(k, i.decode().then(() => i)); if (cache.size > 12) cache.delete(cache.keys().next().value); } return cache.get(k); }
function cutout(frame, mask, lo, hi) { // the frame, with the mask as its alpha
  y.globalCompositeOperation = 'copy'; y.drawImage(mask, 0, 0, W, H); const m = y.getImageData(0, 0, W, H); y.drawImage(frame, 0, 0, W, H); const d = y.getImageData(0, 0, W, H);
  for (let i = 0; i < m.data.length; i += 4) d.data[i + 3] = clamp((m.data[i] - lo) / (hi - lo)) * 255; y.putImageData(d, 0, 0); return tmp; }

// ---- words: thin letters on the wall; one dot leaves his fingertip and bounces them bold. It ends as the dot of an i, or as a full stop.
const lay = canvas(), q = lay.getContext('2d'), acc = canvas(), ax = acc.getContext('2d'), DOTLESS = '\u0131', dip = u => u <= 0 ? 0 : 34 * Math.exp(-5.5 * u) * Math.sin(13 * u);
function wordsSetup(g) { const X = g.x ?? L0 + 7; let S = g.size ?? 214; for (const w of g.lines) S = Math.min(S, S * (R0 - X) / width(w + (w.includes('i') ? '' : '.'), S, -.034)); let T0 = .24; g.S = S; g.X = X; g.hits = [];
  g.L = g.lines.map((w, n) => { const last = n === g.lines.length - 1, rtl = n % 2 === 1 && w.includes('i'), order = [...w].map((_, i) => rtl ? w.length - 1 - i : i), land = order.filter(i => w[i] === 'i').pop() ?? -1, at = [], end = last && land >= 0 ? order.indexOf(land) : order.length - 1;
    const L = { w: [...w].map((l, i) => i === land ? DOTLESS : l), y: (g.y ?? (g.lines.length > 1 ? 322 : 440)) + n * S * 1.14, at, land, start: T0 }; if (n) T0 += .27 - .19; let p = 0, t = T0; at[order[0]] = t; g.hits.push([L, order[0], t]);
    while (p < end) { let nx = Math.min(p + 2, end); const li = order.indexOf(land); if (li > p && li < nx) nx = li; for (let j = p + 1; j <= nx; j++) at[order[j]] = t + .19 * (j - p) / (nx - p); t += .19; p = nx; g.hits.push([L, order[p], t]); }
    for (let j = p + 1; j < order.length; j++) at[order[j]] = t + .085 * (j - p); L.up = n ? L.start - .57 : -.05; T0 = t + .19; if (land < 0 && last) g.stop = L; return L; }); }
function wordsLayer(g, t) { const S = g.S, R = S * .098;
  for (const L of g.L) { let X = g.X; L.p = L.w.map((l, i) => { const wt = Math.round(lerp(230, 800, out(ramp(t, L.at[i], .32)))); q.font = `${wt} ${S}px Manrope8`; const w = q.measureText(l).width - .034 * S, hit = g.hits.some(h => h[0] === L && h[1] === i), o = { l, wt, x: X, c: X + w / 2 + .017 * S - 3, e: out(ramp(t, L.up + i * .035, .45)), d: dip(t - L.at[i]) * (hit ? 1 : .5) }; X += w; return o; }); L.end = X;
    q.fillStyle = WHITE; for (const o of L.p) { if (o.e <= 0) continue; q.save(); q.beginPath(); q.rect(0, L.y - S * 1.07, W, S * 1.07 + S * .33 * o.e); q.clip(); q.font = `${o.wt} ${S}px Manrope8`; q.fillText(o.l, o.x, L.y + 1.17 * S * (1 - o.e) + o.d); q.restore(); } }
  const tall = 'bdfhklt', dot = (a, b, r) => { q.fillStyle = `rgb(${O})`; q.beginPath(); q.arc(a, b, r, 0, TAU); q.fill(); }, spot = ([L, i], ride) => { const o = L.p[i], isI = o.l === DOTLESS; return [o.c + (o.l === 't' ? 5 : 0), L.y - (isI ? .70 : o.l === 't' ? .70 : tall.includes(o.l) ? .74 : .565) * S - (isI ? 0 : R + 2) + (ride ? o.d : 0)]; };
  const hop = (a, b, s, h) => [lerp(a[0], b[0], s), lerp(a[1], b[1], s) - 4 * h * s * (1 - s)], hits = g.hits, n = hits.length, f = finger(g.at + .05), from = f ? [f[0], f[1] - 40] : [g.X + 160, g.L.at(-1).y + 120], size = R * out(ramp(t, 0, .2));
  for (const [L, i, at] of hits) if (i === L.land && L !== hits[n - 1][0] && t >= at) dot(...spot([L, i], true), R);
  if (t < hits[0][2]) return dot(...hop(from, spot(hits[0]), ramp(t, 0, hits[0][2]), 110), size);
  let i = 0; while (i < n - 1 && t >= hits[i + 1][2]) i++; if (i < n - 1) return dot(...hop(spot(hits[i]), spot(hits[i + 1]), ramp(t, hits[i][2], hits[i + 1][2] - hits[i][2]), hits[i][0] !== hits[i + 1][0] ? 70 : i === n - 2 ? 95 : 80), size);
  if (!g.stop) return dot(...spot(hits[n - 1], true), R); dot(...hop(spot(hits[n - 1]), [g.stop.end + R * 1.5, g.stop.y - R], ramp(t, hits[n - 1][2], .24), 60), R); }
function words(g, t) { const a = 1 - soft(ramp(t, g.out ?? 1e9, .38)), s = t - g.at; if (s <= 0 || a <= 0) return; ax.clearRect(0, 0, W, H); ax.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 6; i++) { q.clearRect(0, 0, W, H); wordsLayer(g, Math.max(.001, s + (i / 6 - .4) * .5 / FPS)); ax.globalAlpha = 1 / 6; ax.drawImage(lay, 0, 0); } ax.globalCompositeOperation = 'source-over'; // six thin slices = motion blur
  x.save(); x.globalAlpha = a; x.shadowColor = 'rgba(40,18,0,.38)'; x.shadowBlur = 22; x.shadowOffsetY = 8; x.drawImage(acc, 0, 0); x.restore(); }

// ---- bars: his fingertip pulls them out of the anchor; each stops at its own length. No hand in the shot: they pull themselves.
function bars(g, t) { const e = 1 - stay(t, g.out), D = g.dir ?? -1, A = g.anchor ?? (D < 0 ? 1470 : L0), land = g.land ?? g.at + 1.4; if (t < g.at || e >= 1) return; const top = Math.max(...g.rows.map(r => r.value)), px = (g.reach ?? (D < 0 ? A - 385 : R0 - A)) / top;
  let m = 0, seen = false; for (let u = g.at; u <= Math.min(t, land); u += 1 / 60) { const f = finger(u); if (f) { seen = true; m = Math.max(m, (f[0] - A) * D); } } if (!seen || D > 0 && !g.hand_on_top) m = io(ramp(t, g.at, land - g.at)) * (top * px + 90); if (t >= land) m = 1e4; const go = soft(clamp(m / 90)); if (go <= 0) return;
  x.save(); g.rows.forEach((r, i) => { const Y = (g.y ?? 196) + i * (g.rows.length > 3 ? 190 : 250), full = r.value * px, len = clamp(m, 0, full), hue = r.accent ? io(clamp((m - full) / 90)) : 0, w = Math.max(12, len), edge = D < 0 ? A : A + w;
    x.globalAlpha = (1 - e) * go; shade(1); x.fillStyle = mix(hue); x.beginPath(); x.roundRect(D < 0 ? A - w : A, Y, w, 96, 16); x.fill(); x.fillStyle = WHITE; font(54, -.02); x.textAlign = D < 0 ? 'right' : 'left'; const n = (g.prefix ?? '') + Math.round(len / px).toLocaleString('en');
    if (D > 0) { const room = R0 - A - x.measureText((g.prefix ?? '') + r.value.toLocaleString('en') + (g.unit ?? '')).width * 1.95 - 24, long = x.measureText(r.label).width; if (long > room) font(54 * room / long, -.02); } x.fillText(r.label, A, Y - 24); x.fillStyle = mix(hue);
    if (D > 0) { font(54, -.02); const u = x.measureText(g.unit ?? '').width; x.fillText(g.unit ?? '', R0 - u, Y - 24); font(104, -.045); x.textAlign = 'right'; x.fillText(n, R0 - u - 6, Y - 24); return; } // no hand: the number stands over the end of its bar
    font(128, -.045); x.fillText(n, edge + 34, Y + 94); const nw = x.measureText(n).width; font(58, -.02); x.fillText(g.unit ?? '', edge + 46 + nw, Y + 94); }); x.restore(); }

// ---- liquid glass: bends what is behind it at the rim, splits colour a little, lit from the top left
const g1 = canvas(1, 1), gx = g1.getContext('2d', { willReadFrequently: true });
function glass(px, py, w, h, r, o = {}) { const M = 60, X = Math.round(px) - M, Y = Math.round(py) - M, GW = Math.round(w) + 2 * M, GH = Math.round(h) + 2 * M; g1.width = GW; g1.height = GH; gx.filter = 'blur(5px)'; gx.drawImage(all, X, Y, GW, GH, 0, 0, GW, GH); gx.filter = 'none';
  const src = gx.getImageData(0, 0, GW, GH), S = src.data, dst = gx.createImageData(GW, GH), D = dst.data, cx = px - X + w / 2, cy = py - Y + h / 2, hw = w / 2, hh = h / 2, B = o.bevel ?? 46, tint = o.tint;
  x.save(); x.shadowColor = 'rgba(0,0,0,.42)'; x.shadowBlur = 54; x.shadowOffsetY = 22; x.fillStyle = 'rgba(0,0,0,.5)'; x.beginPath(); x.roundRect(px, py, w, h, r); x.fill(); x.restore();
  const at = (fx, fy, ch) => { const u = clamp(fx, 0, GW - 1.01), v = clamp(fy, 0, GH - 1.01), i = u | 0, j = v | 0, a = u - i, b = v - j, p = (j * GW + i) * 4 + ch; return (S[p] * (1 - a) + S[p + 4] * a) * (1 - b) + (S[p + GW * 4] * (1 - a) + S[p + GW * 4 + 4] * a) * b; };
  for (let j = M - 2; j < GH - M + 2; j++) for (let i = M - 2; i < GW - M + 2; i++) { const dx = i + .5 - cx, dy = j + .5 - cy, qx = Math.abs(dx) - hw + r, qy = Math.abs(dy) - hh + r, ex = Math.max(qx, 0), ey = Math.max(qy, 0), l = Math.hypot(ex, ey), sd = l + Math.min(Math.max(qx, qy), 0) - r; if (sd > .7) continue;
    let nx, ny; if (l > 0) { nx = ex / l * Math.sign(dx); ny = ey / l * Math.sign(dy); } else if (qx > qy) { nx = Math.sign(dx); ny = 0; } else { nx = 0; ny = Math.sign(dy); }
    const d = -sd, k = clamp(1 - d / B), z = k * k * 118, lit = nx * -.55 + ny * -.83, rim = Math.exp(-(((d - 1.6) / 1.5) ** 2)), glow = Math.exp(-d / 13), sp = (Math.max(0, lit) ** 2) * (rim * 1.25 + glow * .42) + (Math.max(0, -lit) ** 2.4) * (rim * 1.1 + glow * .30) + rim * .22, vy = (dy + hh) / h, veil = .20 * (1 - vy) ** 1.6 + .07 + .10 * Math.exp(-(((1 - vy) / .16) ** 2)), p = (j * GW + i) * 4;
    const sw = o.sweep == null ? 0 : .30 * Math.exp(-(((dx + dy * .5 - o.sweep) / 46) ** 2)); let R = at(i - nx * z, j - ny * z, 0), G = at(i - nx * z * 1.14, j - ny * z * 1.14, 1), Bl = at(i - nx * z * 1.22, j - ny * z * 1.22, 2); const lum = .3 * R + .59 * G + .11 * Bl; R = (lum + (R - lum) * 1.2) * 1.16; G = (lum + (G - lum) * 1.2) * 1.16; Bl = (lum + (Bl - lum) * 1.2) * 1.16;
    if (tint) { R = lerp(R, tint[0], tint[3]); G = lerp(G, tint[1], tint[3]); Bl = lerp(Bl, tint[2], tint[3]); } const v = clamp(veil + sp + sw); D[p] = R + (255 - R) * v; D[p + 1] = G + (255 - G) * v; D[p + 2] = Bl + (252 - Bl) * v; D[p + 3] = 255 * clamp(.7 - sd); }
  gx.putImageData(dst, 0, 0); x.drawImage(g1, X, Y); }

// ---- icons: a name from this list, or an SVG path on a 24 x 24 grid ("M4 12 L20 12")
const ICON = {
  card() { x.beginPath(); x.roundRect(-38, -28, 76, 56, 12); x.moveTo(-38, -8); x.lineTo(38, -8); x.moveTo(-22, 12); x.lineTo(0, 12); x.stroke(); },
  sync() { for (const a of [0, Math.PI]) { x.save(); x.rotate(a); x.beginPath(); x.arc(0, 0, 32, -2.75, -.45); x.stroke(); x.beginPath(); x.moveTo(33, -36); x.lineTo(31, -13); x.lineTo(9, -17); x.stroke(); x.restore(); } },
  file() { x.beginPath(); x.moveTo(-26, -36); x.lineTo(10, -36); x.lineTo(28, -18); x.lineTo(28, 36); x.lineTo(-26, 36); x.closePath(); x.stroke(); x.beginPath(); for (const v of [-6, 8, 22]) { x.moveTo(-12, v); x.lineTo(14, v); } x.stroke(); },
  sound() { x.beginPath(); [14, 30, 20, 34, 12].forEach((h, i) => { x.moveTo(-32 + i * 16, -h); x.lineTo(-32 + i * 16, h); }); x.stroke(); },
  scissors() { for (const s of [-1, 1]) { x.beginPath(); x.arc(-22, 18 * s, 11, 0, 7); x.stroke(); x.beginPath(); x.moveTo(-13, 11 * s); x.lineTo(34, -24 * s); x.stroke(); } },
  list() { for (const v of [-22, 0, 22]) { x.beginPath(); x.arc(-27, v, 4, 0, 7); x.fill(); x.beginPath(); x.moveTo(-10, v); x.lineTo(32, v); x.stroke(); } },
  pencil() { x.save(); x.rotate(Math.PI / 4); x.beginPath(); x.moveTo(-10, -38); x.lineTo(10, -38); x.lineTo(10, 20); x.lineTo(0, 38); x.lineTo(-10, 20); x.closePath(); x.moveTo(-10, -22); x.lineTo(10, -22); x.stroke(); x.restore(); },
  check() { x.beginPath(); x.moveTo(-30, 2); x.lineTo(-8, 24); x.lineTo(32, -22); x.stroke(); } };
function icon(name, line, color) { x.save(); x.lineWidth = line; x.lineCap = x.lineJoin = 'round'; x.strokeStyle = x.fillStyle = color; if (ICON[name]) ICON[name](); else { x.scale(3.2, 3.2); x.translate(-12, -12); x.lineWidth = line / 3.2; x.stroke(new Path2D(name)); } x.restore(); }

// ---- cards: glass, one word each, arriving beside the fingertip
function cards(g, t) { const many = g.items.length > 3, h0 = many ? 146 : 184, step = many ? 176 : 262, top = many ? 90 : 218, pad = i => (i.icon ? 158 : 70) + 62; let text = g.size ?? (many ? 72 : 86);
  for (const i of g.items) text = Math.min(text, text * (R0 - L0 - pad(i)) / width(i.word, text, -.03)); const wide = Math.max(...g.items.map(i => pad(i) + width(i.word, text, -.03))), full = Math.max(400, wide), X = g.x ?? Math.max(L0, Math.min(1410, R0 - full));
  g.items.forEach((it, i) => { const s = t - it.at, e = 1 - stay(t, g.out == null ? null : g.out + i * .04); if (s <= 0 || e >= 1) return; const k = spring(s / .85), h = lerp(70, h0, clamp(k * 2.2)), w = Math.max(h, lerp(h0, full, clamp((k - .25) / .75, 0, 1.2))), Y = (it.y ?? top + i * step) + (h0 - h) / 2, ink = it.accent ? '#1d1713' : WHITE;
    x.save(); x.globalAlpha = clamp(s / .12) * (1 - e); glass(X, Y, w, h, Math.min(h / 2, 62), { sweep: lerp(-420, 460, io(ramp(s, .3, .85))), tint: it.accent ? [...O, .86] : null }); x.globalAlpha *= io(ramp(s, .2, .3)); x.beginPath(); x.rect(X, Y, w, h); x.clip(); x.shadowColor = it.accent ? 'transparent' : 'rgba(20,8,0,.45)'; x.shadowBlur = 14; x.shadowOffsetY = 2;
    if (it.icon) { x.save(); x.translate(X + 88, Y + h / 2); icon(it.icon, 8, ink); x.restore(); } x.fillStyle = ink; font(text, -.03); x.fillText(it.word, X + (it.icon ? 158 : 70), Y + h / 2 + text * .337); x.restore(); }); }

// ---- diagram: one thing on top, its parts below, as icons
function diagram(g, t) { const e = 1 - stay(t, g.out), a = g.at; if (t < a || e >= 1) return; const mid = g.x ?? (P.wall ? (L0 + R0) / 2 : 1410), n = g.parts.length, gap = n > 1 ? Math.min(230, (R0 - L0 - 135) / (n - 1)) : 0, half = gap * (n - 1) / 2, xs = g.parts.map((_, i) => mid - half + i * gap), r = Math.min(72, gap ? gap * .44 : 72), y1 = 215, y2 = 585, bus = 400;
  const node = (px, py, k, name, solid) => { if (k <= 0) return; const lift = 18 * (1 - out(k)); x.save(); x.globalAlpha *= out(k); glass(px - r, py - r + lift, 2 * r, 2 * r, 40, { bevel: 34, tint: solid ? [...O, .86] : null }); x.translate(px, py + lift); icon(name, 7, solid ? '#1d1713' : WHITE); x.restore(); };
  x.save(); x.globalAlpha = 1 - io(e); const p = out(ramp(t, a + .15, .45)), s = io(ramp(t, a + .28, .45)), drop = v => s * half < Math.abs(v - mid) - 1 ? 0 : out(ramp(t, a + .5 + (half ? Math.abs(v - mid) / half * .2 : 0), .35)); x.strokeStyle = WHITE; x.lineWidth = 6; x.lineCap = 'round'; shade(1); x.beginPath();
  if (p > 0) { x.moveTo(mid, y1 + r); x.lineTo(mid, lerp(y1 + r, bus, p)); } if (s > 0) { x.moveTo(mid - half * s, bus); x.lineTo(mid + half * s, bus); } for (const v of xs) if (drop(v) > 0) { x.moveTo(v, bus); x.lineTo(v, lerp(bus, y2 - r, drop(v))); } x.stroke();
  node(mid, y1, ramp(t, a, .45), g.top, true); g.parts.forEach((name, i) => node(xs[i], y2, ramp(t, a + .72 + i * .07, .4), name)); x.restore(); }

// ---- stack: words that settle where he points, one at a time. ---- big: one word slides out from behind him
function stack(g, t) { g.items.forEach(it => { const k = ramp(t, it.at, .5), e = 1 - stay(t, g.out); if (k <= 0 || e >= 1) return; x.save(); x.globalAlpha = out(k) * (1 - e); x.translate(-46 * (1 - out(k)), 0); shade(1); font(it.size ?? 190); x.fillStyle = it.accent ? mix(1) : WHITE; x.fillText(it.word, it.x, it.y); x.restore(); }); }
function big(g, t) { const k = ramp(t, g.at, 1), e = ramp(t, g.out ?? 1e9, .4), X = g.x ?? L0; if (k <= 0 || e >= 1) return; let S = g.size ?? 360; S = Math.min(S, S * (R0 - X) / width(g.word, S, -.04)); x.save(); x.beginPath(); x.rect(X - 295, 0, W, H); x.clip(); x.globalAlpha = 1 - io(e); x.translate(-900 * (1 - out(k)) + 30 * e ** 3, 0); shade(1); x.fillStyle = WHITE; font(S, -.04); x.fillText(g.word, X, g.y ?? 500); x.restore(); }

// ---- terminal: types one command, then ticks off what it does
function terminal(g, t) { const k = ramp(t, g.at - .35, .5); if (k <= 0) return; const MONO = 'Consolas, Menlo, monospace', X = g.x ?? L0, Y = g.y ?? 620, w = Math.min(860, R0 - X), h = g.ticks?.length ? 268 : 200, gone = stay(t, g.out); x.save(); x.globalAlpha = out(k) * gone; x.translate(0, 40 * (1 - out(k)));
  x.shadowColor = 'rgba(0,0,0,.5)'; x.shadowBlur = 60; x.shadowOffsetY = 24; x.fillStyle = '#15110e'; x.beginPath(); x.roundRect(X, Y, w, h, 22); x.fill(); shade(0); x.fillStyle = '#241d18'; x.beginPath(); x.roundRect(X, Y, w, 58, [22, 22, 0, 0]); x.fill(); ['#ff5f57', '#febc2e', '#28c840'].forEach((f, i) => { x.fillStyle = f; x.beginPath(); x.arc(X + 34 + i * 32, Y + 29, 9.5, 0, TAU); x.fill(); });
  x.strokeStyle = 'rgba(255,255,255,.16)'; x.lineWidth = 2; x.beginPath(); x.roundRect(X + 1, Y + 1, w - 2, h - 2, 21); x.stroke(); x.letterSpacing = '0px'; x.textBaseline = 'alphabetic'; x.textAlign = 'left';
  const s = g.command, first = s.split(' ')[0].length; let z = 52; x.font = `700 ${z}px ${MONO}`; z = Math.min(z, z * (w - 80) / (x.measureText('0').width * (s.length + 3))); x.font = `700 ${z}px ${MONO}`; const cw = x.measureText('0').width, n = Math.floor(ramp(t, g.at, .95) * s.length + .001), by = Y + 142, tx = X + 40 + cw * 2;
  x.fillStyle = 'rgba(255,255,255,.5)'; x.fillText('>', X + 40, by); x.fillStyle = mix(1); x.fillText(s.slice(0, Math.min(n, first)), tx, by); x.fillStyle = WHITE; x.fillText(s.slice(first, Math.max(first, n)), tx + cw * first, by); if (n < s.length || (t * 2 | 0) % 2 === 0) x.fillRect(tx + cw * n + 5, by - z * .79, cw * .82, z);
  const ticksLong = (g.ticks ?? []).reduce((a, v) => a + v.length + 2.9, 0); let z2 = 54; x.font = `400 54px ${MONO}`; z2 = Math.min(54, 54 * (w - 70) / (ticksLong * x.measureText('0').width || 1)); x.font = `400 ${z2}px ${MONO}`; const c2 = x.measureText('0').width; let u = X + 40; (g.ticks ?? []).forEach((v, i) => { x.globalAlpha = out(k) * gone * out(ramp(t, g.at + 1.12 + i * .13, .3)); x.fillStyle = '#4fd67a'; x.fillText('\u2713', u, Y + 218); x.fillStyle = 'rgba(255,255,255,.86)'; x.fillText(v, u + c2 * 1.7, Y + 218); u += c2 * (v.length + 2.9); }); x.restore(); }

const WALL = { words, diagram, stack, big }, FRONT = { bars, cards, terminal }, starts = g => g.at ?? Math.min(...g.items.map(i => i.at)); let LIGHT; // when the room goes dark, and when it is bright again, for each scene
window.FINGER = finger;
const ready = (async () => { const f = await fetch('plan.json'); if (!f.ok) throw Error('plan.json is missing'); P = await f.json(); O = (P.accent ?? '#ffb257').match(/\w\w/g).map(h => parseInt(h, 16)); [L0, R0] = P.wall ?? [L0, R0];
  LIGHT = SCENES.map(([a, b]) => { const g = P.graphics.filter(g => starts(g) >= a / FPS && starts(g) < b / FPS); return [Math.min(...g.map(starts)), Math.max(...g.map(g => g.out ?? 1e9))]; });
  await Promise.all([230, 800].map(w => document.fonts.load(`${w} 100px Manrope8`, 'abcdefghijklmnopqrstuvwxyz\u01310123456789'))); for (const g of P.graphics) { if (g.type === 'html') continue; if (!WALL[g.type] && !FRONT[g.type]) throw Error(`unknown graphic type: ${g.type}`); if (g.type === 'words') wordsSetup(g); } })();
async function renderAt(time) { await ready; const f = clamp(Math.round(time * FPS), 0, FRAMES - 1), t = f / FPS, now = SCENES.findIndex(([a, b]) => f >= a && f < b); if (now < 0) { for (const k in layer) layer[k].clearRect(0, 0, W, H); return; } // between scenes the cut plays as it is
  const up = P.graphics.filter(g => t >= starts(g) - .4 && t < (g.out ?? 1e9) + 1);
  const [fr, person, ha] = await Promise.all([img('frames', f), img('person', f), tip[f] && up.some(g => g.type === 'bars' || g.hand_on_top) ? img('hand', f) : 0]); for (const k in layer) { x = layer[k]; x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; shade(0); x.clearRect(0, 0, W, H); }
  layer.room.drawImage(fr, 0, 0, W, H); const [dark, bright] = LIGHT[now], dim = soft(ramp(t, dark - .06, .5)) * (1 - soft(ramp(t, bright + .1, .5))); if (!dim) return; layer.room.fillStyle = `rgba(26,12,4,${(P.dim ?? .36) * dim})`; layer.room.fillRect(0, 0, W, H);
  under.drawImage(layer.room.canvas, 0, 0); x = layer.wall; for (const g of up) WALL[g.type]?.(g, t); under.drawImage(layer.wall.canvas, 0, 0);
  layer.speaker.drawImage(cutout(fr, person, 20, 235), 0, 0); under.drawImage(layer.speaker.canvas, 0, 0); x = layer.front; for (const g of up) FRONT[g.type]?.(g, t);
  if (ha) layer.hand.drawImage(cutout(fr, ha, 50, 205), 0, 0); }
window.renderAt = renderAt; let last = Promise.resolve();
window.addEventListener('hf-seek', e => { const t = e.detail.time; last = last.then(() => renderAt(t)); e.detail.waitUntil(last); });
