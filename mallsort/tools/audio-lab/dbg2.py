import asyncio
from playwright.async_api import async_playwright
JS = """async(mode)=>{const R=48000,ctx=new OfflineAudioContext(1,R*4,R),b=ctx.createBuffer(1,R*4,R);b.getChannelData(0)[0]=1;
  const s=ctx.createBufferSource();s.buffer=b;const gain=v=>{const n=ctx.createGain();n.gain.value=v;return n};
  const delay=n=>{const d=ctx.createDelay(1);d.delayTime.value=n/R;return d};let out;
  if(mode==='ap'){const v=gain(1),d=delay(500),o=gain(1);s.connect(v);v.connect(d);d.connect(gain(0.5)).connect(v);d.connect(o);v.connect(gain(-0.5)).connect(o);out=o}
  if(mode==='comb'){const v=gain(1),d=delay(500);s.connect(v);v.connect(d);d.connect(gain(0.5)).connect(v);out=v}
  if(mode==='iircomb'){const v=gain(1),d=delay(500),f=ctx.createIIRFilter([0.25],[1,-0.5]);s.connect(v);v.connect(d);d.connect(f).connect(v);out=v}
  out.connect(ctx.destination);s.start();const L=(await ctx.startRendering()).getChannelData(0);
  const e=[];for(let k=0;k<8;k++){let a=0;for(let i=k*R/8;i<(k+1)*R/8;i++)a+=L[i]*L[i];e.push(Math.round(10*Math.log10(a+1e-30)))}
  const nz=[];for(let i=0;i<3000&&nz.length<6;i++)if(Math.abs(L[i])>1e-9)nz.push([i,Math.round(L[i]*1000)/1000]);return[e,nz]}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_function('!!window.__wh')
        for m in ['comb','ap','iircomb']: print(m, await pg.evaluate(JS, m))
        await b.close()
asyncio.run(main())
