// ---------- cards, shakes ----------
// a CSS animation on el, by its class, from the start (a style read between, not a layout)
function replay(el, cls) {
  if (!el) return;
  if (el.classList.contains(cls)) { el.classList.remove(cls); void getComputedStyle(el).animationName; }
  el.classList.add(cls);
}
const ovOpen = () => !$('#ov').classList.contains('hidden');
function ov(html) { if (MPL.open) mpLeave(); if (RM.open) rmLeave(); disarm(); $('#ovc').className = 'card'; $('#ovc').innerHTML = html; $('#ov').classList.remove('hidden'); wake(); }
// menuUp: the card showing came from ☰ (the menu, or a card it opened), so ☰ shuts it
let menuUp = false;
const hideOv = () => { if (MPL.open) mpLeave(); if (RM.open) rmLeave(); $('#ov').classList.add('hidden'); menuUp = false; };
function closeOv() { hideOv(); wake(); }
// a wrong tap shakes what was tapped
const shake = el => replay(el, 'shk');
// A pulse that lasts as long as its reason: cls's animation (period p s, alternating when alt) runs for secs s, then
// stops by itself; called again once it has stopped, it carries on for the time then left.
const PULSE = new WeakMap();
function pulse(el, cls, on, secs, p, alt) {
  if (!on) { if (PULSE.has(el)) { PULSE.delete(el); el.classList.remove(cls); el.style.removeProperty('--pn'); } return; }
  const now = performance.now(), end = PULSE.get(el); if (end > now) return;
  const n = Math.max(1, Math.ceil(secs / p)), k = alt ? n + n % 2 : n;
  PULSE.set(el, now + k * p * 1000); el.style.setProperty('--pn', k);
  replay(el, cls);
}
