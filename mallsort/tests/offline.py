# Playable offline, both ways: the website is an
# installable web app (a manifest and a service worker that keeps a copy of everything, so once visited it plays with no
# connection; ☰ → 📲 Install as an app where the browser offers it, a card on an iPhone; ☰ → 💾 Download the game), and
# the build writes one self-contained Stockroom.html, minified, that plays from a file with no network at all. SR_SITE: the website's page (default http://localhost:8765/index.html); SR_FILE: the single file.
import os, json
from lib import *
SITE = os.environ.get('SR_SITE', 'http://localhost:8765/index.html')
FILE = os.environ.get('SR_FILE', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dist', 'Stockroom.html'))
MENU = "(()=>{document.querySelector('#menuB').click();return [!!document.querySelector('#mI'),!!document.querySelector('#mD'),document.querySelector('#mI')?.textContent||'',document.querySelector('#mD')?.textContent||'']})()"
async def main():
    async with async_playwright() as p:
        c = Checks()
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        # ---- the website: an installable web app
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, accept_downloads=True, service_workers='allow')
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); g = pg.evaluate
        await pg.goto(SITE); await pg.wait_for_function('!!window.__wh')
        m = await g("fetch(document.querySelector('link[rel=manifest]').href).then(r=>r.json())")
        c(m['start_url'] == './' and m['display'] == 'standalone' and {i['sizes'] for i in m['icons']} >= {'192x192', '512x512'} and any(i['purpose'] == 'maskable' for i in m['icons']),
          f"a manifest: standalone, from the game's folder, icons 192 and 512 (maskable too) {m['start_url']} {m['display']}")
        r = await g("Promise.all(['app/icon-192.png','app/icon-512.png','app/apple-touch-icon.png'].map(u=>fetch(u).then(r=>r.ok&&r.headers.get('content-type'))))")
        c(all(x and 'png' in x for x in r), f"its icons are there {r}")
        r = await g("navigator.serviceWorker.ready.then(reg=>[reg.scope,!!reg.active])")
        c(r[0].endswith('/') and r[1], f"a service worker for the game's pages {r}")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("(async()=>{const ks=await caches.keys(),k=ks.find(k=>k.startsWith('mallsort-')&&!k.startsWith('mallsort-music'));const c=await caches.open(k),all=(await c.keys()).map(r=>new URL(r.url).pathname);return [k,all.length,!!navigator.serviceWorker.controller,all.filter(u=>u.includes('/prints/')).length]})()")
        c(r[1] >= 40 and r[2] and r[3] == 36, f"it keeps a copy of the page, the game, the icons and the 36 papers, and controls the page {r}")
        await ctx.set_offline(True)
        await pg.reload(); await pg.wait_for_function('!!window.__wh', timeout=15000); await pg.wait_for_timeout(500)
        r = await g("[!!__wh.G,!!__wh.TH.paper,document.querySelectorAll('#ovc button').length>0||!__wh.ovOpen()]")
        c(r[0] and r[1], f"with no connection the game still opens, its flower paper too {r}")
        await g("__wh.closeOv()"); await g("document.querySelector('#act').click()"); await pg.wait_for_timeout(300)
        c(await g("__wh.G.phase") == 'rush', "and plays: the shop opens")
        await ctx.set_offline(False)
        # ☰: Download where it's a page in the browser; Install only where the browser offers it
        await g("__wh.closeOv()"); r = await g(MENU)
        c(r[0] is False and r[1] is True and 'Download' in r[3], f"☰ has 💾 Download the game, and no Install while the browser doesn't offer it {r}")
        async with pg.expect_download() as dl: await pg.click('#mD')
        d = await dl.value
        c(d.suggested_filename == 'Stockroom.html' and 'Stockroom.html' in await pg.inner_text('#ovc'), f"💾 saves Stockroom.html and says what it is {d.suggested_filename}")
        await g("__wh.closeOv()")
        await g("(()=>{const e=new Event('beforeinstallprompt');e.prompt=()=>{window.PROMPTED=1};e.userChoice=Promise.resolve({outcome:'accepted'});window.dispatchEvent(e)})()")
        r = await g(MENU)
        c(r[0] and 'Install as an app' in r[2], f"once the browser offers to install it, ☰ has 📲 Install as an app {r}")
        await pg.click('#mI'); await pg.wait_for_timeout(200)
        c(await g("window.PROMPTED===1&&!__wh.ovOpen()"), "📲 opens the browser's own install prompt")
        await pg.wait_for_timeout(100); await g("__wh.closeOv()"); r = await g(MENU)
        c(r[0] is False, f"installed: no more Install {r}")
        c(not errs, f"no page errors on the website {errs[:2]}")
        await ctx.close()
        # an iPhone: no prompt, so a card says how
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg = await ctx.new_page(); g = pg.evaluate
        await pg.goto(SITE); await pg.wait_for_function('!!window.__wh'); await g("__wh.closeOv()")
        r = await g(MENU); await pg.click('#mI'); t = await pg.inner_text('#ovc')
        c(r[0] and not r[1] and 'Add to Home Screen' in t and 'Share' in t, f"on an iPhone, 📲 shows how: Share, then Add to Home Screen (and no Download: a phone can't open a saved page) {r}")
        await ctx.close()
        # ---- the single file: no network at all
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        asked = []
        await ctx.route('**/*', lambda route: (asked.append(route.request.url), route.abort()) if not route.request.url.startswith(('file:', 'data:')) else route.continue_())
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); g = pg.evaluate
        await pg.goto('file://' + FILE); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(500)
        r = await g("[!!__wh.G,!!__wh.TH.paper,!!__wh.TH.paper&&__wh.TH.paper.src.startsWith('data:image/webp'),document.querySelectorAll('script[src],link[rel=stylesheet]').length]")
        c(r[0] and r[1] and r[2] and r[3] == 0, f"the single file opens from disk: the game, its paper built in, nothing loaded from elsewhere {r}")
        await g("__wh.closeOv()"); await g("document.querySelector('#act').click()"); await pg.wait_for_timeout(300)
        c(await g("__wh.G.phase") == 'rush', "and plays")
        await g("__wh.closeOv()"); r = await g(MENU)
        c(r[:2] == [False, False], f"its ☰ has no Install or Download {r}")
        c(not asked, f"it asked the network for nothing {asked[:3]}")
        c(os.path.getsize(FILE) < 900_000, f"light: {os.path.getsize(FILE):,} bytes (under 900 kB)")
        c(not errs, f"no page errors in the file {errs[:2]}")
        await ctx.close()
        await b.close(); c.done()
run(main)
