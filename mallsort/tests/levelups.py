# Level-ups: stars fill the bar, a power-up freezes everything and shows the card picked for you, no slots, and what
# the cards do.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        await pg.wait_for_timeout(150)
        c(await pg.locator('#lvbar').count() == 0 and await pg.locator('#score').count() == 0 and not await g("document.querySelector('#bar').textContent.includes('Lv')"), "no level bar, no score, no level shown on the bar")
        KEEP = "JSON.stringify([(({cards,level,xp,need,pending,qn,promo,extra})=>({cards,level,xp,need,pending,qn,promo,extra}))(__wh.G),__wh.G.stars,__wh.G.life,__wh.HS.map(h=>h.open),__wh.G.bot||null,__wh.G.bot3||null,__wh.G.timed])"
        BACK = "(()=>{const k=JSON.parse(window.%s),w=__wh,G=w.G;Object.assign(G,k[0]);G.stars=k[1];G.life=k[2];w.HS.forEach((h,i)=>h.open=k[3][i]);G.bot=k[4];G.bot3=k[5];G.timed=k[6];while(w.ovOpen())w.closeOv()})()"
        # ---- stars fill the bar; a power-up freezes everything
        await g("(()=>{const w=__wh,G=w.G;G.cards={};G.level=0;G.xp=0;G.need=30;G.pending=0;G.phaseT=100})()")
        await g("__wh.gainXP(29);__wh.tick(2)")
        c(await g("__wh.G.level") == 0, "29★ isn't a level yet")
        await g("window.__keep=" + KEEP)
        await g("__wh.gainXP(1);__wh.tick(2)"); await pg.wait_for_timeout(150)
        r = await g("[__wh.G.level,__wh.ovOpen(),document.querySelectorAll('#ovc .lcard').length,document.querySelector('#ovc h2').textContent,Object.values(__wh.G.cards).reduce((a,b)=>a+b,0),__wh.G.pending]")
        f = await g("(()=>{const c=document.querySelector('#ovc .lcard'),t=c.querySelector('.ltile');return[!!document.querySelector('#ovc .lcards'),!!t&&!!t.querySelector('svg,img'),getComputedStyle(t).backgroundColor,getComputedStyle(c).boxShadow.includes('16px'),getComputedStyle(document.querySelector('#ovc .lcards')).backgroundImage.includes('url(')]})()")
        gp = await g("(()=>{document.querySelectorAll('#ovc .lcard').forEach(e=>e.getAnimations().forEach(a=>a.finish()));const f=document.querySelector('#ovc .lcards').getBoundingClientRect(),cs=[...document.querySelectorAll('#ovc .lcard')].map(e=>e.getBoundingClientRect());return [Math.round(cs[0].top-f.top),Math.round(f.bottom-cs[cs.length-1].bottom)]})()")
        c(gp[0] == gp[1] and gp[0] >= 8, f"the cards sit centered on the paper, the same room above and below {gp}")
        c(f[0] and f[1] and f[2] in ('rgb(166, 227, 161)', 'rgb(137, 180, 250)', 'rgb(249, 226, 175)', 'rgb(242, 135, 163)', 'rgb(197, 163, 254)') and f[3] and f[4], f"a power-up floats over the flower paper as a card, its kind's tile in a tile color with its icon {f}")
        c(r[0] == 1 and r[1] and 1 <= r[2] <= 2 and r[3].strip() == 'Power-up!' and r[4] >= r[2] and r[5] == 0, f"30★: level 1 (a Power-up!, no number), the game freezes and shows the card (or two) picked for you, already taken {r}")
        r = await g("(()=>{const w=__wh,n=[0,0,0,0];for(let i=0;i<3000;i++)n[w.lvCards(false)]++;let big=true;for(let i=0;i<50;i++)if(w.lvCards(true)!==2)big=false;return[n,big]})()")
        c(r[0][0] == 0 and 2050 < r[0][1] < 2450 and 550 < r[0][2] < 950 and r[0][3] == 0 and r[1], f"a level deals 1 card, 2 one time in 4; a big level 2 {r}")
        # levels from stars: the need, the carry-over, the pending cards
        r = await g("(()=>{const w=__wh,r=w.G,s=[r.level,r.xp,r.need,r.pending];r.need=10;r.xp=0;r.pending=0;r.level=2;const l0=r.level;w.gainXP(45);const a=[r.level-l0,r.pending,r.xp<r.need,r.xp===r.need-1];w.gainXP(5);const b=[r.level-l0,r.pending];r.pending=0;w.gainXP(1);const d=[r.level-l0,r.pending];[r.level,r.xp,r.need,r.pending]=s;return[a,b,d]})()")
        c(r == [[1, 1, True, True], [1, 1], [2, 0]], f"a payout of four levels' stars gives one level (3, a power-up); the rest waits just short of the next, which comes with the next star after (4, between power-ups: nothing) {r}")
        # power-ups every other level: 1, 3, 5…; the levels between bring nothing and show nothing
        r = await g("(()=>{const w=__wh,r=w.G,s=[r.level,r.xp,r.need,r.pending],o=[];r.level=0;r.xp=0;r.pending=0;for(let i=0;i<8;i++){r.need=10;r.pending=0;w.gainXP(10);o.push(r.pending)}[r.level,r.xp,r.need,r.pending]=s;return[o,[1,2,3,4,5].map(w.powerLv),w.POWER_EVERY]})()")
        c(r == [[1, 0, 1, 0, 1, 0, 1, 0], [True, False, True, False, True], 2], f"a power-up every other level (1, 3, 5, 7), the levels between bring nothing {r}")
        t0 = await g("[__wh.G.ct,__wh.G.phaseT]"); await g("__wh.tick(120)"); t1 = await g("[__wh.G.ct,__wh.G.phaseT]")
        c(t0 == t1, f"while the card shows, the clocks stand still {t0} {t1}")
        c(await g("!document.querySelector('#luR')&&!document.querySelector('#ovc button.lcard')&&!![...document.querySelectorAll('#ovc button')].find(b=>b.textContent==='Continue')"), "no choosing, no reroll: just Continue")
        await pg.click('#luS'); await pg.wait_for_timeout(100)
        for _ in range(3):
            if await g("__wh.ovOpen()"): await pg.click('#luS'); await pg.wait_for_timeout(100)
        c(not await g("__wh.ovOpen()"), "Continue closes it and play goes on")
        # put the shop back as it was before the card (the card was random), at level 1
        await g(BACK % '__keep')
        await g("(()=>{const w=__wh,G=w.G;G.xp=0;G.level=1;G.pending=0;G.ct=600;G.life=10;G.need=w.levelCost()})()")
        c(await g("__wh.G.need") == 25, "early on the next level costs the 25★ minimum")
        # ---- in a rush too: the power-up shows, and the rush's clock waits for it
        await g("window.__keep3=" + KEEP)
        r = await g("""(()=>{const w=__wh,G=w.G;G.items[w.FN-1]=w.knownProds()[0];G.cnt[w.FN-1]=1;w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});G.need=10;G.xp=0;G.pending=0;G.level=2;const l0=G.level;w.gainXP(10);w.tick(1);
          const T0=G.phaseT;w.tick(60);return[G.level-l0,w.ovOpen(),G.phase,G.phaseT===T0,document.querySelectorAll('#ovc .lcard').length>0]})()""")
        c(r == [1, True, 'rush', True, True], f"a level earned in a rush shows its power-up at once, and the rush waits for it {r}")
        for _ in range(3):
            if await g("__wh.ovOpen()"): await pg.click('#luS'); await pg.wait_for_timeout(100)
        await g(BACK % '__keep3')
        await g("(()=>{const w=__wh,G=w.G;w.HS.forEach(h=>h.cust=null);w.endRush(false);while(w.ovOpen())w.closeOv();G.items[w.FN-1]=-1;G.cnt[w.FN-1]=0;G.phase='stock';G.phaseT=1e9})()")
        # ---- every 5th power-up (level 9, 19…) is a big one: two cards on one card, dealt in
        await g("window.__keep2=" + KEEP)
        r = await g("""(()=>{const w=__wh,G=w.G;G.level=8;G.xp=0;G.need=10;G.pending=0;const n0=Object.values(G.cards).reduce((a,b)=>a+b,0);w.gainXP(10);w.tick(1);
          return[w.ovOpen(),document.querySelector('#ovc h2').textContent,document.querySelectorAll('#ovc .lcard').length,Object.values(G.cards).reduce((a,b)=>a+b,0)-n0,document.querySelectorAll('#ovc .lcard.deal').length,document.querySelector('#ovc h2').classList.contains('biglv')]})()""")
        c(r[0] and 'Big power-up!' in r[1] and 'level' not in r[1].lower() and 1 <= r[2] <= 2 and r[3] == 2 and r[4] == r[2] and r[5], f"level 9 (the 5th power-up): a Big power-up!, two cards taken (one dealt twice shows once), dealt in {r}")
        await pg.wait_for_timeout(300)
        c(await g("document.querySelectorAll('#fx .fxstar').length") >= 10, "a big level bursts stars")
        for _ in range(4):
            if await g("__wh.ovOpen()"): await pg.click('#luS'); await pg.wait_for_timeout(100)
        await g(BACK % '__keep2')
        # ---- smart dealing: what's been hurting makes the cards that help likelier
        r = await g("""(()=>{const w=__wh,G=w.G,keep=JSON.stringify(G.press),wt=id=>{const x=w.cardPool().find(x=>x.c.id===id);return x?x.w:0},ws=()=>['shelves','patient','tip'].map(wt);
          G.press={floor:0,hurry:0};const a=ws();G.press={floor:1,hurry:0.5};const b=ws();
          G.press={floor:1,hurry:0};w.pressStep(60);const e=G.press.floor;G.press=JSON.parse(keep);return[a,b,e]})()""")
        a0, b0 = r[0], r[1]
        c(a0[0] > 0 and a0[1] > 0 and b0[0] == 4 * a0[0] and b0[1] == 2.5 * a0[1] and b0[2] == a0[2], f"a full floor: floor cards ×4; half hurried: hurry cards ×2.5; the rest as they were {r}")
        c(abs(r[2] - 0.5) < 0.01, f"pressure eases off over two minutes {r}")
        # ---- the cards
        T = lambda ids: g("(()=>{const w=__wh;for(const id of %s)w.takeCard(id)})()" % ids)
        await g("(()=>{const G=__wh.G;G.need=1e9;G.xp=0;G.pending=0;G.cards={}})()")  # no level-ups (each takes a card) while the cards are tested
        await T("['arms','stacks','patient']")
        r = await g("(()=>{const w=__wh,G=w.G;const k=10;G.items[k]=w.knownProds()[0];const a=w.capAt(k);G.items[k]=-1;return a})()")
        c(r == 5, f"Taller stacks: floor piles hold 5 {r}")
        await pg.wait_for_timeout(120)
        c('/7' in await pg.inner_text('#hand'), "Bigger arms: hold 7")
        r = await g("(()=>{const w=__wh,G=w.G;const pool=w.cardPool().map(x=>x.c.id);return pool.some(id=>['clank','wbig','twin','paint','webshop','splitter','joiner','stripper','turner','cutter','cleardock','blank'].includes(id))})()")
        c(r is False, f"nothing of the workshop's is dealt, and no Clank {r}")
        c(await g("!__wh.CARD.bag"), "no Star bag")
        # no slots: with several kinds of boost held, new boosts and score cards are still dealt
        c(await g("__wh.cardPool().some(x=>(x.c.kind==='score'||x.c.kind==='boost')&&!__wh.lvl(x.c.id))"), "no slot limit: boosts held, new boost and score cards still dealt")
        # score cards, in a rush
        await g("(()=>{const w=__wh,G=w.G;G.items[w.FN-1]=w.knownProds()[0];G.cnt[w.FN-1]=1;w.startRush(false);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999})})()")
        await T("['tip','combo']")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0],got=[];for(let i=0;i<4;i++){w.HS[0].open=true;w.HS[0].cust={order:[{p,n:1,got:0}],t:0,t3:60};const s=G.stars;G.hand=[p];w.serveAt(0);got.push(G.stars-s)}return got})()""")
        c(r[1] - r[0] == 1 and r[2] - r[1] == 1, f"Tip jar +1★ a perfect service, Combo +1★ more each in a row {r}")
        n0 = await g("__wh.openN()"); await T("['orders']")
        r = await g("[__wh.openN(),__wh.HS.filter(h=>h.open).length]")
        c(r == [n0 + 1, n0 + 1], f"More orders: one more customer at the counter {n0} {r}")
        # Bargain hunters at 3: rack things pay full price
        await T("['bargain','bargain','bargain']")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[1];const k=w.RACKK[0];G.items[k]=p;G.cnt[k]=5;w.HS.forEach(h=>h.cust=null);let x=null;for(let i=0;i<200&&!x;i++){const c=w.newCust(1);if(c&&c.order.some(o=>o.clr))x=c}const o=x&&x.order.find(o=>o.clr);return o?[o.n>=3,o.val===o.n*w.priceOf(p)]:null})()""")
        c(r == [True, True], f"Bargain hunters: rack customers take 3–5 at full price {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.HS.forEach(h=>h.cust=null);const s=G.stars;const u=w.chargeDo('flash');return[G.stars-s>0,w.RACKK.every(k=>G.items[k]<0),u!==false]})()""")
        c(r == [True, True, True], f"Flash sale: everything on the rack sells at once {r}")
        # ---- Clunk
        await T("['clunk']")
        c(await g("!!__wh.G.bot"), "Clunk: hired")
        await g("__wh.tick(30)")
        c(await g("__wh.lvl('clunk')") == 1 and await g("__wh.G.phase==='rush'&&__wh.B.mode==='nap'"), "at level 1 he naps in a rush")
        await T("['clunk','clunk','clunk','clunk','clunk']")
        r = await g("""(()=>{const w=__wh,G=w.G,p=w.knownProds()[0];G.need=1e9;G.pending=0;G.box=[];G.items.fill(-1);G.cnt.fill(0);G.items[23]=p;G.cnt[23]=8;G.items[2]=p;G.cnt[2]=1;G.hand=[];
          w.HS.forEach(h=>{h.cust=null;h.cd=999});w.HS[0].open=true;w.HS[0].cust={order:[{p,n:2,got:0}],t:0,t3:600};let most=0;for(let i=0;i<150;i++){w.tick(10);most=Math.max(most,G.bot.carry.length)}return[w.lvl('clunk'),!!w.HS[0].cust,most]})()""")
        c(r[0] == 6 and r[1] and r[2] <= 12, f"Clunk at level 6 carries up to 12, and never serves a customer {r}")
        # ---- what's dealt
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;G.need=30;G.xp=0;G.level=0;G.pending=0;G.cards={};G.phase='stock';G.phaseT=Infinity;
          const pool=w.cardPool().map(x=>x.c.id);return[['haggle','arms','stacks','clunk','clink','lights','rack','floor','clearout','happy'].filter(id=>pool.includes(id)),pool.includes('patient')]})()""")
        c(r == [[], True], f"nothing the store sells is dealt {r}")
        r = await g("(()=>{const w=__wh,G=w.G;w.setTimers(true);const a=w.cardPool().map(x=>x.c.id);w.setTimers(false);return['patient','shifts'].filter(id=>a.includes(id))})()")
        c(r == [], f"with Timers off the clock cards aren't dealt {r}")
        r = await g("(()=>{const w=__wh,G=w.G;const s=[G.ct,G.life,JSON.stringify(G.cards)];G.ct=600;G.life=1200;G.cards={};const a=w.levelCost();G.ct=s[0];G.life=s[1];G.cards=JSON.parse(s[2]);return a})()")
        c(r == 600, f"a level costs about 300 s of what you've been earning, its time the ⏱ clock (2★/s → 600★) {r}")
        # ---- five cards of three levels each
        r = await g("""(()=>{const w=__wh,ids=['earlybird','gift','lunch','putaway','oil'];return ids.map(i=>w.CARD[i]&&[w.CARD[i].max,w.CARD[i].lv(1)])})()""")
        c(all(x and x[0] == 3 for x in r), f"three levels each: Early bird, Gift wrap, Lunch crowd, Long put-away, Robot oil {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,r=w.G,s=JSON.stringify(r.cards),N=[r.need,r.xp,r.level,r.pending];r.cards={};const c0=w.levelCost();
          w.CARDS.forEach(c=>{if(w.dealt(c))r.cards[c.id]=c.max});const c1=w.levelCost(),pool=w.cardPool().length;
          r.need=5;r.xp=0;r.pending=0;const l0=r.level;w.gainXP(5);const q=[r.level-l0,r.pending,w.ovOpen()];r.cards=JSON.parse(s);[r.need,r.xp,r.level,r.pending]=N;return[c0,c1,pool,q]})()""")
        c(abs(r[1] / max(1, r[0]) - 2) < 0.15 or r[0] == r[1] == 25, f"a level costs up to twice as much once the deck is all dealt {r[:2]}")
        c(r[2] == 0 and r[3] == [1, 0, False], f"all dealt: a level just counts up, quietly (no card, nothing paused) {r[2:]}")
        r = await g("""(()=>{const w=__wh,G=w.G,r=w.G,o=JSON.stringify(r.cards);r.cards={};const a=w.putLen(20);r.cards.putaway=2;const b=w.putLen(20);r.cards=JSON.parse(o);return b-a})()""")
        c(r == 20, f"Long put-away 2: +20 s {r}")
        # ---- a power-up waits for a calm moment, its Continue takes no tap for half a second, and one card dealt
        # twice shows once
        r = await g("""(()=>{const w=__wh,G=w.G;while(w.ovOpen())w.closeOv();G.need=30;G.xp=0;G.pending=0;G.phase='stock';G.phaseT=Infinity;
          const c=document.querySelector('#c'),ev=t=>c.dispatchEvent(new PointerEvent(t,{bubbles:true,pointerId:7}));
          ev('pointerdown');w.earn('sales',30);w.tick(60);const down=w.ovOpen();
          ev('pointerup');w.tick(30);const soon=w.ovOpen();w.tick(20);const calm=w.ovOpen();
          const wait=!!document.querySelector('#luS.wait');return [down,soon,calm,wait,w.cardFace('arms',false,2).includes('2 levels')]})()""")
        c(r == [False, False, True, True, True], f"a power-up waits while a finger is on the play screen and for 0.7 s after; its Continue takes no tap at first; one card dealt twice reads '2 levels' {r}")
        await pg.wait_for_timeout(650)
        r = await g("!document.querySelector('#luS.wait')")
        c(r, f"half a second later Continue takes a tap {r}")
        await g("(()=>{while(__wh.ovOpen())__wh.closeOv()})()")
        c(not errs, f"no page errors {errs[:2]}")
        # every card's face shows its icon as a picture, never as markup
        r = await g("""(()=>{const w=__wh,d=document.createElement('div'),bad=[];for(const c of w.CARDS){d.innerHTML=w.cardFace(c.id);const t=d.textContent;if(/viewBox|aria-hidden|<|\\/>/.test(t))bad.push(c.id)}return bad})()""")
        c(r == [], f"every card's face, group cards too, shows its icon, never markup {r}")
        await b.close(); c.done()
run(main)
