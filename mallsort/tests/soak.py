# Soak: 15 days with Clunk hired and a player who serves whatever it can, through deliveries, rushes, level-ups (taken as
# they come) and days off (the store: Bigger arms when it can), watching for page errors and for stock appearing or
# vanishing.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g("__wh.G.cards.clunk=3;__wh.hireBot();__wh.G.stars=300")
        lost = []
        for day in range(15):
            await g("(()=>{for(let i=0;i<50;i++){__wh.tick(30,1/30);const l=document.querySelector('#luS');if(l)l.click()}})()")  # put-away: Clunk unpacks
            await g("__wh.closeOv();document.querySelector('#act').click()")
            r = await g("""(()=>{const w=__wh,G=w.G;let served=0;for(let s=0;s<1500&&G.phase==='rush';s++){w.tick(6,1/30);const l=document.querySelector('#luS');if(l)l.click();
              for(let h=0;h<3;h++){const cu=w.HS[h].cust;if(!cu||cu.custom)continue;const o=w.nextLine(cu);if(!o)continue;let k=G.items.findIndex(v=>v===o.p);
               if(k<0){const bi=G.box.findIndex(b=>b[0]===o.p&&b[1]>0);if(bi>=0){G.hand=[];w.takeBox(bi)}else continue}else{G.hand=[];w.pickAt(k)}const before=w.HS[h].cust;w.serveAt(h);if(!w.HS[h].cust&&before)served++}}
              return served})()""")
            if await g("__wh.G.phase==='rush'"): await g("__wh.endRush(false)")
            #
            before = await g("[__wh.totalStock(),__wh.G.dn]")
            await g("document.querySelector('#nx')&&document.querySelector('#nx').click()")
            if await g("__wh.G.phase==='down'"):
                await g("__wh.storeBuy('arms');__wh.storeSlide(0)"); await pg.wait_for_timeout(300)
                before = await g("[__wh.totalStock(),__wh.G.dn]")
                await g("(()=>{const l=document.querySelector('#luS');if(l)l.click();__wh.closeOv();document.querySelector('#act').click()})()")
            await g("(()=>{const l=document.querySelector('#luS');if(l)l.click()})()")
            after = await g("[__wh.totalStock(),__wh.G.dn,__wh.G.phase]")
            if after[1] != before[1] + 1 or after[0] < before[0] or after[2] != 'stock': lost.append((day, before, after))
        st = await g("({r:__wh.G.rounds,stars:__wh.G.stars,served:__wh.G.served,life:__wh.G.life,batch:__wh.G.batch,level:__wh.G.level,arms:__wh.lvl('arms')})")
        print('soak:', st)
        c(st['r'] == 15 and st['served'] > 40 and st['life'] > 200 and st['level'] >= 3, f"15 days played; customers served, stars earned, levels gained {st}")
        c(not lost, f"every delivery lands in the box (free, no card) and the put-away starts {lost[:3]}")
        await pg.screenshot(path=f'{SHOTS}/soak.png')
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
