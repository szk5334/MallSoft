// ---------- the album (☰ → Album) ----------
// One page for each cell of the picture grid (rules/museum.js), tabs along the top (each the cell's first picture), the
// page's stickers packed 8 to a row on a paper of its own (random each page load, view/look.js): grouped by thing, the
// things in the order each was first sold to the museum, each thing's colors in rainbow order. A tap shows a sticker's
// tier, the shops it was sold in and its latest sale at the page's foot. Gold and rainbow pictures pulse and sparkle
// here (only here: in play they're still). Share hands the page, as a picture, to the phone's own share sheet (with no
// share sheet, the picture is saved as a file).
// A sale to the museum puts its sticker in: the line's tile flies to ☰ with a page turn. A page done gets its moment: a
// glow, sparkles and a rainbow shimmer over the page, then a card, with the moment to share as a GIF.
const ALB_COLS = 8;
let albPage = 0;
// a cell's first picture, for its tab
const cellPic = i => GLC.indexOf(i);
// a page's stickers in their order: [key, sticker], grouped by thing (first sold first), rainbow within
function pageStickers(i) {
  const s = alb().s, ks = Object.keys(s).map(Number).filter(k => pageOfKey(k) === i), first = {};
  for (const k of ks) { const g = keyG(k); first[g] = Math.min(first[g] ?? Infinity, s[k].q); }
  return ks.sort((a, b) => first[keyG(a)] - first[keyG(b)] || keyG(a) - keyG(b) || keyB(a) - keyB(b)).map(k => [k, s[k]]);
}
const keyName = k => `${cap1(COLOR_NAMES[keyB(k)])} ${GLN[keyG(k)]}`;
// a sticker as SVG: the tile in its color, the picture in its tier (style A); gold and rainbow glow and sparkle
const TIER_GRAD = TIER_STOPS.map((st, t) => st && `<linearGradient id="atg${t}" x1="0" y1="0" x2="1" y2="1"${t === 3 ? ' spreadMethod="repeat"' : ''}>${st.map(([c, at]) => `<stop offset="${at}" stop-color="${c}"/>`).join('')}${t === 3 ? '<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1 1" dur="2.4s" repeatCount="indefinite"/>' : ''}</linearGradient>`).join('');
function stickerSVG(k, tier) {
  const b = keyB(k), gi = keyG(k), c = COLS[b], lt = LIGHT.has(b), z = (GL[gi].z || 1) * 0.86, o = (100 - 100 * z) / 2, d = GL[gi].p;
  const fill = tier ? `url(#atg${tier})` : FG(b);
  const rim = tier && !lt ? `<path d="${d}" fill-rule="evenodd" fill="none" stroke="#e6ebfa" stroke-width="10" stroke-linejoin="round"/>` : '';
  const sp = tier >= 2 ? [[4, 6, 0], [72, 2, 0.5], [74, 70, 0.9]].map(([x, y, dl], i) => `<svg class="asp" style="left:${x}%;top:${y}%;animation-delay:${dl}s" viewBox="0 0 10 10"><path d="M5 0L6 4 10 5 6 6 5 10 4 6 0 5 4 4Z" fill="${tier === 3 ? ['#f287a3', '#a6e3a1', '#89b4fa'][i] : '#fff4b8'}"/></svg>`).join('') : '';
  return `<svg class="atile" viewBox="-4 -4 108 108"><rect width="100" height="100" rx="14" fill="${c}"/><path d="M14 2H86Q98 2 98 14" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="3"/><path d="M98 86Q98 98 86 98H14" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="3"/><g class="${tier >= 2 ? 'aglow' : ''}" style="--g:${tier === 2 ? '#ffd23f' : '#f5c2e7'}" transform="translate(${o} ${o}) scale(${z})">${rim}<path d="${d}" fill-rule="evenodd" fill="${fill}"${tier ? ' stroke="#11111b" stroke-width="5" stroke-linejoin="round" paint-order="stroke"' : ''}/></g></svg>${sp}`;
}
const tabSil = gi => `<svg viewBox="0 0 100 100" aria-hidden="true"><path fill-rule="evenodd" fill="currentColor" d="${GL[gi].p}"/></svg>`;
function showAlbum(i = albPage) {
  albPage = i; menuUp = true; paperImg(pagePaper(i));
  const tabs = Array.from({ length: 16 }, (_, j) => `<button class="atab" role="tab" aria-selected="${j === i}" aria-label="${pageName(j)}" data-i="${j}">${tabSil(cellPic(j))}${pageDone(j) ? '<i class="adone"></i>' : ''}</button>`).join('');
  const st = pageStickers(i), n = Object.keys(alb().s).length;
  ov(`<h2>${ic('album')} Album <small>${plural(n, 'sticker')}</small></h2><svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>${TIER_GRAD}</defs></svg>
<div class="atabs" role="tablist">${tabs}</div>
<div class="apg" id="apg" style="--pp:url(&quot;${paperSrc(pagePaper(i))}&quot;)"><div class="aph"><h3>${pageName(i)}<small>${st.length} of ${PAGE_N}${st.length ? ' · things in the order you first sold them, each in rainbow order' : ''}</small></h3>${st.length ? `<button id="aSh">${ic('share')} Share</button>` : ''}</div>
${st.length ? `<div class="agr">${st.map(([k, s]) => `<button class="ast" data-k="${k}" aria-label="${keyName(k)}, ${TIER_NAME[keyTier(k)]}">${stickerSVG(k, keyTier(k))}</button>`).join('')}</div>` : `<p class="aempty">No stickers yet. Sell a line's last ones to the museum, and its sticker goes here.</p>`}</div>
<div class="ainfo" id="ainfo">${st.length ? 'Tap a sticker to see when it was sold and what for.' : ''}</div>
<div class="row"><button class="big" id="aX">Back</button></div>`);
  $('#ovc').classList.add('alb');
  const c = $('#ovc');
  c.querySelector('.atabs').onclick = e => { const b = e.target.closest('.atab'); if (b) { sTick(); showAlbum(+b.dataset.i); } };
  const gr = c.querySelector('.agr'); if (gr) gr.onclick = e => { const b = e.target.closest('.ast'); if (b) { sTick(); albInfo(+b.dataset.k); } };
  if ($('#aSh')) $('#aSh').onclick = () => albShare(i);
  $('#aX').onclick = closeOv;
  const t = c.querySelector('.atab[aria-selected=true]'); if (t) t.scrollIntoView({ inline: 'nearest', block: 'nearest' });
}
function albInfo(k) {
  const s = alb().s[k], t = keyTier(k), el = $('#ainfo'); if (!s || !el) return;
  el.innerHTML = `<span class="abig">${stickerSVG(k, t)}</span><span><b>${keyName(k)} · ${TIER_NAME[t]}</b>Sold to the museum in ${plural(s.sh.length, 'shop')}. Latest: shop ${s.at}, day ${s.d}, ${s.c} for ${s.st}★.</span>`;
}

// ---------- a sticker going in ----------
const sPage = () => { beep(2400, 0.05, 'triangle', 0.02, 0.5); beep(1700, 0.07, 'sine', 0.025, 0.6, 0.05); beep(1100, 0.06, 'sine', 0.02, 0.7, 0.11); };
// after the museum's stars, the line's tile flies to ☰ (where the album lives), and ☰ bumps; a page just done gets its moment
function albIn(p, r, from) {
  if (!r) return;
  const go = () => { sPage(); replay($('#menuB'), 'bump'); if (r.page >= 0) setTimeout(() => pageDoneShow(r.page), 300); };
  const fr = rectOf(from), to = rectOf($('#menuB'));
  if (!fr || !to || calm()) { go(); return; }
  setTimeout(() => {
    const el = document.createElement('img'); el.className = 'fxtile'; el.src = iconURL(p, 96); el.style.width = el.style.height = '52px';
    flyEl(el, mid(fr), mid(to), 700, 0.4, go, true);
  }, 650);
}

// ---------- a page as a picture (Share, and the page-done moment and its GIF) ----------
// drawn on a canvas in its own units (u: 1 is a CSS pixel of a page 404 wide): a title strip, then the stickers on the
// page's paper under the cream tint; t is the moment's time (s), or null for the plain page
const APG = { cell: 48, pad: 10, head: 40 };
const apW = () => APG.pad * 2 + ALB_COLS * APG.cell;
const apH = n => APG.head + APG.pad * 2 + Math.max(1, Math.ceil(n / ALB_COLS)) * APG.cell;
const DONE_S = 3.2;
function albFrame(g, u, i, st, t, tiles, hu) {
  const w = apW() * u, h = Math.max(apH(st.length), hu || 0) * u, top = APG.head * u, pp = paperImg(pagePaper(i));
  g.save(); g.fillStyle = '#313244'; g.fillRect(0, 0, w, h);
  if (pp) { const sc = Math.max(w / pp.width, (h - top) / pp.height); g.drawImage(pp, (w - pp.width * sc) / 2, top + (h - top - pp.height * sc) / 2, pp.width * sc, pp.height * sc); g.fillStyle = 'rgba(243,231,207,.3)'; g.fillRect(0, top, w, h - top); }
  g.fillStyle = '#11111b'; g.fillRect(0, 0, w, top);
  g.fillStyle = '#cdd6f4'; g.font = `700 ${16 * u}px system-ui,sans-serif`; g.textBaseline = 'middle';
  g.fillText(`${pageName(i)} · ${st.length} of ${PAGE_N}`, 12 * u, top / 2);
  g.fillStyle = '#a6adc8'; g.font = `600 ${12 * u}px system-ui,sans-serif`; g.textAlign = 'right'; g.fillText('Stockroom album', w - 12 * u, top / 2); g.textAlign = 'left';
  const on = t != null, fade = on ? Math.max(0, Math.min(1, (DONE_S - t) / 0.6)) : 0;
  // the moment: a rainbow band sweeps the page corner to corner in 1.4 s, each sticker it passes glowing in its own
  // color and popping; then the whole page shimmers through the rainbow, every sticker glowing, until it fades
  const band = t / 1.4 * 1.5 - 0.25;
  const lit = [];
  st.forEach(([k], j) => {
    const cx = (APG.pad + (j % ALB_COLS + 0.5) * APG.cell) * u, cy = top + (APG.pad + ((j / ALB_COLS | 0) + 0.5) * APG.cell) * u, d = APG.cell * u * 0.96;
    let pop = 1, glow = 0, col = COLS[keyB(k)] === '#11111b' ? '#cdd6f4' : COLS[keyB(k)];
    if (on) {
      const at = (cx / w + (cy - top) / (h - top)) / 2, dt = band - at;
      glow = Math.min(1, (dt > 0 ? Math.max(0, 1 - Math.abs(dt - 0.12) * 4) : 0) + (t > 1.2 ? 0.7 + 0.3 * Math.sin(t * 7 + j * 0.9) : 0)) * fade;
      pop = 1 + 0.22 * Math.max(0, 1 - Math.abs(dt - 0.08) * 7) * fade;
      if (t > 1.2 && dt > 0.3) col = COLS[SHIMMER[(j + Math.floor(t * 10)) % 8]]; // the shimmer runs each sticker's glow through the rainbow
    }
    if (pop > 1.01 || glow > 0) lit.push([j, cx, cy, d * pop, glow, col]);
    g.drawImage(tiles[j], cx - d / 2, cy - d / 2, d, d);
  });
  // each lit sticker glows round its edge in color, the popping ones over their neighbors
  for (const [j, cx, cy, d, glow, col] of lit) {
    const x = cx - d / 2, y = cy - d / 2;
    g.drawImage(tiles[j], x, y, d, d);
    if (glow <= 0) continue;
    g.save(); g.globalAlpha = glow; g.shadowColor = col; g.shadowBlur = 24 * u; g.strokeStyle = col; g.lineWidth = 5 * u;
    rr(g, x + d * 0.07, y + d * 0.06, d * 0.86, d * 0.84, d * 0.18); g.stroke(); g.stroke(); g.restore();
  }
  if (on) {
    // the band itself, bright, over the stickers
    const bx = band * (w + h), gb = g.createLinearGradient(bx - h * 0.35, top, bx + h * 0.05, h);
    SHIMMER.slice(0, 8).forEach((c, k) => gb.addColorStop(k / 7, COLS[c]));
    g.save(); g.globalAlpha = 0.35 * fade; g.globalCompositeOperation = 'overlay'; g.fillStyle = gb; g.beginPath();
    g.moveTo(bx - h * 0.4, top); g.lineTo(bx, top); g.lineTo(bx - (h - top), h); g.lineTo(bx - h * 0.4 - (h - top), h); g.closePath(); g.fill(); g.restore();
    // sparkles: each its own place, color and moment (the same every time it's drawn, so the GIF matches the screen)
    for (let q = 0; q < 260; q++) {
      const R = n => { const x = Math.sin(q * 127.1 + n * 311.7) * 43758.5453; return x - Math.floor(x); };
      const t0 = R(1) * (DONE_S - 0.6), a2 = (t - t0) / 0.6; if (a2 < 0 || a2 > 1) continue;
      const x = R(2) * w, y = top + R(3) * (h - top), r = (6 + R(4) * 12) * u * Math.sin(a2 * Math.PI);
      g.fillStyle = COLS[SHIMMER[(R(5) * SHIMMER.length) | 0]]; g.beginPath();
      g.moveTo(x, y - r); g.lineTo(x + r * 0.2, y - r * 0.2); g.lineTo(x + r, y); g.lineTo(x + r * 0.2, y + r * 0.2);
      g.lineTo(x, y + r); g.lineTo(x - r * 0.2, y + r * 0.2); g.lineTo(x - r, y); g.lineTo(x - r * 0.2, y - r * 0.2); g.closePath(); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, r * 0.18, 0, 7); g.fill();
    }
  }
  g.restore();
}
// the page's stickers painted once at a size, for the canvas (their tiers still, as in play)
const albTiles = (st, px) => st.map(([k]) => { const c = document.createElement('canvas'); c.width = c.height = px; paintFace(c.getContext('2d'), keyB(k), keyG(k), px, keyTier(k)); return c; });
const albCanvas = (i, u, t) => { const st = pageStickers(i), c = document.createElement('canvas'); c.width = apW() * u; c.height = apH(st.length) * u; albFrame(c.getContext('2d'), u, i, st, t, albTiles(st, Math.round(APG.cell * u))); return c; };
// hand a picture to the phone's share sheet, or save it where there's none
function shareFile(blob, name, title) {
  const f = new File([blob], name, { type: blob.type });
  if (navigator.canShare && navigator.canShare({ files: [f] })) { navigator.share({ files: [f], title }).catch(() => {}); return; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
function albShare(i) { sTick(); albCanvas(i, 3, null).toBlob(b => { if (b) shareFile(b, `Stockroom album ${pageName(i)}.png`, `Stockroom album: ${pageName(i)}`); }, 'image/png'); }

// ---------- a page done ----------
// the album opens at the page, the moment plays over it, then a card; Share makes the moment a GIF (drawn again
// offscreen, the same frames), 12 frames a second
const GIF_FPS = 12;
function pageDoneShow(i) {
  showAlbum(i);
  const pg = $('#apg'); if (!pg) return;
  const st = pageStickers(i), cv = document.createElement('canvas'), w = pg.clientWidth, u = w / apW(), dpr = devicePixelRatio || 1;
  const hu = pg.clientHeight / u; pg.scrollTop = 0;
  cv.className = 'adonecv'; cv.width = Math.round(w * dpr); cv.height = Math.round(Math.max(apH(st.length), hu) * u * dpr); pg.appendChild(cv);
  const g = cv.getContext('2d'), tiles = albTiles(st, Math.round(APG.cell * u * dpr)), t0 = performance.now();
  sFanfare();
  const step = () => {
    if (!cv.isConnected) return;
    const t = (performance.now() - t0) / 1000;
    if (t >= DONE_S || calm()) { cv.remove(); pageDoneCard(i); return; }
    albFrame(g, u * dpr, i, st, t, tiles, hu); requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
function pageDoneCard(i) {
  const el = document.createElement('div'); el.className = 'adcard';
  el.innerHTML = `<b>${ic('party')} Page done: ${pageName(i)}</b><span>Every one of its ${PAGE_N} stickers is in.</span><div class="row"><button id="adG">Make the GIF</button><button class="big" id="adX">Continue</button></div>`;
  $('#ovc').appendChild(el);
  $('#adX').onclick = () => el.remove();
  // made on the first tap, shared on a second: the share sheet takes only a fresh tap
  $('#adG').onclick = () => {
    const b = $('#adG'); sTick(); b.disabled = true; b.textContent = 'Making the GIF…';
    doneGIF(i, blob => { b.disabled = false; b.innerHTML = `${ic('share')} Share the GIF <small>${mbText(blob.size)}</small>`; b.onclick = () => { sTick(); shareFile(blob, `Stockroom ${pageName(i)} done.gif`, `Stockroom: ${pageName(i)} done`); }; });
  };
}
// the moment as a GIF: the frames drawn offscreen one at a time (a frame a tick, so the page stays responsive), one
// palette for all of them (median cut over a few frames), then encoded
function doneGIF(i, then) {
  const st = pageStickers(i), u = 1, w = apW() * u, h = apH(st.length) * u, n = Math.round(DONE_S * GIF_FPS), tiles = albTiles(st, APG.cell * u);
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true });
  const px = t => { albFrame(g, u, i, st, t, tiles); return g.getImageData(0, 0, w, h).data; };
  const samp = []; for (const t of [0.4, 1.2, 2, 2.8]) { const d = px(t); for (let q = 0; q < d.length; q += 4 * 5) samp.push([d[q], d[q + 1], d[q + 2]]); }
  const pal = medianCut(samp, 256), near = new Int16Array(32768).fill(-1), frames = [];
  const index = d => { const o = new Uint8Array(w * h); for (let q = 0, j = 0; q < d.length; q += 4, j++) { const key = (d[q] >> 3) << 10 | (d[q + 1] >> 3) << 5 | d[q + 2] >> 3; let k = near[key]; if (k < 0) { let best = 1e9; for (let m = 0; m < pal.length; m++) { const p = pal[m], e = (p[0] - d[q]) ** 2 + (p[1] - d[q + 1]) ** 2 + (p[2] - d[q + 2]) ** 2; if (e < best) { best = e; k = m; } } near[key] = k; } o[j] = k; } return o; };
  let f = 0;
  const tick = () => {
    if (f < n) { frames.push(index(px(f / GIF_FPS))); f++; setTimeout(tick, 0); return; }
    then(new Blob([gifEncode(w, h, pal, frames, Math.round(100 / GIF_FPS))], { type: 'image/gif' }));
  };
  tick();
}
