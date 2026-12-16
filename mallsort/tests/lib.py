# Shared test helpers. Every test drives the built page in headless Chrome over http (file:// storage is flaky).
#   SR_URL (default http://localhost:8765/index.html: the website, built into the served root) - the page to test
import asyncio, os, sys
from playwright.async_api import async_playwright
URL = os.environ.get('SR_URL', 'http://localhost:8765/index.html')
CHROME = os.environ.get('SR_CHROME', '/usr/bin/google-chrome')
SHOTS = os.environ.get('SR_SHOTS', '/tmp/sr-shots'); os.makedirs(SHOTS, exist_ok=True)

# The website's service worker would serve a page from its own copy; the tests load each build fresh, so a context runs
# without it unless it asks for one (service_workers='allow': tests/offline.py)
from playwright.async_api import Browser as _Browser
_plain_context = _Browser.new_context
async def _no_sw(self, **kw):
    kw.setdefault('service_workers', 'block'); return await _plain_context(self, **kw)
_Browser.new_context = _no_sw

# SR_ROOT: with no web server to hand, every browser context answers http://localhost:8765/ from this folder itself
ROOT = os.environ.get('SR_ROOT')
if ROOT:
    import mimetypes, urllib.parse
    from playwright.async_api import Browser
    async def _serve(route):
        path = os.path.join(ROOT, urllib.parse.unquote(urllib.parse.urlparse(route.request.url).path).lstrip('/'))
        if os.path.isdir(path): path = os.path.join(path, 'index.html')
        if not os.path.isfile(path): return await route.fulfill(status=404, body='not found')
        mime = mimetypes.guess_type(path)[0] or ('audio/webm' if path.endswith('.webm') else 'application/octet-stream')
        data = open(path, 'rb').read(); rng = route.request.headers.get('range')
        import re as _re
        m = _re.match(r'bytes=(\d+)-(\d*)', rng or '')
        if m:  # range requests, as a real server answers them (the music player seeks with them)
            s = int(m.group(1)); e = min(int(m.group(2)) if m.group(2) else len(data) - 1, len(data) - 1)
            return await route.fulfill(status=206, body=data[s:e + 1], headers={'Content-Type': mime, 'Cache-Control': 'no-cache', 'Accept-Ranges': 'bytes', 'Content-Range': f'bytes {s}-{e}/{len(data)}'})
        await route.fulfill(status=200, body=data, headers={'Content-Type': mime, 'Cache-Control': 'no-cache', 'Accept-Ranges': 'bytes'})
    _new_context = Browser.new_context
    async def _routed(self, **kw):
        ctx = await _new_context(self, **kw); await ctx.route('http://localhost:8765/**', _serve); return ctx
    Browser.new_context = _routed

# the game draws icons (<svg data-i="…">) where it had emoji. icText(el) and icStr(html) read the page's text with
# each icon put back as the emoji it replaced, so the checks can still say what the screen shows.
ICTEXT = r"""(()=>{const M={cart:'🛒',box:'📦',orders:'📋',robot:'🤖',nap:'💤',stopwatch:'⏱',truck:'🚚',flame:'🔥',sparkle:'✨',medal:'🏅',install:'📲',disk:'💾',gear:'⚙️',shop:'🏪',
 party:'🎉',tag:'🏷',arm:'💪',pancakes:'🥞',bulb:'💡',alarm:'⏰','fx-rack':'🗄','fx-sweep':'🧹','fx-flash':'⚡','fx-freeze':'🧊','fx-rushdel':'🛵','fx-clearout':'💸','fx-happy':'🍻','fx-night':'🌙','fx-promo':'📣'};
 window.icText=el=>{if(!el)return'';const c=el.cloneNode(true);c.querySelectorAll('svg[data-i]').forEach(s=>s.replaceWith(M[s.dataset.i]||'?'));return c.textContent};
 window.icStr=h=>{const d=document.createElement('div');d.innerHTML=h;return icText(d)};})()"""

class Checks:
    def __init__(self): self.ok, self.bad = [], []
    def __call__(self, cond, msg):
        (self.ok if cond else self.bad).append(msg); print(('  ok  ' if cond else 'FAIL  ') + msg, flush=True)
    def done(self):
        print(f'\n{len(self.ok)} ok, {len(self.bad)} failed'); sys.exit(1 if self.bad else 0)

# the game picks the draft's new lines and the lines leaving near the cap (rules/lines.js), so a delivery lands at once;
# tests/draft.py switches it off to use the cards
AUTO = "(()=>{let h;Object.defineProperty(window,'__wh',{configurable:true,get(){return h},set(v){h=v;try{v.draftAuto=true}catch(e){}}})})()"


async def open_game(p, w=390, h=844, url=URL, clear=True):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    pg = await (await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True)).new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.add_init_script(ICTEXT)
    await pg.add_init_script(AUTO)
    await pg.goto(url)
    if clear: await pg.evaluate('localStorage.clear()'); await pg.reload()
    await pg.wait_for_function('!!window.__wh')
    if await pg.locator('#hX').count(): await pg.click('#hX')
    return b, pg, errs


# A blank floor in put-away: no customers, an empty box, stars to spend, the first few lines known, and no level-ups
# (they'd put a card up in the middle of a check).
BLANK = """(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.box=[];G.hand=[];G.hot=null;G.hotD=null;
  G.phase='stock';G.phaseT=Infinity;G.stars=500;G.need=1e9;G.xp=0;G.pending=0;G.tidy.live=0;G.rounds=4;G.batch=Math.max(G.batch,4);
  w.HS.forEach(h=>{h.cust=null;h.cd=999})})()"""

def run(main): asyncio.run(main())
