# Clunk the robot: unpacking the box from his square,
# strays to their pile, never the clearance rack, napping in a rush.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),f=w.wholeId(2,30,0);G.cards.clunk=3;w.hireBot();
          w.toBox([kp[0],kp[0],kp[0],kp[1],kp[1],f,f,f]);for(let i=0;i<3000&&(G.box.length||G.bot.carry.length);i++)w.tick(1,1/30);w.tick(60,1/30);
          const st=w.stockCounts(),onRack=w.RACKK.filter(k=>G.items[k]>=0).length;
          return{box:G.box.length,carry:G.bot.carry.length,kept:[st[kp[0]],st[kp[1]],st[f]],onRack,sq:G.items[6]}})()""")
        c(r['box'] == 0 and r['carry'] == 0 and r['kept'] == [3, 2, 3], f"he unpacks the whole box and loses nothing {r}")
        c(r['onRack'] == 0 and r['sq'] == -1, f"nothing goes on the rack or his square {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),[p,q]=kp;G.cards.clunk=1;G.bot.carry=[];w.B.mode='idle';G.box=[[p,2],[q,1],[p,1],[p,3]];let got=null;
          for(let i=0;i<3000&&!got;i++){w.tick(1,1/30);if(G.bot.carry.length)got=G.bot.carry.slice()}return{n:got&&got.length,same:!!got&&got.every(x=>x===p),left:G.box.filter(b=>b[0]===p).reduce((a,b)=>a+b[1],0),up:(G.cards.clunk=3)}})()""")
        c(r['n'] == 4 and r['same'] and r['left'] == 2, f"he takes as much of one thing as he can carry from several piles in the box {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}G.box=[];G.bot.carry=[];w.B.mode='idle';const p=w.knownProds()[0];G.items[w.RACKK[2]]=p;G.cnt[w.RACKK[2]]=2;
          G.items[7]=p;G.cnt[7]=4;G.items[7+5]=p;G.cnt[12]=1;G.items[5*7]=p;G.cnt[35]=1;for(let i=0;i<1500;i++)w.tick(1,1/30);
          return{rack:G.items[w.RACKK[2]]===p&&G.cnt[w.RACKK[2]]===2,piles:G.items.filter((v,k)=>v===p&&!w.RACKM[k]).length,total:w.stockCounts()[p]}})()""")
        c(r['rack'] and r['total'] == 8, f"he leaves the rack alone {r}")
        c(r['piles'] == 2, f"two strays far from a full pile are carried together: a full pile and one more {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.toBox([w.knownProds()[0]]);w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});w.tick(60,1/30);return[w.B.mode,G.box.length>0]})()""")
        c(r == ['nap', True], f"in a rush he naps {r}")
        await g("__wh.endRush(false);__wh.closeOv()")
        await pg.click('#botB'); c(await g("!__wh.G.bot.on"), "🤖 switches him off")
        # he tops up the half-full pile first, and starts a new one only touching the rest, so the last
        # piece he puts down sparkles
        r = await g("""(()=>{const w=__wh,G=w.G,res=[];
          for(const start of [2,4]){G.items.fill(-1);G.cnt.fill(0);G.hand=[];const v=w.wholeId(4,6,0);G.items[17]=v;G.cnt[17]=start;G.box=[[v,2]];
            if(!G.bot)w.hireBot();G.bot.on=true;G.bot.carry=[];G.bot.x=6.5;G.bot.y=0.5;w.B.mode='idle';w.B.path=[];G.phase='stock';G.phaseT=Infinity;
            for(let i=0;i<400&&(G.box.some(b=>b[1]>0)||G.bot.carry.length);i++)w.tick(10);
            const ks=[];for(let k=0;k<w.N;k++)if(G.items[k]===v)ks.push([k,G.cnt[k]]);res.push(ks)}
          return res})()""")
        near = lambda a, b: abs(a % 7 - b % 7) + abs(a // 7 - b // 7) <= 1
        c(r[0] == [[17, 4]], f"two more of a thing with a half-full pile: he tops it up, no new pile {r[0]}")
        c(len(r[1]) == 2 and [17, 4] in r[1] and all(near(k, 17) for k, n in r[1]), f"with the pile full: one new pile, touching it {r[1]}")
        # no Clank: Clunk carries twice what he did instead
        # the Robots path: Clunk carries 4 · 4 · 8 · 8 · 12 in the Shop (a level past the top counts as the top)
        r = await g("""(()=>{const w=__wh,G=w.G,up=G.cards.clunk,sh=[];for(let l=1;l<=6;l++){G.cards.clunk=l;sh.push(w.botLv().carry)}G.cards.clunk=up;
          return{shop:sh,clank:'hireClank' in w||'bot2' in G||!!document.querySelector('[data-c="clank"]'),robots:[G.bot,G.bot3].filter(Boolean).length}})()""")
        c(r['shop'] == [4, 4, 8, 8, 12, 12] and not r['clank'] and r['robots'] == 1, f"no floor Clank; Clunk carries 4·4·8·8·12 by step in the Shop {r}")
        # a way in
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],q=kp[1];w.startRush(false);w.endRush(false);w.closeOv();G.phase='stock';G.phaseT=Infinity;w.HS.forEach(h=>h.cust=null);
          G.bot.carry=[];w.B.mode='idle';for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0}for(let k=0;k<w.FN;k++)if(!w.botSq(k)&&k!==20&&k!==21){G.items[k]=p;G.cnt[k]=w.capAt(k,p)}
          G.cnt[8]=2;G.box=[[q,2],[p,2]];const wn=()=>{let n=0;for(let k=0;k<w.FN;k++)if(G.items[k]!==-1&&!w.reach(k))n++;return n},w0=wn();for(let i=0;i<1500;i++)w.tick(1,1/30);
          return{spots:[G.items[20],G.items[21]],q:w.boxCount(),p8:G.cnt[8],walled:[w0,wn()],carry:G.bot.carry.length}})()""")
        c(r['spots'] == [-1, -1] and r['q'] == 2 and r['walled'][0] == r['walled'][1], f"a new line with only spots that would wall something in, on a floor already past a tenth walled in: it waits in the box; nothing more is walled in {r}")
        c(r['p8'] == 4 and r['carry'] == 0, f"what tops up a pile still goes on {r}")
        # racks shove like piles, so a spot with full racks and the floor's edge all round would wall a new pile in:
        # Clunk leaves it in the box rather
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],q=kp[1];G.bot.carry=[];w.B.mode='idle';for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0;G.shelf[k]=0}
          for(const k of [13,19,27])G.shelf[k]=1;for(let k=0;k<w.FN;k++)if(!w.botSq(k)&&k!==20&&k!==21){G.items[k]=p;G.cnt[k]=w.capAt(k,p)}
          G.box=[[q,2]];const wn=()=>{let n=0;for(let k=0;k<w.FN;k++)if(G.items[k]!==-1&&!w.reach(k))n++;return n},w0=wn();for(let i=0;i<1500;i++)w.tick(1,1/30);
          const out={at20:G.items[20]===q,q:w.boxCount(),walled:[w0,wn()]};for(const k of [13,19,27])G.shelf[k]=0;return out})()""")
        c(not r['at20'] and r['q'] == 2 and r['walled'][1] <= r['walled'][0], f"a spot with full shelf racks and the edge on every side would wall a pile in: Clunk keeps the way in {r}")
        # no spot keeps a way in, but under a tenth of the floor is walled in: he squeezes it in. A
        # checkerboard: every empty spot boxed in by piles.
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],q=kp[1];G.bot.carry=[];w.B.mode='idle';for(let k=0;k<w.N;k++){G.items[k]=-1;G.cnt[k]=0;G.shelf[k]=0}
          for(let k=0;k<w.FN;k++){const x=w.kx(k),y=w.ky(k);if(!w.botSq(k)&&(y===5||(x+y)%2===1)){G.items[k]=p;G.cnt[k]=w.capAt(k,p)}}
          let open=0;for(let k=0;k<w.FN;k++)if(w.free(k)&&w.keepsOpen(k))open++;
          G.box=[[q,2]];const w0=w.walledN(),room=w.wallRoom();for(let i=0;i<1500;i++)w.tick(1,1/30);
          let at=-1;for(let k=0;k<w.FN;k++)if(G.items[k]===q)at=k;return{open,w0,room,q:w.boxCount(),at,walled:w.walledN(),cap:room+w0}})()""")
        c(r['open'] == 0 and r['w0'] == 0 and r['room'] >= 1 and r['q'] == 0 and r['at'] >= 0 and 0 < r['walled'] <= r['cap'],
          f"no spot keeps a way in, but under a tenth of the floor is walled in: he squeezes the new line in, walling in as few as he can {r}")
        # a slip leaves them where it happened
        r = await g("""(()=>{const w=__wh,G=w.G;if(!G.bot)w.hireBot&&w.hireBot();if(!G.bot)return null;const A=w.knownProds()[0];G.items.fill(-1);G.cnt.fill(0);G.items[0]=A;G.cnt[0]=1;
          G.bot.carry=[A,A,A];G.bot.x=40%7+.5;G.bot.y=(40/7|0)+.5;w.botSlip(G.bot,w.B);const near=[];for(let k=0;k<w.N;k++)if(k!==0&&G.items[k]===A)near.push([k,G.cnt[k]]);
          const far=near.some(([k])=>Math.max(Math.abs(k%7-40%7),Math.abs((k/7|0)-(40/7|0)))>2);return[G.cnt[0],near.reduce((s,x)=>s+x[1],0),far,G.bot.carry.length]})()""")
        c(r == [1, 3, False, 0], f"Clunk slips: what he carried lands where he fell, not on its pile across the floor {r}")
        # ---- the blind playtests: only a tap switches the robots, off shows, an armed ✦ or ✕ lets go for a card or the store
        await g("(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;G.cards.clunk=1;w.hireBot();G.phase='stock';G.phaseT=1e9;w.wake()})()"); await pg.wait_for_timeout(300)
        bb = await pg.locator('#botB').bounding_box()
        await pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); await pg.mouse.down(); await pg.wait_for_timeout(600); await pg.mouse.up(); await pg.wait_for_timeout(100)
        r1 = await g("__wh.G.bot.on")
        await pg.click('#botB'); await pg.wait_for_timeout(150)
        r2 = await g("[__wh.G.bot.on,document.querySelector('#botB').textContent.trim().toLowerCase()]")
        c(r1 is True and r2 == [False, 'off'], f"holding 🤖 switches nothing; a tap switches the robots off, and 🤖 says off {r1} {r2}")
        await pg.click('#botB'); await pg.wait_for_timeout(100)
        r = await g("""(()=>{const w=__wh;const o=[];document.querySelector('#holdB').click();o.push(w.holdArm);w.storeSlide(1);o.push(w.holdArm);w.storeSlide(0);
          document.querySelector('#bcnB').click();o.push(w.bcnArm);document.querySelector('#menuB').click();o.push(w.bcnArm);w.closeOv();return o})()""")
        c(r == [True, False, True, False], f"an armed ✕ lets go when the store opens, an armed ✦ when a card opens {r}")
        # a load goes to a pile of its line with room (topped off, the rest beside it)
        r = await g("""(()=>{const w=__wh,G=w.G;G.cards.stacks=0;G.cards.clunk=3;G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];const v=w.wholeId(4,6,0);
          if(!G.bot)w.hireBot();G.bot.on=true;G.bot.carry=[];G.bot.x=6.5;G.bot.y=0.5;w.B.mode='idle';w.B.path=[];G.phase='stock';G.phaseT=Infinity;
          G.items[17]=v;G.cnt[17]=4;G.items[18]=v;G.cnt[18]=2;const cl=w.clusters(),rb=w.roomBy(cl.get(v),v);
          G.bot.carry=[v,v,v];w.botPlanDeliver(G.bot,w.B,w.bfsFrom(w.botCell()),cl);const dst=w.B.dst;
          for(let i=0;i<400&&G.bot.carry.length;i++)w.tick(10);
          const ks=[];for(let k=0;k<w.N;k++)if(G.items[k]===v)ks.push([k,G.cnt[k]]);return{rb,dst,ks,carry:G.bot.carry.length,box:G.box.length}})()""")
        near = lambda a, b: abs(a % 7 - b % 7) + abs(a // 7 - b // 7) <= 1
        c(r['rb'] == 18 and r['dst'] == 18 and r['carry'] == 0 and r['box'] == 0 and [17, 4] in r['ks'] and [18, 4] in r['ks'] and len(r['ks']) == 3
          and all(near(k, 17) or near(k, 18) for k, n in r['ks']), f"a load goes to the part-full pile of its line, not the full one: topped off, the rest beside it {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);const v=w.wholeId(4,6,0),u=w.wholeId(2,9,0);
          G.items[0]=v;G.cnt[0]=4;G.items[30]=v;G.cnt[30]=1;const free1=w.roomBy(w.clusters().get(v),v),pn=w.partNear(v,0);
          G.cnt[30]=4;const pn2=w.partNear(v,0);return[free1>=0&&free1!==0&&Math.max(Math.abs(free1%7),Math.floor(free1/7))<=1,pn,pn2]})()""")
        c(r == [True, 30, -1], f"a full group's room is the free spot beside it; a pile of the line with room anywhere is found, none once it's full {r}")
        # a stray whose group is full all round and has no free spot within 3 of it: he leaves it be (before, he fetched it,
        # found no room by its full pile and set it down as far off again, over and over)
        r = await g("""(()=>{const w=__wh,G=w.G,o=[];G.cards.clunk=3;if(!G.bot)w.hireBot();const v=w.wholeId(4,6,0),ls=w.knownProds().filter(p=>p!==v);
          for(const gap of [[5],[1,2,3]]){G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];
            for(let y=0;y<6;y++)for(let x=0;x<7;x++){const k=y*7+x;if(gap.includes(x)||w.botSq(k))continue;G.items[k]=ls[k%ls.length];G.cnt[k]=4}
            G.items[0]=v;G.cnt[0]=4;G.items[41]=v;G.cnt[41]=1;G.bot.on=true;G.bot.carry=[];G.bot.made={};G.bot.x=6.5;G.bot.y=0.5;w.B.mode='idle';w.B.path=[];G.phase='stock';G.phaseT=Infinity;
            let fetched=0,had=false;for(let i=0;i<1200;i++){w.tick(1,1/30);const h=G.bot.carry.includes(v);if(h&&!had)fetched++;had=h}
            const at=[];for(let k=0;k<w.FN;k++)if(G.items[k]===v&&k!==0)at.push(k);o.push([fetched,at.map(k=>Math.max(k%7,Math.floor(k/7)))])}
          return o})()""")
        c(r[0] == [0, [6]], f"a stray with no room within 3 of its full group stays put: he never fetches it (4 trips in 40 s) {r[0]}")
        c(r[1][0] == 1 and len(r[1][1]) == 1 and r[1][1][0] <= 3, f"with room near the group he fetches it once, and it stays there {r[1]}")
        # ---- the Robots path: Clunk earns his sense a step at a time (no slips or mix-ups in these scenes)
        L = """const w=__wh,G=w.G;G.cards.stacks=0;G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];G.bcn&&G.bcn.fill(0);if(!G.bot)w.hireBot();G.bot.on=true;G.bot.carry=[];
          G.bot.x=6.5;G.bot.y=0.5;w.B.mode='idle';w.B.path=[];w.B.pause=0;G.phase='stock';G.phaseT=Infinity;G.cards.clunk=LV;const v=w.wholeId(4,6,0),u=w.wholeId(4,7,0);
          const run=()=>{const MR=Math.random;Math.random=()=>0.99;try{for(let i=0;i<4000&&(i<150||G.box.length||G.bot.carry.length||w.B.mode!=='idle');i++)w.tick(1,1/30)}finally{Math.random=MR}};
          const at=x=>{const o=[];for(let k=0;k<w.FN;k++)if(G.items[k]===x)o.push([k,G.cnt[k]]);return o};"""
        near = lambda a, b: abs(a % 7 - b % 7) <= 1 and abs(a // 7 - b // 7) <= 1
        # Hired: the load goes on the nearest free spot by his square, wherever its line is; no strays fetched
        r = await g("(()=>{" + L.replace('LV', '1') + "G.items[35]=v;G.cnt[35]=1;G.items[3]=v;G.cnt[3]=2;G.items[40]=v;G.cnt[40]=1;G.box=[[v,2]];run();return{v:at(v),l:w.botLv()}})()")
        c([35, 1] in r['v'] and [3, 2] in r['v'] and [40, 1] in r['v'] and len(r['v']) == 4 and any(k in (5, 13) and n == 2 for k, n in r['v']), f"Clunk 1: the load goes down on the nearest free spot by his square, not by its line; he leaves strays and part-full piles alone {r['v']}")
        # Beside its line: a new pile touching the line (no topping off); a stray fetched to it
        r = await g("(()=>{" + L.replace('LV', '2') + "G.items[24]=v;G.cnt[24]=2;G.box=[[v,2]];run();const a=at(v);G.box=[];G.items[0]=u;G.cnt[0]=4;G.items[30]=u;G.cnt[30]=1;w.B.mode='idle';run();return{v:a,u:at(u)}})()")
        c(len(r['v']) == 2 and [24, 2] in r['v'] and all(near(k, 24) for k, n in r['v']), f"Clunk 2: beside its line, a new pile touching it (no topping off yet) {r['v']}")
        c(len(r['u']) == 2 and [0, 4] in r['u'] and any(near(k, 0) and n == 1 for k, n in r['u']), f"Clunk 2: a stray is carried back beside its line {r['u']}")
        # Tops off (checked above); a new line with no pile yet goes on the nearest free spot until he knows colors
        q = "(()=>{" + L.replace('LV', 'LV2') + "G.bcn=G.bcn||new Array(w.N).fill(0);G.items[36]=w.wholeId(4,9,0);G.cnt[36]=4;G.bcn[36]=1;G.box=[[v,2]];run();return at(v).map(x=>x[0])})()"
        r = [await g(q.replace('LV2', '3')), await g(q.replace('LV2', '4'))]
        c(len(r[0]) == 1 and r[0][0] in (5, 13) and len(r[1]) == 1 and near(r[1][0], 36), f"a new line: Clunk 3 the nearest free spot by his square; Clunk 4 (knows colors) beside its color's beacon {r}")
        # the night shift: Clunk 4 naps in a rush, Clunk 5 works
        r = await g("(()=>{const w=__wh,G=w.G,o=[];for(const l of [4,5]){G.cards.clunk=l;G.phase='rush';w.B.mode='idle';G.box=[[w.wholeId(4,6,0),2]];w.tick(30,1/30);o.push(w.B.mode)}G.phase='stock';G.box=[];return o})()")
        c(r[0] == 'nap' and r[1] != 'nap', f"Clunk 4 naps in a rush; Clunk 5 (night shift) works {r}")
        # B12: a robot's square shows his head only while he's away, and is painted again as he leaves and comes home
        INK = """(()=>{const w=__wh,G=w.G,q=w.sqOf(G.bot),[x,y]=w.spotXY(q),S=w.S,d=devicePixelRatio,c=document.querySelector('#c').getContext('2d');
          const im=c.getImageData(Math.round((x+S*0.3)*d),Math.round((y+S*0.3)*d),Math.round(S*0.4*d),Math.round(S*0.4*d)).data;let n=0;for(let i=0;i<im.length;i+=4)if(im[i]>190&&im[i+1]>200&&im[i+2]>230)n++;return n})()"""
        await g("(()=>{const w=__wh,G=w.G;w.closeOv();if(!G.bot)w.hireBot();const q=w.sqOf(G.bot);G.bot.x=w.kx(q)+0.5;G.bot.y=w.ky(q)+0.5;G.bot.on=false;G.phase='stock';G.phaseT=Infinity;w.tick(1)})()")
        await pg.wait_for_timeout(300); home = await g(INK)
        await g("(()=>{const w=__wh,G=w.G,q=w.sqOf(G.bot);G.bot.x=w.kx(q)-1.5;w.tick(1)})()"); await pg.wait_for_timeout(300); away = await g(INK)
        await g("(()=>{const w=__wh,G=w.G,q=w.sqOf(G.bot);G.bot.x=w.kx(q)+0.5;G.bot.on=true;w.tick(1)})()"); await pg.wait_for_timeout(300); back = await g(INK)
        c(home < 5 and away > 20 and back < 5, f"B12: Clunk's square shows the robot head while he's away, and not while he's home, repainted each time {home, away, back}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
