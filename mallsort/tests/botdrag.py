# Dragging a sleeping robot: a robot napping on the floor in a rush can be dragged anywhere on the floor (the rack row too),
# following the finger spot by spot any way it goes, over the piles (nothing moves),
# stopping at the edge and before another robot. Let go and it naps there; it wakes and carries on from there. Awake
# robots can't be dragged; a tap on a sleeping one still takes from the pile under it.
from lib import *

async def main():
    async with async_playwright() as p:
        c = Checks()
        b, pg, errs = await open_game(p); g = pg.evaluate
        await g(BLANK)
        await g("""(()=>{const w=__wh,G=w.G,P=window.P=w.knownProds();G.cards.clunk=1;w.hireBot();G.cards.clink=1;w.hireClink();
          for(const k of [2,3,4,5,13,20])G.items[k]=P[k%3],G.cnt[k]=2;G.bot.x=6.5;G.bot.y=1.5;G.bot3.x=0.5;G.bot3.y=1.5;w.startRush(false);w.HS.forEach(h=>{h.cust=null;h.cd=1e9});G.phaseT=1e6;w.tick(5)})()""")
        r = await g("[__wh.B.mode,__wh.B3.mode]")
        c(r == ['nap', 'nap'], f"in a rush the robots (Clunk and Clink) nap where they stopped {r}")
        f = await g("__wh.floorRect()"); X, Y, S = f['x'], f['y'], f['s']
        async def drag(x0, y0, x1, y1, up=True):
            await pg.mouse.move(X + x0 * S, Y + y0 * S); await pg.mouse.down()
            for i in range(1, 13): await pg.mouse.move(X + (x0 + (x1 - x0) * i / 12) * S, Y + (y0 + (y1 - y0) * i / 12) * S); await pg.wait_for_timeout(16)
            if up: await pg.mouse.up(); await pg.wait_for_timeout(80)
        before = await g("JSON.stringify([__wh.G.items,__wh.G.cnt])")
        await drag(6.5, 1.5, 3.5, 1.7)
        r = await g("[__wh.G.bot.x,__wh.G.bot.y,__wh.B.mode]")
        c(r == [3.5, 1.5, 'nap'], f"dragged three spots left along its row, it naps there {r}")
        c(await g("JSON.stringify([__wh.G.items,__wh.G.cnt])") == before, "it floated over the piles: nothing moved")
        await drag(3.5, 1.5, 3.9, 4.5)
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [3.5, 4.5], "down its column: a little sideways drift doesn't move it over")
        await drag(3.5, 4.5, 3.5, 9.5)
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [3.5, 6.5], "it stops at the floor's edge")
        await drag(3.5, 6.5, 3.5, 1.5); await drag(3.5, 1.5, -2, 1.5)
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [1.5, 1.5], "and before another robot")
        # one drag can turn: down three, then right three
        async def path(pts):
            await pg.mouse.move(X + pts[0][0] * S, Y + pts[0][1] * S); await pg.mouse.down()
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                for i in range(1, 9): await pg.mouse.move(X + (ax + (bx - ax) * i / 8) * S, Y + (ay + (by - ay) * i / 8) * S); await pg.wait_for_timeout(12)
            await pg.mouse.up(); await pg.wait_for_timeout(80)
        await path([(1.5, 1.5), (1.5, 4.5), (4.5, 4.5)])
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [4.5, 4.5], "one drag turns a corner: down its column, then along the row")
        await path([(4.5, 4.5), (4.5, 1.5), (1.5, 1.5)])
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [1.5, 1.5], "…and back the same way")
        # a tap on it takes from the pile under it
        await g("(()=>{const w=__wh,G=w.G;G.hand=[];G.items[8]=window.P[0];G.cnt[8]=3})()")
        await pg.mouse.click(X + 1.5 * S, Y + 1.5 * S); await pg.wait_for_timeout(80)
        c(await g("[__wh.G.hand.length,__wh.G.cnt[8],__wh.G.bot.x]") == [1, 2, 1.5], "a tap on a sleeping robot takes one from the pile under it")
        await g("__wh.G.hand=[]")
        # the rush ends: it wakes where it is
        await g("(()=>{const w=__wh,G=w.G;w.HS.forEach(h=>h.cust=null);w.endRush(true);w.closeOv();G.phase='stock';G.phaseT=Infinity;w.tick(2)})()")
        r = await g("[__wh.B.mode!=='nap',__wh.botCell(__wh.G.bot)]")
        c(r[0] and r[1] in (8, 7, 9, 1, 15), f"after the rush it wakes and carries on from where it was left {r}")
        # awake: no drag
        await g("(()=>{const w=__wh,G=w.G;G.bot.x=5.5;G.bot.y=3.5;w.B.mode='idle';w.B.path=[];w.B.scan=99;w.B.pause=99})()")
        await drag(5.5, 3.5, 2.5, 3.5)
        c(await g("[__wh.G.bot.x,__wh.G.bot.y]") == [5.5, 3.5], "an awake robot can't be dragged")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
