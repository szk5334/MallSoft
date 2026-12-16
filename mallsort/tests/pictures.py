# The picture gate. Every picture is drawn by the
# game at a 36 px tile, blurred 1.2 px, and compared with every other, on every colour, with and without colour patterns.
# Any pair that differs by less than 20% fails. A picture added later has to pass this too. Things are whole and
# upright. The shelf rack's picture (its tile is colorless) has to stand apart from every one
# of the 48 the same way, both drawn in the rack tile's ink on its face, at the same size and place.
from lib import *
RACK=r"""(cfg)=>{const w=__wh,PX=cfg.px;const c=document.createElement('canvas');c.width=c.height=PX;const x=c.getContext('2d');
 const src=document.createElement('canvas');src.width=src.height=PX;const sx=src.getContext('2d');
 const rgb=s=>{x.clearRect(0,0,1,1);x.fillStyle=s;x.fillRect(0,0,1,1);return [...x.getImageData(0,0,1,1).data]};const F=rgb(w.FIX_INK),K=rgb(w.FIX_FACE);
 const sz=PX*0.88*0.74,cx=PX/2,cy=PX/2-PX*0.02;
 const mask=draw=>{sx.fillStyle=w.FIX_FACE;sx.fillRect(0,0,PX,PX);sx.save();draw();sx.restore();x.clearRect(0,0,PX,PX);x.filter=`blur(${cfg.blur}px)`;x.drawImage(src,0,0);x.filter='none';
  const d=x.getImageData(0,0,PX,PX).data,m=new Uint8Array(PX*PX);for(let i=0;i<PX*PX;i++){const q=i*4,df=(d[q]-F[0])**2+(d[q+1]-F[1])**2+(d[q+2]-F[2])**2,db=(d[q]-K[0])**2+(d[q+1]-K[1])**2+(d[q+2]-K[2])**2;m[i]=df<db?1:0}return m};
 const path=p=>mask(()=>{sx.translate(cx-sz/2,cy-sz/2);sx.scale(sz/100,sz/100);sx.fillStyle=w.FIX_INK;sx.fill(p,'evenodd')});
 const fx=[['shelf rack',path(w.RACK_GL)],...Object.entries(w.FIX_GL).map(([k,p])=>[k,path(p)])];
 const pics=w.GLN.map((n,g)=>[n,mask(()=>w.drawGlyph(sx,g,w.FIX_INK,cx,cy,sz))]);
 const diff=(a,b)=>{let xo=0,un=0;for(let k=0;k<PX*PX;k++){if(a[k]|b[k]){un++;if(a[k]!==b[k])xo++}}return un?xo/un:0};
 const out=[];let thin=[];for(const [n,m] of fx){let ink=0;for(const v of m)ink+=v;if(ink<60)thin.push(n)}
 for(let i=0;i<fx.length;i++){for(const [n,m] of pics){const d=diff(fx[i][1],m);if(d<cfg.th)out.push([fx[i][0],n,+d.toFixed(3)])}
  for(let j=i+1;j<fx.length;j++){const d=diff(fx[i][1],fx[j][1]);if(d<cfg.th)out.push([fx[i][0],fx[j][0],+d.toFixed(3)])}}
 return {out,n:fx.length,thin}}"""
MEASURE=r"""(cfg)=>{const w=__wh,PX=cfg.px,B=cfg.b,pics=cfg.pics;
 const src=document.createElement('canvas');src.width=src.height=PX;const sx=src.getContext('2d');
 const c=document.createElement('canvas');c.width=c.height=PX;const x=c.getContext('2d');
 // a pixel is picture when it's nearer the picture colour than the tile colour (works for dark pictures on yellow and cream too)
 const rgb=s=>{x.clearRect(0,0,1,1);x.fillStyle=s;x.fillRect(0,0,1,1);return [...x.getImageData(0,0,1,1).data]};const F=rgb(w.FG(B)),K=rgb(w.COLS[B]);
 const mask=id=>{sx.clearRect(0,0,PX,PX);if(cfg.icons)sx.drawImage(w.paintTile(id,PX),0,0);else w.paintItem(sx,id,PX);x.clearRect(0,0,PX,PX);x.filter=`blur(${cfg.blur}px)`;x.drawImage(src,0,0);x.filter='none';
  const d=x.getImageData(0,0,PX,PX).data,m=new Uint8Array(PX*PX);for(let i=0;i<PX*PX;i++){const q=i*4,df=(d[q]-F[0])**2+(d[q+1]-F[1])**2+(d[q+2]-F[2])**2,db=(d[q]-K[0])**2+(d[q+1]-K[1])**2+(d[q+2]-K[2])**2;m[i]=d[q+3]>120&&df<db?1:0}return m};
 const out=[];let pairs=0;
 {const ks=[];for(const g of pics)ks.push([g,mask(w.wholeId(B,g))]);
  for(let i=0;i<ks.length;i++)for(let j=i+1;j<ks.length;j++){pairs++;const a=ks[i][1],b=ks[j][1];let xo=0,un=0;for(let k=0;k<PX*PX;k++){if(a[k]|b[k]){un++;if(a[k]!==b[k])xo++}}
   const d=un?xo/un:0;if(d<cfg.th)out.push([w.GLN[ks[i][0]],w.GLN[ks[j][0]],+d.toFixed(3)])}}
 return {out,pairs}}"""
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks()
        n = await pg.evaluate("__wh.GLN.length")
        for th, pat in [('mocha', False), ('mocha', True)]:
            # Mocha's colours, patterns off and on
            await pg.evaluate(f"__wh.setPat({'true' if pat else 'false'})")
            for col in range(11):
                r = await pg.evaluate(MEASURE, {"px": 36, "blur": 1.2, "th": 0.2, "pics": list(range(n)), "b": col})
                f = r["out"]
                c(not f, f"{th or 'own'}: {n} pictures, colour {col}, patterns {'on' if pat else 'off'}: {r['pairs']} pairs, {len(f)} too alike" + (f" {f[:6]}" if f else ""))
        await pg.evaluate("__wh.setPat(false)")
        # the store's silhouettes: the shelf rack, the unload square, the display table, the charges and the Promotion,
        # against the 96 and each other
        r = await pg.evaluate(RACK, {"px": 36, "blur": 1.2, "th": 0.2})
        c(not r["out"] and not r["thin"] and r["n"] == 11, f"the store's tiles' pictures (the rack, the unload square, the display table, the charges with the Night Crew's moon, the Promotion) differ from all {n} and each other by at least 20% {r}")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close(); c.done()
run(main)
