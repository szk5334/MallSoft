// ---------- photos ----------
// Photo mode (☰ → Photo, or 📷 on the bar): the bar and the dock step aside, the game waits, and the robots step out of
// the picture (their squares stay, showing their heads). The scroll bar stays, to pick a bay. A photo is the floor on
// screen, or the whole floor (every bay side by side, the clearance rack under Bay 1 only), with a strip under it
// stamped with the day and what's true of the floor; it goes to the phone's share sheet, or is saved where there's none.
let PHOTO = null; // photo mode: { whole }
// the stamp: the day, then what's true of the floor now
function stampText() {
  const t = [`Day ${dayNo()}`], n = TD.whole.size;
  if (TD.spot) t.push('Spotless');
  if (TD.conn) t.push('Connected');
  if (n) t.push(`${n} whole color${n > 1 ? 's' : ''}`);
  return t.join(' · ');
}
const stampH = () => Math.round(Math.max(16, S * 0.36));
// the stamp's text in its strip (sh tall, at y), its right end at x
function drawStamp(g, x, y, sh) {
  const fs = Math.round(sh * 0.66); g.font = `700 ${fs}px system-ui`; g.textAlign = 'right'; g.textBaseline = 'middle';
  g.fillStyle = TH.btxt; g.fillText(stampText(), x, y + sh / 2 + 0.5);
}
// The floor drawn afresh on a canvas of its own, u pixels a CSS px: the columns on screen, or (whole) every bay side by
// side. The drawing functions draw where the floor sits on screen, so each bay is drawn with the view set to it and
// shifted into place. Piles are drawn at rest unless o.live (popping, shaking, in flight, as on screen). o.bots: the
// robots drawn in (else they've stepped out); o.tidy: a moment's glows over it (its lists, view/floor.js drawTidy);
// o.stamp false: no strip; o.read: the canvas is read back often (a GIF's frames); o.c: the canvas to draw on.
function floorShot(u, whole, o = {}) {
  const cols = whole ? W : BAY, fw = cols * S + 2 * BG_M, fh = H * S + 2 * BG_M, sh = o.stamp === false ? 0 : stampH();
  const c = o.c || document.createElement('canvas'), cw = Math.round(fw * u), chh = Math.round((fh + sh) * u);
  if (c.width !== cw || c.height !== chh) { c.width = cw; c.height = chh; }
  const g = c.getContext('2d', { willReadFrequently: !!o.read });
  const keep = [ctx, VIEWF, VIEW, DPR, robotsOut, shotStill];
  ctx = g; DPR = u; robotsOut = !o.bots; shotStill = !o.live;
  try {
    const x0 = OX - BG_M, y0 = OY - BG_M;
    g.setTransform(u, 0, 0, u, -x0 * u, -y0 * u); g.fillStyle = TH.page; g.fillRect(x0, y0, fw, fh + sh);
    const bays = whole ? Math.ceil(W / BAY) : 1;
    for (let b = 0; b < bays; b++) {
      VIEWF = whole ? b * BAY : keep[1]; VIEW = Math.round(VIEWF);
      const rack = !whole || b === 0, n = whole ? Math.min(BAY, W - b * BAY) : BAY;
      g.setTransform(u, 0, 0, u, (b * BAY * S * +whole - x0) * u, -y0 * u);
      g.save(); g.beginPath(); g.rect(OX, OY, n * S, H * S); g.clip();
      fieldArt(rack, false); drawEtch(rack);
      clipFloor(); for (const k of visK()) if (rack || k < FN) drawSpot(k);
      bothBots(drawSquare); drawUlds(); drawSigns();
      if (o.tidy) drawTidy(o.tidy);
      if (o.bots) bothBots((r, s) => { if (botLv(r)) drawRobot(r, s); });
      g.restore(); g.restore();
    }
    g.setTransform(u, 0, 0, u, -x0 * u, -y0 * u);
    bevel(Math.round(OX), Math.round(OY), Math.round(cols * S), Math.round(H * S), true);
    if (sh) drawStamp(g, OX + cols * S - 6, y0 + fh, sh);
  } finally { [ctx, VIEWF, VIEW, DPR, robotsOut, shotStill] = keep; }
  return c;
}
// a photo's size: twice the screen's CSS px (the screen's own sharpness on most phones)
const PHOTO_U = 2;
const photoName = whole => `Stockroom day ${dayNo()}${whole ? ' whole floor' : ''}`;

// ---------- photo mode ----------
function photoOpen() {
  if (!G || PHOTO || REC) return;
  if (ovOpen()) closeOv(); if (stoOpen()) storeSlide(0);
  disarm();
  PHOTO = { whole: false }; robotsOut = true; gest = null; chipHide();
  document.body.classList.add('photo'); photoRender(); floorDirty(); sTick();
}
function photoClose() {
  if (!PHOTO) return;
  PHOTO = null; robotsOut = false;
  document.body.classList.remove('photo'); $('#pho').classList.add('hidden'); floorDirty();
}
function photoRender() {
  const p = $('#pho'), wide = W > BAY;
  p.innerHTML = `<h4>${ic('camera')} Photo</h4>
    ${wide ? `<div class="seg" id="phW"><button data-w="0"${PHOTO.whole ? '' : ' class="on"'}>On screen</button><button data-w="1"${PHOTO.whole ? ' class="on"' : ''}>Whole floor</button></div>` : ''}
    <div class="phs" id="phS">${stampText()}</div>
    <div class="row"><button class="big" id="phP">${ic('camera')} Take the photo</button><button id="phX">Done</button></div>
    <div class="row phg"><span>A GIF while you play</span><button id="phG5">5 s</button><button id="phG10">10 s</button></div>`;
  p.classList.remove('hidden');
  $('#phX').onclick = () => { sTick(); photoClose(); };
  $('#phP').onclick = photoTake;
  $('#phG5').onclick = () => recStart(5, PHOTO.whole); $('#phG10').onclick = () => recStart(10, PHOTO.whole);
  const pw = $('#phW'); if (pw) pw.onclick = e => { const b = e.target.closest('[data-w]'); if (!b) return; PHOTO.whole = b.dataset.w === '1'; sTick(); photoRender(); };
}
// the shutter: a white flash over the floor and a click
function shutter() {
  beep(2600, 0.02, 'square', 0.02); beep(900, 0.05, 'triangle', 0.03, 1, 0.03);
  if (calm()) return;
  const f = document.createElement('div'); f.className = 'phflash';
  Object.assign(f.style, { left: OX + 'px', top: OY + 'px', width: BAY * S + 'px', height: H * S + 'px' });
  fxLayer().appendChild(f); setTimeout(() => f.remove(), 450);
}
function photoTake() {
  const whole = PHOTO.whole; shutter();
  floorShot(PHOTO_U, whole).toBlob(b => { if (b) shareFile(b, photoName(whole) + '.png', 'Stockroom'); }, 'image/png');
}
on('#phoB', () => { if (REC) { recEnd(); return; } if (menuUp && ovOpen()) closeOv(); if (ovOpen()) return; photoOpen(); });

// ---------- the big moments: a 📷 prompt ----------
// The connected floor, Spotless and a whole color each keep the floor as it was (robots out, a photo of it at once)
// and the moment's own glows and sparkles; once the glow is over a 📷 chip sits at the floor's top-right corner for
// 8 s. A tap: a card with the photo, or a GIF of the glow (the moment played again offscreen over the kept floor, 12
// frames a second; nothing records while you play). A press and drag moves the chip instead (CHIP_DRAG px before it
// follows the finger), and it doesn't open the card; held, it doesn't fade, and let go its 8 s start again. Where it
// was dragged to is kept on the phone (stockroom.phc, its top-left as shares of the screen) for the chips after,
// kept on screen.
let MKEEP = null;
const CHIP_S = 8, MOMENT_MAX = 6;
const KIND_NAME = { connected: 'The connected floor', spotless: 'Spotless', whole: 'A whole color' };
function momentKeep(kind, g0, f0, cols) {
  if (PHOTO) return;
  const glow = TD.glow.slice(g0).map(g => ({ ...g })), fx = TD.fx.slice(f0).map(f => ({ ...f })), wash = kind === 'connected' && TD.wash ? { ...TD.wash } : null;
  let dur = 0; for (const e of [...glow, ...fx, ...(wash ? [wash] : [])]) dur = Math.max(dur, e.max - e.t);
  dur = Math.min(MOMENT_MAX, dur);
  const name = kind === 'whole' && cols.length ? `${cap1(COLOR_NAMES[cols[0]])}, whole` : KIND_NAME[kind];
  MKEEP = { kind, name, day: dayNo(), vf: VIEWF, glow, fx, wash, dur: Math.max(1, dur), stamp: stampText(), snap: floorShot(PHOTO_U, false), gif: null };
  chipShow(MKEEP.dur);
}
let chipT = 0;
const CHIP_Z = 44, CHIP_DRAG = 8, CHIP_KEY = 'stockroom.phc';
function chipHide() { clearTimeout(chipT); chipT = 0; const c = $('#phC'); if (c) c.remove(); }
// the chip's top-left: where it was last dragged to, else the floor's top-right corner; on screen either way
function chipAt() {
  const W = innerWidth, H = innerHeight, k = (store.get(CHIP_KEY) || '').split(',').map(Number);
  const x = k.length === 2 && k.every(isFinite) ? k[0] * W : OX + BAY * S - CHIP_Z - 4, y = k.length === 2 && k.every(isFinite) ? k[1] * H : OY + 4;
  return [Math.round(Math.max(0, Math.min(W - CHIP_Z, x))), Math.round(Math.max(0, Math.min(H - CHIP_Z, y)))];
}
function chipShow(after) {
  chipHide();
  const b = document.createElement('button'); b.id = 'phC'; b.setAttribute('aria-label', 'Share this moment'); b.innerHTML = ic('camera');
  const [x, y] = chipAt();
  Object.assign(b.style, { left: x + 'px', top: y + 'px', animationDelay: `${calm() ? 0 : after}s, ${calm() ? CHIP_S - 1 : after + CHIP_S - 1}s` });
  let drag = null, moved = false;
  b.addEventListener('pointerdown', e => {
    const r = b.getBoundingClientRect(); drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, dx: e.clientX - r.left, dy: e.clientY - r.top }; moved = false;
    try { b.setPointerCapture(e.pointerId); } catch (er) { }
  });
  b.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return;
    if (!moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < CHIP_DRAG) return;
    if (!moved) { moved = true; clearTimeout(chipT); chipT = 0; b.classList.add('drag'); }
    b.style.left = Math.round(Math.max(0, Math.min(innerWidth - CHIP_Z, e.clientX - drag.dx))) + 'px';
    b.style.top = Math.round(Math.max(0, Math.min(innerHeight - CHIP_Z, e.clientY - drag.dy))) + 'px';
  });
  const up = e => {
    if (!drag || e.pointerId !== drag.id) return; drag = null;
    if (!moved) return;
    // let go: kept where it is, and its 8 s start again
    b.classList.remove('drag'); store.set(CHIP_KEY, `${(parseFloat(b.style.left) / innerWidth).toFixed(4)},${(parseFloat(b.style.top) / innerHeight).toFixed(4)}`);
    b.style.animation = 'none'; void b.offsetWidth; b.style.animation = `phcOut 1s ease-in ${CHIP_S - 1}s forwards`;
    clearTimeout(chipT); chipT = setTimeout(chipHide, CHIP_S * 1000);
  };
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up);
  // a tap opens the card; the click a drag ends with doesn't
  b.onclick = () => { if (moved) { moved = false; return; } ensureAudio(); chipHide(); momentCard(); };
  document.body.appendChild(b);
  chipT = setTimeout(chipHide, ((calm() ? 0 : after) + CHIP_S) * 1000);
}
function momentCard() {
  const m = MKEEP; if (!m || PHOTO) return;
  ov(`<h2>${ic('camera')} ${m.name}</h2><p>${m.stamp}</p>
    <div class="row"><button id="mkP">${ic('camera')} Photo</button><button id="mkG">GIF of the glow</button><button class="big" id="mkX">Close</button></div>`);
  $('#mkX').onclick = closeOv;
  $('#mkP').onclick = () => { sTick(); m.snap.toBlob(b => { if (b) shareFile(b, `Stockroom day ${m.day} ${m.kind}.png`, 'Stockroom'); }, 'image/png'); };
  const gb = $('#mkG'), name = `Stockroom day ${m.day} ${m.kind}.gif`;
  const ready = () => { gb.disabled = false; gb.innerHTML = `${ic('share')} Share the GIF <small>${mbText(m.gif.size)}</small>`; gb.onclick = () => { sTick(); shareFile(m.gif, name, 'Stockroom'); }; };
  if (m.gif) ready();
  else gb.onclick = () => { sTick(); gb.disabled = true; gb.textContent = 'Making the GIF…'; momentGIF(m, () => { if (gb.isConnected) ready(); }); };
}
// the moment as a GIF: the kept floor at the GIF's size, the moment's glows over it frame by frame, a frame a tick
// (so the page keeps answering)
const GIF_U = 1;
function momentGIF(m, then) {
  const w = Math.round(m.snap.width * GIF_U / PHOTO_U), h = Math.round(m.snap.height * GIF_U / PHOTO_U), n = Math.ceil(m.dur * GIF_FPS) + 2;
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true });
  const frame = t => {
    g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(m.snap, 0, 0, w, h);
    const at = e => ({ ...e, t: e.t + t }), live = e => e.t >= 0 && e.t < e.max;
    const L = { glow: m.glow.map(at).filter(live), fx: m.fx.map(at).filter(live), wash: m.wash && live(at(m.wash)) ? at(m.wash) : null };
    const keep = [ctx, VIEWF, VIEW, DPR]; ctx = g; VIEWF = m.vf; VIEW = Math.round(VIEWF); DPR = GIF_U;
    try { g.setTransform(GIF_U, 0, 0, GIF_U, -(OX - BG_M) * GIF_U, -(OY - BG_M) * GIF_U); g.save(); g.beginPath(); g.rect(OX, OY, BAY * S, H * S); g.clip(); drawTidy(L); g.restore(); }
    finally { [ctx, VIEWF, VIEW, DPR] = keep; }
    return g.getImageData(0, 0, w, h).data;
  };
  const samp = []; for (const f of [0.1, 0.35, 0.6, 0.85]) gifSample(frame(m.dur * f), 7, samp);
  const q = gifStart(w, h, gifPalette(samp, [...COLS, '#ffffff', '#ffd23f'].map(hexRGB)));
  let i = 0;
  const tick = () => {
    if (i < n) { gifAdd(q, frame(i / GIF_FPS), gifDelay(i, GIF_FPS)); i++; setTimeout(tick, 0); return; }
    if (q.last) q.last.delay += 80; // a beat on the last frame before it loops
    m.gif = gifEnd(q); then();
  };
  tick();
}

// ---------- the GIF maker ----------
// From photo mode: 5 or 10 s of play, the floor on screen or the whole floor, robots and all. Photo mode closes and the
// game plays on as ever; 📷 on the bar turns red and counts down (a tap stops it early). A frame is taken 12 times a
// second of play (none while the game waits: a card, the menu, the store), written into the GIF as it comes (only
// what changed). The floor on screen is copied from the screen's own layers (the still floor, the moving piles, the
// robots); the whole floor is drawn afresh each frame (floorShot, live), at most REC_W pixels wide.
let REC = null;
const REC_W = 1400;
function recStart(secs, whole) {
  if (!PHOTO) return;
  photoClose(); sTick();
  const cols = whole ? W : BAY, u = whole ? Math.min(GIF_U, REC_W / (cols * S + 2 * BG_M)) : GIF_U, sh = stampH();
  const w = Math.round((cols * S + 2 * BG_M) * u), h = Math.round((H * S + 2 * BG_M + sh) * u), c = document.createElement('canvas'); c.width = w; c.height = h;
  REC = { secs, whole, u, w, h, c, g: c.getContext('2d', { willReadFrequently: true }), t: 0, next: 0, q: null, day: dayNo(), shots: 0 };
  wake();
}
function recFrame() {
  const R = REC, g = R.g;
  if (R.whole) floorShot(R.u, true, { c: R.c, bots: true, live: true, tidy: TD, read: true });
  else {
    const fw = BAY * S + 2 * BG_M, fh = H * S + 2 * BG_M, sh = stampH();
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = TH.page; g.fillRect(0, 0, R.w, R.h);
    for (const l of [cv, MV, RB]) g.drawImage(l, (OX - BG_M) * DPR, (OY - BG_M) * DPR, fw * DPR, fh * DPR, 0, 0, fw * R.u, fh * R.u);
    g.setTransform(R.u, 0, 0, R.u, 0, 0); drawStamp(g, fw - BG_M - 6, fh, sh);
  }
  return g.getImageData(0, 0, R.w, R.h).data;
}
// after each drawing (main/loop.js run): a frame when one is due
const recDue = () => REC && !paused() ? Math.max(0, REC.next - REC.t) : Infinity;
function recStep(dt) {
  const R = REC; if (!R || paused()) return;
  R.t += Math.min(dt, 0.25); // a wake after the game waited doesn't count the wait
  if (R.t + 1e-6 < R.next) return;
  const px = recFrame(), cs = s => Math.round(s * 100); R.shots++;
  if (!R.q) R.q = gifStart(R.w, R.h, gifPalette(gifSample(px, Math.max(9, Math.floor(R.w * R.h / 12000))), [...COLS, '#ffffff', '#ffd23f', BOT_COLS.body, botPal(BOT_HUE({ clink: true })).body].map(hexRGB)));
  const last = R.q.last; if (last) last.delay = cs(R.t) - cs(last.t0);
  gifAdd(R.q, px, 0); if (R.q.last !== last) R.q.last.t0 = R.t;
  R.next = Math.max(R.next + 1 / GIF_FPS, R.t + 0.5 / GIF_FPS); // keeps the pace, with no burst after a slow frame
  if (R.t >= R.secs) recEnd();
}
function recEnd() {
  const R = REC; REC = null; if (!R || !R.q) return;
  R.q.last.delay = Math.max(8, Math.round(R.t * 100) - Math.round(R.q.last.t0 * 100));
  const blob = gifEnd(R.q), name = `Stockroom day ${R.day} ${R.whole ? 'whole floor' : 'floor'}.gif`, secs = Math.round(R.t);
  sChime();
  ov(`<h2>${ic('camera')} Your GIF</h2><p>${secs} s of ${R.whole ? 'the whole floor' : 'the floor'} · ${mbText(blob.size)}</p>
    <div class="row"><button class="big" id="rgS">${ic('share')} Share the GIF</button><button id="rgX">Close</button></div>`);
  $('#rgS').onclick = () => { sTick(); shareFile(blob, name, 'Stockroom'); };
  $('#rgX').onclick = closeOv;
}
