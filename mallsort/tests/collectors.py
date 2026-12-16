# The museum and Promotions (rules/museum.js, rules/powerups.js). The museum: the
# store's Museum section, any time you hold last ones, offers on each in a hidden market (worth ×1 a thing's price as
# its line goes, +1 a day, a third a rush, top ×20; the offer swings within half either way, a spike up to double, a
# step each rush; shown as stars and +++ … −−−); a tap sells every last one of the line; 🛒 wears a purple ticket on a
# +++ offer; a card the first day off you hold last ones. Every other quiet level in the seasons brings a Promotion: the
# tables' stars double for the next 3 openings they pay at.
from lib import *

# a shop at day 4's day off with lines on the floor, seasons on, the card closed and the store shut
SEASON = """(()=>{const w=__wh,G=w.G;G.rounds=9;G.phase='sum';for(let i=0;i<8;i++)w.revealBatch();const kp=w.knownProds();kp.slice(0,10).forEach((p,i)=>{G.items[i*2]=p;G.cnt[i*2]=2});
  w.afterSummary();w.closeOv();w.storeSlide(0);G.phase='stock';G.phaseT=Infinity;return w.seaOn()})()"""

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        c(await g(SEASON), "seasons on")
        # ---- a line discontinued: its worth by age, in rushes
        r = await g("""(()=>{const w=__wh,G=w.G;G.rounds=12;const p=w.discontinue();const v=[12,13,14,15,18,69,90].map(r=>+w.musValue(p,r).toFixed(2));const c0=G.cm[p];
          G.rounds=6;const q=w.knownProds().find(x=>!w.isGone(x));G.gone.push(q);w.colNew(q);G.rounds=15;const late=w.knownProds().find(x=>!w.isGone(x));G.gone.push(late);w.colNew(late);G.rounds=12;
          return[G.goneAt[p],v,!!c0&&['drift','fall','spike'].includes(c0.pat),c0.r]})()""")
        c(r == [12, [2, 2.67, 3.33, 4, 6, 40, 40], True, 12], f"a last one is worth a thing's price (2★) as its line goes, +1× a day (a third a rush), top ×20 (40★) {r}")
        # ---- the market
        r = await g("""(()=>{const w=__wh,o={lo:9,hi:0,spikeHi:0,pats:{drift:0,fall:0,spike:0},peakAfterLow:true};for(let i=0;i<400;i++){const c={sw:1,n:0,k:0};let prev=1;
          for(let v=0;v<40;v++){w.colStep(c);if(c.n===1||v===0||c.n===c.n)0;if(c.pat==='spike'&&c.sw>1.5){o.spikeHi=Math.max(o.spikeHi,c.sw);if(prev>0.85)o.peakAfterLow=false}else o.hi=Math.max(o.hi,c.sw);
            if(c.n===0)o.pats[c.pat]++;o.lo=Math.min(o.lo,c.sw);prev=c.sw}}
          return[+o.lo.toFixed(2),+o.hi.toFixed(2),+o.spikeHi.toFixed(2),o.pats,o.peakAfterLow]})()""")
        c(r[0] >= 0.5 and r[1] <= 1.5 and 1.6 <= r[2] <= 2.0 and min(r[3].values()) >= 0.25 * sum(r[3].values()) and r[4], f"the hidden market: each line's bid within half either way of its value, a spike up to double; drift, falling and spike patterns at about even odds {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=G.gone[0],c=G.cm[p];G.rounds=15;c.r=15;const o=[];for(const sw of [2,1.5,1.3,1.2,1.05,1,0.95,0.8,0.7,0.5]){c.sw=sw;o.push(w.colSigns(p))}c.sw=1;return[o,w.colBid(p)]})()""")
        c(r == [['+++', '+++', '++', '++', '+', '+', '−', '−−', '−−', '−−−'], 6], f"the signs show where the bid sits: +++ 50% over, ++ 20–50%, + up to 20% (and even), − up to 20% under, −− 20–50%, −−− the floor {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=G.gone[0],c=G.cm[p];c.r=15;G.rounds=15;let n=0;const st=w.colStep;w.musSync();const a=c.r;w.musSync();const b=c.r;G.rounds=18;w.musSync();return[a,b,c.r]})()""")
        c(r == [15, 15, 18], f"the museum's offers move a step each rush (none twice for one) {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=G.gone[0],c=G.cm[p];G.rounds=15;c.r=15;const sw0=c.sw;G.phase='rush';w.newRush();w.RS.served=0;G.hand=[];w.endRush(false);w.closeOv();const after=[G.rounds,c.r];G.rounds=15;c.r=15;G.phase='stock';return after})()""")
        c(r == [16, 16], f"a rush ending moves the museum's offers on {r}")
        # ---- the museum is in the store, any time you hold last ones
        await g("""(()=>{const w=__wh,G=w.G,[a,b2]=G.gone;G.rounds=19;for(const p of G.gone)G.cm[p].r=19;G.phase='stock';G.items.fill(-1);G.cnt.fill(0);G.box=[];G.hand=[];G.items[40]=a;G.cnt[40]=3;G.items[38]=b2;G.cnt[38]=1;w.setPanel('board');w.storeSlide(1)})()""")
        await pg.wait_for_timeout(500)
        r = await g("""(()=>{const w=__wh,G=w.G,ts=[...document.querySelectorAll('#sto .colt')],ls=w.colLines(),hd=[...document.querySelectorAll('#sto .sth')].map(e=>icText(e));
          return[ts.length,ls.length,icText(ts[0]).includes(w.colBid(ls[0])+'★'),!!ts[0].querySelector('.cs'),hd[0].includes('Museum'),!!document.querySelector('#sto .sth .ctag')]})()""")
        c(r == [2, 2, True, True, True, True], f"on an ordinary season day the museum's in the store (its section at the top, each last one with its offer and signs) {r}")
        await pg.screenshot(path=SHOTS + '/museum-store.png')
        r = await g("""(()=>{const w=__wh,G=w.G,[a,b2]=G.gone,o=[];G.cm[a].sw=1;G.cm[b2].sw=1;o.push(w.colBadge());G.cm[b2].sw=1.6;o.push(w.colBadge());G.phase='sum';o.push(w.colBadge());G.phase='stock';G.cm[b2].sw=1;return o})()""")
        c(r == [False, True, False], f"🛒 wears the purple ticket only while an offer is +++ {r}")
        await g("__wh.storeSlide(0)"); await pg.wait_for_timeout(500)
        r = await g("""(()=>{const w=__wh,G=w.G;const o=[];G.rounds=13;o.push(w.colOn());G.phase='rush';o.push(w.colOn());G.rounds=19;G.phase='sum';o.push(w.colOn());G.phase='stock';const keep=[G.items[40],G.items[38]];G.items[40]=-1;G.items[38]=-1;o.push(w.colOn());
          G.items[40]=keep[0];G.items[38]=keep[1];G.cnt[40]=3;G.cnt[38]=1;o.push(w.colOn());G.rounds=15;for(const p of G.gone)G.cm[p].r=15;return o})()""")
        c(r == [True, True, False, False, True], f"the museum's open before seasons and in a rush; not in the summary, nor with no last ones in stock {r}")
        # ---- selling: tap a line in the store: every last one of it you have, on the floor (✕ too), in the box and your hands
        r = await g("""(()=>{const w=__wh,G=w.G,[a,b2]=G.gone,n=w.knownProds().find(x=>!w.isGone(x));G.items[40]=a;G.cnt[40]=3;w.holdSet(40,true);G.box=[[a,2],[n,1]];G.hand=[a,n,a];
          const bid=w.colBid(a),s0=G.stars,l0=G.life,x0=G.xp;G.need=1e9;const have=w.colHave(a);const ok=w.colSell(a);
          return[have,ok,G.items[40],G.box.filter(b=>b[0]===a&&b[1]>0).length,G.hand,G.stars-s0===7*bid,G.life-l0,G.xp-x0===0,n,G.items[38]===b2]})()""")
        c(r[0] == 7 and r[1] and r[2] == -1 and r[3] == 0 and r[4] == [r[8]] and r[5] and r[6] == 0 and r[7] and r[9], f"a tap sells every last one of the line, floor (✕ too), box and hands, at its bid; other lines stay; the stars count toward neither levels nor the earning average {r}")
        r = await g("""(()=>{const w=__wh,n=w.knownProds().find(x=>!w.isGone(x));return[w.colSell(n),w.colSell(w.G.gone[0])]})()""")
        c(r == [False, False], f"nothing to sell (not a last one, or none left): the tile shakes {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,a=G.gone[0];G.phase='rush';w.newRush();G.hand=[a];w.colSell(a);const k=w.RS.k.museum;G.phase='stock';return[k===w.colBid(a)]})()""")
        c(r == [True], f"a sale in a rush shows on the rush summary's Museum row {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,b2=G.gone[1];G.hand=[];G.items[38]=b2;G.cnt[38]=1;const v0=w.musValue(b2);G.rounds=21;const v1=w.musValue(b2);G.rounds=15;for(const p of G.gone)G.cm[p].r=15;return[v1-v0]})()""")
        c(abs(r[0] - 4) < 0.01, f"kept 6 rushes (two days), a last one is worth 2 more of its price {r}")
        # ---- the museum's card: the first day off you hold last ones
        r = await g("""(()=>{const w=__wh,G=w.G;G.musSeen=false;G.rounds=15;G.seaK='false:0';G.phase='sum';w.afterSummary();const t=icText(document.querySelector('#ovc'));
          const tg=document.querySelector('#ovc h2 .ctag').getBoundingClientRect(),h2=document.querySelector('#ovc h2').getBoundingClientRect();window._tag=[Math.round(tg.width),Math.round(tg.height),Math.round(h2.height)];document.querySelector('#colX').click();const sto=w.stoTo;w.storeSlide(0);
          G.rounds=24;G.phase='sum';G.seaK='false:1';w.afterSummary();const again=w.ovOpen()&&!!document.querySelector('#colX');w.closeOv();w.storeSlide(0);G.phase='stock';G.rounds=15;return[t.includes('The museum buys last ones'),sto,again,G.musSeen]})()""")
        c(r == [True, 1, False, True], f"the first day off you hold last ones, a card announces the museum; Continue opens the store; once {r}")
        r = await g("window._tag")
        c(r[0] <= 40 and r[1] <= 26 and r[2] <= 60, f"the card's purple ticket is the size of its title's text {r}")
        # ---- Promotion: a quiet level's gift
        r = await g("""(()=>{const w=__wh,G=w.G;for(const c of w.CARDS)if(w.dealt(c))G.cards[c.id]=c.max;G.box=[];G.need=10;G.xp=0;G.pending=0;G.level=4;
          w.gainXP(12);const pend=G.pending;w.showLevelUp();const t=icText(document.querySelector('#ovc'));document.querySelector('#luS').click();
          const o=[w.cardPool().length,pend,t.includes('Promotion'),G.promo];G.promo=0;return o})()""")
        c(r == [0, 1, True, 3], f"a quiet level (nothing left to deal) in the seasons shows a Promotion card and starts it at once: 3 doubled openings {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.qn=0;G.promo=9;G.pending=0;G.xp=0;w.gainXP(12);const full=G.pending;G.promo=0;const G0=G.rounds;G.rounds=6;G.pending=0;G.xp=0;w.gainXP(12);const pre=G.pending;G.rounds=G0;G.pending=0;G.need=1e9;return[full,pre]})()""")
        c(r == [0, 0], f"with 3 Promotions still to run, or before seasons, a quiet level stays quiet {r}")
        # B2: in the Shop only every other quiet level brings one, none while 3 are still to run (started ones); big levels deal 2
        r = await g("""(()=>{const w=__wh,G=w.G;const one=()=>{G.pending=0;G.xp=0;G.need=12;w.gainXP(12);const p=G.pending;G.pending=0;return p};
          G.box=[];G.qn=0;G.promo=0;G.level=100;const alt=[one(),one(),one(),one(),one(),one(),one(),one()];G.promo=9;G.qn=0;G.level=200;const three=one();G.promo=6;G.qn=0;G.level=300;const two=one();G.promo=0;G.need=1e9;
          let big=true;for(let i=0;i<50;i++)if(w.lvCards(true)!==2)big=false;return[alt,three,two,big]})()""")
        c(r == [[1, 0, 0, 0, 1, 0, 0, 0], 0, 1, True], f"the Shop: a Promotion every other quiet power-up level (power-ups every other level, so every 4th level), none while 3 are still to run; a big level deals 2 cards, not 3 (B2) {r}")
        # a Promotion running: a table set in a season, 3 doubled openings to come
        await g("""(()=>{const w=__wh,G=w.G,v=w.seaPool(0).find(x=>!w.isGone(x));G.rounds=10;G.items.fill(-1);G.cnt.fill(0);G.hand=[w.TBL_T];w.applyAt(20);G.tbl[20]=w.TBL_FIT;G.tblL[20]=-1;w.tblLockSync();
          G.items[20]=v;G.cnt[20]=2;w.tblLockScan();G.promo=3})()""")
        await pg.wait_for_timeout(300)
        r = await g("""(()=>{const w=__wh,G=w.G;const t=document.querySelector('#promoT');const shown=!!t&&!!t.querySelector('svg[data-i="fx-promo"]')&&t.textContent.includes('3');
          G.phase='rush';w.newRush();G.cards.overtime=0;G.cnt[20]=w.capAt(20);const s0=G.stars;w.tblPay();const one=G.stars-s0;G.rounds=15;const s1=G.stars;w.tblPay();const prep=[G.stars-s1,G.promo];G.rounds=10;
          w.tblPay();w.tblPay();const s2=G.stars;w.tblPay();const after=G.stars-s2;G.phase='stock';w.save();return[shown,one,prep,after,G.promo]})()""")
        await pg.wait_for_timeout(300)
        r.append(await g("!document.querySelector('#promoT')"))
        c(r == [True, 10, [0, 2], 5, 0, True], f"while it runs the tool row shows its silhouette and the rushes left; the dressed tables' stars double (5★ → 10★ all dressed); prep days don't use it; after 3 rushes it's back to 5★ {r}")
        # B2: a Promotion's extra and a collector's stars don't fill the level bar (the stars themselves still come)
        r = await g("""(()=>{const w=__wh,G=w.G;G.cards.overtime=0;G.xp=0;G.need=1e9;G.pending=0;G.promo=1;G.phase='rush';w.newRush();G.rounds=10;const s0=G.stars;w.tblPay();const pr=[G.stars-s0,G.xp];
          G.xp=0;G.promo=0;w.tblPay();const plain=G.xp;G.xp=0;const s1=G.stars;w.colEarn(24);const col=[G.stars-s1,G.xp];G.phase='stock';G.promo=0;return[pr,plain,col]})()""")
        c(r == [[10, 5], 5, [24, 0]], f"the Promotion's doubled half and a collector's stars are paid but don't fill the level bar; the tables' own stars do (B2) {r}")
        r = await g("""(()=>{const w=__wh;return[w.CARD.promo.name,w.cardFace('promo').includes('Gift'),w.stoE('promo')]})()""")
        c(r == ['Promotion', True, None], f"the Promotion isn't sold in the store {r}")
        # ---- How to play, saved
        await g("(()=>{const w=__wh;w.closeOv();w.save()})()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        r = await g("""(()=>{const w=__wh,G=w.G;return[G.v,G.gone.length>=2,Object.keys(G.cm).length>=2,Object.keys(G.goneAt).length>=2,G.musSeen]})()""")
        c(r == [57, True, True, True, True], f"saved: save version 57, the lines' markets and ages {r}")
        r = await g("""(()=>{const w=__wh;document.querySelector('#menuB').click();document.querySelector('#mH').click();const t=icText(document.querySelector('#ovc'));w.closeOv();return[t.includes('The museum'),t.includes('Grapevine')]})()""")
        c(r == [True, True], f"How to play has a museum line once you've had last ones {r}")
        c(not errs, f"no page errors {errs}")
        await b.close()
    c.done()
run(main)
