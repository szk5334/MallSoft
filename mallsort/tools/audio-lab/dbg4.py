import asyncio
from playwright.async_api import async_playwright
JS = """async([N,useIIR,neg])=>{const R=48000,ctx=new OfflineAudioContext(1,R*4,R),b=ctx.createBuffer(1,R*4,R);b.getChannelData(0)[0]=1;
  const s=ctx.createBufferSource();s.buffer=b;const gain=v=>{const n=ctx.createGain();n.gain.value=v;return n};
  const Ls=[1780,2098,2462,2875,3221,3538,3998,4469].slice(0,N),rN=1/Math.sqrt(N),out=gain(1);
  const z=Ls.map(()=>gain(1)),lines=Ls.map(n=>{const d=ctx.createDelay(1);d.delayTime.value=n/R;return d});
  const lp=Ls.map(()=>useIIR?ctx.createIIRFilter([0.85*0.95*rN],[1,-0.15]):gain(0.95*rN)),ng=Ls.map(()=>gain(-1));
  const H=(i,j)=>{let b=i&j,p=0;while(b){p^=b&1;b>>=1}return p};
  Ls.forEach((n,i)=>{s.connect(z[i]);z[i].connect(lines[i]);lines[i].connect(lp[i]);lp[i].connect(ng[i]);z[i].connect(out)});
  for(let i=0;i<N;i++)for(let j=0;j<N;j++)(H(i,j)&&neg?ng[j]:lp[j]).connect(z[i]);
  out.connect(ctx.destination);s.start();const L=(await ctx.startRendering()).getChannelData(0);
  const e=[];for(let k=0;k<8;k++){let a=0;for(let i=k*R/2;i<(k+1)*R/2;i++)a+=L[i]*L[i];e.push(Math.round(10*Math.log10(a+1e-30)))}return e}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); await pg.goto('http://localhost:8765/index.html')
        for a in [[2,False,True],[2,True,True],[8,False,True],[8,True,True],[8,False,False]]: print(a, await pg.evaluate(JS, a))
        await b.close()
asyncio.run(main())
