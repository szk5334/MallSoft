# Reference screenshots and outputs, deterministic: the page's clock is virtual (performance.now, Date, timers and animation
# frames all run off it, pumped by this script), Math.random is seeded, and CSS animations are frozen on a stopped
# timeline and then set to their end (or, for the 📷 chip, to the moment it's fully in). Two builds that draw alike give
# identical pixels and identical photo and GIF bytes.
#   python3 refshots.py URL OUTDIR
import asyncio, base64, hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'))
from lib import async_playwright, CHROME, ICTEXT
URL, OUT = sys.argv[1], sys.argv[2]
ONLY = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)

VIRT = r"""(()=>{let a=20261215>>>0;Math.random=()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
 const V=window.__V={t:1000,q:[],tm:new Map(),id:1};
 performance.now=()=>V.t;
 const RD=Date,D0=Date.UTC(2026,11,15,18,0,0);
 class VD extends RD{constructor(...a){if(a.length)super(...a);else super(D0+V.t)}static now(){return D0+V.t}}
 window.Date=VD;
 window.requestAnimationFrame=cb=>{const id=V.id++;V.q.push([id,cb]);return id};
 window.cancelAnimationFrame=id=>{V.q=V.q.filter(x=>x[0]!==id)};
 window.setTimeout=(f,ms,...x)=>{const id=V.id++;V.tm.set(id,{at:V.t+Math.max(0,+ms||0),f,x,rep:0});return id};
 window.setInterval=(f,ms,...x)=>{const id=V.id++;V.tm.set(id,{at:V.t+Math.max(1,+ms||0),f,x,rep:Math.max(1,+ms||0)});return id};
 window.clearTimeout=window.clearInterval=id=>{V.tm.delete(id)};
 V.fire=()=>{for(let n=0;n<10000;n++){let best=null;for(const [id,e] of V.tm)if(e.at<=V.t&&(!best||e.at<best[1].at||(e.at===best[1].at&&id<best[0])))best=[id,e];
   if(!best)return;const [id,e]=best;if(e.rep)e.at+=e.rep;else V.tm.delete(id);if(typeof e.f==='function')e.f(...e.x)}};
 V.pump=ms=>{const end=V.t+ms;while(V.t<end-1e-9){V.t=Math.min(end,V.t+1000/60);V.fire();const q=V.q;V.q=[];for(const [,cb] of q)cb(V.t)}V.fire()};
 V.until=(f,max)=>{const end=V.t+max;while(!f()&&V.t<end)V.pump(1000/60);return f()};
 navigator.canShare=()=>true;navigator.share=async d=>{window.__shared=d.files[0]};
 let h;Object.defineProperty(window,'__wh',{configurable:true,get(){return h},set(v){h=v;try{v.draftAuto=true}catch(e){}}});
})()"""

CLOSE = "__wh.closeOv();"
BLANK = """const w=__wh,G=w.G;w.closeOv();G.items.fill(-1);G.cnt.fill(0);G.shelf.fill(0);G.box=[];G.hand=[];G.hot=null;G.hotD=null;
  G.phase='stock';G.phaseT=Infinity;G.stars=500;G.need=1e9;G.xp=0;G.pending=0;G.tidy.live=0;G.rounds=4;G.batch=Math.max(G.batch,4);
  w.HS.forEach(h=>{h.cust=null;h.cd=999});"""
WIDE = """const w=__wh,G=w.G;w.closeOv();G.help=false;G.stars=1e6;G.batch=12;w.syncBord();for(let i=0;i<14;i++)w.growFloor();
 G.cards.clunk=1;w.hireBot();G.cards.clink=1;w.hireClink();w.ensureBayCards();
 const kp=w.knownProds().slice(0,12);let i=0;for(let k=0;k<w.FN;k++){if(w.botSq(k)||G.items[k]!==-1)continue;if(i++%3===0){G.items[k]=kp[i%kp.length];G.cnt[k]=2}}
 G.box=[];for(let j=0;j<12;j++)G.box.push([kp[j],2]);G.phase='stock';G.phaseT=1e9;w.tidyReset();w._prof.dirty();"""
NEARLY = """const s={};let q=0,p=-1;
  for(let i=0;i<480;i++){const d=w.dec(i);if(d&&w.GLC[d.g]===7){p=i;break}}const miss=w.musKey(p);
  for(let gi=0;gi<96;gi++) if(w.GLC[gi]===7) for(let b=0;b<11;b++) if(b*128+gi!==miss) s[b*128+gi]={sh:[1,2,3,4].slice(0,1+((gi+b)%4)),q:++q,at:2,d:7,c:3,st:24};
  w.albRec={n:G.shop,q,s};"""
MOM = """const id=(c,g)=>w.wholeId(c,g,0);w.MKEEP=null;w.chipHide();G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];
  w.tidyReset();w.TD.t=0;w.tidyEval(1);for(const [k,c,g] of [[15,7,1],[16,7,2],[17,7,3],[24,3,1]]){G.items[k]=id(c,g);G.cnt[k]=2}w.TD.cool.clear();w.TD.t=0;w.tidyEval(1);"""

# name, setup JS (run after the page has loaded and settled), ms of virtual time after it, then (optional) a click,
# and ms after the click; 'chip': the chip's CSS animations are set to fully in rather than finished
SCREENS = [
  ('howto', "", 800, None),
  ('putaway', CLOSE, 1200, None),
  ('box', "const w=__wh,G=w.G;w.closeOv();const kp=w.knownProds();const l=[];kp.slice(0,6).forEach((p,i)=>{for(let j=0;j<=i%3;j++)l.push(p)});w.toBox(l);w.setPanel('tray');", 1200, None),
  ('rush', "__wh.closeOv();__wh.startRush(false);", 6000, None),
  ('orders', "__wh.closeOv();__wh.startRush(false);", 14000, None),
  ('store', "const w=__wh,G=w.G;w.closeOv();G.stars=400;", 300, '#stoB'),
  ('powerup', "const w=__wh,G=w.G;w.closeOv();G.pending=1;", 2500, None),
  ('season', "const w=__wh,G=w.G;w.closeOv();G.rounds=9;G.phase='sum';w.afterSummary();", 1500, None),
  ('album-page', f"{BLANK}{NEARLY}w.showAlbum(7);", 800, None),
  ('album-done', f"""{BLANK}{NEARLY}const pp=(()=>{{for(let i=0;i<480;i++){{const d=w.dec(i);if(d&&w.GLC[d.g]===7&&!w.albRec.s[d.b*128+d.g])return i}}}})();
     const res=w.musNote(pp,2,10);w.albIn(pp,res,document.querySelector('#stoB'));""", 2600, None),
  ('album-done-card', f"""{BLANK}{NEARLY}const pp=(()=>{{for(let i=0;i<480;i++){{const d=w.dec(i);if(d&&w.GLC[d.g]===7&&!w.albRec.s[d.b*128+d.g])return i}}}})();
     const res=w.musNote(pp,2,10);w.albIn(pp,res,document.querySelector('#stoB'));""", 5200, None),
  ('photo', "__wh.closeOv();__wh.photoOpen();", 600, None),
  ('photo-wide', f"{WIDE}w.photoOpen();", 600, None),
  ('chip', f"{BLANK}{MOM}", 'chip', None),
  ('menu', CLOSE, 300, '#menuB'),
  ('robots', WIDE, 3000, None),
]
SETTLE = """(mode=>{for(const a of document.getAnimations()){const n=a.constructor.name;if(n!=='CSSAnimation'&&n!=='CSSTransition')continue;
  const e=a.effect.getComputedTiming();if(mode==='chip'&&a.effect.target&&a.effect.target.id==='phC'){a.currentTime=(e.delay||0)+Math.min(e.activeDuration,600);continue}
  if(isFinite(e.endTime))a.currentTime=e.endTime}})"""

OUTPUTS = r"""(async()=>{const w=__wh,G=w.G,V=__V,out={};
  const b64=b=>new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result.split(',')[1]);f.readAsDataURL(b)});
  const png=c=>new Promise(r=>c.toBlob(r,'image/png'));
  %s
  return out})()"""
OUT_PHOTO = f"""{WIDE}V.pump(2000);out.photo=await b64(await png(w.floorShot(2,false)));out.photoWhole=await b64(await png(w.floorShot(2,true)));"""
OUT_MOMENT = f"""{BLANK}{MOM}const m=w.MKEEP;let done=false;w.momentGIF(m,()=>{{done=true}});V.until(()=>done,30000);out.momentGif=await b64(m.gif);out.momentSnap=await b64(await png(m.snap));"""
OUT_REC = f"""{WIDE}V.pump(1500);w.photoOpen();w.recStart(5,%s);V.pump(6000);document.querySelector('#rgS').click();V.pump(100);out.rec=await b64(window.__shared);w.closeOv();"""
OUT_DONE = f"""{BLANK}{NEARLY}let gif=null;w.doneGIF(7,b=>{{gif=b}});V.until(()=>!!gif,60000);out.doneGif=await b64(gif);"""

async def page(p, w, h):
    b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, service_workers='block')
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    # one load, seeded from its first line: storage cleared before the game reads it, so no earlier page's save is there
    await pg.add_init_script('localStorage.clear()'); await pg.add_init_script(VIRT); await pg.add_init_script(ICTEXT)
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', {'playbackRate': 0})
    await pg.goto(URL); await pg.wait_for_function('!!window.__wh')
    # the papers and fonts load in real time; the game's own time stands still meanwhile
    await pg.wait_for_timeout(1500); await pg.evaluate('document.fonts.ready.then(()=>__V.pump(500))')
    await pg.wait_for_timeout(300); await pg.evaluate('__V.pump(200)')
    return b, pg, errs

async def main():
    res = {}
    async with async_playwright() as p:
        for w, h in [(411, 829), (360, 740)]:
            for name, js, ms, click in SCREENS:
                if ONLY and ONLY not in name: continue
                b, pg, errs = await page(p, w, h)
                if js: await pg.evaluate(f"(()=>{{{js}}})()")
                if ms == 'chip':
                    dur = await pg.evaluate("__wh.MKEEP?__wh.MKEEP.dur:1"); await pg.evaluate(f"__V.pump({int(dur * 1000) + 300})")
                else: await pg.evaluate(f"__V.pump({ms})")
                if click: await pg.evaluate(f"document.querySelector('{click}').click()"); await pg.evaluate("__V.pump(800)")
                await pg.evaluate(f"({SETTLE})('{'chip' if ms == 'chip' else ''}')"); await pg.evaluate("__V.pump(50)")
                await pg.wait_for_timeout(100)
                path = f'{OUT}/{name}-{w}.png'; await pg.screenshot(path=path)
                if errs: print(name, w, 'errors', errs[:2])
                await b.close()
        if not ONLY or 'out' in ONLY:
            for label, js in [('photo', OUT_PHOTO), ('moment', OUT_MOMENT), ('rec', OUT_REC.replace('%s', 'false')), ('recWhole', OUT_REC.replace('%s', 'true')), ('done', OUT_DONE)]:
                b, pg, errs = await page(p, 411, 829)
                o = await pg.evaluate(OUTPUTS.replace("%s", "{" + js + "}"))
                for k, v in o.items():
                    raw = base64.b64decode(v); ext = 'gif' if 'if' in k or k.startswith('rec') else 'png'
                    fn = f'{OUT}/out-{label}-{k}.{ext}'; open(fn, 'wb').write(raw); res[f'{label}-{k}'] = [len(raw), hashlib.sha1(raw).hexdigest()[:12]]
                if errs: print(label, 'errors', errs[:2])
                await b.close()
    json.dump(res, open(f'{OUT}/outputs.json', 'w'), indent=1); print(json.dumps(res))
asyncio.run(main())
