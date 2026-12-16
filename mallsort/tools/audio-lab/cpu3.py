# real-time CPU of a soundscape playing a song (all of Chromium's processes), python3 cpu.py
import asyncio, psutil, time
from playwright.async_api import async_playwright
SECS = 20
JS = """async([old,id])=>{const ctx=new AudioContext({latencyHint:'playback'});const ab=await (await fetch('music/jazz/01.webm')).arrayBuffer();
  const bf=await ctx.decodeAudioData(ab),s=ctx.createBufferSource();s.buffer=bf;s.loop=true;const pre=ctx.createGain();pre.gain.value=__wh.SCAPE_LEVEL;
  if(old)await __wh.scapeMods(ctx);let S=__wh.SCAPES.find(x=>x.id===id.split(':')[0]);if(id.endsWith(':tape')){S=JSON.parse(JSON.stringify(S));delete S.room}if(id.includes(':end')){S=JSON.parse(JSON.stringify(S));S.room.end=+id.split(':end')[1]}const c=__wh.scapeChain(S,ctx,ctx.destination);if(c.ready)await c.ready;
  s.connect(pre).connect(c.input);s.start();await ctx.resume();await new Promise(r=>setTimeout(r,1500));window.__ctx=ctx;return ctx.state}"""
def tree(pid):
    p = psutil.Process(pid); return [p] + p.children(recursive=True)
def cpu(ps):
    t = 0
    for p in ps:
        try: c = p.cpu_times(); t += c.user + c.system
        except Exception: pass
    return t
async def one(p, url, old, sid):
    b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    pg = await b.new_page(); await pg.goto(url); await pg.wait_for_function('!!window.__wh')
    st = await pg.evaluate(JS, [old, sid])
    root = [x for x in psutil.process_iter(['name','cmdline']) if x.info['cmdline'] and 'chrom' in (x.info['name'] or '') and '--type' not in ' '.join(x.info['cmdline'])]
    ps = sum((tree(x.pid) for x in root), [])
    a = cpu(ps); t0 = time.time(); await asyncio.sleep(SECS); used = cpu(ps) - a; dt = time.time() - t0
    await b.close(); return round(100 * used / dt, 1), st
async def main():
    async with async_playwright() as p:
        for sid in ['clean','mall:end1.3','mall:end0.75','mall:end0.5','vapor:end1.3','vapor:end0.75']:
            n = await one(p, 'http://localhost:8765/index.html', False, sid)
            print(sid, 'native', n, flush=True)
asyncio.run(main())
