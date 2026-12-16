# Tidiness: a thing is sorted when all of it is on the floor in the fewest piles, all touching; colour patches,
# rainbow rows and Spotless get bigger moments. Every mode pays for a tidy floor (the Shop half).
from lib import *

SET = """(spec=>{const w=__wh,G=w.G;G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];for(const [k,p,n] of spec){G.items[k]=p;G.cnt[k]=n}})"""
async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        await g("__wh.wholeMin(99)")  # whole colors off for the older checks; they have checks of their own at the end
        ids = await g("(()=>{const w=__wh;return {a:w.wholeId(7,1,0),b:w.wholeId(7,2,0),x:w.wholeId(3,4,0),cap:w.capAt(0,w.wholeId(7,1,0))}})()")
        A, B, X, CAP = ids['a'], ids['b'], ids['x'], ids['cap']
        c(CAP >= 2, f"test setup: the stack cap {ids}")
        async def state(spec, pre=""):
            await g(f"({SET})([]);__wh.tidyReset();__wh.TD.log=[];__wh.tidyEval(1)")  # start from an empty floor, silently
            await g(f"({SET})({spec});{pre}")
            # evaluated and read in one step: the game's frames between two steps can age a glow out (0.9 s), as on a slow first frame
            return await g("(__wh.tidyEval(1),{sorted:[...__wh.TD.sorted],log:__wh.TD.log.slice(),glow:__wh.TD.glow.length,fx:__wh.TD.fx.length,c:__wh.TD.glow[0]&&__wh.TD.glow[0].c,n:__wh.TD.n,of:__wh.TD.of})")
        # sorted: a full pile and a partial one, touching
        await g(f"({SET})([])")
        r = await state(f"[[0,{A},{CAP}],[1,{A},2]]")
        col = await g(f"__wh.COLS[__wh.colOf({A})]")
        c(A in r['sorted'] and r['log'] == ['sorted'] and r['fx'] > 0 and r['c'] == col, f"two touching piles, fewest possible: sorted, sparkles in its colour {r['log']} {r['c']} {col}")
        r = await g("[__wh.G.phase,__wh.G.stars,__wh.G.tidy.live,__wh.TD.score]")
        c(r[1] == 500 + r[2] and (r[2] == r[3] if r[0] == 'stock' else r[2] == 0), f"in the Shop too: while putting away, the stars show the floor's score; otherwise they don't move {r}")
        r = await g(f"(()=>{{const w=__wh,G=w.G,TD=w.TD,ph=G.phase,s0=G.stars-G.tidy.live;G.tidy.live=0;G.tidy.at=-1;G.stars=s0;G.phase='down';TD.t=0;w.tidyEval(1);const a=G.stars-s0;G.phase='stock';TD.t=0;w.tidyEval(1);const b=G.stars-s0;G.phase='rush';TD.t=0;w.tidyEval(1);const c=[w.ovOpen(),G.tidy.live,G.stars-s0];w.closeOv();G.phase='stock';TD.t=0;w.tidyEval(1);const d=G.stars-s0;G.phase=ph;return [a,b,c,d]}})()")
        c(r[0] == 0 and r[1] > 0 and r[2] == [False, 0, r[1]] and r[3] == r[1], f"the Shop: nothing on a day off; live while putting away; banked as the rush opens (no card); the same round never pays twice {r}")
        sq4 = "[[0,__wh.wholeId(0,4,0),2],[1,__wh.wholeId(0,9,0),2],[7,__wh.wholeId(5,4,0),2],[8,__wh.wholeId(5,9,0),2]]"
        r = await state(sq4)
        r = await g("(()=>{const w=__wh,G=w.G,ph=G.phase;G.phase='stock';G.tidy.at=-1;w.TD.t=0;w.tidyEval(1);const a=[G.tidy.live,w.TD.parts.sorted[0],w.TD.parts.spotless[0]];G.stars-=G.tidy.live;G.tidy.live=0;G.phase=ph;return a})()")
        c(r == [11, 2, 5], f"the Shop pays half: the square worth 22★ at full pay is 11★ here, each part halved {r}")
        # not sorted: one more in hand; piles apart; more piles than needed
        r = await state(f"[[0,{A},{CAP}],[1,{A},2]]", f"__wh.G.hand=[{A}]")
        c(A not in r['sorted'] and not r['log'], f"one still in hand: not sorted {r['log']}")
        r = await state(f"[[0,{A},{CAP}],[20,{A},2]]")
        c(A not in r['sorted'], "piles that don't touch: not sorted")
        r = await state(f"[[0,{A},{CAP}],[8,{A},2]]")
        c(A not in r['sorted'], "piles touching only corner to corner: not sorted (up, down, left or right)")
        r = await state(f"[[0,{A},2],[1,{A},2],[2,{A},1]]")
        c(A not in r['sorted'], "three part-piles where two would do: not sorted")
        r = await state(f"[[0,{A},{CAP}],[1,{A},2]]", f"__wh.G.items[40]={A};__wh.G.cnt[40]=3;__wh.G.items[56]={A};__wh.G.cnt[56]=3".replace('56', '44'))
        c(A not in r['sorted'], "spare on a storage spot elsewhere: not sorted (the clearance rack doesn't count either way)")
        r = await state(f"[[0,{A},{CAP}],[1,{A},2],[44,{A},3]]")
        c(A in r['sorted'], "what's on the clearance rack doesn't stop a thing being sorted")
        # only putting things down sparkles
        r = await state(f"[[0,{A},2],[1,{A},2]]")
        await g(f"__wh.TD.log=[];__wh.G.items[1]=-1;__wh.G.cnt[1]=0;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[[...__wh.TD.sorted],__wh.TD.log.slice()]")
        c(A in r[0] and not r[1], f"sorted because a customer took a part-pile away: sorted, but no sparkle {r[1]}")
        # a colour patch: two pink things touching
        r = await state(f"[[0,{A},2],[1,{B},2]]")
        c(r['log'].count('patch') >= 1 and r['glow'] >= 2, f"two sorted pink things touching: the patch glows {r['log']} {r['glow']}")
        r = await state(f"[[0,{A},2],[1,{X},2]]")
        c('patch' not in r['log'], "different colours touching make no patch")
        # a picture patch: like items in different colours
        r = await state(f"[[0,__wh.wholeId(1,4,0),2],[1,__wh.wholeId(5,4,0),2]]")
        c('shape' in r['log'], f"two sorted things with the same picture in different colours, touching: a picture patch {r['log']}")
        r = await state(f"[[0,__wh.wholeId(1,4,0),2],[1,__wh.wholeId(5,9,0),2]]")
        c('shape' not in r['log'] and 'patch' not in r['log'], "different pictures and colours touching: no patch")
        # a family: placing a thing that links like items to the colours they touch glows them together
        RB, RK, BB, BA = "__wh.wholeId(0,4,0)", "__wh.wholeId(0,9,0)", "__wh.wholeId(5,4,0)", "__wh.wholeId(5,11,0)"
        r = await state(f"[[0,{RB},2],[1,{RK},2],[14,{BA},2],[30,{X},1],[33,{X},1]]")  # (an unsorted thing, so no Spotless)
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b),Object.fromEntries(__wh.TD.glow.map(x=>[x.k,x.c])),__wh.COLS[0],__wh.COLS[5]]")
        c(r[0] == ['family'] and r[1] == [0, 1, 7, 14] and r[2]['1'] == r[3] and r[2]['7'] == r[4], f"a blue bee put down under a red bee (beside a red key) and over a blue apple: bees, the red key and the blue apple glow together, each in its own colour {r[:3]}")
        GK = "__wh.wholeId(4,9,0)"  # (teal: the filler X is green)
        r = await state(f"[[0,{RB},2],[1,{RK},2],[2,{GK},2],[3,__wh.wholeId(4,2,0),2],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['family'] and r[1] == [0, 1, 2, 3, 7], f"the chain goes on link by link: blue bee, red bee, red key, teal key, teal anything {r}")
        r = await state(f"[[0,{RB},2],[1,{RK},2],[2,{RK},1],[3,{GK},2],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['shape'] and r[1] == [0, 7], f"the red key in two part-piles isn't sorted, so it's no link: only the bees glow {r}")
        r = await state(f"[[0,{RB},2],[1,{RK},{CAP}],[3,{GK},2],[4,{RK},1],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['shape'] and r[1] == [0, 7], f"a full pile of red keys and a part-pile across the floor: not sorted, no link {r}")
        # the colours in the chain have to be tidy too
        RP = "__wh.wholeId(0,2,0)"
        r = await state(f"[[0,{RB},2],[1,{RK},2],[20,{RP},2],[14,{BA},2],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['family'] and r[1] == [0, 1, 7, 14], f"a lone red thing across the floor isn't in red's biggest group, so the family leaves it out {r}")
        r = await state(f"[[0,{RB},2],[1,{RK},2],[2,{RP},2],[14,{BA},2],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['family'] and r[1] == [0, 1, 2, 7, 14], f"the same red thing beside the other reds: red is grouped, and the family reaches it {r}")
        r = await state(f"[[0,{RB},2],[1,{RK},2],[14,{BA},2],[30,{X},1],[33,{X},1],[40,__wh.wholeId(5,7,0),2]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("__wh.TD.log.slice()")
        c(r == ['family'], f"a lone blue thing across the floor doesn't stop the blue group linking {r}")
        r = await state(f"[[0,{RB},2],[1,{RK},2],[16,{RP},2],[17,__wh.wholeId(0,5,0),2],[18,__wh.wholeId(0,6,0),2],[14,{BA},2],[30,{X},1],[33,{X},1]]")
        await g(f"__wh.TD.log=[];__wh.TD.glow=[];__wh.G.items[7]={BB};__wh.G.cnt[7]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("[__wh.TD.log.slice(),[...new Set(__wh.TD.glow.map(x=>x.k))].sort((a,b)=>a-b)]")
        c(r[0] == ['family'] and r[1] == [0, 7, 14], f"a bigger red group (3) across the floor: the red bee's pair isn't red's scoring group, so the red key doesn't link; the bees and the blues do {r}")
        r = await state(f"[[0,__wh.wholeId(3,11,0),2],[1,{RK},2]]")
        await g(f"__wh.TD.log=[];__wh.G.items[2]={RK.replace('(0,9,0)','(5,9,0)')};__wh.G.cnt[2]=2;__wh.TD.t=0;__wh.tidyEval(1)")
        r = await g("__wh.TD.log.slice()")
        c(r == ['shape'], f"a blue key beside a red key with no red neighbours (a green apple beside it): a picture patch, not a family {r}")
        # rainbow rows, either way
        row = lambda cols: '[' + ','.join(f"[{x},__wh.wholeId({cc},{5 + x},0),1]" for x, cc in enumerate(cols)) + ']'
        r = await state(row([0, 1, 2, 3, 4, 5, 6]))
        c('rainbow' in r['log'], f"a row red → purple: rainbow {r['log']}")
        r = await state(row([7, 6, 5, 3, 2, 1, 0]))
        c('rainbow' in r['log'], "a row pink → red: rainbow")
        r = await state(row([0, 1, 2, 3, 4, 6, 5]))
        c('rainbow' not in r['log'], "out of order: no rainbow")
        r = await state(row([0, 1, 2, 3, 4, 5, 9]))
        c('rainbow' not in r['log'], "grey isn't in the rainbow")
        # Spotless
        r = await state(f"[[0,{A},2],[8,{X},2],[20,__wh.wholeId(5,9,0),1],[30,__wh.wholeId(1,10,0),3]]")
        c('spotless' in r['log'] and r['n'] == 4, f"four things of four colours, all sorted, apart: each colour is one group, so Spotless (links are a bonus, not a must) {r['log']}")
        r = await state(f"[[0,{A},2],[8,{X},2],[20,__wh.wholeId(5,9,0),1],[30,__wh.wholeId(1,10,0),3],[34,{B},2]]")
        c('spotless' not in r['log'], f"a second pink thing away from the first: pink isn't one group, so not Spotless {r['log']}")
        r = await state("[[0,__wh.wholeId(0,4,0),2],[1,__wh.wholeId(0,9,0),2],[7,__wh.wholeId(5,4,0),2],[8,__wh.wholeId(5,9,0),2]]")
        c('spotless' in r['log'] and r['n'] == 4 and r['of'] == 4, f"red bee, red key, blue bee, blue key in a square, all linked, nothing in hand or box: Spotless {r['log']}")
        r = await state(f"[[0,__wh.wholeId(0,4,0),2],[1,__wh.wholeId(0,9,0),2],[7,__wh.wholeId(5,4,0),2],[8,__wh.wholeId(5,9,0),2]]", f"__wh.G.box=[[{X},1]]")
        c('spotless' not in r['log'], "something left in the box: not Spotless")
        # the clearance rack is a place of its own: what's on it isn't part of the floor's colour groups
        sq = "[0,__wh.wholeId(0,4,0),2],[1,__wh.wholeId(0,9,0),2],[7,__wh.wholeId(5,4,0),2],[8,__wh.wholeId(5,9,0),2]"
        r = await state(f"[{sq},[42,__wh.wholeId(0,26,0),1]]")
        c('spotless' in r['log'], f"red things on the floor and a red thing on the rack, not touching: the rack counts on its own, so Spotless {r['log']}")
        # sliding by hand ("sliding similar colored objects or like items together should make the chime and
        # sparkle when it's appropriately tidy"): a shove that merges a thing into its fewest piles, or slides a sorted
        # thing up against its colour, sparkles like putting it down
        r = await state(f"[[0,{A},2],[2,{A},2]]")
        c(A not in r['sorted'], f"two part-piles apart: not sorted {r['log']}")
        r = await g(f"""(()=>{{const w=__wh;w.TD.log=[];w.digShove(0,[1,0]);w.digShove(1,[1,0]);w.TD.t=0;w.tidyEval(1);return [w.G.cnt[2],w.TD.sorted.has({A}),w.TD.log.slice()]}})()""")
        c(r[0] == 4 and r[1] and 'sorted' in r[2], f"shoved together and merged into one pile: sorted, and it sparkles {r}")
        r = await state(f"[[0,{A},{CAP}],[3,{B},{CAP}]]")
        c(A in r['sorted'] and B in r['sorted'] and 'patch' not in r['log'], f"two sorted things of one colour apart {r['log']}")
        r = await g("""(()=>{const w=__wh;w.TD.log=[];w.digShove(3,[-1,0]);w.TD.t=0;w.tidyEval(1);const a=w.TD.log.slice();w.digShove(2,[-1,0]);w.TD.t=0;w.tidyEval(1);return [a,w.TD.log.slice()]})()""")
        c(r[0] == [] and r[1] == ['patch'], f"slid along: nothing yet; slid up against its colour: the colour patch sparkles {r}")
        r = await g("""(()=>{const w=__wh;w.TD.log=[];w.digShove(1,[1,0]);w.TD.t=0;w.tidyEval(1);w.digShove(2,[-1,0]);w.TD.t=0;w.tidyEval(1);return w.TD.log.slice()})()""")
        c(r == [], f"slid away and straight back within 10 s: no second sparkle {r}")
        # cooldown: undone and sorted again within 10 s doesn't sparkle again
        await g("__wh.tidyReset();__wh.TD.log=[]"); await g(f"({SET})([]);__wh.tidyEval(1)")
        await g(f"({SET})([[0,{A},2]]);__wh.tidyEval(1);__wh.G.hand=[{A}];__wh.tidyEval(1);__wh.G.hand=[];__wh.tidyEval(1)")
        c(await g("__wh.TD.log.filter(x=>x==='sorted').length") == 1, "sorted, undone and sorted again within 10 s: one sparkle")
        # what was already tidy when you arrive doesn't sparkle
        await g(f"({SET})([[0,{A},2]]);__wh.tidyReset();__wh.TD.log=[];__wh.tidyEval(1)")
        c(await g("__wh.TD.log.length") == 0, "a floor that's already tidy on arrival doesn't sparkle")
        # the chip and the drawing
        await g(f"({SET})([[0,{A},{CAP}],[1,{A},2],[20,{X},1],[22,{X},1]]);__wh.tidyReset();__wh.tidyEval(1);__wh.TD.t=0;__wh.tidyEval(1)"); await pg.wait_for_timeout(200)
        r = await g("[__wh.TD.n,__wh.TD.of,document.querySelector('#hud').textContent.includes('1/2')]")
        c(r == [1, 2, False], f"sorted things are counted, but not shown {r}")
        # ---- the score at full pay (what the floor is worth, tidyWorth; the shop pays half of it, above)
        await g("__wh.closeOv();const G=__wh.G;G.phase='stock';G.phaseT=Infinity;G.need=1e9;G.tidy.live=0;G.tidy.at=-1")
        # tidiness is a live score, at full pay: what a tidy floor is worth, taken back when a scored pile or group
        # is broken up, so tidying again earns nothing new
        r = await g("""(()=>{const w=__wh,G=w.G,TD=w.TD,r=G,p=w.wholeId(7,1,0),q=w.wholeId(7,3,0),out=[];G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];
          const look=()=>{TD.cool.clear();TD.t=0;w.tidyEval(1)},s=()=>w.tidyWorth(),xp=()=>r.level*1e4+r.xp;w.tidyReset();look();
          let s0=s();G.items[0]=p;G.cnt[0]=3;look();out.push(s()-s0);                                    // a sorted thing: 1
          s0=s();G.items[1]=q;G.cnt[1]=3;look();out.push(s()-s0);                                         // a second pink thing beside it: 1 + a group of 2: 3
          const x0=xp();s0=s();
          for(let i=0;i<3;i++){G.items[1]=-1;G.cnt[1]=0;G.hand=[q,q,q];look();out.push(s()-s0);G.hand=[];G.items[1]=q;G.cnt[1]=3;look();out.push(s()-s0)}
          out.push(xp()-x0);
          G.items[1]=-1;G.cnt[1]=0;G.items[20]=q;G.cnt[20]=3;look();out.push(s()-s0);                     // the pink group split: sorted things only
          return out})()""")
        c(r[:2] == [1, 3], f"a sorted thing scores 1; a second pink thing beside it adds 1★ and the pink group 2★ {r[:2]}")
        c(r[2:8] == [-3, 0, -3, 0, -3, 0] and r[8] == 0, f"picking the pile up takes those 3 back, putting it back returns them, and the level count doesn't move {r[2:9]}")
        c(r[9] == -2, f"the same pile put down away from the other pink thing: the group's 2★ come off {r[9]}")
        r = await g("""(()=>{const w=__wh,G=w.G,TD=w.TD,id=(c,g)=>w.wholeId(c,g,0);G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];const look=()=>{TD.cool.clear();TD.t=0;w.tidyEval(1)};
          w.tidyReset();look();const s0=w.tidyWorth(),put=(k,p)=>{G.items[k]=p;G.cnt[k]=2};put(0,id(7,1));put(1,id(7,2));put(15,id(7,3));put(16,id(7,5));look();const a=w.tidyWorth()-s0;put(17,id(7,6));look();return [a,w.tidyWorth()-s0]})()""")
        c(r == [6, 8], f"two pink pairs apart: 4 sorted + only one pair scores (a tie counts once) = 6; a third pink beside the second pair: 5 sorted + that group of 3 = 8 {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,TD=w.TD;G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];const look=()=>{TD.cool.clear();TD.t=0;w.tidyEval(1)};
          w.tidyReset();look();const s0=w.tidyWorth();G.items[0]=w.wholeId(1,4,0);G.cnt[0]=2;G.items[1]=w.wholeId(5,4,0);G.cnt[1]=2;look();return w.tidyWorth()-s0})()""")
        c(r == 4, f"like items in two colours, touching: 1★ each and 2★ for the like-item group {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,TD=w.TD;G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];const look=()=>{TD.cool.clear();TD.t=0;w.tidyEval(1)};
          w.tidyReset();look();const row=[6,5,4,3,2,1,0].map(c=>w.wholeId(c,c+3,0));const s0=w.tidyWorth();row.forEach((p,x)=>{G.items[x]=p;G.cnt[x]=1});look();
          const a=w.tidyWorth()-s0;G.items[3]=-1;G.cnt[3]=0;G.hand=[row[3]];look();const b=w.tidyWorth()-s0;G.hand=[];G.items[3]=row[3];G.cnt[3]=1;look();return [a,b,w.tidyWorth()-s0,w.TD.log.slice(-3)]})()""")
        c(r[0] == 22 and r[1] == 6 and r[2] == 22 and 'rainbow' in r[3], f"a rainbow row of 7 sorted things, all on the floor: 7 + 5 + Spotless 10; one taken up: 6; back: 22 again {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,TD=w.TD,id=(c,g)=>w.wholeId(c,g,0),put=(k,p)=>{G.items[k]=p;G.cnt[k]=2};G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];const look=()=>{TD.cool.clear();TD.t=0;w.tidyEval(1)};
          w.tidyReset();look();const s0=w.tidyWorth();put(0,id(0,4));put(1,id(0,9));put(7,id(5,4));put(8,id(5,9));look();const a=[w.tidyWorth()-s0,w.TD.log.slice()];
          put(20,id(0,2));look();return [a,w.tidyWorth()-s0,w.TD.log.slice(-2)]})()""")
        c(r[0][0] == 22 and 'spotless' in r[0][1], f"red bee, red key, blue bee, blue key in a square: 4 sorted + red 2 + blue 2 + bees 2 + keys 2 = 12, Spotless +10 {r[0]}")
        c(r[1] == 13, f"a third red thing set apart: +1 for it, and Spotless comes off (-10): red isn't one group {r[1]}")
        await g(f"__wh.moment('patch',[0,1,2,3],7);__wh.moment('rainbow',[0,1,2,3,4,5,6]);__wh.moment('spotless',[0,1,2])"); await pg.wait_for_timeout(500)
        t = await g("__wh.ovOpen()")
        c(t is False, f"a rainbow row and Spotless sparkle and chime with no pop-up {t}")
        # Spotless glows when the last thing goes down from your hands, even if it came off the floor since the last look
        # (one taken off a stray pile and put on its own, quick)
        r = await g("""(()=>{const w=__wh,G=w.G,kp=w.knownProds(),cs=new Set(),ps=kp.filter(p=>!cs.has(w.colOf(p))&&cs.add(w.colOf(p))).slice(0,4),a=ps[0];
          G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];ps.forEach((p,i)=>{const k=w.ix(i*2,3);G.items[k]=p;G.cnt[k]=w.capAt(k,p)});G.items[0]=a;G.cnt[0]=1;
          w.tidyReset();w.TD.t=0;w.tidyEval(1);w.TD.log=[];w.floorTap(0,0);w.floorTap(0,2);w.TD.t=0;w.tidyEval(1);return[w.TD.log.includes('spotless'),w.TD.spot]})()""")
        c(r == [True, True], f"Spotless glows when it's reached by a quick move from one pile to another {r}")
        # the sparkles are drawn where they can be seen: the moving layer is showing, with something on it over the floor
        r = await g("""(()=>{const m=document.querySelector('#mv'),x=m.getContext('2d'),d=x.getImageData(0,0,m.width,m.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return[getComputedStyle(m).visibility,n>0]})()""")
        c(r == ['visible', True], f"while sparkles play, the layer they're drawn on shows {r}")
        await pg.screenshot(path=f"{SHOTS}/tidy.png")
        # ---- whole colors: 2+ lines of a color, every one sorted, all its piles one touching group: 5★, its glow
        await g("__wh.closeOv()"); await g(BLANK); await g("__wh.wholeMin(2)")
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,set=sp=>{G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];for(const[k,p,n]of sp){G.items[k]=p;G.cnt[k]=n}};
          const look=()=>{w.TD.cool.clear();w.TD.log=[];w.TD.t=0;w.tidyEval(1);return w.TD.log.slice()};const quiet=sp=>{set([]);w.tidyReset();w.TD.t=0;w.tidyEval(1);set(sp)};
          const P=[id(7,1,0),id(7,2,0),id(7,4,0)],X=id(3,4,0),o={};
          quiet([[0,P[0],2],[1,P[1],2],[20,X,1],[30,X,1]]);o.two=[look(),w.TD.glow.length,w.TD.fx.length,w.TD.glow[0].c,[...w.TD.whole]];
          o.worth=w.tidyWorth();quiet([[0,P[0],2],[1,P[1],2],[20,X,1],[30,X,1]]);G.box=[[P[2],1]];o.box=[look(),[...w.TD.whole]];
          quiet([[0,P[0],2],[3,P[1],2],[20,X,1],[30,X,1]]);o.apart=[look(),[...w.TD.whole]];
          quiet([[0,P[0],2],[20,X,1],[30,X,1]]);o.one=[look(),[...w.TD.whole]];
          quiet([[0,P[0],2],[1,P[1],2],[2,P[2],2],[20,X,1],[30,X,1]]);o.three=[look(),[...w.TD.whole],w.tidyWorth()];
          o.col=w.COLS[w.colOf(P[0])];o.pink=w.colOf(P[0]);return o})()""")
        c(r['two'][0] == ['whole'] and r['two'][1] == 2 and r['two'][2] == 14 and r['two'][3] == r['col'] and r['two'][4] == [r['pink']], f"two pink lines sorted and touching: pink is whole, its piles glow in pink with 7 sparkles each (its things' own moments stand aside) {r['two']}")
        c(r['three'][0] == ['whole'] and r['three'][1] == [r['pink']], f"three pink lines in a row: whole {r['three'][:2]}")
        c(r['worth'] == 2 + 2 + 5 and r['three'][2] == 3 + 3 + 5, f"a whole color is worth 5★ on top: 2 sorted + the pink group's 2 + whole 5 = 9; three pink lines 11 {r['worth']} {r['three'][2]}")
        c('whole' not in r['box'][0] and r['box'][1] == [] and r['apart'][1] == [] and 'whole' not in r['apart'][0] and r['one'] == [['sorted'], []], f"not whole: a third pink line still in the box, pink lines apart, or only one pink line {r['box']} {r['apart']} {r['one']}")
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId;G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];w.tidyReset();w.TD.t=0;w.tidyEval(1);
          G.items[0]=id(7,1,0);G.cnt[0]=2;G.items[1]=id(7,2,0);G.cnt[1]=2;G.items[20]=id(3,4,0);G.cnt[20]=1;G.items[30]=id(3,4,0);G.cnt[30]=1;const ph=G.phase,s0=G.stars;G.phase='stock';G.tidy.at=-1;w.TD.t=0;w.tidyEval(1);
          const p=w.TD.parts.whole;G.stars-=G.tidy.live;G.tidy.live=0;G.phase=ph;return p})()""")
        c(r == [3, 1], f"the Shop pays half of it (5★ → 3★, rounded) {r}")
        # ---- Spotless shimmers through all the tile colors that shine, with more sparkles
        r = await g("""(()=>{const w=__wh,TD=w.TD;TD.glow=[];TD.fx=[];w.moment('spotless',[0,1,2,7,8,9],0);const gc=new Set(TD.glow.map(x=>x.c)),fc=new Set(TD.fx.map(x=>x.c)),cs=w.SHIMMER.map(b=>w.COLS[b]);
          return[TD.glow.length,TD.fx.length,gc.size,[...gc].every(c=>cs.includes(c)),fc.size,!gc.has('#ffd23f'),cs.length]})()""")
        c(r[0] == 24 and r[1] == 48 and r[2] >= 6 and r[3] and r[4] >= 6 and r[5] and r[6] == 9, f"Spotless: each pile glows through 4 of the 9 shimmer colors (the rainbow's 8 and cream, no gold) with 8 sparkles in them {r}")
        await pg.wait_for_timeout(700); await pg.screenshot(path=f"{SHOTS}/tidy-rainbow.png")
        # ---- the connected floor: every pile (6+) linked to the next beside it by a shared color or picture, sorted or not;
        # 10★ (half in the Shop); a flood from the pile just set down, each in its own color, a rainbow wash, confetti;
        # with Spotless at once, the flood first and the shimmer after
        await g(BLANK)
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,W=w.W,o={};w.wholeMin(99);
          const A=id(0,4,0),B=id(0,9,0),C=id(5,9,0),D=id(5,4,0),E=id(1,4,0),F=id(1,9,0),Z=id(3,11,0);
          const set=sp=>{G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];for(const[k,p,n]of sp){G.items[k]=p;G.cnt[k]=n}};
          const row=(ps,n=2)=>ps.map((p,x)=>[w.ix(x,2),p,n]);const L=()=>w.tidyLook();
          set(row([A,B,C,D,E,F]));o.six=[L().conn,L().piles.length,w.tidyWorth()];set(row([A,B,Z,D,E,F]));o.broken=[L().conn,w.tidyWorth()];
          set(row([A,B,C,D,E]));o.five=L().conn;set([...row([A,B,C]),[w.ix(0,4),D,2],[w.ix(1,4),E,2],[w.ix(2,4),F,2]]);o.two=L().conn;
                    set(row([A,B,C,D,E,F]));o.depth=[...w.connDepth(w.ix(5,2)).entries()].map(([k,d])=>d);
          return o})()""")
        c(r['six'][:2] == [True, 6] and r['six'][2] - r['broken'][1] >= 10 and r['broken'][0] is False,
          f"six piles linked beside each other by color or picture: connected, worth 10 more than with one link broken {r}")
        c(r['five'] is False and r['two'] is False, f"not connected: five piles, or two chains apart {r}")
        c(r['depth'] == [0, 1, 2, 3, 4, 5], f"the flood counts links out from where it starts {r['depth']}")
        # a put-down that links the floor up: the show from that pile; the Shop pays half of 10★
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,TD=w.TD,o={};
          const A=id(0,4,0),B=id(0,9,0),C=id(5,9,0),D=id(5,4,0),E=id(1,4,0),F=id(1,9,0);
          const set=sp=>{G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];for(const[k,p,n]of sp){G.items[k]=p;G.cnt[k]=n}};
          set([A,B,C,D,E].map((p,x)=>[w.ix(x,2),p,1]).concat([[w.ix(6,2),F,1],[w.ix(6,3),F,1]]));w.tidyReset();w.TD.t=0;w.tidyEval(1);
          G.items[w.ix(5,2)]=F;G.cnt[w.ix(5,2)]=1;TD.put=true;TD.log=[];TD.cool.clear();TD.glow=[];TD.fx=[];const ph=G.phase;G.phase='stock';G.tidy.at=-1;TD.t=0;w.tidyEval(1);
          const g0=TD.glow.filter(x=>x.fill);o.log=TD.log.slice();o.fill=g0.length;o.first=g0.filter(x=>x.t===0).map(x=>x.k);o.last=Math.min(...g0.map(x=>x.t));
          o.k0=w.ix(5,2);o.cols=g0.every(x=>x.c===w.COLS[w.colOf(G.items[x.k])]);o.wash=TD.wash&&+TD.wash.t.toFixed(2);o.later=TD.later.length;o.part=w.TD.parts.connected;o.spot=TD.spot;
          G.stars-=G.tidy.live;G.tidy.live=0;G.phase=ph;const cf=w.CF.length;w.tick(40);o.cf=w.CF.length-cf;o.wash2=!!TD.wash;
          TD.log=[];TD.put=true;TD.t=0;w.tidyEval(1);o.again=TD.log.slice();return o})()""")
        c(r['log'] == ['connected'] and r['fill'] == 8 and r['first'] == [r['k0']] and abs(r['last'] + 0.35) < 0.01 and r['cols'],
          f"the put-down that links them: the flood starts from it, each pile in its own color, a link a step {r}")
        c(r['wash'] == -0.55 and r['later'] == 1 and r['cf'] >= 200 and r['wash2'], f"then the rainbow wash and a confetti burst {r}")
        c(r['part'] == [5, 1] and r['spot'] is False and r['again'] == [], f"the Shop pays half (5★); not Spotless (a line in two part piles); nothing again on the next look {r}")
        # with Spotless at once: the flood, then the shimmer
        r = await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,TD=w.TD,o={};
          const ps=[id(0,4,0),id(0,9,0),id(5,9,0),id(5,4,0),id(1,4,0),id(1,9,0)];
          const set=sp=>{G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];for(const[k,p,n]of sp){G.items[k]=p;G.cnt[k]=n}};
          set(ps.slice(0,5).map((p,x)=>[w.ix(x,2),p,2]));G.hand=[ps[5],ps[5]];w.tidyReset();w.TD.t=0;w.tidyEval(1);o.before=TD.spot;
          G.hand=[];G.items[w.ix(5,2)]=ps[5];G.cnt[w.ix(5,2)]=2;TD.put=true;TD.log=[];TD.cool.clear();TD.glow=[];TD.fx=[];TD.t=0;w.tidyEval(1);
          o.log=TD.log.slice();const at=-TD.wash.t;o.spotAfter=TD.glow.filter(x=>!x.fill).every(x=>x.t<=-at+1e-9);o.n=TD.glow.filter(x=>!x.fill).length;return o})()""")
        c(r['before'] is False and r['log'] == ['connected', 'spotless'] and r['spotAfter'] and r['n'] == 24, f"connected and Spotless together: the flood first, Spotless's shimmer after it {r}")
        await g(BLANK)
        await g("""(()=>{const w=__wh,G=w.G,id=w.wholeId,TD=w.TD;w.setViewF(0);const ps=[id(0,4,0),id(0,9,0),id(5,9,0),id(5,4,0),id(1,4,0),id(1,9,0),id(1,2,0),id(7,2,0),id(7,6,0),id(2,6,0)];
          G.items.fill(-1);G.cnt.fill(0);G.hand=[];G.box=[];const at=[[0,0],[1,0],[2,0],[3,0],[4,0],[4,1],[4,2],[3,2],[2,2],[1,2]];
          at.forEach(([x,y],i)=>{if(i!==5){G.items[w.ix(x,y)]=ps[i];G.cnt[w.ix(x,y)]=3}});w.tidyReset();TD.t=0;w.tidyEval(1);
          G.items[w.ix(4,1)]=ps[5];G.cnt[w.ix(4,1)]=3;TD.put=true;TD.cool.clear();TD.t=0;w.tidyEval(1)})()""")
        for i, ms in enumerate((350, 450, 500)):
            await pg.wait_for_timeout(ms); await pg.screenshot(path=f"{SHOTS}/tidy-connected{i}.png")
        await g("__wh.wholeMin(2)")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
