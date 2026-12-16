// ---------- the game's step ----------
// The game moves in steps of game time: the effects' own clocks, then (unless a card or the store pauses it, or a
// power-up is waiting) the play clock G.ct, the phase, the rush, the robots.
let boT = 0;
// A power-up waits for a calm moment, so it never lands under a finger mid-move: no finger down on the play screen,
// and none for CALM_S of game time (a touch on a card, the menu or the store doesn't count).
const CALM_S = 0.7, DOWN = new Set(); let calmT = 0;
const calmIn = () => DOWN.size ? Infinity : calmT;
const onPlay = e => !(e.target instanceof Element && e.target.closest('#ov, #sto, #menuB, #stoB'));
addEventListener('pointerdown', e => { if (onPlay(e)) { DOWN.add(e.pointerId); calmT = CALM_S; } }, true);
for (const ev of ['pointerup', 'pointercancel']) addEventListener(ev, e => { if (DOWN.delete(e.pointerId)) calmT = CALM_S; }, true);
function update(dt) {
  tidyAnim(dt); animStep(dt);
  if (ovOpen() || stoOpen() || PHOTO) return;
  calmT = Math.max(0, calmT - dt); goneShow();
  if (levelDue() && !calmIn()) { showLevelUp(); return; }
  G.ct += dt; digLook();
  cardStep(dt);
  tblLockScan(); grapeWait();
  tidyEval(dt);
  boT -= dt; if (boT <= 0) { boT = 0.25; shortCheck(); }
  if (G.phase === 'stock') { if (isFinite(G.phaseT)) { G.phaseT -= dt; if (G.phaseT <= 0) startRush(false); } }
  else if (G.phase === 'rush') stepRush(dt);
  stepBot(dt); clankStep(dt); hintStep(dt);
  saveT += dt; if (saveT > 4 && (G.phase === 'stock' || G.phase === 'down')) { saveT = 0; saveChanged(); }
}

// ---------- waking and sleeping ----------
// The game sleeps until something is due. It wakes for a touch or a key, for the next thing its rules have due (a
// customer arriving, the rack's next sale, a clock's next second, a walled-in pile's next shade, a robot's next
// drawing), and every frame only while something on screen moves (a robot on the move among them; one only bumped is
// drawn 30 times a second). A wake catches the game's time up to now in steps of at most STEP_MAX, draws what changed, and
// sets the next wake: one timer, or one animation frame. Paused (a card, the menu, the store open) the game's time
// stands still; hidden, nothing runs at all.
const STEP_MAX = 0.05, CATCH_MAX = 10;
let last = 0, napT = 0, rafId = 0, running = false;
const paused = () => ovOpen() || (stoO >= 1 && stoTo === 1) || !!PHOTO;
// what moves on screen and needs every frame
const fxQuiet = () => !(POP.size || SQ.size || AIR.size || SHK.size || FL.length || TD.glow.length || TD.fx.length || TD.wash || TD.later.length || CF.length || wideBusy());
const busy = () => fitDirty || !fxQuiet() || drawEvery() === 0 || starsRolling() || stoSliding() || ckBusy();
function frame(now) { rafId = 0; run(now); }
function tick() { napT = 0; run(performance.now()); }
function run(now) {
  running = true;
  const dt = clamp((now - last) / 1000, 0, CATCH_MAX); last = now;
  syncW(); holdCheck(); wideStep(dt);
  steps(dt);
  // the tidy look a put-down or a lifted finger asked for, at once: its glow, sparkle and chime answer the touch, not
  // the next tick of a clock
  if (TD.poke && G) { TD.poke = false; TD.t = 0; tidyEval(0); }
  if (fitDirty) fit(); hud(); draw(); ckDraw(); recStep(dt); cfStep(dt); cfDraw(); audioIdle();
  running = false;
  sleep();
}
const steps = dt => { for (let t = dt; t > 1e-9; t -= STEP_MAX) update(Math.min(STEP_MAX, t)); };
// the game's time while it slept, caught up before whatever woke it (a tap's effects then start from now, and play)
function catchUp(now) {
  if (running || !last) return;
  running = true; const dt = clamp((now - last) / 1000, 0, CATCH_MAX); last = now; steps(dt); running = false;
}
// the next wake, in seconds from now (Infinity: none)
function nextDue() {
  let t = Math.min(audioQuietIn(), botsDue(), fxDue(), recDue());
  if (!clockStill()) t = Math.min(t, clockDue(), rulesDue(), barsDue());
  if (levelDue()) t = Math.min(t, calmIn());
  return t;
}
function sleep() {
  if (napT) { clearTimeout(napT); napT = 0; }
  if (document.hidden || rafId) return; // a frame is already coming: it sets the next wake
  if (busy()) { rafId = requestAnimationFrame(frame); return; }
  warmSoon(); // going to sleep: a quiet moment to make what's still to come (view/warm.js)
  const t = nextDue();
  if (t < 1 / 60) rafId = requestAnimationFrame(frame);
  else if (isFinite(t)) napT = setTimeout(tick, Math.ceil(Math.min(t, 60) * 1000) + 1); // a timer rounds down: wake just after, never before
}
// something changed outside a wake (a touch, a card shut, the view slid): wake at the next frame
function wake() {
  if (napT) { clearTimeout(napT); napT = 0; }
  if (!rafId && !document.hidden) { last = last || performance.now(); rafId = requestAnimationFrame(frame); }
}
// a touch, a key or an effect landing: the game's time catches up first, then it wakes
function wakeNow() { if (!rafId) catchUp(performance.now()); wake(); }
for (const ev of ['pointerdown', 'pointerup', 'keydown']) addEventListener(ev, wakeNow, true);
addEventListener('pointerup', () => { TD.poke = true; }, true);
// hidden: no timer, no frame; back in sight, the game's time starts again from now (it doesn't jump)
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { clearTimeout(napT); napT = 0; if (G && G.phase !== 'sum') save(); return; }
  last = performance.now(); wake();
});

// ---------- what's due ----------
// the next second the bar's clock shows: the phase's countdown where there is one, else the play clock (the two tick
// together, on the phase's second)
function clockDue() {
  if ((G.phase === 'stock' || G.phase === 'rush') && isFinite(G.phaseT)) return secTo(G.phaseT, -1);
  return secTo(G.ct, 1);
}
// seconds until a clock counting up (dir 1) or down (-1) shows its next whole second
const secTo = (t, dir) => { const f = dir > 0 ? Math.floor(t + 1e-6) + 1 - t : t - (Math.ceil(t - 1e-6) - 1); return Math.max(0.001, f); };
// the rules' own countdowns, each at its fastest (waking early is harmless; late isn't)
function rulesDue() {
  let t = Infinity;
  for (const id in G.timed) if (G.timed[id] > 0) t = Math.min(t, secTo(G.timed[id], -1));
  if (G.freezeT > 0) t = Math.min(t, secTo(G.freezeT, -1));
  t = Math.min(t, digDue(), robotsDue(), clankDue(), hintDue());
  if (G.phase === 'rush' && RS) {
    if (RS.selfT != null) t = Math.min(t, RS.selfT);
    if (RS.surprises.length && RS.surprises[0].t >= 0) t = Math.min(t, G.phaseT - RS.surprises[0].t);
    if (RS.early && RS.early.t >= 0) t = Math.min(t, G.phaseT - RS.early.t);
    for (const hs of HS) if (hs.open && !hs.cust) t = Math.min(t, hs.cd / PEAK_MAX);
  }
  return Math.max(0, t);
}
// the effects' own ends: rows that have left the orders list
function fxDue() {
  let t = Infinity; const now = performance.now();
  for (const l of LEAVE) t = Math.min(t, Math.max(0, LEAVE_S - (now - l.t0) / 1000));
  return t;
}
// the robots' next drawing
function botsDue() { const e = drawEvery(); return isFinite(e) ? Math.max(0, e - (performance.now() - drawLast) / 1000) : Infinity; }
// the bar's count of stars rolling up; the store sliding open or shut
const starsRolling = () => starShown != null && starShown < Math.max(0, starHave() - starsAir);
const stoSliding = () => stoTo != null && stoO !== stoTo && stoUsable();
