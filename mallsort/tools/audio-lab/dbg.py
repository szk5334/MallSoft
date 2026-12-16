import asyncio, sys
from playwright.async_api import async_playwright
JS = """async(id)=>{const R=48000,ctx=new OfflineAudioContext(2,R*4,R),b=ctx.createBuffer(1,R*4,R);b.getChannelData(0)[0]=1;
  const s=ctx.createBufferSource();s.buffer=b;const n=__wh.roomNode(ctx,id);s.connect(n.input);n.out.connect(ctx.destination);s.start();const o=await ctx.startRendering(),L=o.getChannelData(0);
  const e=[];for(let k=0;k<16;k++){let a=0;for(let i=k*R/4;i<(k+1)*R/4;i++)a+=L[i]*L[i];e.push(Math.round(10*Math.log10(a+1e-30)))}return e}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_function('!!window.__wh')
        for id in ['mall','lobby']: print(id, await pg.evaluate(JS, id))
        await b.close()
asyncio.run(main())
