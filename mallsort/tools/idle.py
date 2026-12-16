# Idle cost: what the game does while nobody touches it, per minute, in five states.
#   python3 tools/idle.py [URL] [SECONDS]   (SR_ROOT serves it as for the tests; SR_IDLE_ONLY picks one state)
# all_cpu_ms: every Chrome process's CPU (renderer, GPU, compositor), so compositor-only work counts too.
# Counts frames run (requestAnimationFrame callbacks), drawings (__wh._prof.drawN, scrN), timer callbacks fired
# (setTimeout/setInterval), wakeups (frames + timers), DOM mutation records, and CPU (CDP TaskDuration, ScriptDuration).
# "hidden" fakes document.hidden and holds rAF callbacks back as a hidden tab's browser does.
import asyncio, json, os, sys, psutil
def chrome_cpu():
    t = 0.0
    for p in psutil.process_iter(['name']):
        try:
            if 'chrome' in (p.info['name'] or ''): c = p.cpu_times(); t += c.user + c.system
        except Exception: pass
    return t
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/sr19.html'
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 30

INIT = r"""(()=>{const C=window.__idle={raf:0,tmo:0,ivl:0,mut:0,hidden:false,held:[]};
 const rAF=window.requestAnimationFrame.bind(window);
 window.requestAnimationFrame=cb=>{if(C.hidden){C.held.push(cb);return 0}return rAF(t=>{C.raf++;cb(t)})};
 const sT=window.setTimeout.bind(window),sI=window.setInterval.bind(window);
 window.setTimeout=(f,ms,...a)=>sT(typeof f==='function'?(...x)=>{C.tmo++;return f(...x)}:f,ms,...a);
 window.setInterval=(f,ms,...a)=>sI(typeof f==='function'?(...x)=>{C.ivl++;return f(...x)}:f,ms,...a);
 addEventListener('DOMContentLoaded',()=>new MutationObserver(r=>{C.mut+=r.length}).observe(document,{subtree:true,childList:true,attributes:true,characterData:true}));
 C.hide=on=>{C.hidden=on;Object.defineProperty(document,'hidden',{configurable:true,get:()=>on});
  Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>on?'hidden':'visible'});
  document.dispatchEvent(new Event('visibilitychange'));if(!on){const h=C.held;C.held=[];h.forEach(cb=>rAF(t=>{C.raf++;cb(t)}))}};
})()"""

SNAP = """(()=>{const C=__idle,P=__wh._prof;let ac='none';try{ac=(window.__AC||{}).state||'none'}catch(e){}
 return {raf:C.raf,tmo:C.tmo,ivl:C.ivl,mut:C.mut,draw:P.drawN,scr:P.scrN||0,paint:P.paintN}})()"""

# each state: JS to set it up (after the page has loaded with a fresh shop and How to play shut), and whether to close the card
STATES = [
  ('put-away', "(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=170;})()"),
  ('put-away, robots idle', "(()=>{const w=__wh,G=w.G;w.closeOv();G.stars=1e5;G.cards.clunk=1;w.hireBot();G.cards.clink=1;w.hireClink();G.box=[];G.phase='stock';G.phaseT=170;})()"),
  ('rush', "(()=>{const w=__wh,G=w.G;w.closeOv();w.startRush(false);})()"),
  ('card (How to play)', None),
  ('hidden (put-away)', "(()=>{const w=__wh,G=w.G;w.closeOv();G.phase='stock';G.phaseT=170;__idle.hide(true);})()"),
]

async def measure(p, name, js):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': 411, 'height': 829}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.evaluate('localStorage.clear()')
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_function('!!window.__wh')
    await pg.wait_for_timeout(1500)
    if js: await pg.evaluate(js)
    await pg.wait_for_timeout(3000)  # settle: anything a state change starts plays out
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Performance.enable')
    met = lambda: cdp.send('Performance.getMetrics')
    m0 = {x['name']: x['value'] for x in (await met())['metrics']}; s0 = await pg.evaluate(SNAP); c0 = chrome_cpu()
    await pg.wait_for_timeout(SECS * 1000)
    m1 = {x['name']: x['value'] for x in (await met())['metrics']}; s1 = await pg.evaluate(SNAP); c1 = chrome_cpu()
    await b.close()
    k = 60 / SECS
    d = {x: round((s1[x] - s0[x]) * k) for x in s0}
    d['timers'] = d['tmo'] + d['ivl']; d['wakeups'] = d['raf'] + d['timers']
    d['all_cpu_ms'] = round((c1 - c0) * 1000 * k)
    d['cpu_ms'] = round((m1['TaskDuration'] - m0['TaskDuration']) * 1000 * k)
    d['script_ms'] = round((m1['ScriptDuration'] - m0['ScriptDuration']) * 1000 * k)
    d['layouts'] = round((m1.get('LayoutCount', 0) - m0.get('LayoutCount', 0)) * k)
    d['styles'] = round((m1.get('RecalcStyleCount', 0) - m0.get('RecalcStyleCount', 0)) * k)
    if errs: d['errors'] = errs[:2]
    return d

async def main():
    only = os.environ.get('SR_IDLE_ONLY')
    async with async_playwright() as p:
        out = {}
        for name, js in STATES:
            if only and only not in name: continue
            out[name] = await measure(p, name, js); print(name, json.dumps(out[name]), flush=True)
        print('per minute:', json.dumps(out))
asyncio.run(main())
