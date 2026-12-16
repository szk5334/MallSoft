# The album: selling a line's last ones to the museum puts its sticker in, one for each color × picture,
# kept on the phone apart from the shop; each shop it's sold in raises its tier (plain, silver, gold, rainbow), and a
# tiered line shows its tier on its picture and sells for ×1.5, ×2, ×3. 16 pages, grouped by thing; Share; a page done
# gets its moment and a GIF. The flower papers are random everywhere, none repeated. And the Reissue charge.
from lib import *
import base64

# a page (cell 7) all but full: every sticker but one line's, tiers spread; that line (p) is in the shop's catalogue
NEARLY = """(()=>{const w=__wh,G=w.G,s={};let q=0,p=-1;
  for(let i=0;i<480;i++){const d=w.dec(i);if(d&&w.GLC[d.g]===7){p=i;break}}const miss=w.musKey(p);
  for(let gi=0;gi<96;gi++) if(w.GLC[gi]===7) for(let b=0;b<11;b++) if(b*128+gi!==miss) s[b*128+gi]={sh:[1,2,3,4].slice(0,1+((gi+b)%4)),q:++q,at:2,d:7,c:3,st:24};
  w.albRec={n:G.shop,q,s};return p})()"""

async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, 411, 829); c = Checks(); g = pg.evaluate
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;return[G.shop>=1,localStorage.getItem('stockroom.museum'),'papers' in G]})()""")
        c(r == [True, None, False], f"a new shop gets its number on this phone; the old museum record is gone; no papers in the save {r}")
        # ---- a sale to the museum: the sticker goes in, plain; the line's tile flies to ☰
        r = await g("""(()=>{const w=__wh,G=w.G;w.albRec={n:1};G.phase='stock';G.rounds=7;const p=w.liveLines()[0];G.items[5]=p;G.cnt[5]=3;w.retire(p);
          const ok=w.colSell(p),k=w.musKey(p),s=w.albRec.s[k];window.__p=p;return[ok,s.sh,s.at,s.d,s.c,s.st>0,w.keyTier(k),w.lineTier(p),G.musS.includes(p)]})()""")
        c(r[0] and r[1] == [1] and r[2:5] == [1, 3, 3] and r[5] and r[6] == 0 and r[7] == 0 and r[8], f"sold to the museum: its sticker, plain (shop 1, day 3, 3 things, its stars); the line plays as before {r}")
        await pg.wait_for_timeout(1600)
        # ---- tiers: a later shop raises it, the same shop doesn't; tiered lines pay more and look it
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.__p,k=w.musKey(p),o=[];const base=w.priceOf(p),mv=w.musValue(p),u0=w.iconURL(p,96);
          for(const id of [2,2,3,4,5]){G.shop=id;w.musNote(p,1,4);o.push(w.keyTier(k))}
          const pays=[];for(const sh of [[1],[1,2],[1,2,3],[1,2,3,4]]){w.albRec.s[k].sh=sh;pays.push([w.lineTier(p),w.tierPay(p)])}
          return{o,pays,price:[base,w.priceOf(p)],mus:[mv,w.musValue(p)],img:u0!==w.iconURL(p,96)}})()""")
        c(r['o'] == [1, 1, 2, 3, 3], f"each shop it's sold in raises its tier, the same shop again doesn't, rainbow is the top {r['o']}")
        c(r['pays'] == [[0, 1], [1, 1.5], [2, 2], [3, 3]] and r['price'][1] == r['price'][0] * 3 and abs(r['mus'][1] - r['mus'][0] * 3) < 1e-9 and r['img'],
          f"a tiered line pays ×1.5, ×2, ×3 in orders and at the museum, and its picture is drawn in its tier {r}")
        # ---- the album: ☰ → Album, 16 tabs, the page grouped by thing (first sold first), rainbow within
        await g(BLANK); await g("__wh.G.shop=1"); await g(NEARLY)
        await g("document.querySelector('#menuB').click()"); await pg.click('#mA')
        r = await g("""(()=>{const w=__wh,o=document.querySelector('#ovc');return{alb:o.classList.contains('alb'),tabs:o.querySelectorAll('.atab').length,h:o.querySelector('h2').textContent}})()""")
        c(r['alb'] and r['tabs'] == 16 and '65 stickers' in r['h'], f"☰ → Album opens the album: 16 page tabs {r}")
        await g("__wh.showAlbum(7)")
        r = await g("""(()=>{const w=__wh,o=document.querySelector('#ovc'),ks=[...o.querySelectorAll('.ast')].map(b=>+b.dataset.k),s=w.albRec.s;
          let ok=true;for(let i=1;i<ks.length;i++){const a=ks[i-1],b=ks[i];if((a&127)===(b&127)){if((a>>7)>=(b>>7))ok=false}}
          const gs=[...new Set(ks.map(k=>k&127))],first=gs.map(g=>Math.min(...ks.filter(k=>(k&127)===g).map(k=>s[k].q)));
          const cols=getComputedStyle(o.querySelector('.agr')).gridTemplateColumns.split(' ').length;
          return{n:ks.length,ok,sorted:first.every((v,i)=>!i||v>first[i-1]),cols,glow:o.querySelectorAll('.aglow').length>0,share:!!o.querySelector('#aSh'),pp:o.querySelector('#apg').style.getPropertyValue('--pp')}})()""")
        c(r['n'] == 65 and r['ok'] and r['sorted'] and r['cols'] == 8, f"a page: 8 to a row, grouped by thing in the order first sold, each thing's colors in rainbow order {r}")
        c(r['glow'] and r['share'] and r['pp'] .startswith('url('), f"gold and rainbow stickers glow; Share; the page on a paper {r}")
        await pg.click('#ovc .ast >> nth=0')
        r = await g("document.querySelector('#ainfo').textContent")
        c('Sold to the museum in' in r and 'Latest: shop 2, day 7, 3 for 24★' in r, f"a tap shows the sticker's tier, shops and latest sale at the page's foot: {r}")
        await pg.screenshot(path=f'{SHOTS}/album-page.png')
        r = await g("""(()=>{const w=__wh;w.showAlbum(0);return document.querySelector('.aempty')?.textContent||''})()""")
        c('No stickers yet' in r, f"an empty page says how to fill it {r}")
        r = await g("""new Promise(res=>{const cv=__wh.albCanvas(7,3,null);cv.toBlob(b=>res([cv.width,cv.height,b.type,b.size>1000]),'image/png')})""")
        c(r[0] == 404 * 3 and r[2] == 'image/png' and r[3], f"Share draws the page as a PNG for the share sheet {r}")
        # ---- a page done: its moment, then a card with the GIF
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();const p=w.dec?(()=>{for(let i=0;i<480;i++){const d=w.dec(i);if(d&&w.GLC[d.g]===7&&!w.albRec.s[d.b*128+d.g])return i}})():0;
          const res=w.musNote(p,2,10);w.albIn(p,res,document.querySelector('#stoB'));return[res.page,w.pageDone(7)]})()""")
        c(r == [7, True], f"the page's last sticker finishes it {r}")
        await pg.wait_for_timeout(2600)
        r = await g("""(()=>({cv:!!document.querySelector('#apg .adonecv'),dot:!!document.querySelector('.atab[data-i="7"] .adone')}))()""")
        c(r['cv'] and r['dot'], f"the album opens at the page, the moment plays over it, the tab gets its gold corner {r}")
        await pg.screenshot(path=f'{SHOTS}/album-done-moment.png')
        await pg.wait_for_timeout(2600)
        r = await g("""(()=>({card:document.querySelector('.adcard')?.textContent||'',cv:!!document.querySelector('.adonecv')}))()""")
        c('Page done: Sea creatures' in r['card'] and 'Make the GIF' in r['card'] and not r['cv'], f"then a card, with the GIF to share {r}")
        gif = await g("""new Promise(res=>__wh.doneGIF(7,b=>{const fr=new FileReader();fr.onload=()=>res(fr.result);fr.readAsDataURL(b)}))""")
        raw = base64.b64decode(gif.split(',')[1]); open(f'{SHOTS}/album-done.gif', 'wb').write(raw)
        try:
            from PIL import Image; im = Image.open(f'{SHOTS}/album-done.gif'); fr = im.n_frames; sz = im.size
        except Exception as e: fr, sz = str(e), None
        c(raw[:6] == b'GIF89a' and fr == 38 and sz == (404, 492), f"the GIF: 38 frames (3.2 s at 12 a second), the page's size, {len(raw)} bytes {fr} {sz}")
        # two taps: Make the GIF, then Share the GIF with its size (the share sheet takes only a fresh tap)
        await pg.click('#adG')
        await pg.wait_for_function("!document.querySelector('#adG').disabled", timeout=60000)
        t = await g("document.querySelector('#adG').textContent")
        c('Share the GIF' in t and 'MB' in t, f"the first tap makes it, then: Share the GIF with its size ({t.strip()})")
        async with pg.expect_download() as dl:
            await pg.click('#adG')
        f = await dl.value
        c(f.suggested_filename == 'Stockroom Sea creatures done.gif', f'the second shares it ("{f.suggested_filename}")')
        await pg.click('#adX')
        # ---- papers: random everywhere, none repeated; each panel its own
        r = await g("""(()=>{const w=__wh,a=w.PAPER_AT,cs=getComputedStyle(document.documentElement);const v=k=>cs.getPropertyValue('--paper-'+k);
          return[a.length,new Set(a).size,[0,1,2,3,4].map(w.bayName).every(Boolean),new Set([v('o'),v('b'),v('c')]).size,v('o').includes(w.panelPaper(0)),[...Array(16).keys()].every(i=>!a.slice(0,8).includes(w.pagePaper(i)))]})()""")
        c(r[0] == 36 and r[1] == 36 and r[2] and r[3] == 3 and r[4] and r[5], f"36 papers shuffled each load: bays, the orders list, the box, the power-up cards and the album's pages, none repeated {r}")
        b0 = await g("__wh.PAPER_AT.join()"); await g("__wh.save()"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        b1 = await g("__wh.PAPER_AT.join()")
        c(b0 != b1, "a reload draws them afresh")
        # ---- Reissue: a missed line, its price every star it earned this shop, back on the next delivery
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.stars=500;const [a,b2]=w.liveLines();w.lineEarn(a,12);w.lineEarn(a,7.4);w.lineEarn(b2,30);
          for(const q of [a,b2]){for(let k=0;k<w.N;k++)if(G.items[k]===q){G.items[k]=-1;G.cnt[k]=0}G.box=G.box.filter(x=>x[0]!==q);G.hand=G.hand.filter(x=>x!==q);w.retire(q)}
          window.__a=a;window.__b=b2;w.storeSlide(1);const t=document.querySelector('#sto [data-s="reissue"]');
          return[w.missedLines().join()===[a,b2].join(),w.reissueCost(a),w.stoPrice('reissue'),t&&t.querySelector('.sp').textContent,w.stoState(w.stoE('reissue'))]})()""")
        c(r == [True, 19, 19, 'from ★19', 'ok'], f"two missed lines: the tile reads from the cheapest, every star it earned this shop, no multiplier {r}")
        r = await g("""(()=>{const w=__wh;w.storeBuy('reissue');const o=document.querySelector('#ovc');return[w.ovOpen(),o.querySelector('h2').textContent,[...o.querySelectorAll('.dpk')].map(x=>x.textContent)]})()""")
        c(r[0] and 'Reissue' in r[1] and r[2] == ['★19', '★30'], f"buying it opens a card of the missed lines with their prices {r}")
        await pg.click('#ovc .dpk >> nth=1'); await pg.click('#reiY')
        r = await g("""(()=>{const w=__wh,G=w.G,b=window.__b;return[G.stars,w.isGone(b),G.rei,w.missedLines().length,w.ovOpen()]})()""")
        c(r[0] == 470 and r[1] is False and r[2] == [await g('window.__b')] and r[3] == 1 and not r[4], f"picked: its 30★ go, it's live again, waiting for the truck {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;w.storeSlide(0);G.phase='down';G.phaseT=Infinity;w.openOrder();return[G.newLines.includes(window.__b),G.rei.length,(G.sup[window.__b]||0)>0]})()""")
        c(r[0] and r[1] == 0, f"the next delivery brings it, as a new line {r}")
        r = await g("""(()=>{const w=__wh,G=w.G;G.gone=G.gone.filter(x=>x!==window.__a);w.storeSlide(1);w.stoRender();const t=document.querySelector('#sto [data-s="reissue"]');const o=[w.stoState(w.stoE('reissue')),t&&t.querySelector('.sl')?.textContent];w.storeSlide(0);return o})()""")
        c(r == ['no', 'None missed'], f"with none missed it's dimmed, None missed {r}")
        c(not errs, f"no page errors {errs}")
        await b.close()
    c.done()
run(main)
