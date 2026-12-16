import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = await b.new_page()
        for url in ['http://localhost:8765/index.html', 'file:///home/claude/work/stockroom/dist/Stockroom.html']:
            await pg.goto(url); await pg.wait_for_function('!!window.__wh')
            r = await pg.evaluate("""(async()=>{const t0=performance.now();const[a]=__wh.noiseLoop(48000,23.3,5);const t1=performance.now();
              const ctx=new AudioContext();const t2=performance.now();const b=await __wh.noiseBufs(ctx);const t3=performance.now();return[Math.round(t1-t0),Math.round(t3-t2),__wh.AW.w instanceof Worker,b.map(x=>x.duration)]})()""")
            print(url, r)
        await b.close()
asyncio.run(main())
