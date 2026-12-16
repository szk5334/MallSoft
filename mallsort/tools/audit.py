# The battery audit: what the game costs in ten states, a minute each at 411 x 829, nobody touching it.
#   python3 audit.py URL OUT.json [SECONDS] [STATE-FILTER]
# Pass 1 (SECONDS, default 60): wakeups (animation frames + timers), drawings (draw() calls that drew), still-floor paints
#   (all / spots), CPU across every Chrome process (psutil), the renderer's task and script time, layouts, style recalcs,
#   DOM mutation records, JS heap (used at the end, and its growth over the window).
# Pass 2 (SECONDS / 2, scaled to a minute): every game function's call count (precise coverage), for the per-frame
#   inventory and the robots' drawings (drawBots, drawRobot).
# Math.random is seeded in every state so two builds start from the same floor.
import asyncio, json, os, sys, psutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME
URL, OUT = sys.argv[1], sys.argv[2]
SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 60
ONLY = sys.argv[4] if len(sys.argv) > 4 else None

def chrome_cpu():
    t = 0.0
    for p in psutil.process_iter(['name']):
        try:
            if 'chrome' in (p.info['name'] or ''): c = p.cpu_times(); t += c.user + c.system
        except Exception: pass
    return t

INIT = r"""(()=>{let a=20261215>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
 const C=window.__idle={raf:0,tmo:0,ivl:0,mut:0,hidden:false,held:[]};
 const rAF=window.requestAnimationFrame.bind(window);
 window.requestAnimationFrame=cb=>{if(C.hidden){C.held.push(cb);return 0}return rAF(t=>{C.raf++;cb(t)})};
 const sT=window.setTimeout.bind(window),sI=window.setInterval.bind(window);
 window.setTimeout=(f,ms,...a)=>sT(typeof f==='function'?(...x)=>{C.tmo++;return f(...x)}:f,ms,...a);
 window.setInterval=(f,ms,...a)=>sI(typeof f==='function'?(...x)=>{C.ivl++;return f(...x)}:f,ms,...a);
 addEventListener('DOMContentLoaded',()=>new MutationObserver(r=>{C.mut+=r.length}).observe(document,{subtree:true,childList:true,attributes:true,characterData:true}));
 C.hide=on=>{C.hidden=on;Object.defineProperty(document,'hidden',{configurable:true,get:()=>on});
  Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>on?'hidden':'visible'});
  document.dispatchEvent(new Event('visibilitychange'));if(!on){const h=C.held;C.held=[];h.forEach(cb=>rAF(t=>{C.raf++;cb(t)}))}};
 let h;Object.defineProperty(window,'__wh',{configurable:true,get(){return h},set(v){h=v;try{v.draftAuto=true}catch(e){}}});
})()"""
SNAP = "(()=>{const C=__idle,P=__wh._prof;return {raf:C.raf,tmo:C.tmo,ivl:C.ivl,mut:C.mut,draw:P.drawN,scr:P.scrN||0,paint:P.paintN}})()"

PUT = "const w=__wh,G=w.G;w.closeOv();G.help=false;G.phase='stock';G.phaseT=1e4;"
# the bench's floor: three bays, the six robots at their tops, Robot lifts, racks, beacons, a messy floor, 40 piles in the box
FLOOR = """const w=__wh;w.newGame();const G=w.G;w.closeOv();G.help=false;
 G.stars=1e7;G.batch=12;w.syncBord();for(let i=0;i<14;i++)w.growFloor();
 G.cards.clunk=6;w.hireBot();G.cards.clink=5;w.hireClink();w.ensureBayCards();
 for(const b of [2,3])for(const k of ['clunk','clink']){G.cards[k+b]=k==='clunk'?6:4;w.hireBayBot(k+b)}
 G.cards.lifts=1;G.cards.stacks=5;G.cards.arms=5;
 const kp=w.knownProds().slice(0,24),R=Math.random;
 for(let k=0;k<w.FN;k++){if(w.botSq(k)||G.items[k]!==-1)continue;if(R()<0.6){G.items[k]=kp[(R()*kp.length)|0];G.cnt[k]=1+((R()*3)|0)}}
 let racks=0;for(let k=0;k<w.FN&&racks<4;k+=29){if(w.botSq(k))continue;G.shelf[k]=1;if(G.items[k]<0){G.items[k]=kp[racks];G.cnt[k]=5}racks++}
 const seen=new Set();let bc=0;for(let k=3;k<w.FN&&bc<3;k+=37){const v=G.items[k];if(v>=0&&!G.shelf[k]&&!seen.has(w.colOf(v))){seen.add(w.colOf(v));w.bcnToggle(k);bc++}}
 G.box=[];for(let i=0;i<40;i++)G.box.push([kp[(R()*kp.length)|0],1+((R()*3)|0)]);
 G.phase='stock';G.phaseT=1e9;w.tidyReset();w._prof.dirty();"""
STATES = [
  ('put-away still', f"(()=>{{{PUT}}})()"),
  ('rush, customers waiting', "(()=>{const w=__wh,G=w.G;w.closeOv();G.help=false;w.startRush(false);G.phaseT=1e4;})()"),
  ('robots at work', f"(()=>{{{FLOOR}}})()"),
  ('Clank sorting', f"""(()=>{{{PUT}G.stars=1e6;G.batch=12;w.syncBord();G.cards.clank=2;const kp=w.knownProds();G.box=[];
     for(let i=0;i<60;i++)G.box.push([kp[(i*7)%kp.length],1+(i%3)]);w.setPanel('tray');}})()"""),
  ('card up (How to play)', None),
  ('store open', f"(()=>{{{PUT}w.storeSlide(1);}})()"),
  ('photo mode', f"(()=>{{{PUT}w.photoOpen();}})()"),
  ('GIF on screen (robots at work)', f"(()=>{{{FLOOR}w.photoOpen();w.recStart(600,false);}})()"),
  ('GIF whole floor (robots at work)', f"(()=>{{{FLOOR}w.photoOpen();w.recStart(600,true);}})()"),
  ('page hidden', f"(()=>{{{PUT}__idle.hide(true);}})()"),
]

async def open_state(p, js):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': 411, 'height': 829}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.evaluate('localStorage.clear()')
    await pg.add_init_script(INIT); await pg.reload(); await pg.wait_for_function('!!window.__wh')
    await pg.wait_for_timeout(1500)
    if js: await pg.evaluate(js)
    await pg.wait_for_timeout(3000)
    return b, ctx, pg, errs

async def pass1(p, js):
    b, ctx, pg, errs = await open_state(p, js)
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Performance.enable')
    met = lambda: cdp.send('Performance.getMetrics')
    m0 = {x['name']: x['value'] for x in (await met())['metrics']}; s0 = await pg.evaluate(SNAP); c0 = chrome_cpu()
    await pg.wait_for_timeout(SECS * 1000)
    m1 = {x['name']: x['value'] for x in (await met())['metrics']}; s1 = await pg.evaluate(SNAP); c1 = chrome_cpu()
    await b.close()
    k = 60 / SECS; d = {x: round((s1[x] - s0[x]) * k) for x in s0}
    d['timers'] = d.pop('tmo') + d.pop('ivl'); d['wakeups'] = d['raf'] + d['timers']
    d['all_cpu_ms'] = round((c1 - c0) * 1000 * k)
    d['task_ms'] = round((m1['TaskDuration'] - m0['TaskDuration']) * 1000 * k)
    d['script_ms'] = round((m1['ScriptDuration'] - m0['ScriptDuration']) * 1000 * k)
    d['layouts'] = round((m1['LayoutCount'] - m0['LayoutCount']) * k)
    d['styles'] = round((m1['RecalcStyleCount'] - m0['RecalcStyleCount']) * k)
    d['heap_mb'] = round(m1['JSHeapUsedSize'] / 1048576, 1); d['heap_growth_mb'] = round((m1['JSHeapUsedSize'] - m0['JSHeapUsedSize']) / 1048576, 1)
    if errs: d['errors'] = errs[:2]
    return d

async def pass2(p, js):
    b, ctx, pg, errs = await open_state(p, js)
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Profiler.enable')
    await cdp.send('Profiler.startPreciseCoverage', {'callCount': True, 'detailed': False})
    await cdp.send('Profiler.takePreciseCoverage'); r0 = await pg.evaluate(SNAP)
    secs = SECS / 2
    await pg.wait_for_timeout(secs * 1000)
    cov = (await cdp.send('Profiler.takePreciseCoverage'))['result']; r1 = await pg.evaluate(SNAP)
    await b.close()
    k = 60 / secs; counts = {}
    for sc in cov:
        u = sc['url']
        if not (u.endswith('.html') or 'game.js' in u): continue
        for f in sc['functions']:
            n = f['ranges'][0]['count']; name = f['functionName'] or f"(anon@{f['ranges'][0]['startOffset']})"
            if n: counts[name] = counts.get(name, 0) + round(n * k)
    wakes = round(((r1['raf'] + r1['tmo'] + r1['ivl']) - (r0['raf'] + r0['tmo'] + r0['ivl'])) * k)
    return {'wakeups': wakes, 'calls': dict(sorted(counts.items(), key=lambda x: -x[1]))}

async def main():
    out = {}
    async with async_playwright() as p:
        for name, js in STATES:
            if ONLY and ONLY not in name: continue
            a = await pass1(p, js); c = await pass2(p, js)
            a['drawBots'] = c['calls'].get('drawBots', 0); a['drawRobot'] = c['calls'].get('drawRobot', 0)
            out[name] = {'m': a, 'cov': c}
            print(name, json.dumps(a), flush=True)
            json.dump(out, open(OUT, 'w'), indent=0)
    json.dump(out, open(OUT, 'w'), indent=0)
asyncio.run(main())
