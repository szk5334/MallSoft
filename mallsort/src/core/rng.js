// ---------- chance ----------
// The game draws from Math.random; a shop's catalogue and its first floor come from the shop's own seed (rng).
const rnd = a => a[(Math.random() * a.length) | 0];
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }
// a weighted pick: w(item) ≥ 0; null when nothing has weight
function wpickBy(list, w) {
  let t = 0; for (const x of list) t += w(x); if (!list.length || t <= 0) return null;
  let r = Math.random() * t; for (const x of list) { r -= w(x); if (r <= 0) return x; } return list[list.length - 1];
}
// a seeded generator (mulberry32)
function rng(seed) {
  let a = seed >>> 0;
  return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
// a seeded shuffle (the shop's own draws)
function shuffleBy(R, a) { for (let i = a.length - 1; i > 0; i--) { const j = (R() * (i + 1)) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }
