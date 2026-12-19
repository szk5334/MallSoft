// ---------- tidiness ----------
// Tidiness is about the storage floor; the clearance rack is a place of its own, and tiles count for nothing.
// - Sorted: a line all of whose stock is on the storage floor (none in your hands, the box or a robot's arms; the
//   clearance rack left out either way), in the fewest piles (at most one not full), all touching.
// - Scoring groups: for each color (and each picture), its biggest touching group of sorted lines, 2 or more.
// - A whole color: WHOLE_MIN or more lines of it in stock off the rack, every one sorted, its piles one touching group.
// - A rainbow row: a full storage row within one bay whose colors run in rainbow order, either way.
// - Spotless: 4 or more lines on the floor, all sorted, nothing but tiles in your hands or the box, each color one group.
// - The connected floor: CONN_MIN or more piles, every one linked to the next beside it by a shared color or picture.
// The tidy score is what the floor is worth now (TIDY_PAY, each part rounded), so tidying again can't farm it: shown live
// while you put away, banked as the rush opens. Clink works toward the same parts in points (TIDY_POINTS).
const TIDY_PARTS = ['sorted', 'colour', 'picture', 'whole', 'rainbow', 'spotless', 'connected'];
const TIDY_PAY = { sorted: 0.5, colour: 0.5, picture: 0.5, whole: 2.5, rainbow: 2.5, spotless: 5, connected: 5 };
const TIDY_POINTS = { sorted: 1, colour: 1, picture: 1, whole: 5, rainbow: 5, spotless: 10, connected: 10 };
const CONN_MIN = 6;
let WHOLE_MIN = 2;
// (the tests raise it to look at the other moments alone)
const wholeMin = n => { WHOLE_MIN = n; TD.sig = ''; };
// The tidy look's state (parts: the score by part, as last worked out): when it next looks (t), what was true at the last look, the moments' cooldowns, the glows
// and sparkles running (glow, fx), the connected floor's wash and what follows it (later), the floor as it was (pi,
// pc: where a flood starts), things slid by hand since (moved), a put-down from your hands since (put).
const TD = { t: 0, put: false, init: false, sig: '', score: 0, on: {}, sorted: new Set(), cool: new Map(), rows: new Set(), spot: false, whole: new Set(), conn: false,
  fx: [], glow: [], wash: null, later: [], pi: null, pc: null, n: 0, of: 0, log: [], moved: new Set(), gk: new Map() };
const tidyMoved = p => { if (p >= 0) TD.moved.add(p); };
// a put-down by hand asks for a look at once
const tidyPut = () => { TD.put = true; TD.poke = true; };
function tidyReset() {
  Object.assign(TD, { put: false, init: false, sig: '', on: {}, sorted: new Set(), rows: new Set(), spot: false, whole: new Set(), conn: false, fx: [], glow: [], wash: null,
    later: [], pi: null, pc: null, n: 0, of: 0, score: 0, moved: new Set(), gk: new Map() });
  TD.cool.clear();
}
// the touching spots reached from ks through spots ok(j, from)
function flood(ks, ok) {
  const seen = new Set(ks), q = [...ks];
  while (q.length) { const k = q.pop(); for (const j of nbrs(k)) if (!seen.has(j) && ok(j, k)) { seen.add(j); q.push(j); } }
  return seen;
}
const onFloor = j => G.items[j] >= 0 && !isFix(G.items[j]) && !RACKM[j];
// the connected floor: piles side by side link by a shared color or picture; connDepth(k0): every pile reached from k0
// and how many links away
const shareLink = (a, b) => { const x = G.items[a], y = G.items[b]; return colOf(x) === colOf(y) || picOf(x) === picOf(y); };
function connDepth(k0) {
  const d = new Map([[k0, 0]]), q = [k0];
  for (let i = 0; i < q.length; i++) { const k = q[i]; for (const j of nbrs(k)) if (!d.has(j) && onFloor(j) && shareLink(k, j)) { d.set(j, d.get(k) + 1); q.push(j); } }
  return d;
}
const connected = piles => piles.length >= CONN_MIN && connDepth(piles[0]).size === piles.length;
// what's sorted now: the stock, each line's storage spots, what's on the rack
function tidyScan() {
  const st = stockCounts(), spots = {}, rack = {}, on = {};
  for (let k = 0; k < N; k++) {
    const v = G.items[k]; if (v < 0 || isFix(v)) continue;
    if (RACKM[k]) rack[v] = (rack[v] || 0) + G.cnt[k]; else (spots[v] = spots[v] || []).push(k);
  }
  const sorted = new Set();
  for (const id in spots) {
    const p = +id, ks = spots[id]; let n = 0, part = 0;
    for (const k of ks) { n += G.cnt[k]; if (G.cnt[k] < capAt(k)) part++; }
    on[p] = n;
    if ((st[p] || 0) - (rack[p] || 0) !== n || part > 1) continue;
    const all = new Set(ks); if (flood([ks[0]], j => all.has(j)).size === ks.length) sorted.add(p);
  }
  return { st, spots, sorted, on, rack };
}
// the patch of touching sorted things round k0 sharing key (a color, or a picture)
function patchOf(k0, sorted, key = colOf) {
  const c = key(G.items[k0]);
  return [...flood([k0], j => onFloor(j) && sorted.has(G.items[j]) && key(G.items[j]) === c)];
}
// the scoring groups by key: key → {ks: its spots, n: its lines} (a tie goes to the group found first, nearest the top left)
function tidyGroups(sorted, key = colOf) {
  const best = new Map(), done = new Set();
  for (let k0 = 0; k0 < N; k0++) {
    const v0 = G.items[k0]; if (v0 < 0 || RACKM[k0] || done.has(k0) || !sorted.has(v0)) continue;
    const g = key(v0); if (g === -1) continue;
    const ks = flood([k0], j => onFloor(j) && sorted.has(G.items[j]) && key(G.items[j]) === g); for (const k of ks) done.add(k);
    const n = new Set([...ks].map(k => G.items[k])).size;
    if (n >= 2 && !(best.has(g) && best.get(g).n >= n)) best.set(g, { ks, n });
  }
  return best;
}
// a link: two touching piles in the same scoring group (its color's or its picture's)
function linker(sorted) {
  const cg = tidyGroups(sorted), pg = tidyGroups(sorted, picOf);
  const inG = (m, g, k) => !!(m.get(g) && m.get(g).ks.has(k));
  return (a, b) => { const x = G.items[a], y = G.items[b]; return (colOf(x) === colOf(y) && inG(cg, colOf(x), a) && inG(cg, colOf(x), b)) || (picOf(x) >= 0 && picOf(x) === picOf(y) && inG(pg, picOf(x), a) && inG(pg, picOf(x), b)); };
}
// a family: every pile reached from ks link by link
const familyOf = (ks, sorted, link = linker(sorted)) => [...flood(ks, (j, k) => onFloor(j) && link(k, j))];
// rows in rainbow order, each numbered bay × FH + row
const rowSpots = r => { const x0 = Math.floor(r / FH) * BAY, y = r % FH; return Array.from({ length: BAY }, (_, x) => ix(x0 + x, y)); };
function rainbowRows() {
  const out = new Set();
  for (let b = 0; b < W / BAY; b++) for (let y = 0; y < FH; y++) {
    const r = []; for (const k of rowSpots(b * FH + y)) { const v = G.items[k]; if (v < 0) break; const i = RAINBOW.indexOf(colOf(v)); if (i < 0) break; r.push(i); }
    if (r.length === BAY && (r.every((v, i) => !i || v > r[i - 1]) || r.every((v, i) => !i || v < r[i - 1]))) out.add(b * FH + y);
  }
  return out;
}
// everything the tidy look depends on: unchanged, there's nothing new to see or score
const tidySig = () => JSON.stringify([G.items, G.cnt, G.shelf, G.hand, G.box, G.bot && G.bot.carry, G.bot3 && G.bot3.carry, G.xbots.map(b => b.carry),
  G.phase, G.rounds, G.tidy, UV('stack'), lvl('shelves')]);
// the floor as the tidy score sees it
function tidyLook() {
  const { st, spots, sorted, on, rack } = tidyScan(), kinds = Object.keys(spots).length, rows = rainbowRows();
  const piles = Object.values(spots).flat(), link = linker(sorted), by = {};
  for (const k of piles) (by[colOf(G.items[k])] = by[colOf(G.items[k])] || []).push(k);
  const one = {}; for (const b in by) { const all = new Set(by[b]); one[b] = flood([by[b][0]], j => all.has(j)).size === by[b].length; }
  const oneEach = Object.values(one).every(x => x);
  const lines = {}; for (const id in st) { const p = +id; if (isFix(p) || (st[p] || 0) - (rack[p] || 0) <= 0) continue; (lines[colOf(p)] = lines[colOf(p)] || []).push(p); }
  const whole = new Set(); for (const b in lines) if (lines[b].length >= WHOLE_MIN && one[b] && lines[b].every(p => sorted.has(p))) whole.add(+b);
  const spot = kinds >= 4 && sorted.size === kinds && !G.hand.some(v => !isFix(v)) && !G.box.some(([p, m]) => m > 0 && !isFix(p)) && oneEach;
  return { st, spots, sorted, on, kinds, rows, spot, link, piles, whole, by, conn: connected(piles) };
}
// the floor's parts, how many of each: sorted lines, lines in color and picture groups, whole colors, rainbow rows,
// Spotless, connected
function tidyCounts(L) {
  const cg = tidyGroups(L.sorted), pg = tidyGroups(L.sorted, picOf), lines = m => sum([...m.values()], g => g.n);
  return { sorted: L.sorted.size, colour: lines(cg), colourN: cg.size, picture: lines(pg), pictureN: pg.size, whole: L.whole.size, rainbow: L.rows.size, spotless: L.spot ? 1 : 0, connected: L.conn ? 1 : 0 };
}
// how tidy the floor is, in Clink's points
function tidyWorth() { const c = tidyCounts(tidyLook()); return sum(TIDY_PARTS, id => c[id] * TIDY_POINTS[id]); }
// four times a second (and at once after a put-down): the score, and any moments
function tidyEval(dt) {
  TD.t -= dt; if (TD.t > 0) return; TD.t = 0.25;
  const sig = tidySig(); if (TD.init && sig === TD.sig) return; TD.sig = sig;
  const L = tidyLook(), { spots, sorted, on, kinds, rows, spot, link, piles, whole, by, conn } = L, now = performance.now() / 1000;
  TD.n = sorted.size; TD.of = kinds;
  tidyScore(L);
  const pi = TD.pi, pc = TD.pc; TD.pi = G.items.slice(); TD.pc = G.cnt.slice();
  const moved = TD.moved, put = TD.put; TD.moved = new Set(); TD.put = false;
  const grew = p => (on[p] || 0) > (TD.on[p] || 0), placed = Object.keys(on).some(grew) || moved.size > 0 || put;
  const kindsIn = ks => new Set(ks.map(k => G.items[k])).size, gk = new Map(), grp = {};
  // each sorted line's biggest group (its color patch, picture patch or family), to see one slid into a bigger one
  for (const p of sorted) {
    const cp = patchOf(spots[p][0], sorted), sp = picOf(p) >= 0 ? patchOf(spots[p][0], sorted, picOf) : [], fam = familyOf(spots[p], sorted, link);
    grp[p] = { cp, sp, fam }; gk.set(p, Math.max(kindsIn(cp), kindsIn(sp), kindsIn(fam)));
  }
  const look = { sorted, rows, spot, on, gk, whole, conn };
  if (!TD.init) { Object.assign(TD, look, { init: true }); return; }
  const ready = (key, s) => { if ((TD.cool.get(key) || 0) > now) return false; TD.cool.set(key, now + s); return true; };
  // a color made whole has the show (its lines' own moments stand aside); Spotless and the connected floor outdo every
  // other moment (both at once: the flood, then the shimmer)
  const g0 = TD.glow.length, f0 = TD.fx.length;
  const showSpot = spot && !TD.spot && placed && ready('spot', 60), wholeNow = new Set();
  const showConn = conn && !TD.conn && placed && ready('conn', 60), big = showSpot || showConn;
  if (!big) for (const b of whole) if (!TD.whole.has(b) && placed && ready('w' + b, 30)) { wholeNow.add(b); moment('whole', by[b], b); }
  for (const p of sorted) {
    if (big || wholeNow.has(colOf(p))) continue;
    const fresh = !TD.sorted.has(p) && (grew(p) || moved.has(p)), joined = moved.has(p) && TD.sorted.has(p) && gk.get(p) > (TD.gk.get(p) || 1);
    if (!(fresh || joined) || !ready(fresh ? 'k' + p : 'j' + p + ':' + gk.get(p), 10)) continue;
    const { cp, sp, fam } = grp[p];
    if (kindsIn(fam) > Math.max(kindsIn(cp), kindsIn(sp))) moment('family', fam, colOf(p));
    else if (kindsIn(cp) >= 2) moment('patch', cp, colOf(p));
    else if (kindsIn(sp) >= 2) moment('shape', sp, colOf(p));
    else moment('sorted', spots[p], colOf(p));
  }
  if (!showConn) for (const y of rows) if (!TD.rows.has(y) && placed && ready('r' + y, 30)) moment('rainbow', rowSpots(y), 0);
  const after = showConn ? connShow(connStart(piles, pi, pc)) : 0;
  if (showSpot) moment('spotless', piles, 0, after);
  Object.assign(TD, look);
  if (showConn || showSpot || wholeNow.size) momentKeep(showConn ? 'connected' : showSpot ? 'spotless' : 'whole', g0, f0, [...wholeNow]);
}
// The score now: while putting away the change goes to your stars live (not on the day off or over the summary; a
// round banks once; a floor the Night Crew built pays nothing that day); in a rush it's banked.
function tidyScore(L) {
  const c = tidyCounts(L), T = G.tidy;
  // each part: [its stars, how many] (a group's count is its groups; Spotless and the connected floor count 1)
  TD.parts = Object.fromEntries(TIDY_PARTS.map(id => [id, [Math.round(c[id] * TIDY_PAY[id]), id === 'colour' ? c.colourN : id === 'picture' ? c.pictureN : id === 'spotless' || id === 'connected' ? 1 : c[id]]]));
  const n = sum(TIDY_PARTS, id => TD.parts[id][0]);
  TD.score = T.score = n;
  if (G.phase === 'rush') { tidyBank(); return; }
  if (G.phase !== 'stock' || T.at === G.rounds) return;
  if (ncQuiet()) { G.stars -= T.live; T.live = 0; return; }
  G.stars += n - T.live; T.live = n;
}
// the sorted lines' piles, where the tidy pay's stars fly from
function tidyStarSpots() { const { spots, sorted } = tidyScan(), ks = []; for (const p of sorted) ks.push(...spots[p]); return ks; }
// banked as the rush opens: it fills the level bar and counts in the earning average then; the stars fly up from the
// sorted lines' piles, each pile's share by what's in it (none sorted: from the middle of the floor)
function tidyBank() {
  const T = G.tidy, n = T.live; if (!n) return;
  T.live = 0; T.at = G.rounds; G.life += n; gainXP(n);
  if (RS) { RS.stars += n; RS.k.tidy = (RS.k.tidy || 0) + n; }
  sChime();
  const src = tidyStarSpots().map(k => [spotBox(k), G.cnt[k]]);
  if (src.length) fxStarsFrom(shareOut(n, src), false);
  else { const [x, y] = w2s(VIEWF + BAY / 2, 2.5); fxStars(n, { left: x - 60, top: y - 20, width: 120, height: 40 }, false); }
}

// ---------- moments ----------
// Only putting things down sparkles: a moment needs a line's count on the storage floor gone up, a pile slid by hand,
// or anything put down from your hands since the last look. Each glows, sparkles and chimes.
// The chimes are in the key of the song playing (data/music.js's keys; the radio's song while it plays for the game),
// on its major pentatonic (a minor key's relative major), starting in the fifth octave and following the song's speed
// under a soundscape like Vapor's; with no song, G4's. Each color takes a scale step (DEG), so a line's chime is its
// color's note; chords climb the scale from it, each chime rolling in its own time, never on the music's beat.
// Steady play lifts them: every CLIMB_EVERY taps in a row (each within FLOW_STEADY s of the last) the reward chimes
// sit a step higher, up to CLIMB_MAX. And every few minutes of steady play (TWIST_S), one reward chime is the twist:
// an octave up, two notes longer, with three soft high bells drifting after it, never louder than the rest.
const PENTA = [0, 2, 4, 7, 9], DEG = [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11];
const FLOW_STEADY = 3, CLIMB_EVERY = 6, CLIMB_MAX = 4, TWIST_S = [180, 300];
const FLOW = { streak: 0, at: -1e9, steady: 0, twistAt: TWIST_S[0] + Math.random() * (TWIST_S[1] - TWIST_S[0]), twist: false };
document.addEventListener('pointerdown', () => {
  const now = performance.now() / 1000, gap = now - FLOW.at; FLOW.at = now;
  if (gap < FLOW_STEADY) { FLOW.streak++; FLOW.steady += gap; } else FLOW.streak = 0;
  if (FLOW.steady >= FLOW.twistAt) { FLOW.twist = true; FLOW.steady = 0; FLOW.twistAt = TWIST_S[0] + Math.random() * (TWIST_S[1] - TWIST_S[0]); }
}, true);
const climb = () => Math.min(CLIMB_MAX, Math.floor(FLOW.streak / CLIMB_EVERY));
// the key's root (Hz): the song's major pentatonic in the fifth octave, at its playback speed; G4 with none
function keyRoot() {
  const k = typeof RADIO !== 'undefined' && RADIO.on && RADIO.song ? RADIO.song : MP.playing ? mpCur() : null, key = k != null ? SONG_KEY[k] : null;
  if (key == null) return 392;
  const pc = key < 12 ? key : (key - 12 + 3) % 12, rate = (RADIO.on ? scapeOf(RADIO.scape || 'clean').rate : scapeOf(SCAPE).rate) || 1;
  return 523.25 * Math.pow(2, pc / 12) * rate;
}
// scale step k above the root
const keyStep = (k, root = keyRoot()) => root * Math.pow(2, Math.floor(k / 5) + PENTA[((k % 5) + 5) % 5] / 12);
const NOTE = b => keyStep(DEG[clamp(b, 0, NCOL - 1)]);
// a bell: the note with two soft overtones that die sooner
function bell(f, d, v, delay) { beep(f, d, 'sine', v, 1, delay); beep(f * 2, d * 0.45, 'sine', v * 0.35, 1, delay); beep(f * 3, d * 0.25, 'sine', v * 0.12, 1, delay); }
// a reward chime: scale steps from color b's (climbed), rolled gap s apart; the twist takes the one due
function chord(b, steps, d, v, gap, kind = 'sine') {
  const root = keyRoot(), twist = FLOW.twist; FLOW.twist = false;
  const base = DEG[clamp(b, 0, NCOL - 1)] + climb() + (twist ? 5 : 0), st = twist ? [...steps, steps[steps.length - 1] + 2, steps[steps.length - 1] + 4] : steps;
  st.forEach((x, i) => kind === 'sine' ? bell(keyStep(base + x, root), d, v * (twist ? 0.8 : 1), i * gap) : beep(keyStep(base + x, root), d, kind, v, 1, i * gap));
  if (twist) [10, 12, 14].forEach((x, i) => bell(keyStep(base + x, root), 0.9, 0.012, 0.5 + i * 0.18));
}
const colCss = b => COLS[clamp(b, 0, NCOL - 1)];
// each moment's glow (s), sparkles a pile, and chime
const MOMENT = {
  sorted: { glow: 0.9, per: 5, chime: b => chord(b, [0, 5], 0.35, 0.045, 0.06) },
  patch: { glow: 1.4, per: 4, chime: b => chord(b, [0, 2, 4, 5], 0.45, 0.04, 0.06) },
  family: { glow: 1.4, per: 4, chime: b => chord(b, [0, 2, 4, 5, 7, 9], 0.5, 0.036, 0.06) },
  whole: { glow: 1.8, per: 7, chime: b => chord(b, [-5, -3, -1, 0, 2, 4, 5], 0.6, 0.04, 0.07, 'triangle') },
  shape: { glow: 1.4, per: 4, chime: b => chord(b, [0, 3, 5], 0.45, 0.045, 0.07) },
  rainbow: { glow: 1.4, per: 4, chime: () => { const root = keyRoot(); RAINBOW.slice(0, 7).forEach((c, i) => beep(keyStep(DEG[c] + 3, root), 0.3, 'sine', 0.045, 1, i * 0.09)); } },
  spotless: { glow: 1.1, per: 8, chime: (b, dl = 0) => { const root = keyRoot(); [5, 6, 7, 10, 11, 12].forEach((x, i) => beep(keyStep(x, root), 0.5, 'sine', 0.045, 1, dl + i * 0.1)); } },
};
// Spotless's shimmer: the tile colors that shine, in rainbow order, then cream
const SHIMMER = [...RAINBOW, CREAM_B];
const momentLog = kind => { TD.log.push(kind); if (TD.log.length > 50) TD.log.shift(); };
function moment(kind, ks, b, delay = 0) {
  momentLog(kind);
  const m = MOMENT[kind], per = calm() ? 1 : m.per;
  // each pile in its own color (a rainbow row, a shape, a family), or the moment's
  const colAt = k => kind === 'rainbow' || kind === 'shape' || kind === 'family' ? colCss(colOf(G.items[k])) : colCss(b);
  ks.forEach(k => {
    const d = delay + (kind === 'rainbow' ? (kx(k) % BAY) * 0.08 : kind === 'spotless' ? ((kx(k) - VIEW) + ky(k)) * 0.05 : kind === 'whole' ? Math.random() * 0.15 : 0);
    if (kind === 'spotless') {
      // a rainbow band sweeping across the floor: each pile glows through the shimmer's colors in turn, from where the
      // band is as it passes; its sparkles in any of them
      const i0 = ((kx(k) - VIEW) + ky(k)) % SHIMMER.length, n = calm() ? 1 : 4;
      for (let j = 0; j < n; j++) TD.glow.push({ k, c: colCss(SHIMMER[(i0 + j) % SHIMMER.length]), t: -d - j * 0.3, max: m.glow });
      for (let j = 0; j < per; j++) TD.fx.push({ k, c: colCss(SHIMMER[(Math.random() * SHIMMER.length) | 0]), t: -d - j * 0.12, max: 0.9 + Math.random() * 0.8, u: Math.random(), v: Math.random(), vx: (Math.random() - 0.5) * 0.8, vy: -0.4 - Math.random() * 0.6, s: 0.12 + Math.random() * 0.12 });
      return;
    }
    const c = colAt(k);
    TD.glow.push({ k, c, t: -d, max: m.glow });
    for (let j = 0; j < per; j++) TD.fx.push({ k, c, t: -d - j * 0.07, max: 0.9 + Math.random() * 0.6, u: Math.random(), v: Math.random(), vx: (Math.random() - 0.5) * 0.6, vy: -0.4 - Math.random() * 0.5, s: 0.12 + Math.random() * 0.1 });
  });
  m.chime(b, delay);
}
// The connected floor's flood starts from the pile just set down (its line changed or its count rose since the last
// look; on screen first), else any pile on screen, else the first.
function connStart(piles, pi, pc) {
  const fresh = pi && pc && pi.length === G.items.length ? piles.filter(k => G.items[k] !== pi[k] || G.cnt[k] > pc[k]) : [];
  return fresh.find(onView) ?? fresh[0] ?? piles.find(onView) ?? piles[0];
}
// Its show: each pile lights in its own color as the flood reaches it (a step a link, the whole flood within
// CONN_FLOOD s), with sparkles and notes climbing an octave; then a rainbow wash sweeps the floor for CONN_WASH s with a
// chord and a burst of confetti. Returns when the wash starts (Spotless's shimmer follows from there).
const CONN_STEP = 0.07, CONN_FLOOD = 1.8, CONN_WASH = 2.4, CF_CONN = { chips: 220, stars: 16, sparks: 16, lo: 320, hi: 950 };
function connShow(k0) {
  momentLog('connected');
  const d = connDepth(k0), maxD = Math.max(1, ...d.values()), step = calm() ? 0 : Math.min(CONN_STEP, CONN_FLOOD / maxD), lv = [];
  for (const [k, n] of d) {
    const c = colCss(colOf(G.items[k])), t0 = -n * step; if (lv[n] == null) lv[n] = colOf(G.items[k]);
    TD.glow.push({ k, c, t: t0, max: 1.5, fill: true });
    if (!calm()) for (let j = 0; j < 5; j++) TD.fx.push({ k, c, t: t0 - j * 0.05, max: 0.9 + Math.random() * 0.7, u: Math.random(), v: Math.random(), vx: (Math.random() - 0.5) * 0.9, vy: -0.5 - Math.random() * 0.7, s: 0.13 + Math.random() * 0.12 });
  }
  const every = Math.max(1, Math.ceil((maxD + 1) / 16));
  for (let n = 0; n <= maxD; n += every) if (lv[n] != null) beep(keyStep(DEG[clamp(lv[n], 0, NCOL - 1)] + Math.round(5 * n / (maxD + 1))), 0.28, 'triangle', 0.03, 1, n * step);
  const at = maxD * step + 0.2;
  TD.wash = { t: -at, max: CONN_WASH };
  TD.later.push({ t: at, f: () => {
    { const root = keyRoot(); SHIMMER.forEach((c, i) => beep(keyStep(DEG[clamp(c, 0, NCOL - 1)] + 3, root), 0.8, 'sine', 0.03, 1, i * 0.05)); }
    const [x, y] = w2s(VIEWF + BAY / 2, FH / 2); cfBurst(x, y, CF_CONN);
  } });
  wake();
  return at;
}
// the glows' and sparkles' clocks
function tidyAnim(dt) {
  for (const g of TD.glow) g.t += dt; TD.glow = TD.glow.filter(g => g.t < g.max);
  for (const f of TD.fx) f.t += dt; TD.fx = TD.fx.filter(f => f.t < f.max);
  if (TD.wash && (TD.wash.t += dt) >= TD.wash.max) TD.wash = null;
  if (TD.later.length) { for (const e of TD.later) e.t -= dt; const due = TD.later.filter(e => e.t <= 0); TD.later = TD.later.filter(e => e.t > 0); for (const e of due) e.f(); }
}
