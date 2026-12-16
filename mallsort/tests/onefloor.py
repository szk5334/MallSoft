# One floor: no drawers. A 7 × 7 grid: 6 storage rows and the clearance rack's row (rack.py has the rack);
# the bar always open; Taller stacks to 10; Bigger arms and Taller stacks in the store, stacks dearer each level.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 411, 770); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # ---- the layout
        r = await g("""(()=>{const w=__wh;return [w.W,w.H,w.N,w.FN,w.RACKK,typeof w.CASEK,typeof w.SELFK]})()""")
        c(r[:4] == [7, 7, 49, 42] and r[4] == list(range(42, 49)) and r[5] == r[6] == 'undefined', f"7 × 7: 42 storage spots and the clearance rack's row of 7, no cold case or self-serve {r[:4]}")
        await pg.wait_for_timeout(300)
        r = await g("""(()=>{const w=__wh,dock=document.querySelector('#dock').getBoundingClientRect().top,bar=document.querySelector('#bar').getBoundingClientRect().bottom,t=parseFloat(getComputedStyle(document.body).getPropertyValue('--t'));return [+w.S.toFixed(1),Math.round(w.w2s(0,0)[1]),Math.round(w.w2s(0,7)[1]),Math.round(dock),Math.round(bar),t]})()""")
        c(r[0] >= 57 and r[1] >= r[4] and r[2] <= r[3] and r[5] >= 46, f"at 411 × 770 the spots as wide as fits (~58 px), the panel's tiles at least 46 {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,q=w.knownProds()[0];G.hand=[q];w.floorTap(3,6);const a=G.items[45]===q;w.floorTap(3,6);return [a,G.hand.length]})()""")
        c(r == [True, 1], f"the rack takes things with a tap, like the floor {r}")
        # ---- the bar, one row always: no level strip in any phase, and a tap on the
        # bar changes nothing
        await g(BLANK); await pg.wait_for_timeout(300)
        LV = """(()=>{const h=document.querySelector('#hud').getBoundingClientRect(),b=document.querySelector('#bar').getBoundingClientRect();return [!document.querySelector('#lvbar'),Math.round(h.bottom-b.bottom)<=4,Math.round(h.bottom)]})()"""
        a = await g(LV); await pg.mouse.click(120, 14); await pg.wait_for_timeout(200); b2 = await g(LV)
        await g("__wh.closeOv();__wh.G.phase='down'"); await pg.wait_for_timeout(300); d = await g(LV); await g("__wh.G.phase='stock'")
        c(a[0] and a[1] and a == b2 == d, f"the bar is one row, in a put-away and on a day off; a tap on it changes nothing {[a, b2, d]}")
        # ---- Taller stacks stop at 10
        r = await g("""(()=>{const w=__wh,G=w.G;G.cards.stacks=5;const a=w.UV('stack');G.cards.stacks=9;const b=w.UV('stack');G.cards.stacks=0;return [a,b]})()""")
        c(r == [10, 10], f"Taller stacks top out at 10 {r}")
        await pg.wait_for_timeout(300); await pg.screenshot(path=f'{SHOTS}/onefloor-shop.png')
        # ---- the store sells Bigger arms and Taller stacks; never dealt
        await g("(()=>{const w=__wh,G=w.G;w.newGame();w.closeOv();G.help=false})()"); await pg.wait_for_timeout(400)
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=99999;const a0=w.cap(),s0=w.UV('stack');
          for(let i=0;i<5;i++)w.storeBuy('arms');const p=[];for(let i=0;i<5;i++){p.push(w.stoPrice('stacks'));w.storeBuy('stacks')}const pool=w.cardPool?w.cardPool().map(c=>c.id||c):[];
          return [a0,s0,w.cap(),w.UV('stack')===10,w.stoState(w.stoE('stacks')),pool.includes('arms')||pool.includes('stacks'),!w.dealt(w.CARD.arms)&&!w.dealt(w.CARD.stacks),p.every((x,i)=>!i||x>p[i-1]*1.3)]})()""")
        c(r[0] == 6 and r[1] == 4 and r[2] == 12 and r[3] and r[4] == 'max' and not r[5] and r[6] and r[7],
          f"the store's Upgrades: Bigger arms to 12, Taller stacks to 10, each level of stacks much dearer than the last; level-ups never deal them {r}")
        # the bar never covers the floor's top row while you play, in a put-away or a rush, on a phone or a Chromebook's window
        #
        GAP = """(()=>{const f=__wh.floorRect(),h=document.querySelector('#hud').getBoundingClientRect();return [true,Math.round(h.bottom-f.y)]})()"""
        out = []
        for (vw, vh) in [(411, 770), (360, 740), (603, 1000)]:
            await pg.set_viewport_size({'width': vw, 'height': vh}); await g("__wh.closeOv();__wh.G.phase='stock';__wh.G.phaseT=1e6"); await pg.wait_for_timeout(250)
            out.append(('shop', vw, await g(GAP)))
            await g("__wh.startRush(false);__wh.HS.forEach(h=>{h.cust=null;h.cd=999})"); await pg.wait_for_timeout(250)
            out.append(('rush', vw, await g(GAP)))
            await g("(()=>{const w=__wh;w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv()})()")
        c(all(t and gap <= 0 for _, _, (t, gap) in out), f"while you play the bar ends above the floor, in a put-away and a rush {out}")
        c(not errs, f"no page errors {errs[:3]}")
        await b.close(); c.done()
run(main)
