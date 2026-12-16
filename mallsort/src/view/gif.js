// ---------- GIFs ----------
// Two writers, both looping GIF89a with one global palette and LZW-coded frames: the album's page-done GIF has every
// frame in hand and writes each whole (medianCut, gifEncode); photos' GIFs are written a frame at a time as they're
// drawn (gifStart, gifAdd, gifEnd).

// ---------- a GIF with every frame in hand ----------
// colors to a palette of at most n: split the box with the widest channel at its median until there are n
function medianCut(px, n) {
  let boxes = [px];
  while (boxes.length < n) {
    let bi = -1, bw = 0, bc = 0;
    boxes.forEach((b, j) => { if (b.length < 2) return; for (let c = 0; c < 3; c++) { let lo = 255, hi = 0; for (const p of b) { if (p[c] < lo) lo = p[c]; if (p[c] > hi) hi = p[c]; } if (hi - lo > bw) { bw = hi - lo; bi = j; bc = c; } } });
    if (bi < 0) break;
    const b = boxes[bi].sort((x, y) => x[bc] - y[bc]), m = b.length >> 1;
    boxes.splice(bi, 1, b.slice(0, m), b.slice(m));
  }
  return boxes.map(b => [0, 1, 2].map(c => Math.round(b.reduce((s, p) => s + p[c], 0) / b.length)));
}
// a looping GIF89a: one global palette, each frame whole, delay in hundredths of a second
function gifEncode(w, h, pal, frames, delay) {
  const out = [], w16 = v => out.push(v & 255, v >> 8 & 255), str = s => { for (const ch of s) out.push(ch.charCodeAt(0)); };
  str('GIF89a'); w16(w); w16(h); out.push(0xf7, 0, 0);
  for (let j = 0; j < 256; j++) { const p = pal[j] || [0, 0, 0]; out.push(p[0], p[1], p[2]); }
  out.push(0x21, 0xff, 11); str('NETSCAPE2.0'); out.push(3, 1, 0, 0, 0);
  for (const fr of frames) {
    out.push(0x21, 0xf9, 4, 0); w16(delay); out.push(0, 0);
    out.push(0x2c); w16(0); w16(0); w16(w); w16(h); out.push(0, 8);
    const data = lzw(fr, 8);
    for (let q = 0; q < data.length; q += 255) { const k = Math.min(255, data.length - q); out.push(k); for (let j = 0; j < k; j++) out.push(data[q + j]); }
    out.push(0);
  }
  out.push(0x3b);
  return new Uint8Array(out);
}
// a frame's palette indices, LZW-coded at min bits
function lzw(ix, min) {
  const out = [], clear = 1 << min, eoi = clear + 1; let cur = 0, nb = 0, size = min + 1, next = eoi + 1, dict = new Map();
  const emit = c => { cur |= c << nb; nb += size; while (nb >= 8) { out.push(cur & 255); cur >>>= 8; nb -= 8; } };
  emit(clear); let pre = ix[0];
  for (let j = 1; j < ix.length; j++) {
    const k = ix[j], key = pre << 8 | k, c = dict.get(key);
    if (c !== undefined) { pre = c; continue; }
    emit(pre);
    if (next === 4096) { emit(clear); dict = new Map(); size = min + 1; next = eoi + 1; }
    else { if (next >= 1 << size) size++; dict.set(key, next++); }
    pre = k;
  }
  emit(pre); emit(eoi); if (nb > 0) out.push(cur & 255);
  return out;
}

// ---------- writing a GIF, a frame at a time ----------
// One palette for every frame (index 255 is see-through). Each frame is set against the last: only the box of pixels
// that changed is written, those that didn't left see-through, so a floor holding still costs next to nothing; a
// frame with no change at all only lengthens the one before it. The frames are encoded as they come (lzw),
// so nothing but the last frame's pixels is kept.
const GIF_SEE = 255;
function gifPalette(samples, extra = []) {
  const pal = medianCut(samples, GIF_SEE - extra.length);
  for (const c of extra) pal.push(c);
  while (pal.length < GIF_SEE) pal.push([0, 0, 0]);
  return pal;
}
const hexRGB = h => { const n = parseInt(h.slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255]; };
// a canvas's pixels, a few in every n, for a palette
function gifSample(px, n, out = []) { for (let q = 0; q < px.length; q += 4 * n) out.push([px[q], px[q + 1], px[q + 2]]); return out; }
function gifStart(w, h, pal) { return { w, h, pal, near: new Int16Array(32768).fill(-1), prev: null, parts: [], last: null, n: 0, bytes: 0 }; }
function gifNear(q, r, g, b) {
  const key = (r >> 3) << 10 | (g >> 3) << 5 | b >> 3; let k = q.near[key];
  if (k < 0) { let best = 1e9; for (let m = 0; m < GIF_SEE; m++) { const p = q.pal[m], e = (p[0] - r) ** 2 + (p[1] - g) ** 2 + (p[2] - b) ** 2; if (e < best) { best = e; k = m; } } q.near[key] = k; }
  return k;
}
// a frame's RGBA (w × h), shown for delay hundredths of a second
function gifAdd(q, px, delay) {
  const { w, h } = q, cur = new Uint32Array(px.buffer, px.byteOffset, w * h), prev = q.prev;
  let x0 = 0, y0 = 0, x1 = w - 1, y1 = h - 1;
  if (prev) {
    x0 = w; y0 = h; x1 = -1; y1 = -1;
    for (let y = 0, j = 0; y < h; y++) for (let x = 0; x < w; x++, j++) if (cur[j] !== prev[j]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; y1 = y; }
    if (x1 < 0) { if (q.last) q.last.delay += delay; return; } // nothing changed: the last frame shows longer
  }
  const bw = x1 - x0 + 1, bh = y1 - y0 + 1, ix = new Uint8Array(bw * bh);
  for (let y = y0, o = 0; y <= y1; y++) for (let x = x0, j = y * w + x0; x <= x1; x++, j++, o++) ix[o] = prev && cur[j] === prev[j] ? GIF_SEE : gifNear(q, px[j * 4], px[j * 4 + 1], px[j * 4 + 2]);
  const fr = { x0, y0, bw, bh, delay, data: lzw(ix, 8) }; q.parts.push(fr); q.last = fr; q.bytes += fr.data.length; q.n++;
  if (!prev) q.prev = new Uint32Array(w * h); q.prev.set(cur);
}
// the whole GIF, looping
function gifEnd(q) {
  const out = [], w16 = v => out.push(v & 255, v >> 8 & 255), str = s => { for (const ch of s) out.push(ch.charCodeAt(0)); };
  str('GIF89a'); w16(q.w); w16(q.h); out.push(0xf7, 0, 0);
  for (let j = 0; j < 256; j++) { const p = q.pal[j] || [0, 0, 0]; out.push(p[0], p[1], p[2]); }
  out.push(0x21, 0xff, 11); str('NETSCAPE2.0'); out.push(3, 1, 0, 0, 0);
  const parts = [new Uint8Array(out)];
  for (const f of q.parts) {
    const o = []; const o16 = v => o.push(v & 255, v >> 8 & 255);
    o.push(0x21, 0xf9, 4, 0x05); o16(Math.max(2, Math.round(f.delay))); o.push(GIF_SEE, 0); // keep the frame under it; 255 see-through
    o.push(0x2c); o16(f.x0); o16(f.y0); o16(f.bw); o16(f.bh); o.push(0, 8);
    for (let q2 = 0; q2 < f.data.length; q2 += 255) { const k = Math.min(255, f.data.length - q2); o.push(k); for (let j = 0; j < k; j++) o.push(f.data[q2 + j]); }
    o.push(0); parts.push(new Uint8Array(o));
  }
  parts.push(new Uint8Array([0x3b]));
  return new Blob(parts, { type: 'image/gif' });
}
// hundredths of a second for frame i of a GIF at fps (rounded so the whole keeps time)
const gifDelay = (i, fps) => Math.round(100 * (i + 1) / fps) - Math.round(100 * i / fps);
// a file's size for its Share button
const mbText = n => `${(n / 1048576).toFixed(n < 1048576 ? 2 : 1)} MB`;
