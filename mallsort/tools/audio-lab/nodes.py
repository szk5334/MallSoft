import asyncio, psutil, time
from playwright.async_api import async_playwright
JS = """async(kind)=>{const ctx=new AudioContext({latencyHint:'playback'});const o=ctx.createOscillator();o.start();const g=v=>{const n=ctx.createGain();n.gain.value=v;return n};
 const out=g(0.001);out.connect(ctx.destination);const inp=g(1);o.connect(inp);
 if(kind==='fdn'){const L=[37.1,43.7,51.3,59.9,67.1,73.7,83.3,93.1];const d=L.map(ms=>{const n=ctx.createDelay(1);n.delayTime.value=ms/1000;return n});
  const f=d.map(()=>ctx.createIIRFilter([0.3],[1,-0.7]));d.forEach((n,i)=>n.connect(f[i]));const sum=d.map(()=>g(1));
  f.forEach((fi,i)=>sum.forEach((s,j)=>fi.connect(g(((i&j)%2?-1:1)*0.35*0.99)).connect(s)));sum.forEach((s,i)=>{inp.connect(s);s.connect(d[i]);f[i].connect(g(i%2?1:-1)).connect(out)});
  for(let k=0;k<4;k++){const ap=ctx.createDelay(1);ap.delayTime.value=0.005+k*0.002;const a=g(1),b=g(0.5),c=g(-0.5);inp.connect(a);a.connect(ap);ap.connect(b).connect(a);ap.connect(out);a.connect(c).connect(out)}
  for(let k=0;k<24;k++){const e=ctx.createDelay(1);e.delayTime.value=0.01+k*0.007;inp.connect(e).connect(g(0.1)).connect(out)}}
 await ctx.resume();await new Promise(r=>setTimeout(r,1000));return ctx.state}"""
def cpu(ps):
    t=0
    for p in ps:
        try: c=p.cpu_times(); t+=c.user+c.system
        except Exception: pass
    return t
async def one(p, kind):
    b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg = await b.new_page()
    await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_function('!!window.__wh'); st = await pg.evaluate(JS, kind)
    root=[x for x in psutil.process_iter(['name','cmdline']) if x.info['cmdline'] and 'chrom' in (x.info['name'] or '') and '--type' not in ' '.join(x.info['cmdline'])]
    ps=[]; [ps.extend([psutil.Process(r.pid)]+psutil.Process(r.pid).children(recursive=True)) for r in root]
    a=cpu(ps); t=time.time(); await asyncio.sleep(20); u=cpu(ps)-a; dt=time.time()-t; await b.close(); return round(100*u/dt,1), st
async def main():
    async with async_playwright() as p:
        for k in ['none','fdn']: print(k, await one(p,k), flush=True)
asyncio.run(main())
