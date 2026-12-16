# The store's Upgrades: what lasts the shop. Ceiling lights (walled-in things fade over 3 minutes, then never
# past half, then never), Bigger arms, Taller stacks, the robots. None of them is dealt. The 🛒 store opens any time.
from lib import *

async def main():
    async with async_playwright() as p:
        c = Checks()
        b, pg, errs = await open_game(p, 360, 740)
        g = pg.evaluate
        r = await g("[typeof __wh.coolOn,typeof __wh.CASEK,typeof __wh.isFresh]")
        c(r == ['undefined'] * 3, f"no cooler, cold case or fresh things {r}")
        await g("(()=>{const w=__wh,G=w.G;w.closeOv();G.help=false;G.need=1e9;G.stars=0;G.phase='stock';G.phaseT=Infinity})()"); await pg.wait_for_timeout(300)
        # ---- the section, first
        await pg.tap('#stoB'); await pg.wait_for_timeout(400)
        r = await g("(()=>{const hs=[...document.querySelectorAll('#sto .sth')].map(e=>e.textContent);const up=[...document.querySelectorAll('#sto .stoG')].find(x=>x.previousElementSibling.textContent==='Upgrades');return[hs,up?[...up.querySelectorAll('[data-s]')].map(e=>e.dataset.s):null]})()")
        c(r[0][0] == 'Upgrades' and 'Robots' not in r[0] and r[1] == ['lights', 'arms', 'stacks', 'robots', 'rack', 'floor'], f"the store's Upgrades section: Ceiling lights, Bigger arms, Taller stacks, the robots as one Robots tile, shelf racks, Floor column {r}")
        r = await g("['lights','arms','stacks'].map(id=>__wh.stoPrice(id))")
        c(r == [30, 15, 20], f"prices at the start: Ceiling lights 30★, Bigger arms 15★, Taller stacks 20★ {r}")
        r = await g("(()=>{const ids=__wh.cardPool().map(x=>x.c.id);return ['cooler','lights','arms','stacks','marks','clunk'].filter(id=>ids.includes(id))})()")
        c(r == [], f"none of them is dealt as a level-up {r}")
        r = await g("['lights','stacks'].every(id=>__wh.HELPS.floor.includes(id))")
        c(r, "smart dealing reads them under the floor's pressure")
        await g("__wh.storeSlide(0)"); await pg.wait_for_timeout(300)
        r = await g("[!!__wh.CARD.cooler,!!__wh.stoE('cooler')]")
        c(r == [False, False], f"no Cooler card or store item {r}")
        await pg.screenshot(path=f'{SHOTS}/upgrades-store.png')
        # ---- Ceiling lights
        await g("__wh.G.stars=1000")
        q = "(()=>{const w=__wh,G=w.G,k=3*7+3;G.ct=Math.max(G.ct,1000);G.hid[k]=G.ct-SEC;return w.digFade(k)})()"
        f = lambda t: g(q.replace('SEC', str(t)))
        r = [await f(45), await f(90)]
        c(r == [0.5, 1], f"no lights: walled-in things fade over 90 s {r}")
        await g("__wh.storeBuy('lights')"); r = [await f(45), await f(90), await f(180), await g("__wh.stoPrice('lights')")]
        c(r == [0.25, 0.5, 1, 50], f"lights 1: over 3 minutes; the next level 50★ {r}")
        await g("__wh.storeBuy('lights')"); r = [await f(90), await f(600), await g("__wh.stoPrice('lights')")]
        c(r == [0.5, 0.5, 80], f"lights 2: never past half; the next level 80★ {r}")
        await g("__wh.storeBuy('lights')"); r = [await f(600), await g("__wh.reach(3*7+3)"), await g("__wh.stoState(__wh.stoE('lights'))")]
        c(r[0] == 0 and r[2] == 'max', f"lights 3: walled-in things never fade (they still need a free side to be reached) {r}")
        # ---- a new shop: bought, they work at once
        await g("(()=>{const w=__wh;w.newGame();w.closeOv()})()")
        await g("(()=>{const w=__wh,G=w.G;G.stars=999;G.rounds=3;G.phase='down';G.pxm=1;w.storeSlide(1)})()"); await pg.wait_for_timeout(300)
        r = await g("(()=>{const up=[...document.querySelectorAll('#sto .stoG')].find(x=>x.previousElementSibling.textContent==='Upgrades');return up?[...up.querySelectorAll('[data-s]')].map(e=>e.dataset.s):null})()")
        c(r == ['lights', 'arms', 'stacks', 'robots', 'rack', 'floor'], f"a new shop's 🛒 store: the same Upgrades, the robots as one Robots tile, Floor column {r}")
        r = await g("(()=>{const w=__wh,G=w.G,ok=w.storeBuy('lights');const k=3*7+3;G.ct=Math.max(G.ct,1000);G.hid[k]=G.ct-45;return [ok,G.cards.lights||0,w.digFade(k)]})()")
        c(r == [True, 1, 0.25], f"in a new shop, Ceiling lights bought work at once {r}")
        await g("__wh.storeSlide(0)")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
