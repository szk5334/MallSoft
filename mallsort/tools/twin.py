# Two builds side by side: the same scripted sessions, Math.random seeded and the clock faked, the game stepped in game
# time with its own loop stopped; the state's hash compared after every step. Two builds that play alike agree to the
# last step; the first step they part at is printed with what differs.
#   python3 tools/twin.py URL_A URL_B [scenario …]     (SR_ROOT serves both, as for the tests)
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME, AUTO

FROZEN = """(()=>{let a=1>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};window.__seed=s=>{a=s>>>0};
 window.__T=0;performance.now=()=>window.__T;window.requestAnimationFrame=()=>0;})()"""

# the state as a string: the save (less its version, the timers switch and the papers, the first picked as the page loads), the counter, the rush, the robots (not which panel shows: the open Shop keeps its orders list)
# the save's fields the rewrite took out on purpose (save version 57) are left out on both sides (GONE: names, or paths
# like 'tidy.parts'); the state is written with its keys sorted, and a key whose value is empty (null, 0, false, '',
# [] or {}) is left out, so a field made at the start and one made when first needed read alike
GONE = ['sb', 'tidy.parts']
STATE = """(()=>{const w=__wh,G=w.G;const g=JSON.parse(JSON.stringify(G));delete g.v;delete g.notime;delete g.papers;
 for(const f of %s){const p=f.split('.');let o=g;for(let i=0;i<p.length-1&&o;i++)o=o[p[i]];if(o)delete o[p[p.length-1]]}
 const canon=v=>{if(Array.isArray(v))return v.map(canon);if(v&&typeof v==='object'){const o={};for(const k of Object.keys(v).sort()){const c=canon(v[k]);if(c==null||c===0||c===false||c===''||(Array.isArray(c)&&!c.length)||(typeof c==='object'&&!Array.isArray(c)&&!Object.keys(c).length))continue;o[k]=c}return o}return v};
 const bots=[G.bot,G.bot3,...(G.xbots||[])].filter(Boolean).map(b=>[+b.x.toFixed(4),+b.y.toFixed(4),b.carry,b.mode,b.cnt||0]);
 const hs=(w.HS||[]).map(h=>[h.open,h.cd,h.cust&&JSON.stringify(canon(h.cust))]);
 const rs=w.RS?JSON.stringify(canon(JSON.parse(JSON.stringify(w.RS,(k,v)=>v instanceof Element?null:v)))):'';
 return JSON.stringify([canon(g),bots,hs,rs])})()"""

DRIVE = r"""
window.__drive=(steps)=>{const w=__wh;for(let s=0;s<steps;s++){const G=w.G;window.__T+=1000/60;
  if(w.ovOpen()){w.closeOv();continue}
  if(G.phase==='stock'&&isFinite(G.phaseT)&&G.phaseT>4){w.startRush(false);continue}
  if(G.phase==='stock'&&!isFinite(G.phaseT)){w.startRush(false);continue}
  if(G.phase==='sum'){w.afterSummary();continue}
  if(G.phase==='down'){w.openOrder();continue}
  if(G.phase==='rush'&&s%45===0){w.HS.forEach((h,i)=>{const c=h.cust;if(!c)return;G.hand=[];for(const o of c.order)for(let j=o.got;j<o.n;j++)G.hand.push(o.p);w.serveAt(i)})}
  w.tick(1,1/60)}};"""

SCENARIOS = {
  # the bench's floor: three bays, six robots, racks, beacons, a messy floor and a full box, put away
  'bench': ("""(()=>{__seed(1);const w=__wh;w.newGame();const G=w.G;w.closeOv();G.help=false;
 G.stars=1e7;G.batch=12;w.syncBord();for(let i=0;i<14;i++)w.growFloor();
 G.cards.clunk=6;w.hireBot();G.cards.clink=5;w.hireClink();w.ensureBayCards();
 for(const b of [2,3])for(const k of ['clunk','clink']){G.cards[k+b]=k==='clunk'?6:4;w.hireBayBot(k+b)}
 G.cards.lifts=1;G.cards.stacks=5;G.cards.arms=5;
 const kp=w.knownProds().slice(0,24),R=Math.random;
 for(let k=0;k<w.FN;k++){if(w.botSq(k)||G.items[k]!==-1)continue;if(R()<0.6){G.items[k]=kp[(R()*kp.length)|0];G.cnt[k]=1+((R()*3)|0)}}
 let racks=0;for(let k=0;k<w.FN&&racks<4;k+=29){if(w.botSq(k))continue;G.shelf[k]=1;if(G.items[k]<0){G.items[k]=kp[racks];G.cnt[k]=5}racks++}
 const seen=new Set();let bc=0;for(let k=3;k<w.FN&&bc<3;k+=37){const v=G.items[k];if(v>=0&&!G.shelf[k]&&!seen.has(w.colOf(v))){seen.add(w.colOf(v));w.bcnSet(k,true);bc++}}
 G.box=[];for(let i=0;i<40;i++)G.box.push([kp[(R()*kp.length)|0],1+((R()*3)|0)]);
 G.phase='stock';G.phaseT=1e9;w.tidyReset();})()""", "__wh.tick(1,1/60)", 1500, 50),
  # a shop played through its days: deliveries, put-aways, rushes served, summaries, days off, seasons, the museum
  'shop': ("""(()=>{__seed(7);const w=__wh;w.newGame();const G=w.G;w.closeOv();G.help=false;G.stars=300;
 G.cards.clunk=3;w.hireBot();G.cards.clink=2;w.hireClink();})()""", "__drive(1)", 60 * 60 * 14, 600),
  # the shop from day 4: seasons, tables, the Grapevine, the Head start, the museum
  'seasons': ("""(()=>{__seed(11);const w=__wh;w.newGame();const G=w.G;w.closeOv();G.help=false;G.stars=5000;G.rounds=8;G.level=12;
 G.cards.clunk=4;w.hireBot();G.cards.clink=3;w.hireClink();G.cards.grape=3;G.cards.head=1;})()""", "__drive(1)", 60 * 60 * 14, 600),
}

STATE = STATE % json.dumps(GONE)

async def play(p, url, name):
    setup, step, n, every = SCENARIOS[name]
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': 411, 'height': 829}, device_scale_factor=2, has_touch=True)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.add_init_script('localStorage.clear()'); await pg.add_init_script(FROZEN); await pg.add_init_script(AUTO)
    await pg.goto(url); await pg.wait_for_function('!!window.__wh')
    await pg.evaluate(DRIVE); await pg.evaluate(setup)
    # one synchronous run, so nothing the browser does between calls (image loads, timers) can draw a random number
    out = await pg.evaluate("((n,every)=>{const st=()=>%s;const out=[st()];for(let i=0;i<n;i+=every){for(let j=0;j<every;j++){%s}out.push(st())}return out})(%d,%d)" % (STATE, step, n, every))
    await b.close()
    return out, errs

def first_diff(a, b):
    i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return a[max(0, i - 80):i + 120], b[max(0, i - 80):i + 120]

async def main():
    A, B = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or list(SCENARIOS)
    async with async_playwright() as p:
        bad = 0
        for name in names:
            (sa, ea), (sb, eb) = await asyncio.gather(play(p, A, name), play(p, B, name))
            every = SCENARIOS[name][3]
            d = next((i for i in range(min(len(sa), len(sb))) if sa[i] != sb[i]), None)
            if d is None and len(sa) == len(sb):
                g = json.loads(sa[-1])[0]; info = f"rounds {g.get('rounds')}, level {g.get('level')}, served {g.get('served')}, stars {g.get('stars')}"
                print(f'{name}: same over {len(sa)} checkpoints ({info})' + (f'; errors A {ea[:1]} B {eb[:1]}' if ea or eb else ''))
            else:
                bad += 1; x, y = first_diff(sa[d], sb[d])
                print(f'{name}: PARTS at step {d * every} (checkpoint {d}){"; errors A " + str(ea[:1]) + " B " + str(eb[:1]) if ea or eb else ""}\n  A …{x}…\n  B …{y}…')
        print('twin: %d of %d alike' % (len(names) - bad, len(names)))
asyncio.run(main())
