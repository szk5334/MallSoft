# Screens for side-by-side comparison: python3 tools/screens.py URL OUTDIR (SR_ROOT serves it as for the tests)
# Each screen at 411x829 and 360x740 (2x), from a fresh shop with Math.random seeded, so two builds that consume
# randomness alike show the same things.
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME
URL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SEED = """(()=>{let a=20261211>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};})()"""

CLOSE = "(()=>{__wh.closeOv()})()"
BOX = "(()=>{const w=__wh,G=w.G;w.closeOv();const kp=w.knownProds();const l=[];kp.slice(0,6).forEach((p,i)=>{for(let j=0;j<=i%3;j++)l.push(p)});w.toBox(l);w.setPanel('tray');})()"
RUSH = "(()=>{const w=__wh;w.closeOv();w.startRush(false);})()"
STORE = "(()=>{const w=__wh,G=w.G;w.closeOv();G.stars=400;})()"
POWER = "(()=>{const w=__wh,G=w.G;w.closeOv();G.pending=1;})()"
SEASON = "(()=>{const w=__wh,G=w.G;w.closeOv();G.rounds=9;G.phase='sum';w.afterSummary();})()"
RUN = "(()=>{const w=__wh;w.closeOv();w.startRun('lunch');})()"

STAGES = [
  ('howto', None, 800, None),
  ('putaway', CLOSE, 1200, None),
  ('box', BOX, 1200, None),
  ('rush', RUSH, 6000, None),
  ('orders', RUSH, 14000, None),
  ('store', STORE, 600, '#stoB'),
  ('powerup', POWER, 2500, None),
  ('season', SEASON, 1500, None),
  ('run', RUN, 2500, None),
  ('menu', CLOSE, 600, '#menuB'),
]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        for w, h in [(411, 829), (360, 740)]:
            for name, js, wait, click in STAGES:
                ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True)
                pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto(URL); await pg.evaluate('localStorage.clear()')
                await pg.add_init_script(SEED); await pg.reload(); await pg.wait_for_function('!!window.__wh')
                await pg.wait_for_timeout(400)
                if js: await pg.evaluate(js); await pg.evaluate('window.__wh.wake && __wh.wake()')
                await pg.wait_for_timeout(300)
                if click: await pg.click(click)
                await pg.wait_for_timeout(wait)
                await pg.screenshot(path=f'{OUT}/{name}-{w}.png')
                if errs: print(name, w, 'errors', errs[:2])
                await ctx.close()
        await b.close()
    print('done', OUT)
asyncio.run(main())
