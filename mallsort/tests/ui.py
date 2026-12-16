# The screen's wiring, driven by real clicks and presses: the tool row, the box tray, serving from the orders list, the
# magnifier on the board, Clunk's switch, the day off (upgrades, a shelf rack placed), the menu's switches and starting
# over, the main button, Escape.
from lib import *
CLICK = "(s=>{const e=document.querySelector(s);if(!e)return false;e.click();return true})"
async def hold(pg, sel, ms=520):
    # wait for what's pressed to be on screen and settled (a list re-renders each frame; under load it can lag)
    loc = pg.locator(sel).first; await loc.wait_for(state='visible'); box = None
    for _ in range(20):  # the orders list is redrawn as it changes: measure a row that's in place
        box = await loc.bounding_box()
        if box: break
        await pg.wait_for_timeout(50)
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
    await pg.mouse.move(x, y); await pg.mouse.down(); await pg.wait_for_timeout(ms)
    return x, y
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        clk = lambda s: g(CLICK + f"({s!r})")
        await g(BLANK)
        # the tool row and the box tray
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.toBox([kp[0],kp[0],kp[1]])})()""")
        await clk('#boxB'); await pg.wait_for_timeout(80)
        r = await g("[!document.querySelector('#tray').classList.contains('hidden'),document.querySelectorAll('#tray [data-b]').length]")
        c(r[0] and r[1] >= 2, f"📦 opens the box tray with its piles {r}")
        await clk('#tray [data-b]'); await pg.wait_for_timeout(60)
        r = await g("[__wh.G.hand.length,__wh.G.box.reduce((a,b)=>a+b[1],0)]")
        c(r == [1, 2], f"tapping a pile in the tray takes one {r}")
        # press and hold a pile in the tray takes the whole pile (and the click that follows takes no more)
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.hand=[];G.box=[[kp[2],5]]})()"""); await pg.wait_for_timeout(80)
        await hold(pg, '#tray [data-b]'); await pg.mouse.up(); await pg.wait_for_timeout(120)
        r = await g("[__wh.G.hand.length,__wh.G.box.reduce((a,b)=>a+b[1],0)]")
        c(r == [5, 0], f"press and hold a pile in the tray: the whole pile into your hands {r}")
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.hand=[kp[0],kp[0],kp[0],kp[0]];G.box=[[kp[1],5]]})()"""); await pg.wait_for_timeout(80)
        await hold(pg, '#tray [data-b]'); await pg.mouse.up(); await pg.wait_for_timeout(120)
        r = await g("[__wh.G.hand.length,__wh.G.box.reduce((a,b)=>a+b[1],0)]")
        c(r == [6, 3], f"…as many as your hands hold {r}")
        # tap a thing in your hands: it and the rest of its kind come to the front
        r = await g("""(()=>{const w=__wh,G=w.G,[a,b,d]=w.knownProds();G.hand.splice(0,G.hand.length,a,b,d,b);return new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
          const ims=()=>[...document.querySelectorAll('#hand > img')];ims()[1].click();requestAnimationFrame(()=>requestAnimationFrame(()=>{const i=ims();
          res([G.hand.map(x=>[a,b,d].indexOf(x)),i[0].classList.contains('first'),i.filter(e=>e.classList.contains('lift')).length])}))})))})()""")
        c(r == [[1, 1, 0, 2], True, 2], f"tap a thing in your hands: it and the rest of its kind come to the front, and bob {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,h=G.hand.join();document.querySelectorAll('#hand > img')[0].click();const s=G.hand.join()===h;G.hand.splice(0,G.hand.length);return s})()""")
        c(r, "tapping the front one changes nothing")
        c(await g("!document.querySelector('#trX')&&!document.querySelector('#tray h4 button')"), "no Close on the box")
        await clk('#boxB'); await pg.wait_for_timeout(60)
        c(await g("__wh.panel==='board'&&!document.querySelector('#boardP').classList.contains('hidden')"), "📦 again puts the orders list back")
        await clk('#boxB'); await pg.wait_for_timeout(40); await clk('#boxB'); await pg.wait_for_timeout(40)
        c(await g("__wh.panel==='board'"), "📦 again closes the tray")
        # the tool row holds 📋 and 📦 and what you tap
        c(await g("[...document.querySelectorAll('#tools>button')].map(b=>b.id).join()") == 'callB,boxB', "the tool row: 📋 and 📦, then the things to tap")
        # serving from the orders list by tapping rows
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999});
          for(let k=21;k<25;k++){G.items[k]=kp[4];G.cnt[k]=4}w.HS[0].cust={order:[{p:kp[0],n:2,got:0}],t:0,t3:60,no:1};G.hand=[kp[2],kp[0],kp[1],kp[0]];w.setPanel('board')})()""")
        await pg.wait_for_timeout(120)
        await clk('#boardS .br[data-bh="0"]'); await pg.wait_for_timeout(60)
        r = await g("""[!__wh.HS[0].cust,__wh.G.hand.length]""")
        c(r == [True, 2], f"tapping a counter order hands over what it wants from anywhere in your hands {r}")
        await g("(()=>{const w=__wh,G=w.G;w.startRush(true);w.closeOv();w.HS.forEach(h=>{h.cust=null;h.cd=999})})()")
        await g("""(()=>{const w=__wh;w.G.hand=[];w.HS[0].cust={order:[{p:w.knownProds()[4],n:1,got:0}],t:0,t3:60,no:2};w.setPanel('board')})()"""); await pg.wait_for_timeout(120)
        await pg.wait_for_selector('#boardS .br[data-bh="0"]')
        c(await g("(()=>{const r=document.querySelector('#boardS .br[data-bh=\"0\"]');r.click();return r.classList.contains('shk')&&!!__wh.HS[0].cust})()"), "a row that wants nothing you hold shakes")
        # the magnifier on an order; 📋 only switches to the list
        await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds();G.items[30]=kp[0];G.cnt[30]=4;w.HS[0].cust={order:[{p:kp[0],n:2,got:0}],t:0,t3:60,no:3};w.setPanel('board')})()"""); await pg.wait_for_timeout(120)
        await hold(pg, '#boardS .br[data-bh="0"]')
        await pg.wait_for_function("!document.querySelector('#mag').classList.contains('hidden')&&!!document.querySelector('#mag h3')", timeout=3000)
        r = await g("[!document.querySelector('#mag').classList.contains('hidden'),document.querySelector('#mag h3').textContent]")
        await pg.mouse.up(); await pg.wait_for_timeout(80)
        c(r[0] and 'Order' in r[1], f"press and hold an order: it, up close {r}")
        c(await g("document.querySelector('#mag').classList.contains('hidden')"), "it closes when the finger lifts")
        await hold(pg, '#callB'); r = await g("!document.querySelector('#mag').classList.contains('hidden')"); await pg.mouse.up(); await pg.wait_for_timeout(80)
        c(not r, "press and hold 📋: nothing up close")
        await g("(()=>{const w=__wh,G=w.G;w.HS.forEach(h=>{h.cust=null;h.cd=999;h.open=true})})()")
        # Clunk's switch
        r = await g("""(async()=>{const w=__wh,G=w.G,wait=()=>new Promise(r=>setTimeout(r,60));G.cards.clunk=1;w.hireBot();await wait();const b=document.querySelector('#botB');b.click();await wait();const off=[G.bot.on,b.classList.contains('off')];b.click();await wait();return[off,G.bot.on,b.classList.contains('off')]})()""")
        c(r[0] == [False, True] and r[1] is True and r[2] is False, f"🤖 switches Clunk off and on (dimmed while off) {r}")
        # the main button, and the day off
        r = await g("""(async()=>{const w=__wh,G=w.G,wait=()=>new Promise(r=>setTimeout(r,60));w.HS.forEach(h=>h.cust=null);G.call=null;w.endRush(false);w.closeOv();G.phase='stock';G.phaseT=Infinity;await wait();
          document.querySelector('#act').click();await wait();const ph=G.phase;w.HS.forEach(h=>h.cust=null);w.endRush(false);w.closeOv();G.phase='down';G.phaseT=Infinity;G.stars=200;await wait();
          const sto=!document.querySelector('#stoB').classList.contains('hidden'),act=document.querySelector('#act').textContent;return{ph,sto,act}})()""")
        c(r == {'ph': 'rush', 'sto': True, 'act': 'Next delivery'}, f"Open Shop starts the rush; on a day off the main button is Next delivery, the 🛒 store beside ☰ {r}")
        await clk('#stoB'); await pg.wait_for_timeout(300)
        r = await g("""(()=>{const w=__wh,G=w.G,s=G.stars;G.pxm=1;const a=w.storeBuy('arms'),b=[G.cards.arms,s-G.stars];const s2=G.stars;G.box=[];w.storeBuy('rack');return[a,b,s2-G.stars,G.box.filter(b=>b[0]===w.RACK_T).length]})()""")
        c(r[0] and r[1] == [1, 15] and r[2] == 15 and r[3] == 1, f"the day off: Bigger arms bought in the store, then a shelf rack (straight into the box as a tile) {r}")
        await g("__wh.storeSlide(0)"); await pg.wait_for_timeout(300)
        # a long press with the rack's tile first in your hands applies it
        r = await g("""(()=>{const w=__wh,G=w.G;const inBox=G.box.some(b=>b[0]===w.RACK_T&&b[1]>0);G.hand=[w.RACK_T];w.floorHold(2,2);
          return[inBox,G.shelf[2*w.W+2],G.hand.length,!!document.querySelector('#shelfB')]})()""")
        c(r == [True, 1, 0, False], f"back on the floor the rack is in the box; a long press with it in your hands applies it {r}")
        # the menu's switches
        r = await g("""(async()=>{const wait=()=>new Promise(r=>setTimeout(r,60)),q=s=>document.querySelector(s);q('#menuB').click();await wait();const up=!!q('#mU'),opt=!!q('#mO')&&!q('#vSd');q('#mO').click();await wait();
          const st=()=>[localStorage.getItem('stockroom.vsfx'),q('#vSn').textContent,__wh.SNDV,__wh.SFXG?Math.round(__wh.SFXG.gain.value*100)/100:null];const s0=st();q('#vSd').click();await wait();const s1=st();
          for(let i=0;i<5;i++){q('#vSd').click();await wait()}const s2=st();q('#vSd').click();await wait();const sh=q('#vSd').classList.contains('shk');for(let i=0;i<12;i++){q('#vSu').click();await wait()}const s3=st();q('#vSu').click();await wait();const shu=q('#vSu').classList.contains('shk');
          for(let i=0;i<5;i++){q('#vSd').click();await wait()}
          q('#mP').click();await wait();const pat=[localStorage.getItem('stockroom.pat'),q('#mP').textContent];q('#mP').click();await wait();
          return{s0,s1,s2,s3,sh,shu,pat,back:[localStorage.getItem('stockroom.vsfx'),localStorage.getItem('stockroom.pat')],up,opt,back2:(q('#oX').click(),await wait(),!!q('#mN'))}})()""")
        c(r['s0'][1:] == ['5', 5, 0.6] and r['s1'] == ['4', '4', 4, 0.48] and r['s2'] == ['0', '0', 0, 0] and r['sh'] and r['s3'] == ['10', '10', 10, 1.2] and r['shu'] and r['back'][0] == '5',
          f"☰ → Options: Sound − / + from 0 (off) to 10, 5 to start (a gain of level ÷ 5 × 0.6); past either end the button shakes; remembered {r}")
        c(r['pat'] == ['1', 'Color patterns: on'] and r['back'][1] == '0', f"Color patterns switch, and are remembered {r['pat']}")
        c(not r['up'], "☰ has no Upgrades")
        c(r['opt'] and r['back2'], f"☰ holds ⚙️ Options, not the switches; Back returns to ☰ {r}")
        r = await g("""(async()=>{const w=__wh,wait=()=>new Promise(r=>setTimeout(r,60)),q=s=>document.querySelector(s),seed=w.G.seed;w.G.stars=77;q('#mN').click();await wait();q('#nY').click();await wait();
          return[w.G.seed!==seed,w.G.stars,w.G.rounds,w.knownProds().length,w.G.ct<5]})()""")
        c(r == [True, 0, 0, 4, True], f"Start my shop over: a fresh shop on its starter floor, its clock back at 0:00 {r}")
        # Escape closes a card (not the delivery note)
        r = await g("""(async()=>{const w=__wh,wait=()=>new Promise(r=>setTimeout(r,40));w.closeOv();document.querySelector('#menuB').click();await wait();document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));await wait();return w.ovOpen()})()""")
        c(r is False, "Escape closes the menu")
        # the Shop while open keeps the orders list (only a tap switches it), and leaving the Closed card shows the box:
        # it opens on the list from the box; a delivery, an order done with things in the box, the box emptied: the list
        # stays; tapped over to the box, an order coming in leaves it there; closed: the box, and still after the Closed
        # card
        r = await g("""(async()=>{const w=__wh,G=w.G,wait=t=>new Promise(r=>setTimeout(r,t)),p=w.knownProds()[0];w.closeOv();G.box=[[p,3]];G.hand=[];w.setPanel('tray');await wait(150);
          w.startRush(false);w.closeOv();G.phaseT=1e6;w.HS.forEach(h=>{h.cust=null;h.cd=1e9});G.items[0]=p;G.cnt[0]=9;await wait(150);const a=w.panel;
          const cust=h=>{w.HS[h].open=true;w.HS[h].cust={order:[{p,n:1,got:0}],t:0,t3:60}};
          cust(0);await wait(150);w.surprise();await wait(200);const b=w.panel;
          w.HS[0].cust=null;await wait(250);const c=w.panel;
          while(G.box.some(x=>x[1]>0)){w.takeBox(G.box.findIndex(x=>x[1]>0),true);G.hand=[]}await wait(250);const d=w.panel;
          G.box=[[p,2]];w.setPanel('tray');await wait(150);cust(1);await wait(250);const e=w.panel;
          w.setPanel('board');w.HS.forEach(h=>h.cust=null);w.endRush(false);await wait(200);const f=w.panel;
          w.afterSummary();w.closeOv();await wait(200);const g2=w.panel;G.box=[];return [a,b,c,d,e,f,g2]})()""")
        c(r == ['board', 'board', 'board', 'board', 'tray', 'tray', 'tray'], f"open: the orders list from the box, kept through a delivery, an order done and the box emptied; a tap to the box stays; closed: the box {r}")
        # the words players see are American
        t = await g("""(()=>{const w=__wh,o=[];for(const f of [()=>{w.G.phase='down';w.storeSlide(1)},()=>document.querySelector('#menuB').click()])try{f()}catch(e){}
          o.push(document.body.innerText);w.closeOv();w.storeSlide(0);return o.join(' ')+' '+JSON.stringify(w.CARDS.map(c=>[c.name,c.lv?c.lv(1):'']))+' '+w.GLN.join(' ')})()""")
        import re as _re
        uk = sorted(set(_re.findall(r"\b(?:[Cc]olour\w*|[Tt]orch\w*|grey|anticlockwise|towards|organis\w*|centre|Carry on)\b", t)))
        c(not uk, f"no British words on screen or on the cards {uk}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
