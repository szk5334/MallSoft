# renders each soundscape's chain on a song (offline, 48 kHz) and saves the output: python3 render.py OUT.npz
import asyncio, sys, numpy as np
from playwright.async_api import async_playwright
JS = """async(old)=>{const ab=await (await fetch('music/jazz/01.webm')).arrayBuffer();const out={};
  for(const S of __wh.SCAPES){const ctx=new OfflineAudioContext(2,48000*12,48000),bf=await ctx.decodeAudioData(ab.slice(0)),s=ctx.createBufferSource();s.buffer=bf;
    const pre=ctx.createGain();pre.gain.value=__wh.SCAPE_LEVEL;
    if(old)await __wh.scapeMods(ctx);const c=__wh.scapeChain(S,ctx,ctx.destination);if(c.ready)await c.ready;s.connect(pre).connect(c.input);s.start(0,40);
    const t=performance.now();const o=await ctx.startRendering();out[S.id]=[Array.from(o.getChannelData(0)),Array.from(o.getChannelData(1)),performance.now()-t]}
  return out}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_function('!!window.__wh')
        old = await pg.evaluate('!!__wh.scapeMods')
        r = await pg.evaluate(JS, old)
        np.savez(sys.argv[1], **{k: np.array(v[:2], dtype=np.float32) for k, v in r.items()})
        print({k: round(v[2]) for k, v in r.items()}, 'ms')
        await b.close()
asyncio.run(main())
