# Clink, the tidying robot, hired on the Robots path: from his square (bottom left of the storage floor) he rearranges
# the floor for the tidy score while you put away and on days off, never in a rush; careful (nothing lost, nothing on
# the clearance rack) and he comes to rest when the floor is as tidy as his moves can make it. What he does by level:
# merging (1), whole lines and the tables (2), colors, beacons and swaps (3), rainbow bays (4), racks to beacons (5).
from lib import *
import json

# a messy floor: lines in part piles scattered over the storage floor
MESS = """(()=>{const w=__wh,G=w.G;G.batch=12;const kp=w.knownProds().slice(0,12);let seed=7;const rnd=()=>(seed=seed*16807%2147483647)/2147483647;
  const spots=[];for(let k=0;k<42;k++)if(!w.botSq(k))spots.push(k);spots.sort(()=>rnd()-.5);let i=0;
  for(const p of kp){let n=5;while(n>0&&i<spots.length){const k=spots[i++],m=Math.min(n,1+(rnd()*3|0));G.items[k]=p;G.cnt[k]=m;n-=m}}
  const r=w.RACKK[3];G.items[r]=kp[0];G.cnt[r]=2})()"""
# put-away until Clink rests (or the time runs out); returns how long it took
SETTLE = """(()=>{const w=__wh,G=w.G;let t=0;for(;t<900;t++){w.tick(30,1/30);if(w.B3.mode==='idle'&&!G.bot3.carry.length&&!w.clinkBest(G.bot3,w.clinkLv()))break}return t})()"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # ---- the card and the upgrade
        r = await g("""(()=>{const w=__wh,c=w.CARD.clink;return[!!c,c.kind,c.rar,c.max,!!w.stoE('clink'),w.RB_STEPS.findIndex(s=>s[0]==='clink'),Math.round(w.rbCost(1)/5)*5,c.lv(1).includes('tidies')]})()""")
        c(r == [True, 'tool', None, 5, False, 1, 50, True], f"Clink is a card of 5 levels on the Robots path, never dealt, hired as the Robots tile's second step (50★ × the store's multiplier), never a tile of his own {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.items[35]=p;G.cnt[35]=3;G.phase='down';w.takeCard('clink');
          return{lv:G.cards.clink,bot:!!G.bot3&&[G.bot3.sq,G.bot3.clink],sq:G.items[35],kept:w.stockCounts()[p],clunk:!!G.bot}})()""")
        c(r['lv'] == 1 and r['bot'] == [35, True] and r['sq'] == -1 and r['kept'] == 3 and not r['clunk'],
          f"hired, he rolls in to his square (bottom left), and what was there moves aside {r}")
        await g("__wh.closeOv()"); await pg.wait_for_timeout(150)
        r = await g("[getComputedStyle(document.querySelector('#botB')).display!=='none',icText(document.querySelector('#botB'))]")
        c(r == [True, '🤖'], f"🤖 shows in the tool row with only Clink hired {r}")
        await pg.click('#botB'); r = await g("[__wh.G.bot3.on,document.querySelector('#botB').classList.contains('off')]")
        c(r == [False, True], f"🤖 switches him off {r}")
        await pg.click('#botB'); c(await g("__wh.G.bot3.on"), "and on again")

        # ---- the Robots path: level 1 only merges a line's part-full piles into full ones
        await g(BLANK + ";" + MESS + ";__wh.G.cards.clink=1;__wh.G.phase='stock';__wh.G.phaseT=Infinity")
        r = await g("""(()=>{const w=__wh,G=w.G,ps=w.clinkMoves(G.bot3,w.clinkLv());return[ps.every(p=>p.length===1),ps.some(p=>p[0].kind==='swap'),ps.some(p=>p[0].kind==='merge'),ps.some(p=>p[0].kind==='move')]})()""")
        c(r == [True, False, True, False], f"Clink 1: top-ups only, one pile at a time: no moves, no swaps {r}")
        PARTS = "(()=>{const w=__wh,G=w.G,o={};for(let k=0;k<w.FN;k++){const v=G.items[k];if(v>=0&&!w.isFix(v)&&G.cnt[k]<w.capAt(k))o[v]=(o[v]||0)+1}return Object.values(o).reduce((a,n)=>a+n-1,0)})()"
        p0 = await g(PARTS); await g(SETTLE); p1 = await g(PARTS)
        c(p1 < p0, f"Clink 1 leaves fewer part-full piles beyond one a line ({p0} → {p1})")
        # ---- level 2: gathers a line: moves piles and whole lines, no swaps yet
        await g("__wh.G.cards.clink=2")
        r = await g("""(()=>{const w=__wh,G=w.G,ps=w.clinkMoves(G.bot3,w.clinkLv());return[ps.some(p=>p[0].kind==='move'),ps.some(p=>p[0].kind==='swap')]})()""")
        c(r == [True, False], f"Clink 2: moves piles, no swaps yet {r}")
        before = await g("({st:__wh.stockCounts(),w:__wh.tidyWorth(),a:__wh.clinkGather(),rack:[__wh.G.items[__wh.RACKK[3]],__wh.G.cnt[__wh.RACKK[3]]]})")
        t = await g(SETTLE)
        after = await g("""(()=>{const w=__wh,G=w.G;
          return{st:w.stockCounts(),w:w.tidyWorth(),a:w.clinkGather(),rack:[G.items[w.RACKK[3]],G.cnt[w.RACKK[3]]],sq:G.items[35],mode:w.B3.mode,carry:G.bot3.carry.length}})()""")
        c(after['st'] == before['st'] and after['carry'] == 0, f"nothing lost or gained, and his hands end empty {before['st'] == after['st']} {after['carry']}")
        c(after['w'] > before['w'] + 8 and after['a'] > before['a'], f"the floor is worth more and better gathered ({before['w']} → {after['w']}, {before['a']} → {after['a']}) after {t} s")
        c(after['rack'] == before['rack'] and after['sq'] == -1,
          f"the rack untouched, his square clear {after}")
        c(t < 900 and after['mode'] in ('idle', 'park'), f"he comes to rest {t} {after['mode']}")
        # ---- level 3: gathers colors: swaps and whole things; tidier still
        await g("__wh.G.cards.clink=3")
        r = await g("""(()=>{const w=__wh,G=w.G,ps=w.clinkMoves(G.bot3,w.clinkLv());return[ps.some(p=>p[0].kind==='swap'),w.clinkRelocations(G.bot3).length>0]})()""")
        c(r == [True, True], f"Clink 3: swaps two piles, and moves a whole thing at once {r}")
        w1 = after['w']; t = await g(SETTLE); r = await g("[__wh.tidyWorth(),JSON.stringify(__wh.stockCounts())]")
        c(r[0] >= w1 and r[1] == json.dumps(before['st'], separators=(',', ':')), f"at level 3 he gets it at least as tidy, still losing nothing ({w1} → {r[0]})")
        # the classic case one pile at a time can't fix: two piles of a thing on one side, its picture on the other
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);const ax=w.GLN.indexOf('axe'),A=w.wholeId(1,ax,0),Bq=w.wholeId(5,ax,0);
          G.items[1]=A;G.cnt[1]=4;G.items[2]=A;G.cnt[2]=2;G.items[33]=Bq;G.cnt[33]=4;G.items[34]=Bq;G.cnt[34]=2;G.bot3.x=0.5;G.bot3.y=5.5;w.B3.mode='idle';w.B3.scan=0;
          const w0=w.tidyWorth();let t=0;for(;t<600;t++){w.tick(30,1/30);if(w.B3.mode==='idle'&&!w.clinkBest(G.bot3,w.clinkLv()))break}
          const ks=v=>{const o=[];for(let k=0;k<w.N;k++)if(G.items[k]===v)o.push(k);return o};return{w0,w:w.tidyWorth(),A:ks(A),B:ks(Bq)}})()""")
        touch = lambda a, b: any(abs(x % 7 - y % 7) + abs(x // 7 - y // 7) == 1 for x in a for y in b)
        c(r['w'] > r['w0'] and touch(r['A'], r['B']), f"a whole thing moves over to sit beside its picture in another colour {r}")

        # ---- a taken spot
        TAKEN = """(w0=>{const w=__wh,G=w.G,B=w.B3;G.items.fill(-1);G.cnt.fill(0);const ax=w.GLN.indexOf('axe'),A=w.wholeId(1,ax,0),Bq=w.wholeId(5,(ax+7)%48,0);
          G.items[10]=w0==='same'?A:Bq;G.cnt[10]=w0==='same'?w.capAt(10,A):3;G.items[24]=Bq;G.cnt[24]=2;G.bot3.carry=[A,A,A];G.bot3.x=10%7+.5;G.bot3.y=1.5;
          Object.assign(B,{mode:'carry',path:[],i:0,mv:{kind:'move',k:3,v:A,j:10,n:3},plan:[],pause:0,src:3,dst:10});return[A,Bq]})"""
        r = await g(f"""(()=>{{const w=__wh,G=w.G,B=w.B3,[A,Bq]=({TAKEN})('other');w.tick(1,1/30);
          const a=[G.items[10]===A,G.cnt[10],G.bot3.carry.length,G.bot3.carry.every(x=>x===Bq),B.mode,B.mv&&B.mv.kind,B.dst!==10];
          let t=0;for(;t<300&&G.bot3.carry.length;t++)w.tick(1,1/30);const ks=[];for(let k=0;k<w.N;k++)if(G.items[k]===Bq)ks.push(k);
          return[a,G.bot3.carry.length,ks.reduce((s,k)=>s+G.cnt[k],0),ks]}})()""")
        touch = lambda a, b: any(abs(x % 7 - y % 7) + abs(x // 7 - y // 7) == 1 for x in a for y in b)
        c(r[0] == [True, 3, 3, True, 'carry', 'place', True], f"his spot taken by another thing: he puts his pile there and lifts that one {r[0]}")
        c(r[1] == 0 and r[2] == 5 and (24 in r[3]) and touch([k for k in r[3] if k != 24], [24]), f"…and takes it to his best spot for it (beside the rest of it), nothing lost {r[1:]}")
        r = await g(f"""(()=>{{const w=__wh,G=w.G,B=w.B3,[A,Bq]=({TAKEN})('same');const cap=G.cnt[10];w.tick(1,1/30);
          let n=0;for(let k=0;k<w.N;k++)if(G.items[k]===A)n+=G.cnt[k];return[G.items[10]===A,G.cnt[10]===cap,G.bot3.carry.length,n===cap+3,B.mv&&B.mv.kind]}})()""")
        c(r[:4] == [True, True, 0, True] and r[4] != 'place', f"taken by a full pile of the same thing: no swap, his goes down nearby as before {r}")

        # ---- never in a rush; a reload keeps him
        r = await g("""(()=>{const w=__wh,G=w.G;w.toBox([w.knownProds()[0]]);const it=G.items.join();G.bot3.carry=[w.knownProds()[1]];w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});
          w.tick(90,1/30);return[w.B3.mode,G.bot3.carry.length]})()""")
        await pg.wait_for_timeout(150); r.append(await g("icText(document.querySelector('#botB'))"))
        c(r == ['nap', 0, '💤'], f"in a rush he puts down what he holds and naps (💤 on the button) {r}")
        await g("__wh.endRush(false);__wh.closeOv();__wh.save()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[__wh.G.v,!!__wh.G.bot3,__wh.G.bot3&&__wh.G.bot3.sq,__wh.G.cards.clink]")
        c(r == [57, True, 35, 3], f"save version 57; he's still there after a reload {r}")

        # ---- with Clunk: Clunk unpacks while Clink tidies; nothing lost, they never go for the same pile
        await g(BLANK + ";" + MESS)
        r = await g("""(()=>{const w=__wh,G=w.G;G.phase='stock';G.phaseT=Infinity;G.cards.clunk=3;w.hireBot();G.cards.clink=3;if(!G.bot3)w.hireClink();const kp=w.knownProds();w.toBox([kp[1],kp[1],kp[2],kp[3],kp[3],kp[3]]);
          const st0=JSON.stringify(w.stockCounts());let clash=0;
          for(let i=0;i<2400;i++){w.tick(5,1/30);const a=w.B,c3=w.B3;if(a.mode==='fetch'&&c3.mode==='fetch'&&a.src===c3.src&&a.src>=0)clash++}
          return{same:JSON.stringify(w.stockCounts())===st0,box:w.boxLive?w.boxLive():G.box.some(b=>b[1]>0),clash,clunk:w.B.mode,clink:w.B3.mode}})()""")
        c(r['same'] and r['clash'] == 0 and not r['box'], f"Clunk unpacks while Clink tidies: nothing lost, never the same pile {r}")
        # he leaves the pile another robot is fetching
        r = await g("""(()=>{const w=__wh,G=w.G;const k=G.items.findIndex((v,j)=>v>=0&&j<42&&!w.botSq(j));w.B.mode='fetch';w.B.src=k;w.B.dst=-1;const ps=w.clinkMoves(G.bot3,w.clinkLv()),rl=w.clinkRelocations(G.bot3);w.B.mode='idle';
          return[ps.some(p=>p.some(m=>m.k===k||m.j===k)),rl.some(p=>p.some(m=>m.k===k||m.j===k))]})()""")
        c(r == [False, False], f"he never plans around a pile another robot is fetching {r}")

        # ---- level 4: a shelf rack and its
        # pile to the nearest spot touching the beacon it answers to, shoving like you do; never onto the clearance rack, never
        # walling a pile in; a rack that's empty or answers to no beacon stays; walks at 2.4 spots a second
        r = await g("""(()=>{const w=__wh,G=w.G;G.cards.clink=3;const a=w.clinkLv().sp,b0=w.clinkLv().rack;G.cards.clink=4;const c4=[w.clinkLv().sp,!!w.clinkLv().rack,!!w.clinkLv().rb];G.cards.clink=5;return[a,b0,c4,w.clinkLv().sp,w.clinkLv().rack,w.CARD.clink.lv(5)]})()""")
        c(r[0] == 1.6 and not r[1] and r[2] == [2.4, False, True] and r[3] == 2.4 and r[4] and 'racks' in r[5], f"Clink 4 (rainbow) walks 2.4 spots a second (3: 1.6) and moves no racks; Clink 5 moves racks, and his card says so {r}")
        # p: a line with another of its color in the catalogue (o), so a beacon of p's color can stand on o
        RK = """(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.box=[];G.hand=[];G.phase='stock';G.phaseT=Infinity;
          G.cards.clink=LV;if(!G.bot3)w.hireClink();G.bot3.x=0.5;G.bot3.y=5.5;G.bot3.carry=[];Object.assign(w.B3,{mode:'idle',scan:0.1,pause:0,path:[],dirs:[]});if(G.bot){G.bot.on=false;Object.assign(w.B,{mode:'idle',src:-1,dst:-1})}
          const kp=w.knownProds(),p=kp.find(x=>kp.some(y=>y!==x&&w.dec(y).b===w.dec(x).b)),d=w.dec(p),q=kp.find(x=>w.dec(x).b!==d.b),o=kp.find(x=>x!==p&&w.dec(x).b===d.b),B=(k,v)=>{G.items[k]=v;G.cnt[k]=1;G.bcn[k]=1};SETUP;
          const st0=JSON.stringify(w.stockCounts()),wal0=w.walledN(),tots=JSON.stringify(G.bcn);let t=0,shoved=0;
          for(;t<900;t++){w.tick(1,1/30);if(w.B3.mode==='shove')shoved++;if(t>30&&w.B3.mode!=='torack'&&w.B3.mode!=='shove'&&!w.rackBest(G.bot3))break}
          const racks=[];G.shelf.forEach((s,k)=>{if(s)racks.push([k,G.items[k]===p?'p':G.items[k]===q?'q':G.items[k],G.cnt[k]])});
          return{t,shoved,racks,same:JSON.stringify(w.stockCounts())===st0,wal:[wal0,w.walledN()],totSame:JSON.stringify(G.bcn)===tots,clr:G.items.slice(42).every(v=>v===-1)}})()"""
        def rk(lv, setup): return RK.replace('LV', str(lv)).replace('SETUP', setup)
        # a rack across the floor from its color's beacon, piles in the way
        r = await g(rk(5, "B(12,o);G.shelf[22]=1;G.items[22]=p;G.cnt[22]=5;G.items[23]=q;G.cnt[23]=2;G.items[16]=q;G.cnt[16]=1;G.items[19]=q;G.cnt[19]=3"))
        near = lambda k, t: abs(k % 7 - t % 7) + abs(k // 7 - t // 7) == 1
        c(r['racks'] and near(r['racks'][0][0], 12) and r['racks'][0][1:] == ['p', 5] and r['shoved'] > 0 and r['same'] and r['totSame'] and r['clr'] and r['wal'][1] <= r['wal'][0],
          f"Clink 4 shoves a rack and its pile next to the beacon it answers to, shoving what's in the way; nothing lost, the beacon stays, nothing on the clearance rack, nothing walled in {r}")
        # a rack whose pile answers to no beacon, and an empty rack, stay
        r = await g(rk(5, "B(12,kp.find(x=>w.dec(x).b!==d.b&&w.dec(x).b!==w.dec(q).b&&w.picOf(x)!==w.picOf(q)));G.shelf[22]=1;G.items[22]=q;G.cnt[22]=2;G.shelf[30]=1"))
        c([x[0] for x in r['racks']] == [22, 30] and r['shoved'] == 0, f"a rack that answers to no beacon, and an empty rack, stay where they are {r}")
        # below level 4 racks stay
        r = await g(rk(3, "B(12,o);G.shelf[22]=1;G.items[22]=p;G.cnt[22]=5"))
        c(r['racks'] and r['racks'][0][0] == 22 and r['shoved'] == 0, f"Clink 3 leaves racks alone {r}")
        # a rack already beside its beacon stays, and another rack's way never shoves it off
        r = await g(rk(5, "B(17,o);G.shelf[18]=1;G.items[18]=p;G.cnt[18]=2;G.shelf[3]=1;G.items[3]=p;G.cnt[3]=4"))
        c(len(r['racks']) == 2 and 18 in [x[0] for x in r['racks']] and all(near(x[0], 17) for x in r['racks']) and r['same'], f"a rack by its beacon stays put; a second one joins it {r}")

        # a shelf rack's pile bigger than a floor pile: moved off the rack, split into touching piles
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.box=[];G.hand=[];G.phase='stock';G.phaseT=Infinity;
          G.cards.clink=2;G.cards.stacks=0;if(!G.bot3)w.hireClink();G.bot3.x=0.5;G.bot3.y=5.5;G.bot3.carry=[];Object.assign(w.B3,{mode:'idle',scan:0.1,pause:0,path:[],dirs:[],plan:[]});
          const p=w.knownProds()[0];G.shelf[3]=1;G.items[3]=p;G.cnt[3]=7;G.items[22]=p;G.cnt[22]=4;G.items[23]=p;G.cnt[23]=4;
          const sp=w.clinkSplits(),st0=w.stockCounts()[p];for(let t=0;t<1500;t++)w.tick(1,1/30);
          const ks=[];G.items.forEach((v,k)=>{if(v===p)ks.push([k,G.cnt[k]])});return{plans:sp.length,first:sp[0]&&sp[0].map(m=>m.n),ks,same:w.stockCounts()[p]===st0,rack:[G.shelf[3],G.items[3]],sorted:w.tidyScan().sorted.has(p)}})()""")
        c(r['plans'] > 0 and r['first'] == [4, 3] and r['same'] and r['rack'] == [1, -1] and r['sorted'] and max(n for _, n in r['ks']) <= 4,
          f"a rack's pile of 7 (floor piles hold 4) comes off as 4 and 3, touching, and the thing ends up sorted {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);const p=w.knownProds()[0],q=w.knownProds()[1];G.shelf[3]=1;G.items[3]=p;G.cnt[3]=7;
          for(let k=0;k<42;k++)if(k!==3&&!w.botSq(k)&&k%2===0){G.items[k]=q;G.cnt[k]=1}return w.clinkSplits().length})()""")
        c(r == 0, f"with no two touching empty spots, a too-big rack pile isn't split at all {r}")

        # ---- a pile marked ✕ or ✦ while a robot heads for it: he lets it be at once
        r = await g("""(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;G.items.fill(-1,0,w.FN);G.cnt.fill(0,0,w.FN);G.box=[];
          G.cards.clink=1;w.hireClink();G.cards.clunk=1;w.hireBot();G.phase='stock';G.phaseT=1e6;
          const [p,q]=w.knownProds(),k=w.ix(4,3),k2=w.ix(2,1);G.items[k]=p;G.cnt[k]=2;G.items[k2]=q;G.cnt[k2]=3;
          Object.assign(w.B3,{mode:'fetch',path:w.pathTo(w.bfsFrom(w.botCell(G.bot3)),k),i:0,pause:0,scan:9,mv:{kind:'move',k,v:p,j:w.ix(0,2),n:2},plan:[],src:k,dst:w.ix(0,2)});
          Object.assign(w.B,{mode:'fetch',path:w.pathTo(w.bfsFrom(w.botCell(G.bot)),k2),i:0,pause:0,scan:9,src:k2,v:q});
          w.tick(6,1/60);const mid=[w.B3.mode,w.B.mode];const said=[],look=()=>{for(const f of w.FL)if(f.t<0.05)said.push(f.txt||f.icn)};w.holdSet(k,true);w.bcnSet(k2,true);for(let i=0;i<300;i++){w.tick(2,1/60);look()}
          return {said,mid,clink:[G.items[k]===p,G.cnt[k],G.bot3.carry.length,w.B3.mode==='fetch'&&w.B3.src===k],clunk:[G.items[k2]===q,G.cnt[k2],G.bot.carry.length,w.B.mode==='fetch'&&w.B.src===k2]}})()""")
        c(r['mid'] == ['fetch', 'fetch'] and r['clink'] == [True, 2, 0, False] and r['clunk'] == [True, 3, 0, False],
          f"a pile marked ✕ (Clink) or ✦ (Clunk) while the robot heads for it: he turns from it and never picks it up {r}")
        c(r['said'].count('?') >= 2, f"…and each says '?' as he turns from it, Clink as Clunk does {r['said']}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1,0,w.FN);G.cnt.fill(0,0,w.FN);G.hold.fill(0);G.bcn.fill(0);G.bot.on=false;const [p]=w.knownProds(),k=w.ix(4,3),j=w.ix(1,2);G.items[k]=p;G.cnt[k]=2;
          Object.assign(w.B3,{mode:'fetch',path:w.pathTo(w.bfsFrom(w.botCell(G.bot3)),k),i:0,pause:0,scan:9,mv:{kind:'move',k,v:p,j,n:2},plan:[],src:k,dst:j});
          const said=[];for(let i=0;i<450;i++){w.tick(2,1/60);for(const f of w.FL)if(f.t<0.05)said.push(f.txt||f.icn)}return [G.items[j]===p,said]})()""")
        c(r[0] and '♪' in r[1] and 'sparkle' in r[1], f"Clink says '♪' as he puts a pile down, beside his sparkle {r}")
        await pg.screenshot(path=f'{SHOTS}/clink.png')
        # all six robots on a crowded three-bay floor keep walled-in piles to a tenth of the floor, sampled every second
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();while(w.W<21)w.growFloor();G.batch=Math.max(G.batch,30);G.rounds=12;G.phase='stock';G.phaseT=Infinity;
          if(!G.bot)w.takeCard('clunk');if(!G.bot3)w.takeCard('clink');G.cards.clunk=6;G.cards.clink=5;w.ensureBayCards();
          for(const id of ['clunk2','clink2','clunk3','clink3']){if(!G.cards[id])w.takeCard(id);G.cards[id]=id.startsWith('clunk')?6:4}
          [G.bot,G.bot3,...G.xbots].forEach(b=>b.on=true);
          G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hold.fill(0);G.box=[];const kn=w.knownProds();let s=7;const R=()=>{s=(s*16807)%2147483647;return s/2147483647};
          for(let k=0;k<w.FN;k++){if(w.botSq(k))continue;if(R()<0.55){G.items[k]=kn[(R()*kn.length)|0];G.cnt[k]=1+((R()*4)|0)}}
          for(let i=0;i<120;i++)G.box.push([kn[(R()*kn.length)|0],1+((R()*3)|0)]);const b0=w.boxCount();
          let mx=0;for(let t=0;t<240;t++){w.tick(60);mx=Math.max(mx,w.walledN())}return {mx,cap:w.wallCap(),b0,b1:w.boxCount()}})()""")
        c(r['mx'] <= r['cap'] and r['b1'] < r['b0'] - 60, f"six robots on a crowded three-bay floor wall in a tenth of it at most, while they unpack {r}")
        # ---- what he counts by step: a line's own piles alone at 1–2; colors and pictures (and beacons) from 3; rainbow order at 5
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);const A=w.wholeId(1,3,0),Bq=w.wholeId(1,4,0);G.items[8]=A;G.cnt[8]=4;G.items[9]=Bq;G.cnt[9]=4;
          return[2,3].map(l=>w.asClink(w.CL_LV[l],()=>w.clinkGather()))})()""")
        c(r[1] - r[0] == 3, f"two lines of one color side by side count nothing to Clink 2, a color pair (3) to Clink 3 {r}")
        q = """(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];if(G.bcn)G.bcn.fill(0);G.cards.clink=LV;const R=w.wholeId(0,3,0),Bl=w.wholeId(5,9,0);
          G.items[16]=Bl;G.cnt[16]=4;G.items[17]=R;G.cnt[17]=4;G.bot3.x=0.5;G.bot3.y=5.5;G.bot3.carry=[];G.bot3.on=true;if(G.bot)G.bot.on=false;for(const x of G.xbots||[]){x.on=false;x.carry=[]}Object.assign(w.B3,{mode:'idle',scan:0,idle:null,plan:[],mv:null,path:[],pause:0});G.phase='stock';G.phaseT=Infinity;
          for(let t=0;t<400;t++){w.tick(30,1/30);if(t>4&&w.B3.mode==='idle'&&!G.bot3.carry.length&&!w.clinkBest(G.bot3,w.clinkLv()))break}
          const at=v=>{for(let k=0;k<w.FN;k++)if(G.items[k]===v)return k};return[at(R),at(Bl)]})()"""
        r = [await g(q.replace('LV', '3')), await g(q.replace('LV', '4'))]
        c(r[0] == [17, 16] and r[1][0] % 7 < r[1][1] % 7, f"Clink 3 leaves red right of blue; Clink 4 (rainbow) puts red to the left {r}")
        # ---- the robots manage the beacons (a step on the Robots path): a silver ✦ at the heart of each color's biggest
        # group, left to you where you have one, moving only as the group does; ✦ on a silver one makes it yours
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hold.fill(0);G.shelf.fill(0);G.cards.bcnbot=0;
          const A=(g)=>w.wholeId(1,g,0),Bc=(g)=>w.wholeId(5,g,0),put=(k,v,n)=>{G.items[k]=v;G.cnt[k]=n};
          const X=w.ix;put(X(1,1),A(3),4);put(X(2,1),A(4),4);put(X(3,1),A(5),4);put(X(1,4),A(3),2);put(X(5,3),Bc(6),3);put(X(6,3),Bc(7),3);
          const at=()=>{const o=[];for(let k=0;k<w.FN;k++)if(G.bcn[k])o.push([k,G.bcn[k]]);return o};
          w.bcnTendNow();const off=at();G.cards.bcnbot=1;w.bcnTendNow();const on=at();
          w.bcnSet(X(6,3),true,false);w.bcnTendNow();const mine=at();
          put(X(4,1),A(6),4);w.bcnTendNow();const grow=at();
          for(const [x,y] of [[2,4],[3,4],[4,4],[1,5],[2,5],[3,5]])put(X(x,y),A(4+(x%2)),4);w.bcnTendNow();const moved=at();
          const k2=moved.find(x=>x[1]===2)[0];w.bcnToggle(k2);const yours=G.bcn[k2];w.bcnToggle(k2);const gone=G.bcn[k2];w.bcnTendNow();const back=G.bcn[k2];
          return{off,on,mine,grow,moved,yours,gone,back,k2,K:[X(2,1),X(5,3),X(6,3),X(1,4)]}})()""")
        K = r['K']
        c(r['off'] == [] and r['on'] == [[K[0], 2], [K[1], 2]], f"robots' beacons: none before the step; then a silver one at the heart of each color's biggest group (orange's middle pile, blue's first) {r['off'], r['on']}")
        c(r['mine'] == [[K[0], 2], [K[2], 1]], f"a beacon of yours on blue: the robots' blue beacon goes, and blue is left to you {r['mine']}")
        c(r['grow'] == [[K[0], 2], [K[2], 1]], f"orange's group grows: its beacon stays where it is {r['grow']}")
        c([K[0], 2] not in r['moved'] and any(b == 2 and k >= K[3] for k, b in r['moved']) and [K[2], 1] in r['moved'], f"another orange group grows bigger: the beacon moves to its heart {r['moved']}")
        c(r['yours'] == 1 and r['gone'] == 0 and r['back'] == 2, f"✦ on a silver beacon makes it yours (gold); again clears it, and the robots set it again {r}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
