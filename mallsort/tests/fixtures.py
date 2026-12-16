# What the store sells as things: a shelf rack, an unload square and a display table, bought straight into the box;
# tiles aren't stock; a long press applies one to an empty storage spot and picks an empty applied one back up; an
# applied rack holds a pile, always in reach, empty a free side; Dig moves them with their line, never onto the
# clearance rack; the robots leave the tiles in the box and never move one; tidiness ignores the tiles; a tile in your
# hands opens its card (Trash); saved.
# Beacons: a pile on the floor marked for the robots, each color and each thing at most once; a beacon of the color of
# what Clink carries comes before one of the same thing. ✦ in the tool row, shown once a robot is hired, arms; a tap on a
# pile then switches its beacon and disarms; a tap on anything else shakes and stays armed; a double-tap only takes two; one beacon to a color and one to a
# picture, a new one taking over; it moves with its pile and goes when the pile does; Clunk takes a new line of its
# color beside it (else beside the color's biggest group); Clink pulls toward it and never moves its pile; saved.
from lib import *

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        # ---- the store: a shelf rack comes as a tile, straight into the box
        r = await g("""(()=>{const w=__wh,G=w.G;G.pxm=1;const a=[w.stoE('rack').sec,w.stoPrice('rack'),!w.stoE('totem')];
          const s0=G.stars;w.storeBuy('rack');
          return[a,s0-G.stars,G.box.map(b=>[w.fixName(b[0]),b[1]]),w.ovOpen()]})()""")
        c(r[0] == ['u', 15, True] and r[1] == 15 and r[2] == [['shelf rack', 1]] and r[3] is False,
          f"a shelf rack (15★) is an Upgrade, no totems, and lands in the box as a tile at once {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();const st=w.stockCounts();return[Object.keys(st).some(k=>+k>=20000),w.isFix(w.RACK_T),w.isFix(w.ULD_T),w.isFix(kp[0])]})()""")
        c(r == [False, True, True, False], f"a tile isn't stock {r}")
        # ---- the robots leave the tiles in the box
        r = await g("""(()=>{const w=__wh,G=w.G;w.takeCard('clunk');G.cards.clunk=5;if(!G.bot)w.hireBot();G.bot.carry=[];w.B.mode='idle';G.phase='stock';G.phaseT=Infinity;
          for(let i=0;i<600;i++)w.tick(1,1/30);return[w.boxCount(),w.boxForBots(w.botLv()),G.items.some(w.isFix)]})()""")
        c(r == [1, False, False], f"Clunk leaves the tiles in the box {r}")
        await g("(()=>{const w=__wh,G=w.G;G.bot.on=false;G.box=[]})()")
        # ---- in your hands: put down as a pile on a plain spot only; a long press applies it; never the clearance rack
        r = await g("""(()=>{const w=__wh,G=w.G,S=w.ULD_T;G.hand=[w.RACK_T,S];
          w.floorTap(3,6);const onRack=G.items[45];G.shelf[17]=1;w.floorTap(3,2);const onApplied=G.items[17];G.shelf[17]=0;
          w.floorTap(1,1);const pile=[G.items[8]===w.RACK_T,G.cnt[8]];w.floorTap(1,1);const back=[G.hand[0]===S,G.hand[1]===w.RACK_T,G.bcn[8]];G.hand=[w.RACK_T,S];return[onRack,onApplied,pile,back]})()""")
        c(r == [-1, -1, [True, 1], [True, True, 0]], f"a tile goes down as a pile on a plain spot, never on the clearance rack or an applied one; it never becomes a beacon {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.floorHold(3,6);const rack=w.applied(45);w.floorHold(6,0);const sq=w.applied(6);
          G.items[9]=w.knownProds()[0];G.cnt[9]=1;const onPile=w.canApply(9)||w.holdEmpty(9)!==null;G.items[9]=-1;G.cnt[9]=0;
          w.floorHold(2,2);return[rack,sq,onPile,G.shelf[16],G.hand.length,G.hand[0]===w.ULD_T,w.holdEmpty(16)]})()""")
        c(r == [False, False, False, 1, 1, True, 'lift'], f"a long press applies the front tile to an empty storage spot (not the clearance rack, a robot's square or a pile) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.hand=Array(w.cap()).fill(w.knownProds()[0]);w.floorHold(2,2);const full=G.shelf[16];G.hand=[];w.floorHold(2,2);return[full,G.shelf[16],G.hand[0]===w.RACK_T]})()""")
        c(r == [1, 0, True], f"an empty applied rack comes back up with a long press (not with full hands) {r}")
        # ---- reach: an applied one's pile always, empty it's a free side; nothing else stops a pile dimming
        await g("(()=>{const G=__wh.G;G.shelf.fill(0);G.hand=[]})()")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),k=16;G.shelf[k]=1;for(let q=0;q<42;q++)if(q!==k){G.items[q]=kp[1];G.cnt[q]=1}G.items[k]=kp[0];G.cnt[k]=1;
          const a=w.reach(k),n=w.reach(15);G.items[k]=-1;G.cnt[k]=0;const e=w.reach(15);G.shelf[k]=0;G.items[k]=kp[0];G.cnt[k]=1;
          G.shelf[8]=G.shelf[22]=G.shelf[14]=1;const four=w.reach(15);G.shelf.fill(0);return[a,n,e,four]})()""")
        c(r == [True, False, True, False], f"an applied rack's pile is always in reach; full it's no free side, empty it is; full racks all round don't keep a pile from dimming {r}")
        # ---- Dig: applied ones move with their line; never onto the clearance rack, nor a tile
        await g("(()=>{const G=__wh.G;G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.box=[];G.hand=[]})()")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();
          G.shelf[2*7+4]=1;G.items[2*7+4]=kp[2];G.cnt[2*7+4]=3;const r1=w.digShove(2*7+4,[1,0]);const s2=[G.shelf[2*7+5],G.items[2*7+5]===kp[2],G.shelf[2*7+4]];
          G.shelf[5*7+3]=1;G.items[5*7+3]=kp[3];G.cnt[5*7+3]=1;const e2=w.digShove(5*7+3,[0,1]);const s3=[G.shelf[5*7+3],G.shelf[6*7+3]];
          G.items[5*7+1]=w.RACK_T;G.cnt[5*7+1]=1;const e3=w.digShove(5*7+1,[0,1]);return[r1,s2,e2,s3,e3,G.items[6*7+1]]})()""")
        c(r[0] is True and r[1] == [1, True, 0], f"a shove moves an applied rack along with its line {r[:2]}")
        c(r[2] is False and r[3] == [1, 0] and r[4] is False and r[5] == -1, f"an applied rack, or a tile, never goes onto the clearance rack {r[2:]}")
        # ---- Clink: never moves a tile
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),q=kp[2],o=kp.find(p=>w.dec(p).b!==w.dec(q).b);G.bot=null;G.box=[];G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);
          G.items[2]=o;G.cnt[2]=1;G.items[30]=q;G.cnt[30]=1;G.items[12]=w.RACK_T;G.cnt[12]=1;w.takeCard('clink');G.cards.clink=3;w.hireClink();
          const ms=w.clinkMoves(G.bot3,w.clinkLv()).map(p=>p[0]);const tile=ms.some(m=>m.k===12||m.w===w.RACK_T);G.bot3=null;return[ms.length>0,tile]})()""")
        c(r == [True, False], f"Clink never moves a tile {r}")
        # ---- tidiness ignores the tiles
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];G.items[0]=kp[0];G.cnt[0]=1;
          const a=w.tidyScan().sorted.has(kp[0]);G.items[1]=w.RACK_T;G.cnt[1]=2;G.hand=[w.RACK_T];const b=w.tidyScan().sorted.has(kp[0]),f=w.floorThings();return[a,b,f]})()""")
        c(r == [True, True, 1], f"tidiness and the floor's count ignore the tiles (on the floor or in your hands) {r}")
        # ---- a tile in your hands: its card, Trash
        await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.items[1]=-1;G.cnt[1]=0;G.hand=[w.knownProds()[0],w.RACK_T]})()""")
        await pg.wait_for_timeout(250); await pg.locator('#hand > img').nth(1).click(); await pg.wait_for_timeout(250)
        r = await g("""(()=>{const w=__wh,G=w.G;const front=G.hand[0]===w.RACK_T,card=document.querySelector('#ovc').innerText;document.querySelector('#fxTrash').click();return[front,/rack/i.test(card),G.hand.length,w.ovOpen()]})()""")
        c(r == [True, True, 1, False], f"tapping a rack's tile in your hands brings it to the front and opens its card; Trash throws it away {r}")
        # ---- the look: a pile on an applied one at 80%; silhouettes for everything the store sells as a tile
        c(await g("__wh.APPLIED_Z===0.8&&!!__wh.FIX_GL.uld&&!!__wh.FIX_GL.table&&!document.querySelector('img[src^=\"data:image/webp\"]')"), "a pile on an applied rack is drawn at 80%; the unload square and the display table have silhouettes")

        # ==== beacons
        BL = """(()=>{const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.box=[];G.hand=[];G.bot=null;G.bot3=null})()"""
        await g(BL)
        # ✦: hidden with no robot, shown once one is hired
        F = "new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))"
        await g(F); h0 = await g("document.querySelector('#bcnB').classList.contains('hidden')")
        await g("(()=>{__wh.hireBot();__wh.G.bot.on=false})()"); await g(F)
        r = [h0] + await g("(()=>{const b=document.querySelector('#bcnB');return[b.classList.contains('hidden'),b.textContent]})()")
        c(r == [True, False, '✦'], f"✦ sits in the tool row once a robot is hired, not before {r}")
        # armed, a tap on a pile: a beacon, nothing taken, disarmed; again: off
        r = await g("""(()=>{const w=__wh,G=w.G,b=document.querySelector('#bcnB'),p=w.knownProds()[0],k=w.ix(3,2);G.items[k]=p;G.cnt[k]=3;
          b.click();const a=[w.bcnArm,b.classList.contains('on')];w.floorTap(3,2);const c=[G.hand.length,G.cnt[k],w.bcnAt(k),w.bcnArm,b.classList.contains('on')];
          b.click();w.floorTap(3,2);return[a,c,[G.hand.length,G.cnt[k],w.bcnAt(k),w.bcnArm]]})()""")
        c(r == [[True, True], [0, 3, True, False, False], [0, 3, False, False]], f"✦ pressed in, then a tap on a pile makes it a beacon (nothing taken) and pops ✦ back out; the same again switches it off {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,b=document.querySelector('#bcnB'),kp=w.knownProds(),k=w.ix(5,4),e=w.ix(4,4),q=w.ix(5,6);G.items[k]=kp[1];G.cnt[k]=2;G.hand=[];w.SHK.clear();
          b.click();w.floorTap(4,4);const a=[w.bcnArm,G.items[e],w.SHK.has(e)];G.hand=[kp[2],kp[2]];w.floorTap(5,6);const r=[w.bcnArm,G.items[q],w.SHK.has(q)];
          w.floorTap(5,4);const d=[w.bcnAt(k),G.cnt[k],G.hand.length,w.bcnArm];b.click();b.click();const e2=w.bcnArm;G.hand=[];return[a,r,d,e2]})()""")
        c(r == [[True, -1, False], [True, -1, True], [True, 2, 2, False], False], f"armed: empty hands on an empty spot do nothing, no shake, still armed; a thing in hand on the clearance rack shakes and stays armed; with another thing in hand a pile becomes a beacon, nothing taken; ✦ twice disarms {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[3],k=w.ix(2,1);G.hand=[];G.items[k]=p;G.cnt[k]=3;w.floorTap(2,1);w.floorTap(2,1);const a=[G.hand.length,G.cnt[k],w.bcnAt(k)];G.hand=[];return a})()""")
        c(r == [2, 1, False], f"no double-tap: two quick taps on a pile take two {r}")
        # one beacon to a color, one to a picture: a new one takes over
        await g(BL)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),A=kp[0],cA=w.colOf(A),pA=w.picOf(A);
          const sc=kp.find(x=>x!==A&&w.colOf(x)===cA&&w.picOf(x)!==pA)??w.wholeId(cA,(pA+1)%w.NPIC),sp=kp.find(x=>x!==A&&w.picOf(x)===pA&&w.colOf(x)!==cA)??w.wholeId((cA+1)%11,pA),nn=kp.find(x=>w.colOf(x)!==cA&&w.picOf(x)!==pA&&w.colOf(x)!==w.colOf(sp)&&w.picOf(x)!==w.picOf(sc))??w.wholeId([2,3,4].map(i=>(cA+i)%11).find(c=>c!==w.colOf(sp)),[2,3,4].map(i=>(pA+i)%w.NPIC).find(q=>q!==w.picOf(sc)));
          const put=(k,v)=>{G.items[k]=v;G.cnt[k]=2};put(0,A);put(10,sc);put(20,nn);if(sp)put(30,sp);
          const out=[];w.bcnToggle(0);w.bcnToggle(20);out.push([G.bcn[0],G.bcn[20]]);w.bcnToggle(10);out.push([G.bcn[0],G.bcn[10],G.bcn[20]]);
          if(sp){w.bcnToggle(0);w.bcnToggle(30);out.push([G.bcn[0],G.bcn[30]])}else out.push([0,1]);
          return[!!sc,out]})()""")
        c(r == [True, [[1, 1], [0, 1, 1], [0, 1]]], f"one beacon to a color and one to a picture: a new one sharing either takes over, others stay {r}")
        # which beacon a thing answers to: its color's over its picture's
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);const v=kp[0];
          const sc=kp.find(x=>x!==v&&w.colOf(x)===w.colOf(v)&&w.picOf(x)!==w.picOf(v))??w.wholeId(w.colOf(v),(w.picOf(v)+1)%w.NPIC),sp=kp.find(x=>x!==v&&w.picOf(x)===w.picOf(v)&&w.colOf(x)!==w.colOf(v))??w.wholeId((w.colOf(v)+1)%11,w.picOf(v));
          if(!sp)return'skip';G.items[5]=sc;G.cnt[5]=1;G.items[33]=sp;G.cnt[33]=1;w.bcnToggle(33);const a=w.bcnFor(v);w.bcnToggle(5);return[a,w.bcnFor(v),w.bcnColFor(sp),w.bcnFor(kp.find(x=>w.colOf(x)!==w.colOf(v)&&w.picOf(x)!==w.picOf(v)&&x!==sp&&w.picOf(x)!==w.picOf(sc)&&w.colOf(x)!==w.colOf(sp)))]})()""")
        c(r == 'skip' or r == [33, 5, 33, -1], f"a thing answers to its color's beacon before its picture's; none, -1 {r}")
        # it moves with its pile, and goes when the pile does
        await g(BL)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items[8]=kp[0];G.cnt[8]=2;G.items[7]=kp[1];G.cnt[7]=1;w.bcnToggle(8);
          const a=w.digShove(7,[1,0]);const s=[G.bcn[8],G.bcn[9],G.items[9]===kp[0]];G.hand=[];w.floorHold(2,1);const t=[G.items[9],G.bcn[9]];G.hand=[];return[a,s,t]})()""")
        c(r == [True, [0, 1, True], [-1, 0]], f"a beacon moves with its pile when shoved, and goes when the pile is taken whole {r}")
        # Clunk: a new line of the beacon's color beside it; with none, beside the color's biggest group
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),q=kp[2],o=kp.find(x=>x!==q&&w.colOf(x)===w.colOf(q))??w.wholeId(w.colOf(q),(w.picOf(q)+1)%w.NPIC);G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hand=[];
          w.takeCard('clunk');G.cards.clunk=5;w.hireBot();G.bot.on=true;G.bot.carry=[];G.bot.x=6.5;G.bot.y=0.5;w.B.mode='idle';const k=4*7+1;G.items[k]=o;G.cnt[k]=2;w.bcnToggle(k);
          G.items[13]=o;G.cnt[13]=1;G.items[12]=o;G.cnt[12]=1;G.box=[[q,3]];G.phase='stock';G.phaseT=Infinity;
          for(let i=0;i<1500;i++)w.tick(1,1/30);const at=[];G.items.forEach((v,j)=>{if(v===q)at.push(j)});return[at.length>0&&at.every(j=>w.cheb(j,k)<=1),G.items[k]===o,G.cnt[k],w.boxCount()]})()""")
        c(r == [True, True, 2, 0], f"Clunk takes a new line beside the beacon of its color and leaves the beacon's pile alone {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),q=kp[4],o=kp.find(x=>x!==q&&w.colOf(x)===w.colOf(q))??w.wholeId(w.colOf(q),(w.picOf(q)+1)%w.NPIC);G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.bot=null;
          w.hireBot();G.bot.on=true;G.bot.carry=[];G.bot.x=6.5;G.bot.y=0.5;Object.assign(w.B,{mode:'idle',path:[],scan:0.1,pause:0});G.items[29]=o;G.cnt[29]=3;G.items[30]=o;G.cnt[30]=3;G.items[3]=o;G.cnt[3]=1;G.box=[[q,2]];
          for(let i=0;i<1500;i++)w.tick(1,1/30);const at=[];G.items.forEach((v,j)=>{if(v===q)at.push(j)});G.bot=null;return[at.length>0&&at.every(j=>w.cheb(j,29)<=1||w.cheb(j,30)<=1),w.boxCount()]})()""")
        c(r == [True, 0], f"with no beacon of its color, Clunk takes it beside the color's biggest group {r}")
        # Clink: pulls toward the beacons, never moves a beacon's pile
        await g(BL)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),q=kp[2],o=kp.find(x=>x!==q&&w.colOf(x)===w.colOf(q))??w.wholeId(w.colOf(q),(w.picOf(q)+1)%w.NPIC);
          G.items[20]=q;G.cnt[20]=1;G.items[2]=o;G.cnt[2]=1;G.items[40]=o;G.cnt[40]=1;const g0=w.bcnGather();w.bcnToggle(20);const g1=w.bcnGather();
          w.takeCard('clink');w.hireClink();const ms=w.clinkMoves(G.bot3,w.clinkLv()).map(p=>p[0]);
          const touch=ms.some(m=>m.k===20||m.j===20),toward=ms.some(m=>(m.k===2||m.k===40)&&w.cheb(m.j,20)<w.cheb(m.k,20));G.bot3=null;return[g0,g1<0,touch,toward]})()""")
        c(r == [0, True, False, True], f"Clink's pull counts the distance to the beacons; he never moves the beacon's pile and moves its color toward it {r}")
        # Clink 4 shoves a rack to the beacon its pile answers to
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],o=kp.find(x=>x!==p&&w.colOf(x)===w.colOf(p))??w.wholeId(w.colOf(p),(w.picOf(p)+1)%w.NPIC),q=kp.find(x=>w.colOf(x)!==w.colOf(p)&&w.picOf(x)!==w.picOf(p))??w.wholeId((w.colOf(p)+1)%11,(w.picOf(p)+2)%w.NPIC);
          G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.shelf.fill(0);G.phase='stock';G.phaseT=Infinity;G.items[12]=o;G.cnt[12]=1;w.bcnToggle(12);G.shelf[22]=1;G.items[22]=p;G.cnt[22]=5;G.items[23]=q;G.cnt[23]=2;
          G.cards.clink=5;w.hireClink();G.bot3.x=0.5;G.bot3.y=5.5;G.bot3.carry=[];Object.assign(w.B3,{mode:'idle',scan:0.1,pause:0,path:[],dirs:[]});
          for(let t=0;t<900;t++){w.tick(1,1/30);if(t>30&&w.B3.mode!=='torack'&&w.B3.mode!=='shove'&&!w.rackBest(G.bot3))break}
          const rk=G.shelf.findIndex(s=>s);G.bot3=null;return[rk>=0&&w.cheb(rk,12)===1&&Math.abs(rk%7-12%7)+Math.abs((rk/7|0)-1)===1,G.items[rk]===p,G.bcn[12],G.items[12]===o]})()""")
        c(r == [True, True, 1, True], f"Clink 4 shoves a rack next to the beacon its pile answers to; the beacon stays {r}")
        # ✕: a pile the robots never move (it can still grow), a red x where a beacon's mark is; its own button beside ✦, armed the same way
        await g(BL)
        r = await g("""(()=>{const w=__wh,G=w.G;if(!G.bot)w.hireBot();G.bot.on=false;const b=document.querySelector('#bcnB'),x=document.querySelector('#holdB'),p=w.knownProds()[0],k=w.ix(3,2);
          G.items[k]=p;G.cnt[k]=3;return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{const shown=[x.classList.contains('hidden'),x.textContent];
          b.click();x.click();const a=[w.bcnArm,w.holdArm,x.classList.contains('on')];w.floorTap(3,2);const t=[w.holdAt(k),w.holdArm,G.cnt[k],G.hand.length];
          w.bcnToggle(k);const bc=[w.bcnAt(k),w.holdAt(k)];x.click();w.floorTap(3,2);const back=[w.bcnAt(k),w.holdAt(k)];x.click();w.floorTap(3,2);
          res([shown,a,t,bc,back,w.holdAt(k)])})))})()""")
        c(r == [[False, '✕'], [False, True, True], [True, False, 3, 0], [True, False], [False, True], False],
          f"✕ sits beside ✦ (arming one disarms the other); a tap on a pile marks it to stay, nothing taken; a pile is a beacon or ✕, never both; again, off {r}")
        # ✦ and ✕ with the thing in hand: tapped onto its own pile or an empty spot, it's put down and marked; a marked pile
        # stays marked, a full or walled-in one is marked anyway, a spot it can't go down on shakes
        await g(BL)
        r = await g("""(()=>{const w=__wh,G=w.G;if(!G.bot)w.hireBot();G.bot.on=false;G.hold.fill(0);const b=document.querySelector('#bcnB'),x=document.querySelector('#holdB'),kp=w.knownProds(),p=kp[0],k=w.ix(3,2),e=w.ix(5,2);
          return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{G.items[k]=p;G.cnt[k]=1;G.hand=[p,p,kp[1]];
          b.click();w.floorTap(3,2);const own=[G.cnt[k],G.hand.length,G.hand[0]===kp[1],w.bcnAt(k),w.bcnArm];
          G.hand=[p,p,p];x.click();w.floorTap(5,2);const emp=[G.items[e]===p,G.cnt[e],G.hand.length,w.holdAt(e),w.holdArm];
          G.hand=[p];b.click();w.floorTap(3,2);const again=[G.cnt[k],G.hand.length,w.bcnAt(k),w.bcnArm];
          G.hand=[p,p];b.click();w.floorTap(3,2);const full=[G.cnt[k],G.hand.length,w.bcnAt(k),w.bcnArm];G.hand=[];res([own,emp,again,full])})))})()""")
        c(r == [[3, 1, True, True, False], [True, 3, 0, True, False], [4, 0, True, False], [4, 2, True, False]],
          f"armed, the thing in hand onto its own pile goes down and the pile is marked; onto an empty spot, put down and marked (✕ too); a marked pile stays marked; a full one is marked with nothing put down; each pops the button out {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,b=document.querySelector('#bcnB'),x=document.querySelector('#holdB'),kp=w.knownProds(),p=kp[2],k=w.ix(3,3);G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hold.fill(0);
          for(const j of [w.ix(2,3),w.ix(4,3),w.ix(3,2),w.ix(3,4)]){G.items[j]=kp[3];G.cnt[j]=1}G.items[k]=p;G.cnt[k]=1;w.bcnToggle(k);
          G.hand=[p];x.click();w.floorTap(3,3);const wall=[w.reach(k),G.cnt[k],G.hand.length,w.holdAt(k),w.bcnAt(k),w.holdArm];
          G.hand=[w.RACK_T];w.SHK.clear();b.click();w.floorTap(0,0);const tile=[G.items[0],w.SHK.has(0),w.bcnArm];
          G.tbl[w.ix(6,0)]=w.TBL_NEW;G.hand=[p];w.SHK.clear();w.floorTap(6,0);const tbl=[G.items[w.ix(6,0)],w.SHK.has(w.ix(6,0)),w.bcnArm];G.tbl[w.ix(6,0)]=-1;b.click();G.hand=[];return[wall,tile,tbl]})()""")
        c(r == [[False, 1, 1, True, False, False], [-1, True, True], [-1, True, True]],
          f"armed, its own walled-in pile is marked with nothing put down (✕ takes the ✦ off); a tile in hand, or a table that doesn't take it, shakes and stays armed {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hold.fill(0);G.items[8]=kp[0];G.cnt[8]=2;G.items[7]=kp[1];G.cnt[7]=1;w.holdToggle(8);
          w.digShove(7,[1,0]);const s=[G.hold[8],G.hold[9]];G.hand=[];w.floorHold(2,1);const t=[G.items[9],G.hold[9]];G.hand=[];return[s,t]})()""")
        c(r == [[0, 1], [-1, 0]], f"a ✕ moves with its pile when shoved, and goes when the pile is taken whole {r}")
        # the sales and a ✕ pile
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();for(const h of w.HS)h.cust=null;G.items.fill(-1);G.cnt.fill(0);G.bcn.fill(0);G.hold.fill(0);
          G.items[10]=kp[0];G.cnt[10]=8;G.hold[10]=1;G.items[12]=kp[0];G.cnt[12]=2;G.items[20]=kp[1];G.cnt[20]=3;G.items[24]=kp[2];G.cnt[24]=2;G.items[30]=kp[3];G.cnt[30]=1;G.items[32]=kp[4];G.cnt[32]=6;G.hold[32]=1;
          w.clearout();const co=[G.cnt[10],G.items[10],G.cnt[12],G.cnt[20],G.cnt[24],G.cnt[30],G.cnt[32]];
          G.items[10]=kp[0];G.cnt[10]=8;G.hold[10]=1;G.items[14]=kp[1];G.cnt[14]=7;w.fireSale();const fs=[G.cnt[10],G.cnt[14],G.cnt[32]];
          G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);return[co,fs]})()""")
        c(r[0][:2] == [8, r[0][1]] and r[0][2] == 0 and r[0][3] == 0 and r[0][6] == 6 and r[1] == [8, 4, 6],
          f"Clearout and Fire sale leave a ✕ pile whole, and Clearout picks its three lines from the piles it may sell {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),v=kp[0];G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);w.takeCard('clink');G.cards.clink=2;if(!G.bot3)w.hireClink();G.bot3.on=false;
          G.items[3]=v;G.cnt[3]=1;G.items[25]=v;G.cnt[25]=1;G.items[16]=kp[1];G.cnt[16]=1;w.holdToggle(25);w.holdToggle(16);
          const ms=w.clinkMoves(G.bot3,{big:true}).flat(),rel=w.clinkRelocations(G.bot3).flat();
          return[ms.some(m=>m.k===25||m.k===16||(m.kind==='swap'&&(m.j===25||m.j===16))),rel.some(m=>m.k===25||m.k===16),ms.some(m=>m.kind==='merge'&&m.k===3&&m.j===25)]})()""")
        c(r == [False, False, True], f"Clink never lifts, swaps or relocates a ✕ pile, but may top it up {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),v=kp[0];G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);G.items[0]=v;G.cnt[0]=1;G.items[30]=v;G.cnt[30]=1;G.items[40]=v;G.cnt[40]=1;w.holdToggle(30);
          w.chargeDo('sweep');const sw=[G.items[30]===v,G.hold[30]];G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);G.items[20]=v;G.cnt[20]=1;w.holdToggle(20);G.hand=[];return sw})()""")
        c(r == [True, 1], f"Sweep leaves a ✕ pile where it is {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),v=kp[0];G.items.fill(-1);G.cnt.fill(0);G.hold.fill(0);G.shelf.fill(0);G.bcn.fill(0);G.cards.clink=5;
          const o=kp.find(x=>x!==v&&w.colOf(x)===w.colOf(v))??w.wholeId(w.colOf(v),(w.picOf(v)+1)%w.NPIC);G.items[40]=o;G.cnt[40]=1;w.bcnToggle(40);G.shelf[8]=1;G.items[8]=v;G.cnt[8]=3;
          const a=!!w.rackBest(G.bot3);w.holdToggle(8);const b=!!w.rackBest(G.bot3);G.cards.clink=2;return[a,b]})()""")
        c(r == [True, False], f"Clink 4 never shoves a rack whose pile is marked ✕ {r}")
        # the badge: drawn; saved
        await g(BL)
        await g("(()=>{const w=__wh,G=w.G;G.items[12]=w.knownProds()[0];G.cnt[12]=2;w.bcnToggle(12);G.shelf[13]=1;w.save()})()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(300)
        r = await g("[__wh.G.v,__wh.G.bcn[12],__wh.G.shelf[13]]")
        c(r == [57, 1, 1], f"beacons and applied ones are saved (save version 57) {r}")
        # ---- the Night Crew: the robots rebuild the floor from the ground up
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();const e=w.stoE('night');return[e&&e.sec,e&&e.cost,w.CARD.night.name]})()""")
        c(r == ['c', 80, 'Night Crew'], f"the Night Crew: a charge in the store at 80★ {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.batch=Math.max(G.batch,16);G.rounds=15;w.seaTurn();while(w.W<14)w.growFloor();
          if(!G.bot)w.takeCard('clunk');if(!G.bot3)w.takeCard('clink');G.hand=[];G.box=[];for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0;G.bcn[k]=0;G.hold[k]=0;G.yt[k]=0;G.shelf[k]=0;G.tbl[k]=-1;G.tblL[k]=-1}
          const kn=w.knownProds().filter(p=>!w.isGone(p));let s=11;const rnd=()=>{s=(s*16807)%2147483647;return s/2147483647};
          const fit=kn.filter(p=>w.tblFits(w.TBL_FIT,p));
          for(let k=0;k<w.FN;k++){if(w.botSq(k))continue;if(rnd()<0.75){G.items[k]=kn[(rnd()*kn.length)|0];G.cnt[k]=1+((rnd()*4)|0)}}
          const xk=[5,22,33].filter(k=>G.items[k]>=0);xk.forEach(k=>w.holdSet(k,true));
          G.shelf[12]=1;G.items[12]=kn[0];G.cnt[12]=7;
          G.tbl[40]=w.TBL_FIT;G.tblL[40]=-1;G.items[40]=-1;G.cnt[40]=0;G.tbl[45]=w.TBL_FIT;G.items[45]=-1;G.cnt[45]=0;G.tblL[45]=fit[0];w.tblLockSync();
          for(let i=0;i<70;i++)G.box.push([kn[i%kn.length],2]);G.box.push([w.RACK_T,1]);
          const tally=()=>{const t={};for(let k=0;k<w.N;k++)if(G.items[k]>=0&&!w.isFix(G.items[k]))t[G.items[k]]=(t[G.items[k]]||0)+G.cnt[k];for(const b of G.box)if(b[1]>0&&!w.isFix(b[0]))t[b[0]]=(t[b[0]]||0)+b[1];return JSON.stringify(Object.keys(t).sort().map(k=>[k,t[k]]))};
          const xl=new Set(xk.map(k=>G.items[k])),sq=[];for(let k=0;k<w.FN;k++)if(w.botSq(k))sq.push(k);
          G.phase='rush';const inRush=w.chargeDo('night');G.phase='stock';G.phaseT=60;
          const t0=tally(),stars0=G.stars,live0=G.tidy.live;w.chargeDo('night');const t1=tally();
          const key=p=>{const d=w.dec(p);return d.b*128+d.g},stack=w.UV('stack');
          const sqz=w.ncSq.slice(),racks=[],tbls=[],main=[],xs=[];for(let k=0;k<w.FN;k++){if(G.shelf[k])racks.push(k);if(G.tbl[k]>=0)tbls.push(k);if(G.items[k]>=0&&!G.shelf[k]&&G.tbl[k]<0&&!w.isFix(G.items[k])&&!sqz.includes(k))(G.hold[k]?xs:main).push(k)}
          let spotsN=0;for(let k=0;k<w.FN;k++)if(!w.botSq(k))spotsN++;const walled=w.walledN(),cap=Math.floor(0.1*spotsN+1e-9);
          // the main floor's walk: pairs of columns, a row-by-row snake
          const walk=[],grp=[[0]];for(let c=2;c<w.W;c+=3)grp.push([c,c+1]);for(const cs of grp)for(let y=0;y<6;y++)for(const x of(y%2?cs.slice().reverse():cs))if(x<w.W)walk.push(w.ix(x,y));
          const seq=walk.filter(k=>main.includes(k)).map(k=>key(G.items[k]));
          const lines={};for(const k of main){const p=G.items[k];(lines[p]=lines[p]||[]).push(G.cnt[k])}
          const tidyP=Object.values(lines).every(a=>a.filter(n=>n<stack).length<=1);
          const bc=[];for(let k=0;k<w.FN;k++)if(G.bcn[k])bc.push(w.dec(G.items[k]));
          return {inRush,same:t0===t1,racks:racks.map(k=>[w.ky(k),G.cnt[k]]),tbls:tbls.map(k=>[w.ky(k),G.tblL[k],G.items[k],G.cnt[k]]),fit0:fit[0],fitOK:tbls.every(k=>G.tblL[k]<0||w.tblFits(w.TBL_FIT,G.tblL[k])||G.tblL[k]===fit[0]),
            rainbow:seq.every((v,i)=>!i||seq[i-1]<=v),aisles:main.filter(k=>!w.reach(k)).length<=cap,fewest:tidyP,
            xRight:xs.length>0&&Math.min(...xs.map(w.kx))>Math.max(...main.map(w.kx)),xKept:xs.every(k=>xl.has(G.items[k]))&&[...xl].every(p=>xs.some(k=>G.items[k]===p)),
            fixed:[sq.every(k=>w.botSq(k)),G.box.some(b=>b[0]===w.RACK_T)],bcn:bc.length>0&&new Set(bc.map(d=>d.b)).size===bc.length&&new Set(bc.map(d=>d.g)).size===bc.length,
            stars:G.stars-stars0+live0,live:G.tidy.live,quiet:w.ncQuiet(),sqz:sqz.length,walled,cap,boxLeft:G.box.filter(b=>b[1]>0&&!w.isFix(b[0])).length}})()""")
        c(r['inRush'] is False and r['same'], f"in a rush it refuses; between rushes every thing is kept: what doesn't fit waits in the box {r['inRush']} {r['same']}")
        c([y for y, _ in r['racks']] == [0] and r['racks'][0][1] > 4, f"the shelf rack goes to the back row, holding one of the lines you have most of {r['racks']}")
        c(len(r['tbls']) == 2 and all(t[0] == 1 for t in r['tbls']) and any(t[1] == r['fit0'] and t[2] == r['fit0'] for t in r['tbls']) and all(t[1] >= 0 and t[2] == t[1] for t in r['tbls']) and r['fitOK'],
          f"display tables in a row in front of the racks: a set one keeps its line, one not set yet gets a line that fits the season; both dressed {r['tbls']}")
        c(r['rainbow'] and r['aisles'] and r['fewest'], f"the main floor runs in rainbow order (color, then picture) along its walk, each line in its fewest piles; the piles laid out walled in only by what was squeezed in after (a tenth of the floor at most) {[r['rainbow'], r['aisles'], r['fewest']]}")
        c(r['xRight'] and r['xKept'] and r['fixed'] == [True, True] and r['bcn'], f"✕ piles packed at the far right and still ✕; robot squares and tiles in the box stay; a beacon at each color's head, one to a picture {r['xRight']} {r['xKept']} {r['fixed']} {r['bcn']}")
        c(r['sqz'] > 0 and 0 < r['walled'] <= r['cap'], f"then the rest is squeezed in past the aisles, walling piles in up to a tenth of the floor {r['sqz']} squeezed, {r['walled']} walled of {r['cap']}, {r['boxLeft']} box piles left")
        r2 = await g("(()=>{const w=__wh,G=w.G;const s0=G.stars;w.tick(30);w.tidyEval&&w.tidyEval(0);return[G.stars-s0,G.tidy.live,w.ncQuiet()]})()")
        c(r['stars'] == 0 and r['live'] == 0 and r2[0] <= 0 and r2[1] == 0 and r2[2], f"that day's tidy floor pays nothing (the old floor's unbanked stars go with it) {r['stars']} {r2}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
