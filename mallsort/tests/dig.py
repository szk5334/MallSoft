# Dig. On the storage floor a thing needs a free side to be
# reached; walled in, it fades from view over 90 s. Swipe from a thing to shove its line, from an empty spot to pull the
# line behind it; lines keep to their part of the floor, stop at robot squares and shelf racks; shoved down off
# the bottom, the last thing goes back to the box. The clearance rack and the bottom row are always in reach; robots reach anything.
from lib import *

FILL = """(()=>{const w=__wh,G=w.G,p=w.knownProds();window.P=p;for(let y=0;y<6;y++)for(let x=0;x<7;x++){const k=y*7+x;G.items[k]=p[(x+y)%p.length];G.cnt[k]=2}})()"""

async def drag(pg, x0, y0, x1, y1):
    f = await pg.evaluate("__wh.floorRect()")
    sx, sy = f['x'] + (x0 + 0.5) * f['s'], f['y'] + (y0 + 0.5) * f['s']
    ex, ey = f['x'] + (x1 + 0.5) * f['s'], f['y'] + (y1 + 0.5) * f['s']
    await pg.mouse.move(sx, sy); await pg.mouse.down()
    # moves back to back: a drag that lags past 380 ms before it has moved 14 px is a press and hold (which takes a pile)
    for i in range(1, 13): await pg.mouse.move(sx + (ex - sx) * i / 12, sy + (ey - sy) * i / 12)
    await pg.mouse.up(); await pg.wait_for_timeout(60)

async def dragf(pg, x0, y0, x1, y1):
    # a drag between points in spots (fractions allowed), not just spot centres. The press, the moves and the release
    # go to the floor in one step, so no frame lands in between: a page slowed by other tabs can't turn the press into
    # a press and hold (380 ms) before it has seen the finger move.
    await pg.evaluate("""([x0,y0,x1,y1])=>{const w=__wh,f=w.floorRect(),cv=document.querySelector('#c'),P=(t,x,y)=>cv.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,pointerId:7,pointerType:'touch',isPrimary:true,bubbles:true}));
      const sx=f.x+x0*f.s,sy=f.y+y0*f.s,ex=f.x+x1*f.s,ey=f.y+y1*f.s;P('pointerdown',sx,sy);for(let i=1;i<=12;i++)P('pointermove',sx+(ex-sx)*i/12,sy+(ey-sy)*i/12);P('pointerup',ex,ey)}""", [x0, y0, x1, y1])
    await pg.wait_for_timeout(60)

async def main():
    c = Checks()
    async with async_playwright() as p:
        b, pg, errs = await open_game(p)
        g = pg.evaluate
        await g(BLANK)
        await g(FILL)
        await pg.click('#menuB'); await pg.wait_for_timeout(100); await pg.click('#mO'); await pg.wait_for_timeout(100)
        c('Dig' not in await pg.inner_text('#ovc'), "Dig is always on: no switch in ☰ → Options")
        await g("__wh.closeOv();__wh.G.items[2*7+3]=__wh.G.items[2*7+3]===-1?window.P[0]:__wh.G.items[2*7+3];__wh.G.cnt[2*7+3]=2")
        # ---- walled in: no reach, fading; a free side brings it back. The fade clock starts fresh here, so the time
        # the page spent between filling the floor and this check (a busy machine) doesn't count.
        r = await g("(()=>{const w=__wh,G=w.G,k=2*7+3;G.hid[k]=-1;w.tick(2);G.hand=[];w.floorTap(3,2);const t=G.hand.length;w.floorHold(3,2);return [w.reach(k),t,G.cnt[k],G.hid[k]>=0,+w.digFade(k).toFixed(2)]})()")
        c(r == [False, 0, 2, True, 0], f"a pile with no free side can't be reached: tap and hold do nothing {r}")
        r = await g("(()=>{const w=__wh,G=w.G,k=2*7+3;G.ct+=45;const a=+w.digFade(k).toFixed(2);G.ct+=60;const b=w.digFade(k);G.items[k+1]=-1;G.cnt[k+1]=0;w.tick(1);return [a,b,w.reach(k),G.hid[k],w.digFade(k)]})()")
        c(r == [0.5, 1, True, -1, 0], f"walled in it fades over 90 s; a free side brings it straight back {r}")
        r = await g("(()=>{const w=__wh,G=w.G;G.items[2*7+4]=window.P[1];G.cnt[2*7+4]=2;return [w.reach(0*7+0),w.reach(6*7+3)]})()")
        c(r == [False, True], f"the corner of a full floor is walled in; the rack is always in reach {r}")
        # shelf racks ("Racks should only ensure the items on top of them can never be boxed in, not the items
        # around them"; "Empty racks are free sides"; "an item boxed in on four sides by racks cannot be boxed in and dimmed")
        r = await g("""(()=>{const w=__wh,G=w.G,k=1*7+1,nb=[0*7+1,1*7+0,1*7+2,2*7+1];const n0=w.walledN();G.shelf[k]=1;w.tick(1);
          const full=[w.reach(k),nb.map(j=>w.reach(j)),n0-w.walledN(),G.hid[k]];
          const v=G.items[k],n=G.cnt[k];G.items[k]=-1;G.cnt[k]=0;w.tick(1);const empty=nb.map(j=>w.reach(j));G.items[k]=v;G.cnt[k]=n;G.shelf[k]=0;w.tick(1);
          for(const j of [1*7+3,3*7+3,2*7+2,2*7+4])G.shelf[j]=1;const four=w.reach(2*7+3);for(const j of [1*7+3,3*7+3,2*7+2,2*7+4])G.shelf[j]=0;
          G.shelf[0*7+1]=G.shelf[1*7+0]=1;const corner=w.reach(0);G.shelf[0*7+1]=G.shelf[1*7+0]=0;
          G.shelf[0*7+1]=1;const half=w.reach(0);G.shelf[0*7+1]=0;w.tick(1);return[full,empty,four,corner,half]})()""")
        c(r[0][0] and r[0][1] == [False] * 4 and r[0][2] == 1 and r[0][3] == -1, f"a full shelf rack on a full floor is in reach itself, but its neighbors stay walled in {r[0]}")
        c(r[1] == [True] * 4, f"an empty shelf rack is a free side for all four neighbors {r[1]}")
        c(not r[2] and not r[3] and not r[4], f"racks shove now, so a pile with full racks on all four sides, or full racks and the floor's edge, is walled in like any other {r[2:]}")
        # ---- shove: a real swipe on the floor
        await g("(()=>{const w=__wh,G=w.G;for(let x=0;x<7;x++){G.items[7+x]=-1;G.cnt[7+x]=0;G.items[x]=-1;G.cnt[x]=0}for(const x of [0,1,2])G.items[7+x]=window.P[x],G.cnt[7+x]=1+x;window.ROW=[0,1,2].map(x=>G.items[7+x])})()")
        await drag(pg, 0, 1, 2, 1)
        r = await g("[__wh.G.items.slice(7,14),__wh.G.cnt.slice(7,14)]")
        c(r[0][2:5] == await g("window.ROW") and r[0][0] == -1 and r[0][1] == -1 and r[1][2:5] == [1, 2, 3], f"a swipe right from a pile shoves its line one spot per spot of drag {r}")
        # ---- pull: from an empty spot, the line behind it moves in
        await drag(pg, 1, 1, 0, 1)
        r = await g("__wh.G.items.slice(7,14)")
        c(r[1:4] == await g("window.ROW") and r[0] == -1 and r[4] == -1, f"a swipe left from an empty spot pulls the line behind it in {r}")
        # ---- the line stops at the far wall; an applied shelf rack moves along in it
        r = await g("""(()=>{const w=__wh,G=w.G,row=[...G.items.slice(7,14)];const a=w.digShove(7+1,[1,0])?1:0;const mid=[...G.items.slice(7,14)];
          for(let x=0;x<7;x++){G.items[7+x]=window.P[x%3];G.cnt[7+x]=1}const full=w.digShove(7,[1,0]);G.items[7+6]=-1;G.shelf[7+5]=1;const shelf=w.digShove(7,[1,0]);const moved=[G.shelf[7+5],G.shelf[7+6]];G.shelf[7+6]=0;
          return [a,full,shelf,moved]})()""")
        c(r == [1, False, True, [0, 1]], f"a line can't go through the wall; a shelf rack in it moves along with it {r}")
        # ---- one floor ("the items should be able to be pushed onto the clearance rack like anywhere else on the
        # floor"): down onto the rack, then off its bottom edge into the box; pulls come up off the rack
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.P;G.box=[];for(let y=0;y<7;y++){G.items[y*7+6]=-1;G.cnt[y*7+6]=0}
          G.items[5*7+6]=p[0];G.cnt[5*7+6]=3;G.items[4*7+6]=p[1];G.cnt[4*7+6]=2;
          const ok=w.digShove(4*7+6,[0,1]);const a=[ok,G.items[5*7+6]===p[1],G.items[6*7+6]===p[0],w.boxCount()];
          const e=w.digShove(5*7+6,[0,1],false);const ok2=w.digShove(5*7+6,[0,1]);return [a,e,ok2,G.items[6*7+6]===p[1],G.items[5*7+6],w.boxCount()]})()""")
        c(r == [[True, True, True, 0], 'edge', True, True, -1, 3], f"a line shoves down onto the clearance rack; against the rack's bottom edge, the last thing goes to the box {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.P;G.items[6*7+0]=p[0];G.cnt[6*7+0]=1;G.items[5*7+0]=p[1];G.cnt[5*7+0]=1;G.items[4*7+0]=-1;const ok=w.digPull(4*7+0,[0,-1]);return [ok,G.items[4*7+0]===p[1],G.items[5*7+0]===p[0],G.items[6*7+0]]})()""")
        c(r == [True, True, True, -1], f"a pull draws the line up off the clearance rack too {r}")
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.P;for(let k=0;k<7;k++){G.items[5*7+k]=p[k%3];G.cnt[5*7+k]=1}G.items[6*7+3]=-1;G.items[6*7+2]=p[0];G.cnt[6*7+2]=1;G.items[6*7+4]=p[0];G.cnt[6*7+4]=1;
          G.items[4*7+3]=p[1];G.cnt[4*7+3]=1;G.items[5*7+2]=p[1];G.items[5*7+4]=p[1];w.tick(1);return w.reach(5*7+3)})()""")
        c(r, f"an empty clearance-rack spot is a free side for the pile above it {r}")
        # ---- Clink: with Dig on, walled-in things count against the floor
        r = await g("(()=>{const w=__wh;return [w.walledN()>0,Number.isFinite(w.clinkGather())]})()")
        c(r == [True, True], f"a packed floor has walled-in things for Clink to count against it {r}")
        # ---- saved; a reload keeps Dig on and what's walled in
        await g("(()=>{const w=__wh;w.tick(5);w.save()})()")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.wait_for_timeout(300)
        r = await g("[__wh.G.hid.some(t=>t>=0),__wh.G.v]")
        c(r == [True, 57], f"a reload keeps the walled-in clocks (save version 57) {r}")
        await g("__wh.closeOv()")
        # ---- a sloppy tap doesn't shove: a drag shoves only past half a spot
        await g("""(()=>{const w=__wh,G=w.G,p=window.P=w.knownProds();G.hand=[];for(let k=0;k<42;k++){G.items[k]=-1;G.cnt[k]=0}G.items[2*7+1]=p[0];G.cnt[2*7+1]=2;G.items[2*7+2]=p[1];G.cnt[2*7+2]=2})()""")
        await dragf(pg, 1.5, 2.5, 1.85, 2.5)
        r = await g("[__wh.G.items[2*7+1]===window.P[0],__wh.G.items[2*7+2]===window.P[1],__wh.G.hand.length]")
        c(r == [True, True, 0], f"a drift of a third of a spot neither shoves nor taps {r}")
        await dragf(pg, 1.5, 2.5, 2.5, 2.5)
        r = await g("[__wh.G.items[2*7+1],__wh.G.items[2*7+2]===window.P[0],__wh.G.items[2*7+3]===window.P[1]]")
        c(r == [-1, True, True], f"a spot's drag shoves {r}")
        # ---- one drag can turn
        async def pathf(pts):
            await pg.evaluate("""(pts)=>{const w=__wh,f=w.floorRect(),cv=document.querySelector('#c'),P=(t,x,y)=>cv.dispatchEvent(new PointerEvent(t,{clientX:f.x+x*f.s,clientY:f.y+y*f.s,pointerId:8,pointerType:'touch',isPrimary:true,bubbles:true}));
              P('pointerdown',...pts[0]);for(let s=1;s<pts.length;s++){const [ax,ay]=pts[s-1],[bx,by]=pts[s];for(let i=1;i<=10;i++)P('pointermove',ax+(bx-ax)*i/10,ay+(by-ay)*i/10)}P('pointerup',...pts[pts.length-1])}""", pts)
            await pg.wait_for_timeout(60)
        await g("""(()=>{const w=__wh,G=w.G,p=window.P;G.hand=[];for(let k=0;k<42;k++){G.items[k]=-1;G.cnt[k]=0}G.items[1*7+1]=p[0];G.cnt[1*7+1]=2})()""")
        await pathf([(1.5, 1.5), (3.5, 1.5), (3.5, 3.5)])
        r = await g("[__wh.G.items[1*7+1],__wh.G.items[3*7+3]===window.P[0],__wh.G.cnt[3*7+3]]")
        c(r == [-1, True, 2], f"a shove turns a corner: right two, then down two {r}")
        await g("""(()=>{const w=__wh,G=w.G,p=window.P;for(let k=0;k<42;k++){G.items[k]=-1;G.cnt[k]=0}G.items[1*7+6]=p[1];G.cnt[1*7+6]=2;window.SH=0;const o=w.shakeSpot;})()""")
        await pathf([(6.5, 1.5), (7.8, 1.5), (6.5, 1.6), (6.5, 3.5)])
        r = await g("[__wh.G.items[1*7+6],__wh.G.items[3*7+6]===window.P[1]]")
        c(r == [-1, True], f"blocked at the floor's side, the drag goes on: turned, the pile goes down instead {r}")
        await g("""(()=>{const w=__wh,G=w.G,p=window.P;for(let k=0;k<42;k++){G.items[k]=-1;G.cnt[k]=0}G.items[4*7+0]=p[0];G.cnt[4*7+0]=1;G.items[4*7+1]=p[1];G.cnt[4*7+1]=1})()""")
        await pathf([(2.5, 4.5), (4.5, 4.5), (4.5, 2.5)])
        r = await g("[[0,1,2,3].map(x=>__wh.G.items[4*7+x]),__wh.G.items[3*7+4]===window.P[1],__wh.G.items[4*7+4]===window.P[0]]")
        c(r == [[-1, -1, -1, -1], True, True], f"a pull is a snake: the line follows the finger right, then round the corner up {r}")
        # ---- the bottom edge ("A whole item length should pass the bottom edge of the clearance rack, and only
        # then should the item... fly to the box icon"; "Items over the edge of the clearance rack should be above the UI")
        await g("""(()=>{const w=__wh,G=w.G,p=window.P;G.box=[];for(let y=0;y<7;y++){G.items[y*7+4]=-1;G.cnt[y*7+4]=0}G.items[5*7+4]=p[2];G.cnt[5*7+4]=2})()""")
        await dragf(pg, 4.5, 5.5, 4.5, 6.5)
        r = await g("[__wh.G.items[5*7+4],__wh.G.items[6*7+4]===window.P[2],__wh.boxCount()]")
        c(r == [-1, True, 0], f"a pile shoves down onto the clearance rack {r}")
        r = await g("""(()=>{const w=__wh,f=w.floorRect(),cv=document.querySelector('#c'),P=(t,y)=>cv.dispatchEvent(new PointerEvent(t,{clientX:f.x+4.5*f.s,clientY:f.y+y*f.s,pointerId:9,pointerType:'touch',isPrimary:true,bubbles:true}));
          P('pointerdown',6.5);for(let i=1;i<=10;i++)P('pointermove',6.5+0.8*i/10);const h=w.HANG,el=document.querySelector('#fx .hang'),top=el&&el.getBoundingClientRect().top,tools=document.querySelector('#tools').getBoundingClientRect().top;
          const out=[!!h&&+h.f.toFixed(2),!!el&&getComputedStyle(el).display,w.G.items[6*7+4]===window.P[2],w.boxCount(),Math.round(top-(f.y+6.8*f.s))];P('pointerup',7.3);out.push(!!w.HANG,w.G.items[6*7+4]===window.P[2]);return out})()""")
        c(r == [0.8, 'block', True, 0, 0, False, True], f"pushed four fifths of a spot past the edge, it hangs over it (drawn above the page) and stays when let go {r}")
        await dragf(pg, 4.5, 6.5, 4.5, 7.6)
        r = await g("[__wh.G.items[6*7+4],__wh.boxCount()]")
        c(r == [-1, 2], f"a whole spot past the edge, it goes back to the box {r}")
        # ---- like piles pushed together merge: the one pushed into fills up, the rest stays behind
        CLR = "(()=>{const G=__wh.G;G.hand=[];for(let k=0;k<42;k++){G.items[k]=-1;G.cnt[k]=0}})()"
        await g(CLR); await g("(()=>{const G=__wh.G,p=window.P;G.items[7]=p[0];G.cnt[7]=2;G.items[8]=p[0];G.cnt[8]=3})()")
        await drag(pg, 0, 1, 1, 1)
        r = await g("[__wh.G.items[7]===window.P[0],__wh.G.cnt[7],__wh.G.cnt[8],__wh.G.items[9]]")
        c(r == [True, 1, 4, -1], f"a pile shoved into a like pile tops it up to 4; the rest stays behind {r}")
        await g(CLR); await g("(()=>{const G=__wh.G,p=window.P;G.items[7]=p[0];G.cnt[7]=1;G.items[9]=p[0];G.cnt[9]=2})()")
        await drag(pg, 0, 1, 2, 1)
        r = await g("[__wh.G.items[7],__wh.G.items[8],__wh.G.cnt[9]]")
        c(r == [-1, -1, 3], f"a shove slides the pile up to a like pile, then into it {r}")
        await g(CLR)
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.P,row=[[p[1],1],[p[0],2],[p[0],1],[p[2],1],[p[1],1],[p[2],1],[p[1],1]];row.forEach(([v,n],x)=>{G.items[7+x]=v;G.cnt[7+x]=n});
          const a=w.digShove(7,[1,0]);const mid=[G.items[8],G.cnt[9]];const b=w.digShove(7,[1,0]);return[a,mid,b,G.items[7],G.items[8]===p[1]]})()""")
        c(r == ['merge', [-1, 3], True, -1, True], f"a line with nowhere to go squeezes its like piles together, then can move {r}")
        # a covered-over pile can't be seen, so it doesn't merge: the shove pushes it along; one still fading merges
        await g(CLR)
        r = await g("""(()=>{const w=__wh,G=w.G,p=window.P;const set=()=>{for(let k=0;k<14;k++){G.items[k]=-1;G.cnt[k]=0;G.hid[k]=-1}G.items[7]=p[0];G.cnt[7]=1;G.items[8]=p[0];G.cnt[8]=2};
          set();G.hid[8]=G.ct-91;const a=w.digShove(7,[1,0]);const hidden=[G.items[7],G.cnt[8],G.cnt[9]];
          set();G.hid[8]=G.ct-45;const b=w.digShove(7,[1,0]);const fading=[G.items[7],G.cnt[8]];return[a,hidden,b,fading]})()""")
        c(r == [True, [-1, 1, 2], 'merge', [-1, 3]], f"a covered-over pile doesn't merge (the line moves); a half-faded one does {r}")
        await g(CLR); await g("(()=>{const G=__wh.G,p=window.P;G.items[7]=p[0];G.cnt[7]=2;G.items[8]=p[0];G.cnt[8]=4;G.items[9]=-1})()")
        await drag(pg, 0, 1, 1, 1)
        r = await g("[__wh.G.cnt[7],__wh.G.cnt[8],__wh.G.items[9]===window.P[0],__wh.G.cnt[9]]")
        c(r == [0, 2, True, 4], f"into a full like pile it just shoves the line {r}")
        # ---- a covered pile never passes for an empty spot; a walled-in tap shows a padlock
        r = await g("""(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;G.items.fill(-1,0,w.FN);G.cnt.fill(0,0,w.FN);
          const kp=w.knownProds();for(let y=0;y<3;y++)for(let x=0;x<3;x++){const k=w.ix(x,y);G.items[k]=kp[0];G.cnt[k]=1}
          G.phase='stock';G.phaseT=1e6;w.tick(5,1/60);G.ct+=200;w.tick(5,1/60);w._prof.dirty();w._prof.draw();
          const px=(x,y)=>{const [sx,sy]=w.w2s(x,y),d=w.DPR;return [...document.querySelector('#c').getContext('2d').getImageData(Math.round(sx*d),Math.round(sy*d),1,1).data].slice(0,3)};
          const cov=px(1.5,1.5),fl=w.FL.length;w.floorTap(1,1);const lock=w.FL.length===fl+1&&!!w.FL[w.FL.length-1].lock,walled=!w.reach(w.ix(1,1));
          const k=w.ix(1,1),v=G.items[k],n=G.cnt[k],h=G.hid[k];G.items[k]=-1;G.cnt[k]=0;G.hid[k]=-1;w._prof.dirty();w._prof.draw();const empty=px(1.5,1.5);G.items[k]=v;G.cnt[k]=n;G.hid[k]=h;w._prof.dirty();
          return {walled,cov,empty,lock}})()""")
        dist = sum((a - b) ** 2 for a, b in zip(r['cov'], r['empty'])) ** 0.5
        c(r['walled'] and dist > 25, f"a pile walled in past its fade still shows (its middle unlike the same spot empty: {dist:.0f} apart) {r}")
        c(r['lock'], f"tapping a walled-in pile raises a padlock from it {r}")
        # ---- the clearance rack never walls a pile in: the storage floor's bottom row is always in reach
        r = await g("""(()=>{const w=__wh;w.newGame();w.closeOv();const G=w.G;G.help=false;G.items.fill(-1);G.cnt.fill(0);G.hid.fill(-1);
          const kp=w.knownProds();for(let y=3;y<6;y++)for(let x=0;x<4;x++){const k=w.ix(x,y);G.items[k]=kp[(x+y)%4];G.cnt[k]=2}
          for(let i=0;i<4;i++){G.items[w.FN+i]=kp[i];G.cnt[w.FN+i]=1}
          G.phase='stock';G.phaseT=1e6;w.tick(5,1/60);G.ct+=200;w.tick(5,1/60);
          return [w.reach(w.ix(1,5)),w.reach(w.ix(2,5)),G.hid[w.ix(1,5)],w.reach(w.ix(1,4)),G.hid[w.ix(1,4)]>=0]})()""")
        c(r == [True, True, -1, False, True], f"a pile on the bottom row beside a full clearance rack stays in reach and never fades; one row up, walled in, it does {r}")
        c(not errs, f"no page errors {errs[:2]}")
        await b.close(); c.done()
run(main)
