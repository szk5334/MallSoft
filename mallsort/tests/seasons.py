# Seasons and display tables (the Shop, from day 4): four buying seasons, two days each with a prep day between,
# repeating every 12 days; each drawn afresh as the season before opens: as many colors, unlocked pictures and
# lines seen on the floor, 2 of each and one more per 16 pictures unlocked past 16 (6 at most); every display table takes
# any line that fits the season; the first line set on it is its line for the season: in season full or empty
# (×1.5, a green ticket, wanted more, add-ons), a standing order on the truck (a crate each delivery, 3 when every table
# is set); a table dressed full when the shop opens pays 3★ (5★ each when all are); last season's lines at most 10%, two
# new lines as a season opens; the Grapevine's guess and its yellow tickets riding on things; the Head start
#; the season card (on the day off, and from the bar's season mark), the bar's colors and days; the robots refill
# tables with their line; the purple last-ones ticket.
from lib import *

# a shop at day 4's day off with four lines on the floor, the season card closed and the store shut
SEASON = """(()=>{const w=__wh,G=w.G;G.rounds=9;G.phase='sum';const kp=w.knownProds();kp.slice(0,4).forEach((p,i)=>{G.items[i*2]=p;G.cnt[i*2]=2});
  w.afterSummary();const card=[w.ovOpen(),document.querySelector('#ovc h2').textContent,document.querySelector('#ovc p').textContent];
  document.querySelector('#seaX').click();const sto=w.stoTo;w.storeSlide(0);w.closeOv();return[card,sto]})()"""
# a table that takes any line of the season, set to one of the season's lines no other table has (the robots' and Dig's
# checks need one); a plain one, not set yet; and whether what a table takes (w) is season s's
HELPERS = """(()=>{window.fitTbl=k=>{const w=__wh,G=w.G;G.hand=[w.TBL_T];w.applyAt(k);G.tbl[k]=w.TBL_FIT;G.tblL[k]=-1;w.tblLockSync();return k};
 window.thingTbl=k=>{const w=__wh,G=w.G;fitTbl(k);const t=new Set(G.tblL.filter(l=>l>=0)),v=w.seaPool(Math.max(0,w.seaFor())).find(p=>!t.has(p)&&!w.isGone(p));G.tblL[k]=v;w.tblLockSync();return v};
 window.wantOf=(s,x)=>{const G=__wh.G;return x===__wh.TBL_FIT?true:x>=31000?G.sea.kind[s].includes(x-31000):x>=30000?G.sea.pal[s].includes(x-30000):__wh.seaFits(s,x)}})()"""

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK); await g(HELPERS)
        # ---- before day 4: nothing of it
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=8;return[w.seaAt(),w.seaOn(),document.querySelector('#sea').classList.contains('hidden'),w.stoShown(w.stoE('table')),w.stoPrice('rack')]})()""")
        c(r == [None, False, True, False, 15], f"before day 4 there's no season, no bar mark, no display table in the store and plain prices {r}")
        # ---- the calendar
        r = await g("""(()=>{const w=__wh,o=[];for(const r of [9,11,12,14,15,17,18,24,27,33,36,42,44,45,54])o.push((a=>[a.s,a.prep,a.left])(w.seaAt(r)));return o})()""")
        c(r == [[0, False, 2], [0, False, 2], [0, False, 1], [0, False, 1], [0, True, 1], [0, True, 1], [1, False, 2], [1, True, 1], [2, False, 2], [2, True, 1], [3, False, 2], [3, True, 1], [3, True, 1], [0, False, 2], [1, False, 2]],
          f"day 4 opens Season 1: two days of a season, a prep day, four seasons a year of 12 days, then round again {r}")
        # ---- switching on: the card, the draw, the store
        r = await g(SEASON)
        c(r[0][:2] == [True, 'Season 1'] and 'Seasons start' in r[0][2] and r[1] == 1, f"the day off opening day 4 shows the Season 1 card; Continue opens the store {r}")
        # a season draws as many colors as things and specific items: things unlocked, items the floor has seen; drawn
        # fresh each time, 2 to 6, +1 per 16 pictures unlocked past 16
        r = await g("""(()=>{const w=__wh,G=w.G,S=G.sea,n=w.seaSize(),ok=s=>S.pal[s].length===n&&S.kind[s].length===n&&S.kind[s].every(w.picOpen)&&S.spec[s].every(p=>G.seen[p])&&S.spec[s].length<=n;
          return[n,ok(0),ok(1),S.pal[1].some(b=>S.pal[0].includes(b)),S.kind[1].some(q=>S.kind[0].includes(q)),
          S.spec[0].length===Math.min(n,Object.keys(G.seen).filter(p=>!w.isGone(+p)&&!w.seaFits(0,+p)||S.spec[0].includes(+p)).length),S.spec[1].length>0,S.pal[2].length+S.pal[3].length,G.seaK]})()""")
        c(r == [2, True, True, False, False, True, True, 0, 'false:0'], f"switching on draws Season 1 and Season 2 (as Season 1 opens): 2 colors, 2 unlocked pictures and up to 2 lines seen on the floor each, Season 2's colors and pictures not Season 1's; the rest wait for the season before them {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,S=G.sea,L=G.level,sz=[0,4,8,28,32,40].map(l=>{G.level=l;return w.seaSize()});G.level=28;w.seaDraw(3);const five=[S.pal[3].length,S.kind[3].length];
          G.level=40;const n={},ok=[];for(let i=0;i<200;i++){w.seaDraw(2);w.seaDraw(3);n[S.pal[3].length]=1;ok.push(S.kind[3].length===6&&S.spec[3].length<=6&&S.kind[3].every(q=>!S.kind[2].includes(q))&&S.pal[3].filter(b=>S.pal[2].includes(b)).length<=Math.max(0,S.pal[3].length+S.pal[2].length-11))}
          for(const s of [2,3]){S.pal[s]=[];S.kind[s]=[];S.spec[s]=[]}G.level=L;return[sz,five,Object.keys(n).map(Number).sort(),ok.every(x=>x)]})()""")
        c(r == [[2, 2, 3, 5, 6, 6], [5, 5], [2, 3, 4, 5, 6], True], f"a season's size grows with the pictures unlocked: 2 with 16, one more each 16 past that, 6 at 80 and up; below the top its colors match; at the top its colors are anywhere from 2 to 6, its pictures and lines 6, sharing only what it must with the season before {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.pxm=1;const e=w.stoE('table');return[w.stoShown(e),e.sec,w.stoPrice('table'),w.stoPrice('rack'),w.stoPrice('sweep'),w.CARD.table.name]})()""")
        c(r == [True, 'u', 25, 15, 15, 'Display table'], f"the store has Display table (25★) and no seasons' ×1.5 on prices {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.box=[];G.stars=999;const s0=G.stars;w.storeBuy('table');const p1=s0-G.stars,p2=w.stoPrice('table');w.storeBuy('table');
          return[p1,p2,G.box.map(b=>[w.fixName(b[0]),b[1]]),w.tblCount(),w.tblMax()]})()""")
        c(r == [25, 35, [['display table', 1], ['display table', 1]], 2, 12], f"a table comes as a tile into the box; the next costs 10 more; 12 at most on one bay {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.box=[[w.TBL_T,10]];const a=w.stoState(w.stoE('table'));G.box=[[w.TBL_T,6],[w.TBL_T,6]];const f=w.stoState(w.stoE('table'));G.box=[];return[a,f]})()""")
        c(r == ['ok', 'full'], f"with 12 tables (tiles or set down) the store's table is full {r}")
        # ---- a table: applied, taking any line of the season; the first set on it is its line
        r = await g("""(()=>{const w=__wh,G=w.G;fitTbl(20);fitTbl(22);const pool=w.seaPool(0).filter(p=>!w.isGone(p)),o=w.knownProds().find(p=>!w.seaFits(0,p)&&!w.isGone(p));
          return[G.tbl[20]===w.TBL_FIT,pool.length>=2&&pool.every(p=>w.tblOk(20,p)),o==null||!w.tblOk(20,o),w.applied(20),w.tblAt(20),w.free(20),w.holdEmpty(20),w.tblLock(20)]})()""")
        c(r == [True, True, True, True, True, False, 'lift', -1], f"a table takes any line that fits the season (not one outside it), set to none yet; it's applied, never a free spot for deliveries {r}")
        # ---- a new table takes at once
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.hand=[w.TBL_T];w.applyAt(30);const a=[G.tbl[30]===w.TBL_FIT,kp.some(p=>w.tblOk(30,p)),w.dispState().n];
          G.phase='stock';G.phaseT=Infinity;G.rounds=10;w.openOrder();const mid=G.tbl[30]!==w.TBL_NEW;G.rounds=12;w.openOrder();const b=[G.tbl[30]!==w.TBL_NEW,wantOf(0,G.tbl[30]),w.dispState().n];
          G.tbl[30]=-1;G.box=[];G.rounds=9;G.phaseT=Infinity;return[a,mid,b]})()""")
        c(r == [[True, True, 3], True, [True, True, 3]], f"a table set down asks at once for anything of the season and is part of the display {r}")
        # ---- every table takes any line that fits the season
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds().filter(p=>!w.isGone(p)),o=[];for(let i=0;i<50;i++){G.tbl[30]=-2;w.tblPick(30);o.push(G.tbl[30])}G.tbl[30]=w.TBL_FIT;G.tblL[30]=-1;w.tblLockSync();
          const fit=kp.every(p=>w.tblOk(30,p)===(w.seaFits(0,p)&&!w.tblLock(30)<0||w.seaFits(0,p)&&!G.tblL.includes(p)));G.tbl[30]=-1;return[o.every(x=>x===w.TBL_FIT),fit,'TBL_COL' in w]})()""")
        c(r == [True, True, False], f"a table takes any line that fits the season; there are no color or picture tables {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp[0],b=w.colOf(p),px=60;const at=(c,x,y)=>Array.from(c.getContext('2d').getImageData(x,y,1,1).data.slice(0,3));
          const hx=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));return[at(w.wantImg(p,px),6,30).join()===hx(w.COLS[b]).join(),true]})()""")
        c(r == [True, True], f"a table set to a line shows that line's color, its picture drawn over it {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,pool=w.seaPool(0).filter(p=>!w.isGone(p)),v=pool[0],u=pool[1],o=w.knownProds().find(p=>!w.seaFits(0,p)&&!w.isGone(p));window.V=v;window.U=u;
          G.hand=[o,o];w.putAt(20);const wrong=[G.items[20],w.SHK.has(20)];G.hand=[v,v,u];w.putAt(20);w.tblLockScan();const right=[G.items[20]===v,G.cnt[20],G.hand.length,w.tblLock(20)===v];
          G.hand=[v];w.addAt(20);const add=G.cnt[20];G.items[20]=-1;G.cnt[20]=0;const kept=[w.tblLock(20)===v,w.tblOk(20,u),w.tblOk(20,v),w.tblOk(22,v),w.tblOk(22,u)];
          G.items[20]=v;G.cnt[20]=3;G.hand=[];return[wrong,right,add,kept]})()""")
        c(r == [[-1, True], [True, 2, 1, True], 3, [True, False, True, False, True]],
          f"a table takes only what fits: anything else shakes; the first line set is its line, emptied or not, and no other table takes it {r}")
        # ---- in season: the price, the ticket, the demand
        r = await g("""(()=>{const w=__wh,G=w.G,v=V,u=U,d=w.dispState(),a=[w.inSeason(v),w.inSeason(u),w.priceOf(v),w.priceOf(u),w.tagOf(v),w.tagOf(u),d.n,d.f,[...d.lines].length];
          G.items[20]=-1;G.cnt[20]=0;const e=[w.inSeason(v),w.priceOf(v)];G.items[20]=v;G.cnt[20]=3;return[a,e]})()""")
        c(r == [[True, False, 3, 2, 'g', '', 2, 1, 1], [True, 3]], f"a table's line is in season, full or empty: it pays 3★ (×1.5), with a green ticket; a line no table is set to isn't {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,v=V,a=w.weightOf(v);G.tblL[22]=U;w.tblLockSync();const b=w.weightOf(v);G.tblL[22]=-1;w.tblLockSync();const G0=G.rounds;G.rounds=15;const c=w.weightOf(v),pr=[w.inSeason(v),w.priceOf(v),w.tagOf(v)];G.rounds=G0;return[+(b/a).toFixed(3),+(c*1.5/a).toFixed(3),pr]})()""")
        c(r[0] == round(2 / 1.5, 3) and r[1] == 1 and r[2] == [False, 2, ''], f"a line in season is wanted ×(1 + set/tables): half set ×1.5, all ×2; on a prep day nothing is in season {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,v=V,kp=w.knownProds();G.box=[];kp.forEach(p=>G.box.push([p,30]));G.phase='rush';w.newRush();let add=0,n=0;
          for(let i=0;i<400;i++){const c=w.newCust();if(!c)continue;n++;if(c.order.some(o=>o.p===v&&!o.clr))add++}G.phase='stock';G.box=[];return[n,+(add/n).toFixed(2)]})()""")
        c(r[0] > 300 and 0.45 <= r[1] <= 0.8, f"about half of customers add a line in season to their order (more with its pull as a main line) {r}")
        # ---- the tickets
        r = await g("""(()=>{const w=__wh;return[w.TAG_COL,[w.COLS[6],w.COLS[3],w.COLS[0]]]})()""")
        c(r[0] == {'p': '#c5a3fe', 'g': '#a6e3a1', 'y': '#f9e2af', 'r': '#f287a3'} and r[1] == ['#c5a3fe', '#a6e3a1', '#f287a3'] and r[0]['y'] == '#f9e2af', f"tickets in the tiles' own colors: purple last ones, green in season, yellow the Grapevine's, red wrong table {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),p=kp.find(q=>q!==G.tbl[20]&&q!==G.tbl[22]);const was=G.gone;G.gone=[p];const t=w.tagOf(p);G.gone=was;return t})()""")
        c(r == 'p', f"a discontinued line's last ones carry the purple ticket {r}")
        # tickets read on every tile color: the ticket's fill beside its edge, sampled from painted tiles
        r = await g("""(()=>{const w=__wh,o=[];for(let b=0;b<11;b++){const c=document.createElement('canvas');c.width=c.height=100;const x=c.getContext('2d');x.fillStyle=w.COLS[b];x.fillRect(0,0,100,100);
          for(const t of ['p','g','y','r']){x.fillStyle=w.COLS[b];x.fillRect(0,0,100,100);w.drawTag(x,60,5,36,22,w.TAG_COL[t],b);const e=x.getImageData(97,16,1,1).data,f=x.getImageData(80,16,1,1).data;
          o.push(Math.abs(e[0]-f[0])+Math.abs(e[1]-f[1])+Math.abs(e[2]-f[2]))}}return Math.min(...o)})()""")
        c(r >= 60, f"every ticket's edge stands out from its fill on every tile color (least difference {r})")
        # ---- the bar
        await pg.wait_for_timeout(400)
        r = await g("""(()=>{const w=__wh,G=w.G;const e=document.querySelector('#sea');return[e.classList.contains('hidden'),e.classList.contains('prep'),icText(e),[...e.querySelectorAll('i')].map(i=>getComputedStyle(i).backgroundColor)]})()""")
        cols = await g("__wh.G.sea.pal[0].map(b=>__wh.COLS[b])")
        c(r[:3] == [False, False, '2d · 1/2'] and len(r[3]) == 2, f"the bar shows the season's two colors, its days left and the tables set {r} {cols}")
        # the season mark opens the season card
        await pg.click('#sea'); await pg.wait_for_timeout(150)
        r = await g("""(()=>{const w=__wh,t=icText(document.querySelector('#ovc')),n=document.querySelectorAll('#ovc .seac img').length;const o=[w.ovOpen(),/Season 1/.test(t),/2 days left/.test(t),/On your tables/.test(t)];
          document.querySelector('#seaX').click();return[o,w.ovOpen(),w.stoTo]})()""")
        c(r == [[True, True, True, True], False, 0], f"tap the bar's season mark: the season card, with its days left and the lines your tables are set to; Continue just closes it {r}")
        # ---- the shop opens: each table dressed full pays
        r = await g("""(()=>{const w=__wh,G=w.G;G.phase='rush';w.newRush();G.rounds=10;G.cnt[20]=w.capAt(20);document.querySelectorAll('#fx .fxrise').forEach(e=>e.remove());const s0=G.stars;w.tblPay();const one=G.stars-s0,rise=document.querySelectorAll('#fx .fxrise').length;
          G.items[22]=U;G.cnt[22]=w.capAt(22);w.tblLockScan();const s1=G.stars;w.tblPay();const all=G.stars-s1;
          G.rounds=15;const s2=G.stars;w.tblPay();const prep=G.stars-s2;G.rounds=10;G.cnt[20]=1;const s3=G.stars;w.tblPay();const part=G.stars-s3;
          const rs=w.RS.k.display;G.items[22]=-1;G.cnt[22]=0;G.tblL[22]=-1;w.tblLockSync();G.cnt[20]=3;G.phase='stock';G.rounds=9;return[one,all,prep,part,rs,rise]})()""")
        c(r == [3, 10, 0, 3, 16, 1], f"a table dressed full when the shop opens pays 3★, 5★ each when all are; a part-full one nothing; nothing on a prep day; a Displays row on the summary; its pile rises as its stars fly {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.cnt[20]=w.capAt(20);G.phase='stock';G.phaseT=Infinity;G.rounds=10;const s0=G.stars;w.startRush(false);w.closeOv();const got=G.stars-s0,rs=w.RS.k.display;
          w.HS.forEach(h=>{h.cust=null});w.endRush(false);w.closeOv();const after=w.RS.k.display;G.phase='stock';G.rounds=9;G.cnt[20]=3;return[got>=3,rs,after]})()""")
        c(r[0] and r[1] == 3 and r[2] == 3, f"it pays as the shop opens, and nothing more at the rush's end {r}")
        # ---- the truck
        r = await g("""(()=>{const w=__wh,G=w.G;for(let i=0;i<12;i++)w.revealBatch();const pool=new Set(w.seaPool(0));const share=r0=>{G.rounds=r0;let inP=0,all=0;
          for(let t=0;t<60;t++){w.rollSupply();for(const p of w.knownProds())G.sup[p]=99;G.sold=30;w.autoOrder();for(const p in G.ord){all+=G.ord[p];if(pool.has(+p))inP+=G.ord[p]}}return inP/all};
          const a=share(10),b=share(8);G.rounds=9;return[pool.size,+a.toFixed(2),+b.toFixed(2)]})()""")
        c(r[0] >= 3 and abs(r[1] - r[2]) <= 0.12, f"the truck doesn't lean to the season: its pool lines come about as often as out of season {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=18;w.seaTurn();const last=new Set(w.seaPool(0).filter(p=>!w.seaFits(1,p)));let l=0,all=0,worst=0;
          for(let t=0;t<40;t++){w.rollSupply();for(const p of w.knownProds())G.sup[p]=99;G.sold=30;w.autoOrder();let n=0,m=0;for(const p in G.ord){m+=G.ord[p];if(last.has(+p))n+=G.ord[p]}all+=m;l+=n;worst=Math.max(worst,n/m)}
          G.rounds=9;G.seaK='false:0';return[last.size>0,+worst.toFixed(2)]})()""")
        c(r[0] and r[1] <= 0.15, f"last season's lines come rarely: at most about 10% of a truck {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,v=V,u=U;const ex=()=>{G.ord={};w.seaExtra([]);return[G.ord[v]||0,G.ord[u]||0]};
          G.items[20]=-1;G.cnt[20]=0;const one=ex();G.tblL[22]=u;w.tblLockSync();const all=ex();G.tblL[22]=-1;w.tblLockSync();G.rounds=15;const prep=ex();G.rounds=9;
          const none=[];for(let i=0;i<4;i++)none.push(ex()[1]);G.items[20]=v;G.cnt[20]=3;return[one,all,prep,none,typeof w.tblLine]})()""")
        c(r == [[1, 0], [3, 3], [0, 0], [0, 0, 0, 0], 'undefined'],
          f"a table's line is a standing order: a crate with each delivery of its season, full table or empty; 3 each when every table is set; none on a prep day; a table not yet set brings nothing, however long (no catch-up crate) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=18;G.seaK='true:0';w.seaTurn();G.newLines=[];const kn=new Set(w.knownProds()),n=w.seaNewLines();
          return[n.length,n.every(p=>!kn.has(p)),n.every(p=>{const d=w.dec(p);return G.sea.pal[1].includes(d.b)||G.sea.kind[1].includes(d.g)}),n.every(p=>w.knownProds().includes(p)),n.every(p=>G.newLines.includes(p))]})()""")
        c(r == [2, True, True, True, True], f"a season's first delivery brings two new lines that fit its colors or pictures {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=19;G.newLines=[];const n=w.seaNewLines();G.rounds=15;const m=w.seaNewLines();return[n.length,m.length]})()""")
        c(r == [0, 0], f"no new lines on a season's second day or a prep day {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.hot={p:0,left:2};G.hotD={b:1,left:2};G.rounds=15;G.seaK='x';w.seaTurn();const a=[G.hot,G.hotD];G.phase='sum';G.rounds=16;w.afterSummary();return[a,G.hot,G.hotD]})()""")
        c(r == [[None, None], None, None], f"the trending line and color give way to the seasons {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,S=G.sea;G.phase='stock';S.spec[2]=[-5];S.spec[3]=[-6];G.rounds=18;G.seaK='true:0';w.seaTurn();const a=[S.spec[2].includes(-5),S.spec[2].length>0,S.spec[3].includes(-6)];
          G.rounds=9;G.seaK='true:3';w.seaTurn();return[a,S.spec[1].length>0,S.spec[1].every(p=>G.seen[p]&&!w.isGone(p))]})()""")
        c(r == [[False, True, True], True, True], f"a season's lines are drawn afresh each year as the season before it opens, from lines seen on the floor {r}")
        # ---- the Grapevine and its yellow tickets
        r = await g("""(()=>{const w=__wh,G=w.G;G.pxm=1;G.stars=999;const ids=w.STORE.filter(w.stoShown).map(e=>e.id),e=w.stoE('grape');const pr=[];for(let l=0;l<5;l++){G.cards.grape=l;pr.push(w.stoPrice('grape'))}G.cards.grape=0;
          const G0=G.rounds;G.rounds=8;const pre=w.stoShown(e);G.rounds=G0;return[ids.indexOf('grape')===ids.indexOf('table')+1,e.sec,pr,pre,w.CARD.grape.name,G.grape]})()""")
        c(r == [True, 'u', [60, 90, 130, 180, 240], False, 'Grapevine', None], f"the store has the Grapevine after the display table once seasons are on: five levels, 60 · 90 · 130 · 180 · 240★; no yellow tickets before it's bought {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.box=[];kp.forEach(p=>G.box.push([p,2]));const s0=G.stars;w.storeBuy('grape');const paid=s0-G.stars,gr=G.grape,real=G.sea.spec[1].filter(p=>!w.isGone(p));
          const on=p=>G.items.some(v=>v===p),hold=p=>{const f=[];G.items.forEach((v,k)=>{if(v===p&&G.yt[k])f.push('f')});G.box.forEach(b=>{if(b[0]===p&&b[2])f.push('b')});return f};
          return[paid,G.cards.grape,gr.s,gr.l.length===real.length,new Set(gr.l).size===gr.l.length,gr.l.every(p=>hold(p).length===1),gr.l.every(p=>!on(p)||hold(p)[0]==='f'),gr.w.length]})()""")
        c(r == [60, 1, 1, True, True, True, True, 0], f"bought, it guesses as many lines as the coming season has, all different, and puts a yellow ticket on one pile of each: a floor pile when there is one, else a box pile {r}")
        # the ticket sits on things and spreads by adding or merging ; the whole
        # line in your hands, spreading only by merging or adding
        r = await g("""(()=>{const w=__wh,G=w.G,a=w.seaAt(),p=w.knownProds().find(x=>!w.inSeason(x)&&!w.isGone(x)),keep=G.grape,kb=G.box.map(b=>b.slice(0,2)),o=[],cl=k=>{G.items[k]=-1;G.cnt[k]=0;G.yt[k]=0;G.bcn[k]=0;G.hold[k]=0};G.grape={s:a.next,l:[p],w:[]};G.yt.fill(0);G.yh={};G.hand=[];
          for(const k of [40,41,42,43,44,45,46,47,48])cl(k);G.items[40]=p;G.cnt[40]=2;G.yt[40]=1;G.items[42]=p;G.cnt[42]=1;
          o.push([w.ytAt(40),w.ytAt(42),w.tagOf(p,true),w.tagOf(p)]);
          w.pickAt(40);o.push([w.ytHand(p),w.ytAt(40)]);w.putAt(44);o.push([w.ytAt(44),G.hand.length]);
          w.pickAt(42);o.push(w.ytHand(p));w.putAt(42);o.push(w.ytAt(42));w.pickAt(44);w.addAt(42);o.push([w.ytAt(42),G.cnt[42]]);
          G.items[46]=p;G.cnt[46]=1;w.pileInto(42,46);o.push(w.ytAt(46));G.items[48]=p;G.cnt[48]=1;w.pileInto(48,40);o.push(w.ytAt(40));
          G.box=[[p,1],[p,1,1]];w.sortDock();o.push([G.box[0][1],w.ytBox(G.box[0])]);G.box=[];w.toBox([p,p,p],{[p]:1});o.push(G.box.every(b=>w.ytBox(b)));
          G.hand=[];w.takeBox(0);o.push(w.ytHand(p));G.hand=[];cl(41);w.putNear(41,p,2,0,null,false,true);o.push(w.ytAt(41));
          const q=w.knownProds().find(x=>x!==p&&!G.items.includes(x)&&!w.isGone(x));G.box=[];G.grape={s:a.next,l:[q],w:[q]};w.grapeWait();const wt=G.grape.w.length;G.items[43]=q;G.cnt[43]=1;w.grapeWait();o.push([wt,w.ytAt(43),G.grape.w.length]);
          for(const k of [40,41,42,43,44,45,46,47,48])cl(k);G.grape=keep;G.hand=[];G.box=kb;return o})()""")
        c(r == [[True, False, 'y', ''], [True, True], [True, 0], False, False, [True, 2], True, True, [2, True], True, True, True, [1, True, 0]],
          f"the yellow ticket rides with things: taken into your hands, put down, added to or merged with a pile it spreads to that pile; not to a pile only taken from or put beside; box piles merge it, the box and a robot's put-downs keep it; a line not on the floor or in the box waits for its first pile {r}")
        # the Head start
        r = await g("""(()=>{const w=__wh,G=w.G,ids=w.STORE.filter(w.stoShown).map(e=>e.id);G.pxm=1;const pr=w.stoPrice('head'),R=G.rounds,sp=G.sea.spec[1].filter(p=>!w.isGone(p)),o=[];
          for(const [r,l] of [[15,1],[16,1],[15,0]]){G.rounds=r;G.cards.head=l;G.ord={};w.seaExtra([]);o.push(Object.keys(G.ord).length===0?0:sp.every(p=>G.ord[p]===1)&&Object.keys(G.ord).length===sp.length?1:-1)}
          const at12=l=>{G.rounds=12;G.cards.head=l;G.ord={};w.seaExtra([]);return JSON.stringify(G.ord)};o.push(at12(1)===at12(0)?0:-1);
          G.cards.head=0;G.rounds=R;G.ord={};return[ids.indexOf('head')===ids.indexOf('grape')+1,pr,w.CARD.head.max,o]})()""")
        c(r == [True, 60, 1, [1, 0, 0, 0]], f"the Head start in the store after the Grapevine, 60★, one level: the prep day's first delivery brings a crate of each of the coming season's lines, and no other delivery {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,acc=l=>{G.cards.grape=l;const real=new Set(G.sea.spec[1]),st=w.stockCounts(),ds=w.dispState().lines;let ok=0,n=0,bad=0;
          for(let i=0;i<300;i++){w.grapeDraw();for(const p of G.grape.l){n++;if(real.has(p))ok++;else if(w.isGone(p)||w.seaFits(1,p)||ds.has(p)||!(st[p]>0))bad++}}return[+(ok/n).toFixed(2),bad]};
          const a=acc(1),b=acc(5);G.cards.grape=1;w.grapeDraw();return[a,b]})()""")
        c(0.58 <= r[0][0] <= 0.72 and 0.85 <= r[1][0] <= 0.95 and r[0][1] == 0 and r[1][1] == 0, f"a yellow ticket is right 65% of the time at level 1, 90% at level 5; a wrong one is a line you have, not the coming season's, not in season, not discontinued {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,a=G.grape.s;G.rounds=18;G.seaK='true:0';w.seaTurn();const b=G.grape.s,real=G.sea.spec[2];const ok=G.grape.l.length===real.filter(p=>!w.isGone(p)).length;
          G.rounds=15;const prep=w.grapeOn(G.grape.l[0]);G.rounds=27;const stale=w.grapeOn(G.grape.l[0]);G.rounds=9;G.seaK='false:0';w.grapeDraw();G.box=[];return[a,b,ok,prep,stale]})()""")
        c(r == [1, 2, True, False, False], f"as the next season opens the tickets move on to the one after; they show only while their season is the one coming {r}")
        # ---- a prep day: the tables dress for the next season; a pile left on one gets the red ticket
        r = await g("""(()=>{const w=__wh,G=w.G;G.phase='stock';G.phaseT=Infinity;G.box=[];G.rounds=14;G.seaK='false:0';const v=V;G.items[20]=v;G.cnt[20]=3;G.rounds=15;w.seaTurn();const lk=w.tblLock(20);
          return[w.seaFor(),wantOf(1,G.tbl[20]),wantOf(1,G.tbl[22]),w.tblWrong(20)===!w.tblOk(20,v),w.inSeason(v),lk]})()""")
        c(r == [1, True, True, True, False, -1], f"a prep day dresses the tables for the next season, their lines let go; a pile a table no longer takes is wrong (red ticket), and nothing is in season {r}")
        await pg.wait_for_timeout(400)
        r = await g("""(()=>{const w=__wh,G=w.G;const e=document.querySelector('#sea');const sq=[...e.querySelectorAll('i')].map(i=>getComputedStyle(i).backgroundColor);
          return[e.classList.contains('prep'),icText(e).startsWith('Prep day'),sq]})()""")
        nxt = await g("__wh.G.sea.pal[1].map(b=>__wh.COLS[b])")
        c(r[:2] == [True, True], f"on a prep day the bar is dimmed, says Prep day and shows the season coming {r} {nxt}")
        # ---- Dig: a table moves with its line, frees a side when empty, its pile always in reach; never onto the rack
        r = await g("""(()=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);G.tbl.fill(-1);G.tblL.fill(-1);w.tblLockSync();const v=thingTbl(16);G.items[16]=v;G.cnt[16]=2;
          w.digShove(16,[1,0]);const moved=[w.tblLock(17)===v,G.items[17]===v,G.tbl[16]];w.digShove(17,[0,1]);w.digShove(24,[0,1]);w.digShove(31,[0,1]);w.digShove(38,[0,1]);
          return[moved,w.tblAt(38),w.tblAt(45)]})()""")
        c(r == [[True, True, -1], True, False], f"a table and its pile shove along with their line; never onto the clearance rack {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.tbl.fill(-1);G.tblL.fill(-1);w.tblLockSync();const v=thingTbl(16),o=kp.find(p=>!w.tblOk(16,p));
          for(let q=0;q<42;q++)if(q!==16){G.items[q]=o;G.cnt[q]=1}const e=w.reach(15);G.items[16]=v;G.cnt[16]=1;const f=[w.reach(16),w.reach(15)];
          G.items[15]=v;G.cnt[15]=1;G.cnt[16]=1;const lr=w.digShove(15,[1,0]);G.items.fill(-1);G.cnt.fill(0);return[e,f,w.tblLock(16)===v]})()""")
        c(r == [True, [True, False], True], f"an empty table is a free side; a filled one's pile is always in reach {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.hand=[];w.floorHold(2,2);const up=[G.tbl[16],G.hand[0]===w.TBL_T];w.floorHold(2,2);return[up,w.tblAt(16)]})()""")
        c(r == [[-1, True], True], f"an empty table comes back up as its tile with a long press, and goes down again asking afresh {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.hand=[];G.tblUp=[];const ks=w.tblSpots().filter(k=>G.tbl[k]!==w.TBL_NEW&&G.items[k]===-1);if(!ks.length)return 'none';const k=ks[0],was=G.tbl[k],wasL=w.tblLock(k);
          w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));const up=[G.tbl[k],G.hand[0]===w.TBL_T];w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));const back=G.tbl[k]===was&&w.tblLock(k)===wasL&&wasL>=0;
          w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));const s=G.seaK;G.seaK='moved';w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));const fresh=[G.tbl[k]!==w.TBL_NEW,G.tbl[k]>=0];G.seaK=s;
          G.tbl[k]=w.TBL_NEW;w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));w.floorHold(w.kx(k)-w.VIEWF,w.ky(k));const nw=G.tbl[k]===w.TBL_NEW;G.tbl[k]=was;return[up,back,fresh,nw]})()""")
        c(r == [[-1, True], True, [True, True], False], f"a table lifted and set down again takes what it took, set to its line; after the calendar turns it picks afresh; one lifted before it asked takes at once too {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.hireBot();const v=thingTbl(16);G.items[16]=v;G.cnt[16]=1;const a=w.bcnToggle(16);const b=G.bcn[16];w.bcnToggle(16);G.items[16]=-1;G.cnt[16]=0;return[a,b]})()""")
        c(r == [True, 1], f"a pile on a table can be a beacon too {r}")
        # ---- the robots
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.tbl.fill(-1);G.bcn.fill(0);G.phase='stock';G.phaseT=Infinity;
          w.takeCard('clunk');G.cards.clunk=5;G.bot.carry=[];G.bot.on=true;w.B.mode='idle';G.bot.x=6.5;G.bot.y=0.5;G.tblL.fill(-1);w.tblLockSync();const v=thingTbl(31),o=kp.find(p=>p!==v);fitTbl(33);
          const u=w.seaPool(0).find(p=>p!==v&&!w.isGone(p));G.items[2]=v;G.cnt[2]=1;G.box=[[v,3],[o,3],[u,3]];for(let i=0;i<900;i++)w.tick(1,1/30);
          let wrong=0;for(const k of w.tblSpots())if(w.tblWrong(k))wrong++;const r=[G.items[31]===v,G.cnt[31]>=1,w.boxCount(),wrong,G.items[33],w.tblLock(33)];G.tbl[33]=-1;w.tblLockScan();return r})()""")
        c(r == [True, True, 0, 0, -1, -1], f"Clunk takes a delivered thing to the empty table set to it first, never puts anything else on a table, and never sets a table's line {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.bot.on=false;G.items.fill(-1);G.cnt.fill(0);G.tbl.fill(-1);G.tblL.fill(-1);w.tblLockSync();G.box=[];const v=thingTbl(31);
          G.items[31]=v;G.cnt[31]=1;G.items[10]=v;G.cnt[10]=1;w.B.mode='idle';G.bot.on=true;for(let i=0;i<600;i++)w.tick(1,1/30);G.bot.on=false;return[G.items[31]===v,G.cnt[31]]})()""")
        c(r[0], f"Clunk never carries a filled table's pile off as a stray {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items.fill(-1);G.cnt.fill(0);G.tbl.fill(-1);G.tblL.fill(-1);w.tblLockSync();G.box=[];w.takeCard('clink');G.cards.clink=1;if(!G.bot3)w.hireClink();G.bot3.on=true;G.bot3.carry=[];
          const v=thingTbl(17),u=thingTbl(20),o=kp.find(p=>p!==v&&p!==u);G.items[3]=v;G.cnt[3]=2;G.items[20]=o;G.cnt[20]=2;
          for(let i=0;i<900;i++)w.tick(1,1/30);const one=[G.items[17],G.items[20]===o];G.cards.clink=2;w.B3.mode='idle';w.B3.idle=null;for(let i=0;i<1800;i++)w.tick(1,1/30);
          return[one[0]===-1,one[1],G.items[17]===v,G.items[20]!==o,G.items.some((x,k)=>x===o)]})()""")
        c(r == [True, True, True, True, True], f"Clink from level 2 refills an empty table with its line from a pile on the floor and takes a pile a table doesn't take off it; level 1 leaves tables be {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.bot3.on=false;const ms=w.clinkMoves(G.bot3,{big:true}).flat();return ms.some(m=>m.k===17||(m.j===17&&m.v!==w.tblLock(17))||(m.j===20&&m.v!==w.tblLock(20)))})()""")
        c(r is False, f"Clink never moves a filled table's pile and never puts another thing on a table {r}")
        # ---- the wider floor: tables keep their line; 4 more a bay
        r = await g("""(()=>{const w=__wh,G=w.G;const v=w.tblLock(17);for(let i=0;i<7;i++)w.growFloor();const k=w.tblSpots();return[k.length,w.tblLock(k[0])===v||w.tblLock(k[1])===v,w.tblMax()]})()""")
        c(r == [2, True, 16], f"columns bought keep each table and its line; a second bay allows 16 tables {r}")
        # ---- How to play, saved
        await g("(()=>{const w=__wh;w.closeOv();w.G.rounds=10;w.save()})()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        r = await g("""(()=>{const w=__wh,G=w.G;return[G.v,w.tblSpots().length,!!G.sea,G.sea.pal.length,w.seaOn()]})()""")
        c(r == [57, 2, True, 4, True], f"saved: save version 57, the tables, the seasons {r}")
        r = await g("""(()=>{const w=__wh;document.querySelector('#menuB').click();document.querySelector('#mH').click();const t=icText(document.querySelector('#ovc'));w.closeOv();return[t.includes('Seasons'),t.includes('purple ticket'),t.includes('red ticket')&&t.includes('Display tables'),t.includes('Grapevine')&&t.includes('yellow ticket'),t.includes('half as much again once')]})()""")
        c(r == [True, True, True, True, False], f"How to play has a Seasons line once they're on, the purple last-ones ticket, and a Grapevine line {r}")
        # ---- no errors, and a look
        c(not errs, f"no page errors {errs}")
        await b.close()
    c.done()
run(main)
