# Pieces and the catalogue: a thing is a color and a picture.
from lib import *
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        await g(BLANK)
        # ---- codes
        r = await g("""(()=>{const w=__wh;let bad=0,n=0;for(let b=0;b<11;b++)for(let gg=0;gg<w.NPIC;gg++){n++;const d=w.dec(w.wholeId(b,gg));if(!d||d.b!==b||d.g!==gg)bad++}
          const cat=w.cat().every((p,i)=>w.wholeId(p.b,p.g)===i);return[n,bad,cat]})()""")
        c(r[1] == 0 and r[2], f"every color and picture decodes to what made it; a catalogue line's code is its number {r}")
        c(await g("__wh.pName(__wh.wholeId(5,0))==='blue '+__wh.GLN[0]"), "a thing is named for its color and picture")
        # ---- no blank tiles: every catalogue line has one of the pictures
        r = await g("""(()=>{const w=__wh;let lines=0,blank=0;for(let t=0;t<30;t++){w.newGame();w.closeOv();for(const p of w.cat()){lines++;if(!(p.g>=0&&p.g<w.NPIC))blank++}}
          return[lines,blank]})()""")
        c(r[0] > 1000 and r[1] == 0, f"no blank tiles in the catalogue {r}")
        # ---- no workshop
        r = await g("""[!!document.querySelector('#wbB'),!!document.querySelector('#recB'),!!document.querySelector('#bench'),!!document.querySelector('#trashB'),'wb' in __wh.G,'bin' in __wh.G,'web' in __wh.G,'sale' in __wh.G]""")
        c(r == [False] * 8, f"no workbench, scrap bin, online orders or sale tickets anywhere {r}")
        # a new game is a new catalogue: a line's number draws the new catalogue's thing, not a picture kept from the old
        r = await g("""(()=>{const w=__wh,old=w.cat().map(p=>p.b*128+p.g),seen=old.map((_,i)=>w.iconURL(i,80));let i=-1;
          for(let t=0;t<20&&i<0;t++){w.newGame();w.closeOv();const now=w.cat();i=now.findIndex((p,j)=>j<old.length&&p.b*128+p.g!==old[j])}
          const u=w.iconURL(i,80);w.setPat(false);return [i>=0,u!==seen[i],u===w.iconURL(i,80)]})()""")
        c(r == [True, True, True], f"after New game, a line's number draws the new catalogue's thing (no picture kept from the old) {r}")
        # no brown, and no blank color: 11 colors, every one dealt
        r = await g("""(()=>{const w=__wh,seen=new Set();for(let t=0;t<12;t++){w.newGame();w.closeOv();for(const p of w.cat())seen.add(p.b)}
          return[w.COLS.length,[...seen].sort((a,b)=>a-b).join()]})()""")
        c(r == [11, '0,1,2,3,4,5,6,7,8,9,10'], f"11 colors (no brown, no blank); catalogues deal all 11 {r}")
        # a new shop's box starts empty: its first lines are on the floor
        r = await g("(()=>{__wh.newGame();__wh.closeOv();return[__wh.G.box.length,__wh.knownProds().length]})()")
        c(r[0] == 0 and r[1] == 4, f"a new shop opens with nothing in the box (no starter blanks) {r}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
