// ---------- helpers ----------
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const sum = (a, f = x => x) => a.reduce((t, x) => t + f(x), 0);
// a clock as m:ss, rounded up (a countdown)
const fmt = t => { t = Math.max(0, Math.ceil(t)); return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0'); };
// time played: m:ss, from an hour h:mm:ss
const fmtPlayed = t => {
  t = Math.max(0, Math.floor(t + 1e-6)); const p2 = n => String(n).padStart(2, '0');
  return t < 3600 ? Math.floor(t / 60) + ':' + p2(t % 60) : Math.floor(t / 3600) + ':' + p2(Math.floor(t / 60) % 60) + ':' + p2(t % 60);
};
const plural = (n, w, ws = w + 's') => `${n} ${n === 1 ? w : ws}`;
const cap1 = t => t ? t[0].toUpperCase() + t.slice(1) : t;
// reduced motion asked for: nothing flies, puffs or bursts
const calm = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };

// ---------- the page's elements ----------
// The shell's own elements (shell.html) never leave the page, so each is looked up once.
const SHELL = new Set(['#c', '#mv', '#rb', '#mm', '#fx', '#cf', '#hud', '#bar', '#phase', '#stars', '#combo', '#sea', '#clk', '#stoB', '#menuB',
  '#dock', '#tools', '#callB', '#boxB', '#acts', '#bcnB', '#holdB', '#rehB', '#botB', '#chg', '#pane', '#boardP', '#tray', '#bot', '#hand', '#act',
  '#ov', '#ovc', '#mag', '#stoV', '#sto', '#stoTip', '#pho', '#phoB']);
const ELS = new Map();
const $ = s => { if (!SHELL.has(s)) return document.querySelector(s); let e = ELS.get(s); if (!e || !e.isConnected) ELS.set(s, e = document.querySelector(s)); return e; };
// text, markup and classes written only when they change
const setText = (el, t) => { if (el.textContent !== t) el.textContent = t; el._h = null; };
const setHTML = (el, h) => { if (el._h !== h) { el._h = h; el.innerHTML = h; } };
const setCls = (el, c, on) => { on = !!on; if (el.classList.contains(c) !== on) el.classList.toggle(c, on); };

// ---------- this phone's storage ----------
const store = {
  get(k, d = null) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { } },
  del(k) { try { localStorage.removeItem(k); } catch (e) { } },
  json(k, d) { try { const v = JSON.parse(localStorage.getItem(k) || 'null'); return v ?? d; } catch (e) { return d; } },
};
