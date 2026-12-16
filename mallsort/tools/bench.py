# How much work the game does: a Shop on a three-bay floor (21 columns) with all six robots at their top levels, shelf
# racks with piles, beacons, a messy floor and a full box, during a put-away.
#   python3 tools/bench.py [URL]       (default: SR_URL, as the tests; SR_ROOT serves it the same way)
# Part 1 steps the game in game time with its own loop stopped, Math.random seeded and the clock faked, so every build
# does the same work from the same start: it reports the time a game step and a drawing take, how often the still floor
# is painted, and a hash of where everything ends up (two builds that play alike end on the same hash).
# Part 2 plays the same floor in real time for 20 s with Chrome's profiler on and reports where the time goes.
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME, URL as URL0
URL = sys.argv[1] if len(sys.argv) > 1 else URL0
STEPS, SEED = int(os.environ.get('SR_BENCH_STEPS', 3600)), 20261209
DRAW = os.environ.get('SR_BENCH_DRAW', '1') != '0' # SR_BENCH_DRAW=0: game steps only

FROZEN = """(()=>{let a=%d>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};window.__seed=s=>{a=s>>>0};
 const real=performance.now.bind(performance);window.__REAL=real;window.__T=0;performance.now=()=>window.__T;
 window.requestAnimationFrame=()=>0;})()""" % SEED
SEEDED = """(()=>{let a=%d>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};})()""" % SEED

# the floor: 14 columns bought, the six robots at their tops, Robot lifts, 4 shelf racks, 3 beacons, 60% of the storage
# floor in piles of 1–3 of 24 lines, 40 piles in the box
SETUP = """(()=>{if(window.__seed)__seed(1);const w=__wh;w.newGame();const G=w.G;w.closeOv();G.help=false;
 G.stars=1e7;G.batch=12;w.syncBord();for(let i=0;i<14;i++)w.growFloor();
 G.cards.clunk=6;w.hireBot();G.cards.clink=5;w.hireClink();w.ensureBayCards();
 for(const b of [2,3])for(const k of ['clunk','clink']){G.cards[k+b]=k==='clunk'?6:4;w.hireBayBot(k+b)}
 G.cards.lifts=1;G.cards.stacks=5;G.cards.arms=5;
 const kp=w.knownProds().slice(0,24),R=Math.random;
 for(let k=0;k<w.FN;k++){if(w.botSq(k)||G.items[k]!==-1)continue;if(R()<0.6){G.items[k]=kp[(R()*kp.length)|0];G.cnt[k]=1+((R()*3)|0)}}
 let racks=0;for(let k=0;k<w.FN&&racks<4;k+=29){if(w.botSq(k))continue;G.shelf[k]=1;if(G.items[k]<0){G.items[k]=kp[racks];G.cnt[k]=5}racks++}
 const seen=new Set();let bc=0;for(let k=3;k<w.FN&&bc<3;k+=37){const v=G.items[k];if(v>=0&&!G.shelf[k]&&!seen.has(w.colOf(v))){seen.add(w.colOf(v));w.bcnToggle(k);bc++}}
 G.box=[];for(let i=0;i<40;i++)G.box.push([kp[(R()*kp.length)|0],1+((R()*3)|0)]);
 G.phase='stock';G.phaseT=1e9;w.tidyReset();w._prof.dirty();
 return {W:w.W,FN:w.FN,robots:[G.bot,G.bot3,...G.xbots].length,piles:G.items.filter(v=>v>=0).length}})()"""

STEP = """((draw,n)=>{__seed(2);const w=__wh,G=w.G,P=w._prof,real=window.__REAL,st=[],dr=[];const p0=P.paintN,d0=P.drawN,s0=P.scrN||0,mins=[];
 for(let i=0;i<n;i++){window.__T+=1000/60;const a=real();w.tick(1,1/60);const b=real();if(draw)P.draw();const c=real();st.push(b-a);dr.push(c-b);if(i%%3600===3599)mins.push(+(st.slice(-3600).reduce((x,y)=>x+y,0)).toFixed(1))}
 const q=(a,f)=>{const s=a.slice().sort((x,y)=>x-y);return +s[Math.min(s.length-1,Math.floor(f*s.length))].toFixed(3)};
 const avg=a=>+(a.reduce((x,y)=>x+y,0)/a.length).toFixed(3);
 const bots=[G.bot,G.bot3,...G.xbots].map(b=>[+b.x.toFixed(3),+b.y.toFixed(3),b.carry]);
 const s=JSON.stringify([G.items,G.cnt,G.box,G.bcn,G.shelf,bots,G.stars]);let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}
 return {mins,step:{avg:avg(st),p95:q(st,0.95),max:q(st,1)},draw:{avg:avg(dr),p95:q(dr,0.95),max:q(dr,1)},drawings:P.drawN-d0,paints:P.paintN-p0,screens:P.scrN==null?'-':P.scrN-s0,
   sorted:w.TD.n,boxLeft:G.box.reduce((a,b)=>a+Math.max(0,b[1]),0),hash:(h>>>0).toString(16)}})(%s,%d)"""

# a CPU profile's time by function: self, and total (inclusive) for the names asked
def tally(prof, names=()):
    nodes = {n['id']: n for n in prof['nodes']}; parent = {}
    for n in prof['nodes']:
        for c in n.get('children', []): parent[c] = n['id']
    self_t, incl = {}, {}
    for s, dt in zip(prof['samples'], prof['timeDeltas']):
        n = nodes[s]; k = n['callFrame']['functionName'] or '(anonymous)'; self_t[k] = self_t.get(k, 0) + dt
        seen = set(); i = s
        while i is not None:
            f = nodes[i]['callFrame']['functionName']
            if f in names and f not in seen: seen.add(f); incl[f] = incl.get(f, 0) + dt
            i = parent.get(i)
    return self_t, incl

STEP_FNS = ('update', 'draw', 'stepBot', 'botPlan', 'clinkPlan', 'clinkBest', 'clinkHome', 'rackBest', 'tidyEval', 'tidyWorth', 'clinkGather',
            'digLook', 'floorChanged', 'floorSig', 'backorderCheck', 'cardStep', 'boxForBots', 'clusters', 'bfsFrom', 'tryMoves',
            'gatherWith', 'gatherNear', 'partsOn', 'clinkMoves', 'clinkRelocations', 'clinkSplits', 'otherSrc', 'nearerBot', 'hud', 'storeHud')

FRAME_FNS = ('frame', 'update', 'draw', 'hud', 'storeHud', 'dockFrame', 'renderDock', 'fxFrame', 'comboHud', 'runHud', 'stepBot', 'tidyEval',
             'floorChanged', 'mmDraw', 'drawRobot', 'drawTidy', 'drawSpot', 'drawField', 'digLook', 'cardStep', 'pressStep', 'syncW', 'wideStep')

async def part1(p):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': 411, 'height': 770}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL); await pg.evaluate('localStorage.clear()')
    await pg.add_init_script(FROZEN); await pg.reload(); await pg.wait_for_function('!!window.__wh')
    info = await pg.evaluate(SETUP)
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', {'interval': 100})
    await cdp.send('Profiler.start')
    r = await pg.evaluate(STEP % ('true' if DRAW else 'false', STEPS))
    prof = (await cdp.send('Profiler.stop'))['profile']
    await b.close()
    self_t, incl = tally(prof, STEP_FNS)
    r['incl'] = {k: round(incl[k] / 1000, 1) for k in STEP_FNS if k in incl}
    r['self'] = [(k, round(v / 1000, 1)) for k, v in sorted(self_t.items(), key=lambda x: -x[1])[:15] if k != '(idle)']
    return info, r, errs

async def part2(p):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': 411, 'height': 770}, device_scale_factor=2.625, is_mobile=True, has_touch=True)
    pg = await ctx.new_page()
    await pg.goto(URL); await pg.evaluate('localStorage.clear()')
    await pg.add_init_script(SEEDED); await pg.reload(); await pg.wait_for_function('!!window.__wh')
    await pg.evaluate(SETUP)
    cdp = await ctx.new_cdp_session(pg)
    await cdp.send('Performance.enable')
    met = lambda: cdp.send('Performance.getMetrics')
    await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', {'interval': 200})
    m0 = {x['name']: x['value'] for x in (await met())['metrics']}
    d0 = await pg.evaluate('__wh._prof.drawN'); await cdp.send('Profiler.start')
    await pg.wait_for_timeout(20000)
    prof = (await cdp.send('Profiler.stop'))['profile']; d1 = await pg.evaluate('__wh._prof.drawN')
    m1 = {x['name']: x['value'] for x in (await met())['metrics']}
    await b.close()
    mets = {k: round(m1[k] - m0[k], 3) for k in ('TaskDuration', 'ScriptDuration', 'LayoutDuration', 'RecalcStyleDuration', 'LayoutCount', 'RecalcStyleCount') if k in m1}
    self_t, incl = tally(prof, FRAME_FNS)
    total = sum(self_t.values()); busy = total - self_t.get('(idle)', 0)
    top = sorted(((k, v) for k, v in self_t.items() if k != '(idle)'), key=lambda x: -x[1])[:25]
    return {'busy%': round(100 * busy / total, 1), 'drawings/s': round((d1 - d0) / 20, 1), 'metrics': mets,
            'incl': {k: round(incl[k] / 1000, 1) for k in FRAME_FNS if k in incl},
            'top': [(k, round(v / 1000, 1), round(100 * v / total, 1)) for k, v in top]}

async def main():
    async with async_playwright() as p:
        info, r, errs = await part1(p)
        print('floor:', info)
        print(f"part 1 ({STEPS} steps of 1/60 s): step ms {r['step']}  draw ms {r['draw']}")
        print(f"   game steps' time, minute by minute (ms): {r['mins']}")
        print(f"   drawings {r['drawings']} (the screen's canvas {r['screens']})  still-floor paints {r['paints']}  sorted {r['sorted']}  box left {r['boxLeft']}  hash {r['hash']}")
        print('   time inside (ms):', r['incl'])
        print('   most self time (ms):', r['self'])
        if errs: print('   page errors:', errs[:3])
        if os.environ.get('SR_BENCH_PROFILE', '1') != '0':
            q = await part2(p)
            print(f"part 2 (20 s real time): main thread busy {q['busy%']}%  drawings/s {q['drawings/s']}")
            print('   page metrics over the 20 s (s, or counts):', q['metrics'])
            print('   time inside (ms):', q['incl'])
            for k, ms, pc in q['top']: print(f"   {ms:8.1f} ms {pc:5.1f}%  {k}")
asyncio.run(main())
