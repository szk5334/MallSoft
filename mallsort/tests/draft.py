# The draft and the leaving picks: wherever new lines are due, a New lines card deals 4 lines never had
# (a picture waiting among them) and you pick 2; near the line cap, a Lines leaving card shows the least popular older
# lines, 2 more than must go, and you pick which; a line never sold to the museum carries its mark there (a record kept on
# the phone across shops). A card up when the game is left comes back as it was. (The other suites let the game pick.)
from lib import *

SCENE = """(()=>{const w=__wh,G=w.G;w.draftAuto=false;w.albRec={};G.gone=[];G.xl=[];G.bord=[];G.batch=2;w.syncBord();G.level=0;G.dOff=[];
  G.dft=null;G.lvo=null;G.oo=null;G.newLines=[];G.tblL.fill(-1);G.grape=null;G.need=1e9;G.box=[];return w.liveLines().length})()"""
# fill the shop's live lines to n (drafted lines, the game's pick), nothing waiting
FILL = """(n=>{const w=__wh,G=w.G;while(w.liveLines().length<n){const d=w.draftDeal();w.draftTake(d.slice(0,Math.min(2,n-w.liveLines().length)))}G.newLines=[];G.dft=null;return w.liveLines().length})"""
OPEN = "(()=>{const w=__wh,G=w.G;G.phase='down';G.phaseT=Infinity;w.openOrder();return w.ovOpen()})()"
CARD = "(()=>{const o=document.querySelector('#ovc');return{h:o.querySelector('h2')?.textContent,n:o.querySelectorAll('.dpk').length,on:[...o.querySelectorAll('.dpk.on')].map(b=>+b.dataset.p),ps:[...o.querySelectorAll('.dpk')].map(b=>+b.dataset.p),mus:[...o.querySelectorAll('.dpk')].filter(b=>b.querySelector('.dmus')).map(b=>+b.dataset.p),leg:!!o.querySelector('.dleg'),btn:o.querySelector('.row .big')?.textContent,dis:o.querySelector('.row .big')?.disabled}})()"

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK); n0 = await g(SCENE)
        # ---- the draft: a due delivery deals 4 lines never had, with unlocked pictures; you pick 2
        await g("(()=>{const G=__wh.G;G.rounds=4;G.dn=4})()")
        r = await g(OPEN); k = await g(CARD)
        d = await g("""(()=>{const w=__wh,G=w.G,kn=new Set(w.knownProds());return[G.dft.length,new Set(G.dft).size,G.dft.every(p=>!kn.has(p)&&!w.isGone(p)&&w.picOpen(w.dec(p).g)),G.phase]})()""")
        c(r and k['h'] == 'New lines' and k['n'] == 4 and k['dis'] and k['btn'] == 'Take these 2' and d == [4, 4, True, 'down'], f"a due delivery: the New lines card deals 4 different lines never had, with unlocked pictures; the button waits {k} {d}")
        c(k['mus'] == [] and not k['leg'], f"the draft's cards carry no museum mark {k}")
        ps = k['ps']
        await pg.click(f'#ovc .dpk[data-p="{ps[0]}"]'); k1 = await g(CARD)
        await pg.click(f'#ovc .dpk[data-p="{ps[1]}"]'); k2 = await g(CARD)
        await pg.click(f'#ovc .dpk[data-p="{ps[2]}"]'); k3 = await g(CARD)
        await pg.click(f'#ovc .dpk[data-p="{ps[0]}"]'); k4 = await g(CARD)
        await pg.click(f'#ovc .dpk[data-p="{ps[3]}"]'); k5 = await g(CARD)
        c(k1['dis'] and not k2['dis'] and sorted(k3['on']) == sorted(ps[:2]) and k4['dis'] and k4['on'] == [ps[1]] and not k5['dis'] and sorted(k5['on']) == sorted([ps[1], ps[3]]),
          f"a tap picks a card (pressed in), again lets it go; a third with two picked doesn't take; the button lights at exactly 2 {[k1['on'], k2['dis'], k3['on'], k4['on'], k5['on']]}")
        await pg.click('#dftX')
        r = await g(f"""(()=>{{const w=__wh,G=w.G,kn=w.knownProds(),t=[{ps[1]},{ps[3]}],s=[{ps[0]},{ps[2]}];return[w.ovOpen(),G.phase,[...G.newLines].sort().join(),t.sort().join(),t.every(p=>kn.includes(p)),s.some(p=>kn.includes(p)),G.dft,t.every(p=>(G.sup[p]||0)>=1),w.liveLines().length]}})()""")
        c(r[0] is False and r[1] == 'stock' and r[2] == r[3] and r[4] and not r[5] and r[6] is None and r[7] and r[8] == n0 + 2,
          f"Take these 2: the two picked are new lines on this delivery (the supplier has them), the two passed on aren't, and the delivery lands {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,kn=new Set(w.knownProds());let back=0;for(let i=0;i<30;i++){if(w.draftDeal().some(p=>!kn.has(p)))back++}G.dOff=[];return back})()""")
        c(r == 30, f"lines passed on go back: every later deal is still only lines never had {r}")
        # ---- not due: no card
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=4;G.dn=7;const l=w.liveLines().length,o=(G.phase='down',w.openOrder(),w.ovOpen());return[o,G.newLines.length,w.liveLines().length-l,G.phase]})()""")
        c(r == [False, 0, 0, 'stock'], f"a delivery with no new lines due: no card, it lands {r}")
        # ---- a picture waiting is always dealt, and calls a draft (below the cap) until it has been dealt once
        r = await g("""(()=>{const w=__wh,G=w.G;G.level=4;G.dOff=[];const wait=new Set(w.picsWaiting());let all=0;
          for(let i=0;i<8;i++){const d=w.draftDeal();if(d.some(p=>wait.has(w.dec(p).g)))all++}
          const left=w.picsWaiting().length,still=w.picsWaiting(true).length;G.dOff=[];const before=w.picsWaiting().length;
          G.rounds=4;G.dn=7;G.phase='down';w.openOrder();const card=w.ovOpen(),has=G.dft&&G.dft.some(p=>wait.has(w.dec(p).g));w.closeOv();G.dft=null;
          G.dOff=[...wait];G.phase='down';w.openOrder();const none=!w.ovOpen();G.dOff=[];G.level=0;return[wait.size,all,left,still,before,card,has,none]})()""")
        c(r[0] == 8 and r[1] == 8 and r[2] == 0 and r[3] == 8 and r[4] == 8 and r[5] and r[6] and r[7],
          f"level 4's 8 new pictures: each deal holds one waiting; a waiting picture calls a draft on any delivery until each has been dealt once {r}")
        # ---- a card up when the game is left comes back as it was
        await g("(()=>{const w=__wh,G=w.G;G.dft=null;G.rounds=4;G.dn=4})()")
        await g(OPEN); before = await g("__wh.G.dft.slice()")
        await g("__wh.save()"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        await g("(()=>{const w=__wh;w.draftAuto=false;w.closeOv();w.storeSlide(0)})()"); await pg.wait_for_timeout(300)
        await pg.click('#act'); k = await g(CARD)
        c(k['h'] == 'New lines' and sorted(k['ps']) == sorted(before), f"reloaded with the New lines card up: Next delivery deals the same 4 {k['ps']} {before}")
        await pg.click('#ovc .dpk >> nth=0'); await pg.click('#ovc .dpk >> nth=1'); await pg.click('#dftX')
        # ---- leaving near the cap: the 4 least popular older lines (never a table's line or a Grapevine pick); pick 2
        await g(BLANK); await g(SCENE)
        r = await g(FILL + "(20)")
        prot = await g("""(()=>{const w=__wh,G=w.G,live=w.liveLines(),wt=p=>w.weightOf(p),old=live.slice(0,10).sort((a,b)=>wt(a)-wt(b));
          G.tblL=new Array(w.N).fill(-1);G.tblL[3]=old[0];G.grape={s:0,l:[old[1]],w:[]};G.rounds=9;G.dn=12;return[old[0],old[1]]})()""")
        r2 = await g(OPEN); k = await g(CARD)
        await pg.click('#ovc .dpk >> nth=0'); await pg.click('#ovc .dpk >> nth=1'); await pg.click('#dftX'); await pg.wait_for_timeout(50)
        k = await g(CARD)
        pl = await g("""(()=>{const w=__wh,G=w.G,fresh=new Set(G.newLines),keep=new Set([...fresh,...(G.tblL||[]).filter(l=>l>=0),...(G.grape?G.grape.l:[])]),
          pool=w.liveLines().filter(p=>!keep.has(p)),h=Math.ceil(pool.length/2),wt=p=>w.weightOf(p),by=(a,b)=>wt(a)-wt(b);
          return{lvo:G.lvo,want:pool.slice(0,h).sort(by).concat(pool.slice(h).sort(by)).slice(0,4),fresh:[...fresh],live:w.liveLines().length,cap:w.lineCap(),phase:G.phase,oo:!!G.oo}})()""")
        c(r == 20 and k['h'] == 'Lines leaving' and k['n'] == 4 and k['btn'] == 'Discontinue these 2' and k['dis'] and pl['lvo']['n'] == 2 and k['ps'] == pl['want'] and pl['live'] == 22 and pl['phase'] == 'down' and pl['oo'],
          f"at the cap, a draft's 2 new lines: the Lines leaving card shows the 4 least popular older lines (least first), pick 2 {k} {pl}")
        c(not any(x in k['ps'] for x in prot + pl['fresh']), f"never a table's line, a Grapevine pick or a line just in {prot} {k['ps']}")
        c(sorted(k['mus']) == sorted(k['ps']) and k['leg'], f"every line there is new to the museum (an empty record): each carries the mark, with its key {k['mus']}")
        await pg.click('#ovc .dpk >> nth=1'); await pg.click('#ovc .dpk >> nth=3'); await pg.click('#lvoX')
        r = await g(f"""(()=>{{const w=__wh,G=w.G,ps={k['ps']};return[ps.map(w.isGone),w.liveLines().length,w.lineCap(),G.phase,G.oo,G.lvo,w.ovOpen(),ps.filter(w.isGone).every(p=>w.GONE_NEW.includes(p)||!w.GONE_NEW.length)]}})()""")
        c(r[0] == [False, True, False, True] and r[1] == r[2] == 20 and r[3] == 'stock' and r[4] is None and r[5] is None and r[6] is False,
          f"the two picked are discontinued (purple tickets), the others stay; back at the cap, the delivery lands {r}")
        # ---- the museum mark goes by the record: a line sold to the museum isn't new
        await g(BLANK); await g(SCENE); await g(FILL + "(19)")
        await g("(()=>{const G=__wh.G;G.rounds=9;G.dn=12})()"); await g(OPEN)
        await pg.click('#ovc .dpk >> nth=0'); await pg.click('#ovc .dpk >> nth=1'); await pg.click('#dftX')
        lv = await g("(()=>{const w=__wh,G=w.G,c=G.lvo.c.slice();w.closeOv();w.albRec={s:{[w.musKey(c[0])]:{sh:[1],q:1}}};w.openOrder();return c})()")
        k = await g(CARD)
        c(k['h'] == 'Lines leaving' and k['n'] == 3 and k['btn'] == 'Discontinue it' and k['ps'] == lv and lv[0] not in k['mus'] and sorted(k['mus']) == sorted(lv[1:]),
          f"one over the cap: 1 of 3 (Discontinue it); a line already sold to the museum (by its color and picture) has no mark {k}")
        await pg.click('#ovc .dpk >> nth=2'); await pg.click('#lvoX')
        # ---- 4 must go (a season's two on draft day): 4 of 6
        await g(FILL + "(24)")
        r = await g("""(()=>{const w=__wh,G=w.G;G.newLines=w.liveLines().slice(-4);const pl=w.leavePlan();G.newLines=[];return[w.liveLines().length,pl.n,pl.c.length]})()""")
        c(r == [24, 4, 6], f"4 over the cap: pick 4 of 6 {r}")
        # ---- the record (the album's): a sale to the museum notes the color × picture, kept apart from the shop
        r = await g("""(()=>{const w=__wh,G=w.G;w.albRec={};G.phase='stock';const p=w.liveLines()[0];G.items[5]=p;G.cnt[5]=3;w.retire(p);const ok=w.colSell(p);
          const k=w.musKey(p),rec=JSON.parse(localStorage.getItem('stockroom.album')||'{}');
          return[ok,!!w.albRec.s[k],!!(rec.s||{})[k],!w.musNew(p)]})()""")
        c(r == [True, True, True, True], f"selling a line to the museum notes its color and picture on the phone (the album's record) {r}")
        # ---- reloaded with the leaving card up: it comes back, with no second draft
        await g(BLANK); await g(SCENE); await g(FILL + "(20)")
        await g("(()=>{const G=__wh.G;G.rounds=9;G.dn=12})()"); await g(OPEN)
        await pg.click('#ovc .dpk >> nth=0'); await pg.click('#ovc .dpk >> nth=1'); await pg.click('#dftX')
        before = await g("(()=>{const G=__wh.G;return{c:G.lvo.c,xl:G.xl.length,nl:G.newLines.slice()}})()")
        await g("__wh.save()"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        await g("(()=>{const w=__wh;w.draftAuto=false;w.closeOv();w.storeSlide(0)})()"); await pg.wait_for_timeout(300)
        await pg.click('#act'); k = await g(CARD)
        after = await g("(()=>{const G=__wh.G;return{xl:G.xl.length,nl:G.newLines.slice()}})()")
        c(k['h'] == 'Lines leaving' and k['ps'] == before['c'] and after['xl'] == before['xl'] and after['nl'] == before['nl'], f"reloaded with the Lines leaving card up: Next delivery shows it again, with no second draft {k['ps']} {before} {after}")
        await pg.click('#ovc .dpk >> nth=0'); await pg.click('#ovc .dpk >> nth=1'); await pg.click('#lvoX')
        r = await g("[__wh.G.phase,__wh.liveLines().length,__wh.lineCap()]")
        c(r == ['stock', 20, 20], f"and it lands {r}")
        # ---- the day-off drop below the cap stays the game's
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.gone=[];G.xl=[];G.bord=[];G.batch=4;w.syncBord();G.rounds=6;G.phase='sum';G.lastRS=w.RS;w.afterSummary();return[G.phase,G.gone.length,w.ovOpen()&&document.querySelector('#ovc h2').textContent==='Lines leaving']})()""")
        c(r == ['down', 1, False], f"the day-off drop stays the game's: a line goes with no card {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
