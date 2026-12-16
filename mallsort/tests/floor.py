# The one screen: layout and tile sizes on three phones (the floor first, as wide as fits, pinned to the top under the
# bar; the tiles as big as its spots where the height allows), picking up and putting down, stacks, shelf racks,
# the box, Clunk's square, and a real press-and-hold on the floor.
from lib import *
LAYOUT = """(()=>{const w=__wh,t=parseFloat(getComputedStyle(document.body).getPropertyValue('--t')),R=e=>document.querySelector(e).getBoundingClientRect(),fl=w.w2s(0,w.H)[1];
  w.G.hand=w.knownProds().slice(0,3);document.querySelector('#hand').innerHTML='';return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{const hi=document.querySelector('#hand img').getBoundingClientRect();
  res({t,S:w.S,pane:R('#pane').height,tools:R('#tools').top,floorBottom:fl,handImg:hi.width,handBottom:R('#hand').bottom,paneBottom:R('#pane').bottom,handTop:R('#hand').top,vh:innerHeight,floorRight:w.w2s(w.W,0)[0],vw:innerWidth,floorTop:w.w2s(0,0)[1],hud:document.querySelector('#hud').getBoundingClientRect().bottom})})))})()"""
async def main():
    async with async_playwright() as p:
        c = Checks()
        for (w, h, want) in ((360, 740, 50), (390, 844, 54), (411, 829, 57)):
            b, pg, errs = await open_game(p, w, h); g = pg.evaluate
            r = await g(LAYOUT)
            c(abs(r['t'] - want) <= 1 and r['S'] - 1 < r['t'] <= r['S'] and r['vw'] - r['floorRight'] <= 6, f"{w}×{h}: the panel's tiles {r['t']} px, as big as the floor's spots ({r['S']:.1f}); the floor as wide as fits")
            c(r['hud'] <= r['floorTop'] <= r['hud'] + 2 + 3 + 1, f"{w}×{h}: the floor is pinned to the top, right under the bar and its level strip ({r['floorTop']:.0f}, the bar ends {r['hud']:.0f})")
            c(abs(r['handImg'] - r['t']) <= 1 and abs(r['pane'] - (3 * r['t'] + 46)) <= 1, f"{w}×{h}: the hand's pictures and the panel are tile-sized ({r['handImg']:.0f}, {r['pane']:.0f})")
            c(r['floorBottom'] <= r['tools'] + 1 and r['paneBottom'] <= r['handTop'] + 1 and r['handBottom'] <= r['vh'] and r['floorRight'] <= r['vw'], f"{w}×{h}: floor, tools, panel and hand stack without overlapping, all on screen")
            await pg.screenshot(path=f'{SHOTS}/floor_{w}.png'); await b.close()
        b, pg, errs = await open_game(p); g = pg.evaluate
        r = await g("""(()=>{const w=__wh,G=w.G,row=ks=>[...new Set(ks.map(k=>(k/w.W)|0))];return{N:w.N,FN:w.FN,rack:w.RACKK.map(k=>k%w.W),rackRow:row(w.RACKK),noauto:[...w.RACKM].filter(Boolean).length,box:G.box.reduce((a,b)=>a+b[1],0),floor:G.items.filter(v=>v>=0).length}})()""")
        c(r == {'N': 49, 'FN': 42, 'rack': [0, 1, 2, 3, 4, 5, 6], 'rackRow': [6], 'noauto': 7, 'box': 0, 'floor': r['floor']} and r['floor'] > 0, f"7×7: storage rows 0–5, the clearance rack along row 6; a new game starts on a sloppy floor, its box empty {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kn=w.knownProds(),st=w.stockCounts();return[kn.every(p=>st[p]>=3),kn.reduce((a,p)=>a+st[p],0),Object.keys(st).length,G.batch]})()""")
        c(r == [True, 24, 4, 1], f"the starter: 24 of the first lines (at least 3 of each) and nothing else, from rush 1 {r}")
        await g(BLANK)
        # picking up and putting down
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[0]=p;G.cnt[0]=3;w.floorTap(0,0);w.floorTap(0,0);const a=[G.hand.length,G.cnt[0]];w.floorTap(2,0);const b=[G.items[w.W*0+2],G.cnt[2],G.hand.length];
          G.hand=[p,p,p,p,p,p];w.floorTap(4,0);const c=[G.cnt[4],G.hand.length];w.addAt(2);const d=[G.cnt[2],G.hand.length];G.hand=[];return{a,b,c,d}})()""")
        c(r['a'] == [2, 1] and r['b'][1:] == [2, 0], f"tap a pile to take one; tap an empty spot to put the run down {r['a'], r['b']}")
        c(r['c'] == [4, 2] and r['d'] == [4, 0], f"piles hold 4; adding fills a pile up {r['c'], r['d']}")
        # shelf racks
        r = await g("""(()=>{const w=__wh,G=w.G,h=G.hand.slice();G.hand=[w.RACK_T];w.floorHold(0,6);const inCase=G.shelf[42];w.floorHold(6,3);
          const k=3*w.W+6;const out=[inCase,G.shelf[k],w.capAt(k,w.knownProds()[0]),G.hand.length];G.shelf[k]=0;G.hand=h;return out})()""")
        c(r == [0, 1, 10, 0], f"shelf racks go on storage spots only and hold 10 {r}")
        # a real press and hold on the floor adds to a pile
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[1];G.items[8]=p;G.cnt[8]=1;G.hand=[p,p];const [x,y]=w.w2s(1.5,1.5);return[x,y]})()""")
        await pg.mouse.move(r[0], r[1]); await pg.mouse.down(); await pg.wait_for_timeout(520); await pg.mouse.up(); await pg.wait_for_timeout(80)
        c(await g("__wh.G.cnt[8]===3&&__wh.G.hand.length===0"), "press and hold a pile: what you're holding goes onto it")
        await pg.mouse.click(r[0], r[1]); await pg.wait_for_timeout(80)
        c(await g("__wh.G.cnt[8]===2&&__wh.G.hand.length===1"), "a quick tap takes one")
        # press and hold a pile without that thing in front takes the whole pile, as many as your hands hold
        r = await g("""(()=>{const w=__wh,G=w.G,[p,q]=w.knownProds(),at=k=>w.floorHold(k%w.W,(k/w.W)|0);G.items[8]=-1;G.cnt[8]=0;G.hand=[];G.items[20]=p;G.cnt[20]=4;at(20);const a=[G.hand.length,G.items[20]];
          G.items[22]=p;G.cnt[22]=4;G.hand=[q,q,q,q];at(22);const b=[G.hand.length,G.cnt[22],G.hand.slice(4).every(x=>x===p)];
          G.hand=[q,q,q,q,q,q];at(22);const d=[G.hand.length,G.cnt[22]];G.hand=[p];at(22);const e=[G.hand.length,G.cnt[22]];G.hand=[];G.items[22]=-1;G.cnt[22]=0;return{a,b,d,e}})()""")
        c(r['a'] == [4, -1], f"hold a pile with empty hands: the whole pile, its spot empty {r['a']}")
        c(r['b'] == [6, 2, True], f"hold a pile with something else in front: as many as your hands hold, at the back {r['b']}")
        c(r['d'] == [6, 2] and r['e'] == [0, 3], f"full hands take nothing; the same thing in front still adds to the pile {r['d'], r['e']}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[2];G.hand=[];G.items[30]=p;G.cnt[30]=3;const [x,y]=w.w2s(30%w.W+0.5,((30/w.W)|0)+0.5);return[x,y]})()""")
        await pg.mouse.move(r[0], r[1]); await pg.mouse.down(); await pg.wait_for_timeout(520); await pg.mouse.up(); await pg.wait_for_timeout(400)
        c(await g("__wh.G.items[30]===-1&&__wh.G.hand.length===3"), "a real press and hold on a pile with empty hands picks up all of it")
        await g("__wh.G.hand=[]")
        # the box
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.hand=[];w.toBox([kp[0],kp[0],kp[1],kp[2],kp[2],kp[2]]);w.setPanel('tray');const n0=G.box.length,first=G.box[0][1];
          for(let i=0;i<first;i++)w.takeBox(0);const hole=G.box.length===n0&&G.box[0][1]===0;G.hand=[];while(G.box.some(b=>b[1]>0)){const i=G.box.findIndex(b=>b[1]>0);w.takeBox(i);G.hand=[]}
          return{hole,reset:G.box.length,tray:!document.querySelector('#tray').classList.contains('hidden')}})()""")
        c(r['hole'] and r['reset'] == 0 and r['tray'], f"the box: taking a pile's last leaves a hole; it resets once empty {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.toBox([kp[0],kp[1]]);const fl=G.items.filter(v=>v>=0).length;w.tick(120);return[fl===G.items.filter(v=>v>=0).length,G.box.length>0]})()""")
        c(r == [True, True], "deliveries never land on the floor by themselves")
        # Clunk's square
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[6]=p;G.cnt[6]=2;G.cards.clunk=1;w.hireBot();const moved=G.items[6]===-1&&w.stockCounts()[p]>=2;G.hand=[p];w.floorTap(6,0);return[moved,G.items[6],G.hand.length]})()""")
        c(r == [True, -1, 1], f"hiring Clunk clears his square, and nothing can be put there {r}")
        # a phone that drops the cached tiles' pixels (a lost canvas): the floor paints them afresh
        await g(BLANK)
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let i=0;i<6;i++){G.items[8+i]=kp[i%kp.length];G.cnt[8+i]=3}})()""")
        await pg.wait_for_timeout(400)
        px = """(()=>{const w=__wh,[x,y]=w.w2s(1,1),s=w.S,d=document.querySelector('#c').getContext('2d').getImageData(Math.round((x+s*0.15)*w.DPR),Math.round((y+s*0.15)*w.DPR),Math.round(s*0.7*w.DPR),Math.round(s*0.5*w.DPR)).data,m=[0,0,0];let n=0;for(let i=0;i<d.length;i+=4){m[0]+=d[i];m[1]+=d[i+1];m[2]+=d[i+2];n++}return m.map(v=>Math.round(v/n))})()"""
        a0 = await g(px)
        await g("for(const cv of __wh.TILES.values()){cv.width=cv.width} __wh.G.cnt[8]=2")
        await pg.wait_for_timeout(300); a1 = await g(px)
        await g("[...__wh.TILES.values()][0].dispatchEvent(new Event('contextrestored'))")
        await pg.wait_for_timeout(300); a2 = await g(px)
        await g("for(const cv of __wh.TILES.values()){cv.width=cv.width} __wh.G.cnt[8]=3;document.dispatchEvent(new Event('visibilitychange'))")
        await pg.wait_for_timeout(300); a3 = await g(px)
        near = lambda u, v: sum(abs(i - j) for i, j in zip(u, v)) < 40
        c(not near(a1, a0) and near(a2, a0) and near(a3, a0), f"tiles the phone emptied are painted again (a lost canvas, coming back to the page) {[a0, a1, a2, a3]}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
