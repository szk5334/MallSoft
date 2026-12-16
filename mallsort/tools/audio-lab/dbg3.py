import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_function('!!window.__wh')
        for mod in [{}, {'apG':0}, {'rt':0.3}, {'tail':0}, {'scale':3}]:
            r = await pg.evaluate("""async(mod)=>{const R=48000,ctx=new OfflineAudioContext(2,R*4,R),b=ctx.createBuffer(1,R*4,R);b.getChannelData(0)[0]=1;
              const s=ctx.createBufferSource();s.buffer=b;const S=JSON.parse(JSON.stringify(__wh.SCAPES[0]));S.chain=[];S.roomDb=0;Object.assign(S.room,mod);const c=__wh.scapeChain(S,ctx,ctx.destination);s.connect(c.input);s.start();
              const L=(await ctx.startRendering()).getChannelData(0);const e=[];for(let k=0;k<16;k++){let a=0;for(let i=k*R/4;i<(k+1)*R/4;i++)a+=L[i]*L[i];e.push(Math.round(10*Math.log10(a+1e-30)))}return e}""", mod)
            print(mod, r)
        await b.close()
asyncio.run(main())
