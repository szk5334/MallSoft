# The wider floor: columns bought from the store, one at a time, on the right; every 7 a bay on its own
# flower paper (kept for the life of the shop) with its sign; 7 columns on screen, scrolled by a Windows 95 scroll bar
# under the floor (drag the thumb, tap the track, tap an arrow), by dragging a pile or a sleeping robot to the floor's
# side; the clearance rack 7 spots, pinned under whatever columns show above it (a bottom-row pile
# counts the rack spot under it when its bay is on screen as its side, so scrolling never dims anything); a rainbow row
# is a row within one bay. Until a column is bought nothing changes.
from lib import *

FILL = """(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let k=0;k<w.FN;k++)if(!w.botSq(k)&&G.items[k]<0&&k%3===0){G.items[k]=kp[k%kp.length];G.cnt[k]=2}})()"""
async def bar(pg):
    return await pg.evaluate("(()=>{const m=document.querySelector('#mm'),r=m.getBoundingClientRect(),L=__wh.mmLay();return {x:r.left,y:r.top,w:r.width,h:r.height,on:m.style.display!=='none',L}})()")

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 411, 770); g = pg.evaluate
        await g(BLANK)
        # ---- a new shop: one bay, nothing new on screen
        t0 = await g("getComputedStyle(document.body).getPropertyValue('--t')")
        r = await g("(()=>{const w=__wh,G=w.G;return [w.W,G.W,w.N,w.FN,!!w.bayName(0),document.querySelector('#mm').style.display,w.VIEW]})()")
        c(r == [7, 7, 49, 42, True, 'none', 0], f"a new shop: 7 columns, its own paper, no scroll bar {r}")
        # ---- the store sells columns (the Shop only), 40★ and 15 more each, × the earning rate
        r = await g("(()=>{const w=__wh,G=w.G;w.G.pxm=1;G.stars=1000;const a=w.stoPrice('floor');const s0=G.stars;const ok=w.storeBuy('floor');return [a,ok,s0-G.stars,w.W,G.W,w.stoPrice('floor'),w.CARD.floor.name]})()")
        c(r == [40, True, 40, 8, 8, 55, 'Floor column'], f"a Floor column: 40★, the next 55★; the floor 8 wide {r}")
        await pg.wait_for_timeout(700)
        r = await g("(()=>{const w=__wh,G=w.G;return [w.VIEW,G.view,2,new Set([w.bayName(0),w.bayName(1)]).size,w.NEWCOL]})()")
        c(r == [1, 1, 2, 2, None], f"the floor glides right to show it; Bay 2 opens on a paper of its own {r}")
        bb = await bar(pg); t1 = await g("getComputedStyle(document.body).getPropertyValue('--t')")
        c(bb['on'] and bb['h'] >= 36 and bb['L']['h'] == 36, f"the scroll bar shows under the floor, 36 px thick {bb}")
        c(int(t0[:-2]) - 10 <= int(t1[:-2]) < int(t0[:-2]), f"on a short screen the panel's tiles give up some px for it, the floor's spots none {t0} {t1}")
        # the bar one row, so a 411 × 829 phone keeps full tiles and spots with the 36-px scroll bar; at
        # 360 × 740 the spots stay full and the tiles give a few px
        out = []
        for (vw, vh) in [(411, 829), (360, 740)]:
            await pg.set_viewport_size({'width': vw, 'height': vh}); await pg.wait_for_timeout(500)
            out.append(await g("[(innerWidth-8)/7,__wh.S,parseInt(getComputedStyle(document.body).getPropertyValue('--t')),getComputedStyle(document.querySelector('#mm')).display!=='none']"))
        c(abs(out[0][1] - out[0][0]) < 0.01 and out[0][2] == 57 and out[0][3] and abs(out[1][1] - out[1][0]) < 0.01 and 44 <= out[1][2] < 50,
          f"with a wider floor and its 36-px scroll bar: 411 × 829 full spots and 57 px tiles; 360 × 740 full spots, the tiles give a few px {out}")
        await pg.set_viewport_size({'width': 411, 'height': 770}); await pg.wait_for_timeout(400)
        # ---- every spot keeps its column and row; the robots their squares
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.hireBot();w.hireClink();G.items[w.ix(6,2)]=kp[0];G.cnt[w.ix(6,2)]=3;G.items[w.ix(3,5)]=kp[1];G.cnt[w.ix(3,5)]=2;G.items[w.RACKK[2]]=kp[2];G.cnt[w.RACKK[2]]=1;
          const sq=[w.sqOf(G.bot),w.sqOf(G.bot3)].map(k=>[w.kx(k),w.ky(k)]);w.growFloor();const sq2=[w.sqOf(G.bot),w.sqOf(G.bot3)].map(k=>[w.kx(k),w.ky(k)]);
          return [G.items[w.ix(6,2)]===kp[0]&&G.cnt[w.ix(6,2)]===3,G.items[w.ix(3,5)]===kp[1],G.items[w.RACKK[2]]===kp[2],JSON.stringify(sq)===JSON.stringify(sq2),sq2,G.items.length===w.N,w.N]})()""")
        c(r[:4] == [True, True, True, True] and r[4] == [[6, 0], [0, 5]] and r[5], f"a new column: every pile keeps its column and row, the rack its own, Clunk and Clink their squares {r}")
        for _ in range(12): await g("__wh.growFloor()")
        await pg.wait_for_timeout(700)
        r = await g("(()=>{const w=__wh,G=w.G;return [w.W,3,new Set([0,1,2].map(w.bayName)).size,w.VIEW,w.N]})()")
        c(r == [21, 3, 3, 14, 133], f"three bays, three papers, none shared {r}")
        # ---- the rack under the view
        r = await g("(()=>{const w=__wh;const o=[];for(const v of [0,7,14]){w.setViewF(v);o.push([w.ix(v+3,6)===w.FN+3,w.nbrs(w.FN+3).includes(w.ix(v+3,5)),w.kx(w.FN+3)])}w.setViewF(14);return o})()")
        c(r == [[True, True, 3], [True, True, 10], [True, True, 17]], f"the rack's spots sit under whatever columns are on screen {r}")
        # ---- reach: a bottom-row pile in another bay keeps its free side whatever is on screen
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.hid.fill(-1);const k=w.ix(10,5);G.items[k]=kp[0];G.cnt[k]=1;
          for(const j of [w.ix(9,5),w.ix(11,5),w.ix(10,4)]){G.items[j]=kp[1];G.cnt[j]=1}const o=[];for(const v of [0,7,14]){w.setViewF(v);w.digLook();o.push([w.reach(k),G.hid[k]])}
          G.items[w.FN+3]=kp[2];G.cnt[w.FN+3]=1;w.setViewF(7);w.digLook();o.push([w.reach(k)]);G.items[w.FN+3]=-1;G.cnt[w.FN+3]=0;return o})()""")
        c(r == [[True, -1], [True, -1], [True, -1], [True]], f"a bottom-row pile walled in on three sides stays in reach at any view, even with the rack spot under it taken: the clearance rack never walls a pile in {r}")
        # ---- a shove from the bottom row goes onto the rack spot under it on screen
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.phase='stock';for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}w.setViewF(7);const k=w.ix(9,5);G.items[k]=kp[0];G.cnt[k]=2;
          const ok=w.digShove(k,[0,1]);return [ok,G.items[w.FN+2]===kp[0],G.items[k]]})()""")
        c(r == [True, True, -1], f"a shove down from column 9 lands on the rack spot under it (with columns 7–13 on screen) {r}")
        # ---- taps only on screen
        r = await g("(()=>{const w=__wh,f=w.floorRect();return [w.spotAt(f.x-3,f.y+10),w.spotAt(f.x+f.s*7+3,f.y+10),w.spotAt(f.x+f.s*0.5,f.y+f.s*0.5)]})()")
        c(r[0] == [-1, -1] and r[1] == [-1, -1] and r[2] == [7, 0], f"a tap outside the 7 columns on screen does nothing; inside, it's the column under it {r}")
        # ---- the scroll bar: an arrow, the track, the thumb
        await g("__wh.setViewF(7)"); await pg.wait_for_timeout(200)
        bb = await bar(pg); L = bb['L']; y = bb['y'] + L['y0'] + L['h'] / 2
        await pg.mouse.click(bb['x'] + bb['w'] - L['aw'] / 2, y); await pg.wait_for_timeout(450)
        v1 = await g("__wh.VIEW")
        await pg.mouse.click(bb['x'] + L['aw'] / 2, y); await pg.wait_for_timeout(450)
        v2 = await g("__wh.VIEW")
        c(v1 == 8 and v2 == 7, f"an arrow scrolls a column {v1} {v2}")
        bb = await bar(pg); L = bb['L']
        await pg.mouse.click(bb['x'] + L['tx'] + L['tw'] - 3, y); await pg.wait_for_timeout(500)
        v3 = await g("__wh.VIEW")
        await pg.mouse.click(bb['x'] + L['tx'] + 3, y); await pg.wait_for_timeout(500)
        v4 = await g("__wh.VIEW")
        c(v3 == 14 and v4 == 0, f"a tap on the track jumps there {v3} {v4}")
        bb = await bar(pg); L = bb['L']; tx = bb['x'] + L['thx'] + L['thw'] / 2
        await pg.mouse.move(tx, y); await pg.mouse.down(); await pg.mouse.move(tx + (L['tw'] - L['thw']) * 0.5 + 10, y, steps=6)
        mid = await g("[__wh.VIEWF,!!__wh.GLIDE]"); await pg.mouse.up(); await pg.wait_for_timeout(450)
        v5 = await g("[__wh.VIEW,__wh.VIEWF,__wh.G.view]")
        c(6 < mid[0] < 9 and not mid[1] and v5[0] == v5[1] == v5[2] and 6 <= v5[0] <= 8, f"dragging the thumb moves the floor with it; let go, it eases to a column {mid} {v5}")
        # ---- dragging a pile to the floor's side scrolls a column at a time
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}w.setViewF(7);G.items[w.ix(8,2)]=kp[0];G.cnt[w.ix(8,2)]=1})()""")
        f = await g("__wh.floorRect()"); S = f['s']
        sx, sy = f['x'] + 1.5 * S, f['y'] + 2.5 * S
        await pg.mouse.move(sx, sy); await pg.mouse.down(); await pg.mouse.move(sx - 0.7 * S, sy, steps=4); await pg.mouse.move(f['x'] + 0.2 * S, sy, steps=6)
        await pg.wait_for_timeout(1100)
        r = await g("(()=>{const w=__wh,G=w.G,kp=w.knownProds();let at=-1;for(let k=0;k<w.FN;k++)if(G.items[k]===kp[0])at=w.kx(k);return [w.VIEW,at]})()")
        await pg.mouse.up(); await pg.wait_for_timeout(300)
        c(r[0] < 7 and r[1] < 7, f"a pile shoved to the floor's left side: the floor scrolls and the pile goes on into Bay 1 {r}")
        # ---- a rainbow row is a row within one bay
        r = await g("""(()=>{const w=__wh,G=w.G;for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}const cols=[0,1,2,3,4,5,6];for(let i=0;i<7;i++){const k=w.ix(7+i,0);G.items[k]=w.wholeId(i,i,0);G.cnt[k]=1}
          const a=[...w.rainbowRows()];for(let i=0;i<7;i++){const k=w.ix(7+i,0);G.items[k]=-1;G.cnt[k]=0;const j=w.ix(5+i,1);G.items[j]=w.wholeId(i,i,0);G.cnt[j]=1}return [a,[...w.rainbowRows()]]})()""")
        c(r[0] == [6] and r[1] == [], f"a rainbow row counts within a bay (Bay 2's top row), not across a bay line {r}")
        # ---- the robots walk the whole floor
        r = await g("(()=>{const w=__wh,p=w.pathTo(w.bfsFrom(6),w.ix(20,3));return [p&&p.length,p&&p.every(k=>k<w.FN)]})()")
        c(r == [17, True], f"a robot's path from Clunk's square to Bay 3, on the storage floor {r}")
        # ---- saved: the width and the view (the papers are drawn afresh each page load)
        pap = await g("[0,1,2].map(__wh.bayName).join()"); await g("__wh.setViewF(9);__wh.save()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(400)
        r = await g("(()=>{const w=__wh,G=w.G;return [w.W,G.W,w.VIEW,[0,1,2].map(w.bayName).join(),w.N,G.items.length,document.querySelector('#mm').style.display]})()")
        c(r[:3] == [21, 21, 9] and r[3] != pap and r[4] == r[5] == 133 and r[6] == 'block', f"a reload keeps the floor's width and the view; the bays' papers are drawn afresh {r}")
        # ---- robots for every bay, unload squares, Robot lifts
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=1e6;w.G.pxm=1;const shown=()=>w.STORE.filter(e=>(!e.show||e.show())&&w.cardHere(w.CARD[e.id]||{})).map(e=>e.id);
          const a=shown();w.ensureBayCards();w.takeCard('clunk');w.takeCard('clink');w.takeCard('clunk2');w.takeCard('clink3');G.cards.clink=3;
          const c3=G.xbots.find(x=>x.id==='clink3');
          return {a:a.filter(i=>/^cl[iu]nk|^uld|^lifts|^robots/.test(i)),lv:[w.lvl('clunk'),w.lvl('clunk2'),w.lvl('clink3'),w.clinkLvOf(c3)===w.CL_LV[3]],xb:G.xbots.map(x=>[x.id,w.kx(x.sq),w.ky(x.sq),x.clink]),name:w.CARD.clink3.name}})()""")
        c(r['a'] == ['robots', 'uld'], f"three bays full: the Robots tile (its steps hire each bay's robots and Robot lifts) and an unload square {r['a']}")
        c(r['lv'] == [1, 1, 1, True] and r['xb'] == [['clunk2', 13, 0, False], ['clink3', 14, 5, True]] and r['name'] == 'Clink 3',
          f"a bay's robot is hired at its bay's corner (the unpacker top right, the tidier bottom left) and works at its kind's level {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;const p0=w.stoPrice('uld');w.storeBuy('uld');const inbox=G.box.some(p=>p[0]===w.ULD_T);G.box=[];G.hand=[w.ULD_T];const k=w.ix(16,2);G.items[k]=-1;
          const ok=w.applyAt(k);const wall=[w.botSq(k),w.digWall?w.digWall(k):null];const u=w.unloadSqs();w.floorHold(16,2);const back=[G.hand[0]===w.ULD_T,G.uld[k]];G.hand=[];return {p0,inbox,ok,wall,u,back,k}})()""")
        c(r['p0'] == 40 and r['inbox'] and r['ok'] and r['wall'][0] and r['u'] == [6, r['k']] and r['back'] == [True, 0],
          f"an unload square: 40★, a tile in the box, set down with a hold (a robot square: a wall), picked back up with a hold {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.uldBought=0;for(let i=0;i<3;i++){G.uld.fill(0);}G.hand=[];G.box=[];for(let i=0;i<3;i++)w.storeBuy('uld');const n=w.uldCount();const s=w.stoState(w.STORE.find(e=>e.id==='uld'));G.box=[];return [n,s]})()""")
        c(r == [3, 'full'], f"one unload square for each bay {r}")
        # the store's unload tile: too dear, its price in red; as many as you can have, no price (B4)
        tile = "(()=>{const b=document.querySelector('#sto [data-s=\"uld\"]');return b?[b.dataset.st,b.querySelector('.sp')?.textContent||'',getComputedStyle(b.querySelector('.sp')||b).color,b.querySelector('.sl')?.textContent||'']:null})()"
        await g("(()=>{const w=__wh,G=w.G;G.stars=9999;G.uld.fill(0);G.box=[];for(let i=0;i<3;i++)w.storeBuy('uld')})()")
        await g("__wh.storeSlide(1)"); await pg.wait_for_timeout(450)
        full = await g(tile)
        await g("(()=>{const w=__wh,G=w.G;w.storeSlide(0);G.box=[];G.uldBought=1;G.stars=5})()"); await pg.wait_for_timeout(450)
        await g("__wh.storeSlide(1)"); await pg.wait_for_timeout(450)
        dear = await g(tile)
        await g("(()=>{const w=__wh,G=w.G;w.storeSlide(0);G.stars=9999})()"); await pg.wait_for_timeout(450)
        c(full and full[0] == 'full' and full[1] == '' and full[3] == 'One a bay' and dear and dear[0] == 'dear' and dear[1].startswith('★') and dear[2] == 'rgb(255, 138, 122)',
          f"the unload tile: too dear shows its price in red; with one for every bay it shows no price, only 'One a bay' {full} {dear}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.uld.fill(0);const u=w.ix(15,1);G.uld[u]=1;G.box=[[kp[0],3]];G.phase='stock';
          const b2=G.xbots[0],s2=w.brainOf(b2);b2.carry=[];s2.mode='idle';w.botPlan(b2,s2);const a=[s2.mode,s2.src];w.botPlan(G.bot,w.B);const c=[w.B.src];
          const far=w.ix(18,3);G.items[far]=kp[1];G.cnt[far]=1;G.items[w.ix(2,2)]=kp[1];G.cnt[w.ix(2,2)]=4;const n1=w.nearerBot(G.bot,far,99),n2=w.nearerBot(b2,far,w.bfsFrom(w.botCell(b2)).d[far]);G.box=[];return {a,c,u,n:[n1,n2]}})()""")
        c(r['a'] == ['fetch', r['u']] and r['c'] == [6] and r['n'] == [True, False], f"each unpacker unpacks at the unload square nearest it; a job is left to the robot nearer to it {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;const q=w.sqOf(G.xbots[0]);const a=w.pathTo(w.bfsFrom(6),q).length;G.stars=1e6;w.takeCard('lifts');const b=w.pathTo(w.bfsFrom(6),q).length;
          const bot=G.bot,s=w.B;bot.x=6.5;bot.y=0.5;s.path=[q];s.i=0;s.pause=0;w.botWalk(bot,s,1,1/60);return [a,b,w.lvl('lifts'),[bot.x,bot.y]]})()""")
        c(r[0] == 7 and r[1] == 1 and r[2] == 1 and r[3] == [13.5, 0.5], f"Robot lifts: Clunk's square to Clunk 2's is one step, taken at once {r}")
        # 
        r = await g("(()=>{const w=__wh,G=w.G,k=w.ix(12,1);return [w.botDist(6,k),w.botDist(6,k,null),w.botDist(w.ix(1,1),w.ix(2,2))]})()")
        c(r == [2, 6, 1], f"with Robot lifts, how far the robots reckon a spot is goes through the lifts when that's shorter (Clunk's square to beside Clunk 2's: 2, not 6); short hops stay straight {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;const sq=G.xbots.map(x=>[w.kx(x.sq),w.ky(x.sq)]);G.uld.fill(0);G.uld[w.ix(15,1)]=1;w.growFloor();return [sq,G.xbots.map(x=>[w.kx(x.sq),w.ky(x.sq)]),G.uld[w.ix(15,1)],G.uld.length===w.N]})()""")
        c(r[0] == r[1] and r[2] == 1 and r[3], f"a new column: the bay robots and unload squares keep their places {r}")
        await g("__wh.save()"); await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(400)
        r = await g("(()=>{const w=__wh,G=w.G;return [G.xbots.map(x=>x.id),G.uld[w.ix(15,1)],w.lvl('lifts'),w.lvl('clunk2'),!!w.CARD.clink3]})()")
        c(r == [['clunk2', 'clink3'], 1, 1, 1, True], f"saved: the bay robots (hired: level 1), the unload squares, Robot lifts {r}")
        # ---- a bay's sign is see-through: the pile under it shows
        sign = """(()=>{const w=__wh,[x,y]=w.w2s(7,0),s=w.S,d=document.querySelector('#c').getContext('2d').getImageData(Math.round((x+5)*w.DPR),Math.round((y+3)*w.DPR),Math.round(s*0.35*w.DPR),Math.round(s*0.12*w.DPR)).data,m=[0,0,0];let n=0;for(let i=0;i<d.length;i+=4){m[0]+=d[i];m[1]+=d[i+1];m[2]+=d[i+2];n++}return m.map(v=>Math.round(v/n))})()"""
        put = """(b=>{const w=__wh,G=w.G;const v=w.knownProds().find(p=>w.colOf(p)===b),k=w.ix(7,0);G.items[k]=v;G.cnt[k]=3;w.setViewF(7);w._prof.dirty();return v})"""
        # the darkest and lightest colors of the lines known (whichever the catalogue brought out)
        cols = await g("(()=>{const w=__wh,s=new Set(w.knownProds().map(p=>w.colOf(p))),L=b=>{const h=w.COLS[b].replace('#','');return[0,2,4].reduce((t,i)=>t+parseInt(h.substr(i,2),16),0)};return [...s].sort((a,b)=>L(a)-L(b))})()")
        r1 = await g(f"({put})({cols[0]})"); await pg.wait_for_timeout(300); a = await g(sign)
        r2 = await g(f"({put})({cols[-1]})"); await pg.wait_for_timeout(300); bb2 = await g(sign)
        await g("(()=>{const w=__wh,G=w.G,k=w.ix(7,0);G.items[k]=-1;G.cnt[k]=0;w._prof.dirty()})()")
        c(len(cols) > 1 and sum(abs(x - y) for x, y in zip(a, bb2)) > 30, f"a bay's sign is see-through: two colors of pile under it show through it differently {a} {bb2}")
        await g(FILL)
        r = await g(f"""(()=>{{const w=__wh,G=w.G,kp=w.knownProds();for(const id of ['clunk','clink','clunk2','clink2','clunk3','clink3']){{G.cards[id]=Math.max(G.cards[id]||0,1);w.CARD[id].kind;}}w.hireBayBot('clink2');w.hireBayBot('clunk3');
          G.cards.clunk=6;G.cards.clink=5;G.cards.clunk2=6;G.cards.clink2=5;G.cards.clunk3=6;G.cards.clink3=5;G.box=[[kp[0],6],[kp[1],6],[kp[2],6]];G.phase='stock';G.phaseT=1e9;const b0=w.boxCount();const t0=performance.now();w.tick(900,1/60);
          return {{ms:(performance.now()-t0)/900,bots:G.xbots.length+2,unpacked:b0-w.boxCount()}}}})()""")
        c(r['ms'] < 8 and r['bots'] == 6 and r['unpacked'] > 0, f"three bays with all six robots at their best, 15 s of put-away: {r['ms']:.2f} ms a step, {r['unpacked']} unpacked {r}")
        # ---- five bays at most
        r = await g("""(()=>{const w=__wh,G=w.G;G.stars=1e7;while(w.W<35)w.growFloor();const W1=w.W;w.growFloor();const W2=w.W;
          const st=w.stoState(w.stoE('floor')),bought=w.storeBuy('floor'),s0=G.stars;
          return [W1,W2,w.floorFull(),st,bought,w.W,w.tblMax(),w.BAYS_MAX]})()""")
        c(r == [35, 35, True, 'max', False, 35, 28, 5], f"five bays (35 columns) at most: a sixth bay's column isn't sold and growFloor stops; tables up to 28 {r}")
        # the scroll bar stays through a session: rushes, days off, the store, the panel, a resize, and its drawing lost
        # while the app was away (B8)
        mmbar = """(()=>{const m=document.querySelector('#mm');if(!m||getComputedStyle(m).display==='none')return 'hidden';const r=m.getBoundingClientRect();
          const d=m.getContext('2d').getImageData(0,Math.floor(m.height/2),m.width,1).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i])n++;return r.height>=30&&n>m.width*0.9?'ok':'blank '+r.height+' '+n})()"""
        seen = []
        await g("(()=>{const w=__wh,G=w.G;w.closeOv();while(w.W<16)w.growFloor();G.phase='stock';G.phaseT=60})()"); await pg.wait_for_timeout(700)
        seen.append(['grown', await g(mmbar)])
        for step, js in [('rush', "__wh.startRush(true);__wh.closeOv()"), ('rush over', "__wh.endRush(true);__wh.closeOv()"),
                         ('day off', "(()=>{const w=__wh,G=w.G;G.rounds=6;G.phase='sum';G.lastRS=w.RS;w.afterSummary();w.closeOv()})()"),
                         ('store', "__wh.storeSlide(1)"), ('store shut', "__wh.storeSlide(0)"), ('box', "__wh.setPanel('tray')"), ('orders', "__wh.setPanel('board')")]:
            await g(js); await pg.wait_for_timeout(500); seen.append([step, await g(mmbar)])
        await pg.set_viewport_size({'width': 360, 'height': 740}); await pg.wait_for_timeout(500); seen.append(['360 wide', await g(mmbar)])
        await pg.set_viewport_size({'width': 411, 'height': 829}); await pg.wait_for_timeout(500); seen.append(['411 wide', await g(mmbar)])
        # the drawing lost while hidden (the phone takes a hidden app's canvas memory back): it's drawn again on return
        await g("(()=>{const m=document.querySelector('#mm');m.getContext('2d').clearRect(0,0,m.width,m.height);document.dispatchEvent(new Event('visibilitychange'))})()"); await pg.wait_for_timeout(400)
        seen.append(['back from hidden', await g(mmbar)])
        await g("(()=>{const m=document.querySelector('#mm');m.getContext('2d').clearRect(0,0,m.width,m.height);m.dispatchEvent(new Event('contextrestored'))})()"); await pg.wait_for_timeout(400)
        seen.append(['context restored', await g(mmbar)])
        c(all(x[1] == 'ok' for x in seen), f"the floor's scroll bar stays drawn through rushes, days off, the store, the panel, resizes, and a lost drawing {seen}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
