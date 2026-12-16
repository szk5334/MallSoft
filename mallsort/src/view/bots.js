// ---------- drawing the robots ----------
// The floor's robots on their own canvas (#rb), Clank on his own in the box. Clunk is orange, Clink the same with his
// hue turned, Clank teal (not what they carry). Each robot's colors are turned once (the matrix of CSS's hue-rotate):
// a canvas filter every frame costs a phone dearly.
const BOT_HUE = b => b.clink ? 240 : 0;
const BOT_COLS = { wheel: '#2b2d33', side: '#b85f26', body: '#ef8a3c', bolt: '#3b3f4a', head: '#d8dde6', lamp: '#ffd23f', lampOff: '#6b6450', screen: '#1c2430', eye: '#7fe3ff' };
function hueRot(hex, deg) {
  const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), n = parseInt(hex.slice(1), 16), R = n >> 16, G_ = (n >> 8) & 255, B = n & 255;
  const m = [0.213 + c * 0.787 - s * 0.213, 0.715 - c * 0.715 - s * 0.715, 0.072 - c * 0.072 + s * 0.928,
    0.213 - c * 0.213 + s * 0.143, 0.715 + c * 0.285 + s * 0.140, 0.072 - c * 0.072 - s * 0.283,
    0.213 - c * 0.213 - s * 0.787, 0.715 - c * 0.715 + s * 0.715, 0.072 + c * 0.928 + s * 0.072];
  const v = i => Math.round(clamp(m[i] * R + m[i + 1] * G_ + m[i + 2] * B, 0, 255));
  return '#' + [v(0), v(3), v(6)].map(x => x.toString(16).padStart(2, '0')).join('');
}
const BOT_PAL = new Map();
const botPal = h => { let p = BOT_PAL.get(h); if (!p) { p = {}; for (const k in BOT_COLS) p[k] = h ? hueRot(BOT_COLS[k], h) : BOT_COLS[k]; BOT_PAL.set(h, p); } return p; };
// where a robot is drawn this frame: its spot, size, wobble and hop
// (a robot holding still: upright, no hop)
const botStill = s => !botMoving(s) && !(s.bump > 0);
function botPose(b, s) {
  const [sx, sy] = w2s(b.x, b.y), r = S * 0.46, moving = botMoving(s);
  return { sx, sy, r, moving, tilt: moving ? Math.sin(s.wob * 9) * 0.07 : (s.bump > 0 ? Math.sin(s.bump * 22) * 0.4 * s.bump : 0), hop: moving ? Math.abs(Math.sin(s.wob * 9)) * r * 0.08 : 0 };
}
function drawBot(b, s) {
  if (!botLv(b)) return;
  const { sx, sy, r, tilt, hop } = botPose(b, s);
  drawBotAt(sx, sy, r, tilt, hop, botPal(BOT_HUE(b)), b.on ? 1 : 0.7, b.on && s.mode !== 'nap' && (botStill(s) || Math.sin(s.wob * 5) > 0),
    s.mode === 'nap' || !b.on || (s.blink > 0 && !botStill(s)) ? 'shut' : s.bump > 0 ? 'x' : 'open');
}
// a robot on ctx at (sx, sy), r its size: wheels, body, bolts, a head with a screen and two eyes (open, shut, or × ×),
// an antenna with its lamp (lit or dark); Clank (in the box) is drawn the same way (ckDraw)
function drawBotAt(sx, sy, r, tilt, hop, P, alpha, lamp, eyes) {
  ctx.save(); ctx.translate(sx, sy - hop); ctx.rotate(tilt); ctx.globalAlpha = alpha;
  ctx.fillStyle = 'rgba(0,0,0,.28)'; ctx.beginPath(); ctx.ellipse(0, r * 0.98 + hop, r * 0.95, r * 0.26, 0, 0, 7); ctx.fill();
  ctx.fillStyle = P.wheel; rr(ctx, -r * 0.86, r * 0.42, r * 0.52, r * 0.5, r * 0.16); ctx.fill(); rr(ctx, r * 0.34, r * 0.42, r * 0.52, r * 0.5, r * 0.16); ctx.fill();
  ctx.fillStyle = P.side; rr(ctx, -r * 0.8, -r * 0.28, r * 1.6, r * 0.92, r * 0.22); ctx.fill(); ctx.fillStyle = P.body; rr(ctx, -r * 0.8, -r * 0.34, r * 1.6, r * 0.82, r * 0.22); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,.22)'; rr(ctx, -r * 0.6, -r * 0.26, r * 1.2, r * 0.14, r * 0.07); ctx.fill();
  ctx.fillStyle = P.bolt; ctx.beginPath(); ctx.arc(-r * 0.42, r * 0.12, r * 0.1, 0, 7); ctx.arc(r * 0.42, r * 0.12, r * 0.1, 0, 7); ctx.fill();
  ctx.strokeStyle = P.head; ctx.lineWidth = Math.max(1.5, r * 0.09); ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(r * 0.1, -r * 1.12); ctx.lineTo(r * 0.3, -r * 1.5); ctx.stroke();
  ctx.fillStyle = lamp ? P.lamp : P.lampOff; ctx.beginPath(); ctx.arc(r * 0.3, -r * 1.52, r * 0.12, 0, 7); ctx.fill();
  ctx.fillStyle = P.head; rr(ctx, -r * 0.62, -r * 1.16, r * 1.24, r * 0.78, r * 0.26); ctx.fill(); ctx.fillStyle = P.screen; rr(ctx, -r * 0.5, -r * 1.06, r * 1.0, r * 0.56, r * 0.18); ctx.fill();
  ctx.fillStyle = ctx.strokeStyle = P.eye; ctx.lineWidth = Math.max(1.2, r * 0.08);
  if (eyes === 'shut') { ctx.beginPath(); ctx.moveTo(-r * 0.32, -r * 0.78); ctx.lineTo(-r * 0.12, -r * 0.78); ctx.moveTo(r * 0.12, -r * 0.78); ctx.lineTo(r * 0.32, -r * 0.78); ctx.stroke(); }
  else if (eyes === 'x') { ctx.font = `800 ${Math.round(r * 0.4)}px system-ui`; centreText('× ×', 0, -r * 0.78); }
  else { ctx.beginPath(); ctx.arc(-r * 0.22, -r * 0.8, r * 0.09, 0, 7); ctx.arc(r * 0.22, -r * 0.8, r * 0.09, 0, 7); ctx.fill(); }
  ctx.restore();
}
// a napping robot's z's, held still over its head
function drawZzz(b, s) {
  if (!botLv(b) || s.mode !== 'nap') return;
  const { sx, sy, r } = botPose(b, s);
  ctx.fillStyle = 'rgba(200,220,255,.8)'; ctx.textAlign = 'center';
  ctx.font = `800 ${Math.round(S * 0.24)}px system-ui`; ctx.fillText('z', sx + r * 0.85, sy - r * 1.15);
  ctx.font = `800 ${Math.round(S * 0.3)}px system-ui`; ctx.fillText('z', sx + r * 1.2, sy - r * 1.5);
}
// what a robot carries, above its head, in its own colors (never the robot's tint)
function drawCarry(b, s) {
  if (!botLv(b) || !b.carry.length) return;
  const { sx, sy, r, tilt, hop } = botPose(b, s), z = S * 0.72, ty = sy - hop - r * 1.1 - z;
  ctx.drawImage(tileImg(b.carry[0], z * DPR, !!b.yt[b.carry[0]]), sx - z / 2 + tilt * z, ty, z, z);
  if (b.carry.length > 1) { const br = Math.max(6, S * 0.16); ctx.fillStyle = '#14161c'; ctx.beginPath(); ctx.arc(sx + z * 0.42, ty + z * 0.15, br, 0, 7); ctx.fill(); ctx.fillStyle = '#fff'; ctx.font = `800 ${Math.round(br * 1.2)}px system-ui`; centreText(String(b.carry.length), sx + z * 0.42, ty + z * 0.15 + 0.5); }
}
// a robot (Clink in his own colors), its z's and what it carries
function drawRobot(b, s) { drawBot(b, s); drawZzz(b, s); drawCarry(b, s); drawOff(b, s); }
// a robot switched off (🤖) says so over his head: OFF on the text color, a dark edge
function drawOff(b, s) {
  if (!botLv(b) || b.on) return;
  const { sx, sy, r } = botPose(b, s), h = Math.max(11, S * 0.24), y = sy - r * 1.55;
  ctx.font = `800 ${Math.round(h * 0.72)}px system-ui`; const w = ctx.measureText('OFF').width + h * 0.6;
  ctx.fillStyle = '#11111b'; rr(ctx, sx - w / 2 - 1.5, y - h / 2 - 1.5, w + 3, h + 3, h * 0.3); ctx.fill();
  ctx.fillStyle = '#cdd6f4'; rr(ctx, sx - w / 2, y - h / 2, w, h, h * 0.25); ctx.fill();
  ctx.fillStyle = '#11111b'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('OFF', sx, y + 0.5);
}
// where a robot's drawing can reach, round where it stands: its antenna, what it carries, its z's, its tilt
const BOT_BOX = { l: 1.25, r: 1.25, u: 2.25, d: 1 };
let rbBoxes = null; // where each robot was drawn last, cleared before they're drawn again
// How the robots look now, as numbers (kept in LOOK; a change draws them again): the spot size and the view, then for
// each robot where it stands (to 1/64 of a spot), napping or not, on or off, what it carries. A robot holding still
// looks the same however often it's drawn, so the robots' canvas is drawn only when this changes, while a robot moves
// or is bumped (every frame alongside other effects, else 30 times a second), and with the whole floor.
const LOOK = [];
function lookChanged() {
  let i = 0, ch = false;
  const put = v => { if (LOOK[i] !== v) { LOOK[i] = v; ch = true; } i++; };
  put(S); put(VIEWF);
  for (const [b, s] of robots()) {
    if (!botLv(b)) { put(-1); continue; }
    put(Math.round(b.x * 64)); put(Math.round(b.y * 64)); put((s.mode === 'nap' ? 2 : 0) + (b.on ? 1 : 0)); put(b.carry.length); put(b.carry.length ? b.carry[0] : -1); put(b.yt[b.carry[0]] ? 1 : 0);
  }
  if (LOOK.length !== i) { LOOK.length = i; ch = true; }
  return ch;
}
const botsAnimating = () => !paused() && robots().some(([b, s]) => botLv(b) && (s.bump > 0 || botMoving(s)));
// the robots on their own canvas, above the bar (an antenna on the top row shows whole; the bar still takes taps)
function drawBots() {
  RBX.setTransform(1, 0, 0, 1, 0, 0);
  if (!rbBoxes) RBX.clearRect(0, 0, RB.width, RB.height);
  else for (const [x, y, w, h] of rbBoxes) RBX.clearRect(Math.floor(x * DPR) - 1, Math.floor(y * DPR) - 1, Math.ceil(w * DPR) + 2, Math.ceil(h * DPR) + 2);
  RBX.setTransform(DPR, 0, 0, DPR, 0, 0);
  rbBoxes = [];
  ctx = RBX; clipFloor(); bothBots((b, s) => { if (!botLv(b)) return; const [sx, sy] = w2s(b.x, b.y); rbBoxes.push([sx - BOT_BOX.l * S, sy - BOT_BOX.u * S, (BOT_BOX.l + BOT_BOX.r) * S, (BOT_BOX.u + BOT_BOX.d) * S]); drawRobot(b, s); }); ctx.restore();
}
// Clank in the box (robots/clank.js): a robot like the others, in teal, each on a canvas of his own a slot in size that
// rides over the tray's piles (it scrolls with them), with what he holds over his head and what he says by it. Drawn
// only while the box shows, and again only when he's moved or something about him changed.
const CK_HUE = 150, CKV = [], CK_SAY_S = 1.2;
function ckCanvas(i) { let c = CKV[i]; if (!c) { c = document.createElement('canvas'); c.className = 'ckv'; CKV[i] = c; } return c; }
function ckAttach() { const s = $('#trayS'); if (!s) return; CK.bots.forEach((b, i) => { s.appendChild(ckCanvas(i)); CKV[i]._k = null; }); }
const ckSaying = b => performance.now() - b.sayAt < CK_SAY_S * 1000;
const ckBusy = () => panel === 'tray' && CK.bots.some(b => b.moving || ckSaying(b));
function ckDraw() {
  if (panel !== 'tray' || !CK.bots.length) return;
  const t = TILE, g = t + 3, now = performance.now();
  CK.bots.forEach((b, i) => {
    const c = CKV[i]; if (!c || !c.isConnected) return;
    const hold = b.L >= 0 ? G.box[b.L] : null, key = [b.x.toFixed(3), b.y.toFixed(3), b.wob.toFixed(2), hold ? hold[0] : -1, ckSaying(b) ? Math.round((now - b.sayAt) / 33) : -1, t, DPR].join();
    if (c._k === key) return; c._k = key; // kept on the element in script: no DOM write
    if (c.width !== Math.round(t * DPR)) { c.width = c.height = Math.round(t * DPR); c.style.width = c.style.height = t + 'px'; }
    const tf = `translate(${(3 + b.x * g).toFixed(1)}px,${(3 + b.y * g).toFixed(1)}px)`; // the tray's 3 px padding
    if (c._tf !== tf) { c._tf = tf; c.style.transform = tf; }
    const was = ctx; ctx = c.getContext('2d'); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.clearRect(0, 0, t, t);
    const r = t * 0.3, sy = t - r - 1, tilt = b.moving ? Math.sin(b.wob * 9) * 0.07 : 0, hop = b.moving ? Math.abs(Math.sin(b.wob * 9)) * r * 0.08 : 0;
    drawBotAt(t / 2, sy, r, tilt, hop, botPal(CK_HUE), 1, !b.moving || Math.sin(b.wob * 5) > 0, 'open');
    if (hold && hold[1] > 0) { // over his head, as Clunk and Clink carry, with a dark edge so it reads over the piles
      const z = t * 0.36, hx = t / 2 - z / 2 + tilt * z, hy = Math.max(1, sy - hop - r * 1.12 - z);
      ctx.fillStyle = 'rgba(17,17,27,.85)'; rr(ctx, hx - 2, hy - 2, z + 4, z + 4, z * 0.22); ctx.fill(); ctx.drawImage(tileImg(hold[0], z * DPR, ytBox(hold)), hx, hy, z, z);
    }
    if (ckSaying(b)) {
      const a = (now - b.sayAt) / (CK_SAY_S * 1000); ctx.globalAlpha = Math.max(0, 1 - a); ctx.font = `800 ${Math.round(t * 0.3)}px system-ui`;
      ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 3; ctx.fillStyle = '#94e1d6'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      const x = t * 0.86, y = t * 0.32 - a * t * 0.2; ctx.strokeText(b.say, x, y); ctx.fillText(b.say, x, y); ctx.globalAlpha = 1;
    }
    ctx = was;
  });
}
