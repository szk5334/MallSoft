# The music: the playlists' songs (54 each in Elevator, Jazz, LoFi and Doppler: nine blocks of six), shuffled together, one file a song, under the sound effects, from the first tap; ☰ → Options has its volume and a chip for each playlist, no track dropdown; it pauses while
# the page is out of sight. Storm behind it (a rain bed and thunder claps, shuffled); ATC, the air-traffic chatter, put
# on the radio live as tools/atc/atc.py does; the PA, the store's announcements, put through its paging system live;
# Noise, warm noise from loops made on the phone. The website keeps each song and clip for offline the first time it plays (its own copy, across builds); the
# single file has none.
import os
from lib import *
SITE = os.environ.get('SR_SITE', 'http://localhost:8765/index.html')
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p); c = Checks(); g = pg.evaluate
        r = await g("[__wh.PLAYLISTS.map(p=>[p.id,p.name,p.gain.length]),__wh.SONGS.length,__wh.SONGS[0],__wh.SONGS[53],__wh.musicSrc('muzak/07'),__wh.MUS_X,localStorage.getItem('stockroom.mus')]")
        c(r == [[['muzak', 'Elevator', 54], ['jazz', 'Jazz', 54], ['lofi', 'LoFi', 54], ['doppler', 'Doppler', 54]], 216, 'muzak/01', 'muzak/54', 'music/muzak/07.webm', 8, None], f"four playlists, Elevator, Jazz, LoFi and Doppler, 54 songs each, 216 in all, each its own file; the ambience's 8 s crossfade; no track picked on the phone {r}")
        r = await g("[__wh.SONGS[54],__wh.SONGS[108],__wh.SONGS[161],__wh.SONGS[162],__wh.SONGS[215],__wh.SONGS.includes('doppler/25'),__wh.SONG_TITLE['doppler/25'],__wh.SONG_TITLE['jazz/01'],__wh.SONG_TITLE['muzak/27'],__wh.musicSrc('lofi/07'),__wh.songsOn().length,[...__wh.MUS_OFF],localStorage.getItem('stockroom.musoff')]")
        c(r == ['jazz/01', 'lofi/01', 'lofi/54', 'doppler/01', 'doppler/54', True, 'Brass and Glass Observation Cab', 'Midnight Aisle Serenade', 'Walnut & Brass Clock', 'music/lofi/07.webm', 216, [], None], f"all four playlists on to start: all 216 songs in the shuffle; every song has its title {r}")
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(2500)
        try: await pg.wait_for_function("(()=>{const m=__wh.MP;return m.g.length&&m.g[m.cur].gain.value>0})()", timeout=6000)
        except Exception: pass
        r = await g("(()=>{const m=__wh.MP,a=m.els[m.cur];return[m.els.length,m.playing,!a.paused,a.currentTime>0,Math.round(a.duration),m.g[m.cur].gain.value>0]})()")
        c(r[0] == 2 and r[1] and r[2] and r[3] and 130 <= r[4] <= 175 and r[5], f"the first tap starts it: playing, one song (2–3 min), fading in {r}")
        # each song plays from its top, its own file
        r = await g("(()=>{const m=__wh.MP,a=m.els[m.cur];return[+a.dataset.cue,Math.round(a.currentTime),a.currentTime<6,a.src.endsWith('music/'+a.dataset.song+'.webm'),__wh.SONGS.includes(a.dataset.song)]})()")
        c(r[0] == 0 and r[2] and r[3] and r[4], f"…a song from the bag, from its top, its own file {r}")
        r = await g('''(()=>{const a=new Audio();a.dataset.t='music';const seen=new Set();for(let i=0;i<60;i++){__wh.musicCue(a);seen.add(a.dataset.song)}return seen.size})()''')
        c(r >= 30, f"60 songs from the bag land on many of the 216 {r}")
        r = await g('''(async()=>{const m=__wh.MP,a=m.els[m.cur],wait=ms=>new Promise(r=>setTimeout(r,ms));Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
          document.dispatchEvent(new Event('visibilitychange'));await wait(400);const t0=a.currentTime,p0=a.paused;Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});
          document.dispatchEvent(new Event('visibilitychange'));await wait(1500);return[p0,!a.paused,a.currentTime>=t0,a.currentTime-t0<4]})()''')
        c(r == [True, True, True, True], f"hidden, it pauses; back, it carries on where it was {r}")
        # song by song
        r = await g("""(()=>{const m=__wh.MP,i=m.cur,a=m.els[i],b=m.els[1-i];return[a.dataset.song,b.dataset.song,b.dataset.t===a.dataset.t,b.paused,b.currentTime<1&&b.src.endsWith('music/'+b.dataset.song+'.webm')]})()""")
        c(r[0] != r[1] and r[2] and r[3] and r[4], f"while one song plays, the other copy waits at the top of the next song from the bag {r}")
        r = await g("""(()=>{const m=__wh.MP,i=m.cur,a=m.els[i],s0=a.dataset.song,nx=m.els[1-i].dataset.song;a.currentTime=__wh.musicEnd(a)-1.2;return new Promise(res=>setTimeout(()=>{const j=m.cur,b=m.els[j];
          res([i!==j,!b.paused,b.dataset.song===nx,b.currentTime<5,a.paused,a.dataset.song!==nx])},3200))})()""")
        r2 = await g("(()=>{const m=__wh.MP,a=m.els[m.cur];return new Promise(res=>setTimeout(()=>res(Math.abs(m.g[m.cur].gain.value-__wh.MUS_VOL*__wh.songGain(a))<1e-3),400))})()")
        c(r2, f"…the new song comes in at its own gain {r2}")
        c(r == [True, True, True, True, True, True], f"at a song's end the next song from the bag takes over; the first copy stops and waits at the song after (never the same song twice running) {r}")
        r = await g("""(()=>{const m=__wh.MP,C=__wh.SONGS,a=new Audio();a.dataset.t='music';m.bag=[];m.last=-1;const s=[];for(let i=0;i<216+215+215;i++){__wh.musicCue(a);s.push(a.dataset.song)}
          m.bag=[];const p1=s.slice(0,216),p2=s.slice(216,431),p3=s.slice(431);return[new Set(p1).size,new Set(p2).size,new Set(p3).size,!p2.includes(p1[215]),!p3.includes(p2[214]),p3.includes(p1[107]),s.every((x,i)=>!i||x!==s[i-1])]})()""")
        c(r == [216, 215, 215, True, True, True, True], f"the bag: every song once a time through; the song that ends one time through sits out the whole next (and comes back after); never the same twice running {r}")
        # the music's gentle low-pass: −3 dB at 9 kHz, 12 dB an octave, the top end softened, the middle untouched
        r = await g("""(()=>{const f=__wh.MUSF,hz=new Float32Array([1000,4000,9000,18000]),m=new Float32Array(4),p=new Float32Array(4);f.getFrequencyResponse(hz,m,p);
          return[f.type,f.frequency.value,Math.round(f.Q.value*1000)/1000,[...m].map(x=>Math.round(20*Math.log10(x)*10)/10)]})()""")
        c(r[:3] == ['lowpass', 9000, -3.01] and abs(r[3][0]) < 0.1 and -0.6 < r[3][1] <= 0 and abs(r[3][2] + 3) < 0.2 and r[3][3] < -12, f"the music through a gentle low-pass at 9 kHz, no bump at the corner: dB at 1, 4, 9, 18 kHz {r}")
        # the room: a feedback-delay network's echo played by a convolver, sent 19.5 dB under the music. An impulse through it offline:
        # silent until its nearest reflection (60 ms pre-delay + 16.9), as loud as tools/room.py's (1.69 per ear), a ~3 s tail, wide
        r = await g("""(async()=>{const R=48000,ctx=new OfflineAudioContext(2,R*4,R),b=ctx.createBuffer(2,R*4,R);b.getChannelData(0)[0]=1;b.getChannelData(1)[0]=1;
          const s=ctx.createBufferSource();s.buffer=b;const n=await __wh.roomNode(ctx);s.connect(n).connect(ctx.destination);s.start();const o=await ctx.startRendering(),L=o.getChannelData(0),Rr=o.getChannelData(1);
          let first=-1;for(let i=0;i<L.length;i++)if(Math.abs(L[i])+Math.abs(Rr[i])>1e-6){first=i;break}
          let e=0;for(let i=0;i<L.length;i++)e+=(L[i]*L[i]+Rr[i]*Rr[i])/2;
          const tail=[];let acc=0;for(let i=L.length-1;i>=0;i--){acc+=L[i]*L[i];tail[i]=acc}
          const db=i=>10*Math.log10(tail[i]/tail[0]);let i5=0,i25=0;for(let i=0;i<L.length;i++){if(!i5&&db(i)<-5)i5=i;if(!i25&&db(i)<-25){i25=i;break}}
          let c=0,a2=0,b2=0;for(let i=R*0.3|0;i<R*1.5;i++){c+=L[i]*Rr[i];a2+=L[i]*L[i];b2+=Rr[i]*Rr[i]}
          return[n.constructor.name,Math.round(first/R*10000)/10,Math.round(e*100)/100,Math.round((i25-i5)/R*3*100)/100,Math.round(c/Math.sqrt(a2*b2)*100)/100,__wh.SCAPES[0].roomDb]})()""")
        c(r[0] == 'ConvolverNode' and r[1] == 76.9 and 1.6 < r[2] < 1.8 and 2.4 < r[3] < 3.4 and abs(r[4]) < 0.3 and r[5] == -19.5, f"the music's room: a convolver; first sound the nearest reflection (60 ms pre-delay + 16.9 ms), as loud as designed, a ~3 s tail, wide [kind, ms, energy, s, L/R corr, dB] {r}")
        # the warble: a 1 kHz tone through it for 20 s offline swings at most ±22 cents (wow 18 + flutter 4), and does swing
        r = await g("""(async()=>{const S=20,R=48000,ctx=new OfflineAudioContext(1,R*S,R),o=ctx.createOscillator();o.frequency.value=1000;
          const d=__wh.warbleNode(ctx);o.connect(d.input);d.out.connect(ctx.destination);o.start();const x=(await ctx.startRendering()).getChannelData(0);
          const z=[];for(let i=R;i<x.length;i++)if(x[i-1]<0&&x[i]>=0)z.push(i-1+(-x[i-1])/(x[i]-x[i-1]));
          const c=[];for(let i=50;i<z.length;i+=50)c.push(1200*Math.log2(R*50/(z[i]-z[i-50])/1000));
          return[Math.round(Math.max(...c)*10)/10,Math.round(Math.min(...c)*10)/10]})()""")
        c(-22.5 <= r[1] < -6 and 6 < r[0] <= 22.5, f"the music's tape warble (a delay swung by oscillators): a tone through it drifts up and down, within ±22 cents [highest, lowest cents, kind] {r}")
        # ☰ → Options → Soundscape: Mall · Forecast · Lobby · Vapor · Clean, Mall to start, kept on the phone. A pick routes the
        # music through its chain at once (the one left rests); Vapor plays the songs at 0.85, pitch and all; the 9 kHz
        # low-pass is under all of them
        await g("document.querySelector('#menuB').click();document.querySelector('#mO').click()"); await pg.wait_for_timeout(300)
        chips = "[...document.querySelectorAll('[id^=sc]')].map(b=>[b.id,b.textContent,b.classList.contains('on')])"
        r = await g(chips + ".concat([[__wh.SCAPE,localStorage.getItem('stockroom.scape'),Object.keys(__wh.SCAPE_N),__wh.MUSF.frequency.value]])")
        c(r == [['scmall', 'Mall', True], ['scforecast', 'Forecast', False], ['sclobby', 'Lobby', False], ['scvapor', 'Vapor', False], ['scclean', 'Clean', False], ['mall', None, ['mall'], 9000]], f"Options: five soundscapes, Mall on to start and playing through its chain, the 9 kHz low-pass after {r}")
        await g("""(()=>{const A=__wh.MUSO.context;window.__an={};window.__rms=id=>{const n=__an[id];if(!n)return -1;const d=new Float32Array(2048);n.getFloatTimeDomainData(d);let e=0;for(const v of d)e+=v*v;return Math.sqrt(e/d.length)};
          window.__tap=id=>{const c=__wh.SCAPE_N[id];if(c&&!__an[id]){__an[id]=A.createAnalyser();c.out.connect(__an[id])}}})()""")
        await g("__tap('mall')")
        await pg.click('#scvapor'); await pg.wait_for_timeout(2500); await g("__tap('vapor')"); await pg.wait_for_timeout(500)
        r = await g(chips + ".concat([[__wh.SCAPE,localStorage.getItem('stockroom.scape'),__wh.MP.els.map(a=>[a.playbackRate,a.preservesPitch]),__rms('vapor')>1e-5]])")
        c(r[3][2] and r[5][:2] == ['vapor', 'vapor'] and all(x == [0.85, False] for x in r[5][2]) and r[5][3], f"Vapor: pressed in, kept, the songs at 0.85 with their pitch, its chain sounding {r[3:]}")
        await pg.click('#scclean'); await pg.wait_for_timeout(6500)
        r = await g("[__wh.SCAPE,__wh.MP.els.map(a=>[a.playbackRate,a.preservesPitch]),__rms('vapor'),__rms('mall'),__wh.MP.playing]")
        c(r[0] == 'clean' and all(x == [1, True] for x in r[1]) and r[2] == 0 and r[3] == 0 and r[4], f"Clean: the songs at full speed, Vapor's and Mall's chains silent once rung out, the music still playing {r}")
        await pg.click('#scmall'); await pg.wait_for_timeout(1500)
        r = await g("[__wh.SCAPE,__rms('mall')>1e-5]")
        c(r == ['mall', True], f"Mall again: its chain sounds {r}")
        await g("document.querySelector('#oX').click();document.querySelector('#mX')&&document.querySelector('#mX').click()")
        # each soundscape as loud as Clean (its gain), on a song, through the game's own chain and the low-pass, weighted
        # as loudness is (a high shelf and a low cut, BS.1770's K-weighting)
        r = await g("""(async()=>{const out={};
          for(const f of ['muzak/05','jazz/01','jazz/23']){const ab=await (await fetch('music/'+f+'.webm')).arrayBuffer();
          for(const S of __wh.SCAPES){const ctx=new OfflineAudioContext(2,48000*12,48000),bf=await ctx.decodeAudioData(ab.slice(0)),s=ctx.createBufferSource();s.buffer=bf;s.playbackRate.value=S.rate||1;
            const pre=ctx.createGain();pre.gain.value=__wh.SCAPE_LEVEL;const lp=ctx.createBiquadFilter();lp.type='lowpass';lp.frequency.value=9000;
            const sh=ctx.createBiquadFilter();sh.type='highshelf';sh.frequency.value=1682;sh.gain.value=4;const hp=ctx.createBiquadFilter();hp.type='highpass';hp.frequency.value=38;hp.Q.value=-6;lp.connect(sh).connect(hp).connect(ctx.destination);
            const c=__wh.scapeChain(S,ctx,lp);await c.ready;s.connect(pre).connect(c.input);s.start(0,40);const o=await ctx.startRendering();
            let e=0;for(let k=0;k<2;k++)for(const v of o.getChannelData(k).subarray(48000))e+=v*v;(out[S.id]=out[S.id]||[]).push(e)}}
          const db=id=>out[id].reduce((a,e,i)=>a+10*Math.log10(e/out.clean[i]),0)/3;return Object.fromEntries(Object.keys(out).map(k=>[k,Math.round(db(k)*10)/10]))})()""")
        c(all(abs(v) <= 1.5 for v in r.values()), f"each soundscape within 1.5 dB of Clean's loudness (K-weighted, as LUFS), the mean over three songs {r}")
        await g("localStorage.setItem('stockroom.scape','lofi')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("__wh.SCAPE"); c(r == 'mall', f"a soundscape the game doesn't have: Mall {r}")
        await g("localStorage.setItem('stockroom.scape','lobby')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("__wh.SCAPE"); c(r == 'lobby', f"after a reload the choice stands {r}")
        # two contexts: the effects on their own, quick; the music on roomier buffers; no AudioWorklet anywhere in the game
        # (one moves a whole context off the real-time thread)
        await g("localStorage.setItem('stockroom.scape','clean')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(2500)
        r = await g("(async()=>[__wh.SC!==__wh.MUSG.context,__wh.SFXG.context===__wh.SC,__wh.ATCG?__wh.ATCG.context===__wh.MUSG.context:true,__wh.SCAPE_AT,!!__wh.MP.playing,__wh.SC.baseLatency<=__wh.MUSG.context.baseLatency,/\\.audioWorklet|AudioWorkletNode\\(/.test(await (await fetch('stockroom/game.js')).text())])()")
        c(r == [True, True, True, 'clean', True, True, False], f"the effects and the music in contexts of their own, the music through Clean; no worklet anywhere in the game {r}")
        await g("__wh.setScape('mall')"); r = await g("__wh.SCAPE_AT")
        await pg.wait_for_function("__wh.SCAPE_AT==='mall'", timeout=5000)
        r = [r, await g("[__wh.SCAPE_AT,__wh.SCAPE_N.mall.ok]")]; c(r == ['clean', ['mall', True]], f"…picking Mall: the music stays on Clean until Mall's room is ready, then goes through it {r}")
        await g("localStorage.removeItem('stockroom.scape')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(2500)
        # the tempo-aware shuffle: each song's BPM; the next song close in tempo (±6%, half and double time alike), else the nearest
        r = await g("(()=>{const B=Object.values(__wh.SONG_BPM),G=__wh.bpmGap;return[B.length,Math.min(...B)>=55,Math.max(...B)<=140,G(86,172),G(172,86),Math.abs(G(100,106)-__wh.BPM_NEAR)<1e-9,G(100,107)>__wh.BPM_NEAR,__wh.SONG_BPM['muzak/01'],__wh.SONG_BPM['muzak/02']]})()")
        c(r == [216, True, True, 0, 0, True, True, 92.2, 80], f"every song's tempo (55–140 BPM, tools/music-tiers.py); half and double time count as the same; ±6% is close {r}")
        # each song's tempo fits its group (slow under 88.5, mid to 97.8, upbeat above; a slow song may be read at 60),
        # but for the three the readings couldn't settle (left in their block's group)
        r = await g("(()=>{const w=__wh,f=b=>b<88.5?'slow':b<97.8?'mid':'up',odd=w.SONGS.filter(k=>f(w.SONG_BPM[k])!==w.tempoOf(k)&&!(w.SONG_BPM[k]>=115&&w.tempoOf(k)==='up'));return odd})()")
        c(r == ['muzak/08', 'muzak/10', 'jazz/14'], f"every song's tempo fits its group but the three left unclear {r}")
        r = await g('''(()=>{const m=__wh.MP,G=__wh.bpmGap,B=__wh.SONG_BPM,N=__wh.BPM_NEAR,a=new Audio();a.dataset.t='music';m.bag=[];m.last=-1;
          let bad=0,near=0,nearest=0,big=0,pass=new Set(),dup=0,prev=null;
          for(let i=0;i<646;i++){const fresh=!m.bag.length,bag=fresh?__wh.songsOn().filter(k=>k!==m.last):m.bag.slice();if(fresh)pass=new Set();__wh.musicCue(a);const k=a.dataset.song;
            if(!bag.includes(k))bad++;if(pass.has(k))dup++;pass.add(k);
            if(prev){const d=G(B[k],B[prev]),close=bag.filter(x=>G(B[x],B[prev])<=N);
              if(close.length){if(d<=N)near++;else bad++}else{if(Math.abs(d-Math.min(...bag.map(x=>G(B[x],B[prev]))))<1e-12)nearest++;else bad++}
              if(d>Math.log2(1.15))big++}
            prev=k}
          m.bag=[];return[bad,dup,near,nearest,big]})()''')
        c(r[0] == 0 and r[1] == 0 and r[2] > 530 and r[4] <= 20, f"three times through (216, 215, 215): each song once a time through; each next song within ±6% of the one before when any unheard one is, else the nearest; few jumps over 15% [wrong, repeats, close, nearest, big jumps] {r}")
        r = await g("(()=>{const B=__wh.SONG_BPM,keep={...B};Object.assign(B,{'jazz/14':86,'jazz/02':90.7,'jazz/10':172.3,'muzak/02':161.5});const s=[];for(let i=0;i<40;i++)s.push(__wh.musicNext(['muzak/02','jazz/02','jazz/10'],'jazz/14'));const o=[B['jazz/14'],B['jazz/02'],B['jazz/10'],B['muzak/02'],[...new Set(s)].sort()];Object.assign(B,keep);return o})()")
        c(r[4] == ['jazz/02', 'jazz/10'], f"after an 86 BPM song: a 90.7 or a 172.3 (double time), never the 161.5 {r}")
        # ☰ → Options: the Music volume, and no track to pick
        await g("document.querySelector('#menuB').click();document.querySelector('#mO').click()")
        r = await g("[!!document.querySelector('#vMd'),!!document.querySelector('#ovc select')]")
        c(r == [True, False], f"☰ → Options: Music − n +, no track dropdown {r}")
        # ☰ → Options → Playlists: a chip for each, pressed in with a ✓ while it plays; at least one stays on
        q = "[...document.querySelectorAll('.opl[id^=pl]')].map(b=>[b.id,b.textContent,b.classList.contains('on'),b.getAttribute('aria-pressed')])"
        r = await g(q)
        c(r == [['plmuzak', '✓ Elevator', True, 'true'], ['pljazz', '✓ Jazz', True, 'true'], ['pllofi', '✓ LoFi', True, 'true'], ['pldoppler', '✓ Doppler', True, 'true']], f"Playlists: Elevator, Jazz, LoFi and Doppler, all on {r}")
        await pg.click('#pllofi'); await pg.wait_for_timeout(1200)
        r = await g("[localStorage.getItem('stockroom.musoff'),__wh.songsOn().length,__wh.songsOn().some(k=>k.startsWith('lofi/'))]")
        c(r == ['lofi', 162, False], f"LoFi off: Elevator's, Jazz's and Doppler's 162 shuffle {r}")
        await pg.click('#pldoppler'); await pg.wait_for_timeout(300); await pg.click('#pljazz'); await pg.wait_for_timeout(1500)
        r = await g(q + ".concat([[localStorage.getItem('stockroom.musoff'),__wh.songsOn().length,__wh.songsOn().every(k=>k.startsWith('muzak/'))]])")
        c(r == [['plmuzak', '✓ Elevator', True, 'true'], ['pljazz', 'Jazz', False, 'false'], ['pllofi', 'LoFi', False, 'false'], ['pldoppler', 'Doppler', False, 'false'], ['lofi,doppler,jazz', 54, True]], f"Doppler and Jazz off too: only Muzak's 54 shuffle, remembered on the phone {r}")
        r = await g("(()=>{const m=__wh.MP;return[m.els[m.cur].dataset.song,m.els[1-m.cur].dataset.song,m.playing,!m.els[m.cur].paused]})()")
        c(r[0].startswith('muzak/') and r[1].startswith('muzak/') and r[2] and r[3], f"…an Elevator song plays (one from a playlist turned off hands over at once), and the next waiting is Elevator's {r}")
        r = await g('''(()=>{const a=new Audio();a.dataset.t='music';__wh.MP.bag=[];__wh.MP.last=-1;const s=new Set();for(let i=0;i<54;i++){__wh.musicCue(a);s.add(a.dataset.song)}__wh.MP.bag=[];return[s.size,[...s].every(k=>k.startsWith('muzak/'))]})()''')
        c(r == [54, True], f"…the bag: Elevator's 54, each once {r}")
        await pg.click('#plmuzak'); await pg.wait_for_timeout(300)
        r = await g(q + ".concat([[localStorage.getItem('stockroom.musoff'),[...__wh.MUS_OFF]]])")
        c(r[0][2] and not r[1][2] and not r[2][2] and r[4] == ['lofi,doppler,jazz', ['lofi', 'doppler', 'jazz']], f"the last one on can't be turned off (it shakes) {r}")
        await pg.click('#pljazz'); await pg.wait_for_timeout(200); await pg.click('#plmuzak'); await pg.wait_for_timeout(1800)
        r = await g("(()=>{const m=__wh.MP;return[m.els[m.cur].dataset.song,m.els[1-m.cur].dataset.song,m.playing,!m.els[m.cur].paused,m.els[1-m.cur].paused,localStorage.getItem('stockroom.musoff')]})()")
        c(r[0].startswith('jazz/') and r[1].startswith('jazz/') and r[2] and r[3] and r[4] and r[5] == 'lofi,doppler,muzak', f"Jazz on, Elevator off: the Elevator song hands over to a Jazz one at once {r}")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[[...__wh.MUS_OFF],__wh.songsOn().length,__wh.songsOn().every(k=>k.startsWith('jazz/'))]")
        c(r == [['lofi', 'doppler', 'muzak'], 54, True], f"after a reload the choice stands {r}")
        await g("localStorage.setItem('stockroom.musoff','muzak,jazz,lofi,doppler')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[[...__wh.MUS_OFF],__wh.songsOn().length]")
        c(r == [[], 216], f"a phone with every playlist off plays them all {r}")
        await g("localStorage.setItem('stockroom.musoff','polka')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[[...__wh.MUS_OFF],__wh.songsOn().length]")
        c(r == [[], 216], f"a playlist the game doesn't have is ignored {r}")
        # thumbs given before the renumber (no stockroom.ratev) move to the songs' new numbers once
        await g("localStorage.setItem('stockroom.rate',JSON.stringify({'jazz/07':1,'muzak/45':-1,'lofi/03':1,'doppler/21':1}));localStorage.removeItem('stockroom.ratev')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[{...__wh.RATE},JSON.parse(localStorage.getItem('stockroom.rate')),localStorage.getItem('stockroom.ratev')]")
        c(r == [{'jazz/08': 1, 'muzak/53': -1, 'lofi/03': 1, 'doppler/25': 1}] * 2 + ['6'], f"old thumbs move to the new numbers (07 → 08, 45 → 53, 21 → 25) {r}")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[{...__wh.RATE}]"); c(r == [{'jazz/08': 1, 'muzak/53': -1, 'lofi/03': 1, 'doppler/25': 1}], f"…only once {r}")
        await g("localStorage.removeItem('stockroom.rate')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        # ☰ → Options → Tempo: each song's group by its measured tempo (tools/music-tiers.py); past the data, upbeat
        r = await g("[['jazz/01','jazz/02','jazz/03','jazz/04','jazz/05','jazz/06','jazz/43','jazz/45','jazz/46','lofi/55','muzak/01','muzak/12'].map(__wh.tempoOf),__wh.PLAYLISTS.every(p=>p.tiers.length===54&&/^[smu]+$/.test(p.tiers))]")
        c(r == [['slow', 'mid', 'up', 'mid', 'slow', 'up', 'slow', 'up', 'mid', 'up', 'mid', 'up'], True], f"Tempo: each song's group from its measured tempo (jazz 43 measured slow, muzak 01 mid; each block's sixth upbeat); past the data (55 on) upbeat {r}")
        await g("localStorage.removeItem('stockroom.musoff')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("(()=>{const w=__wh,n=t=>w.SONGS.filter(k=>w.tempoOf(k)===t).length;return[n('slow'),n('mid'),n('up'),[...w.TEMPO_OFF]]})()")
        c(r == [65, 70, 81, []], f"…65 slow, 70 mid and 81 upbeat across the four playlists, all on to start {r}")
        r = await g("(()=>{const w=__wh,a=w.setTempo('up',false),b=w.songsOn().length,u=w.songsOn().some(k=>w.tempoOf(k)==='up'),c=w.setTempo('slow',false),d=w.songsOn().length,e=w.songsOn().every(k=>w.tempoOf(k)==='mid'),f=w.setTempo('mid',false);return[a,b,u,c,d,e,f,[...w.TEMPO_OFF],localStorage.getItem('stockroom.tempooff')]})()")
        c(r == [True, 135, False, True, 70, True, False, ['up', 'slow'], 'up,slow'], f"Upbeat off: 135 play; Slow off too: only the 70 mid; the last one on can't be turned off; remembered {r}")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[[...__wh.TEMPO_OFF],__wh.songsOn().length]"); c(r == [['up', 'slow'], 70], f"…after a reload the choice stands {r}")
        await g("localStorage.setItem('stockroom.tempooff','slow,mid,up')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[[...__wh.TEMPO_OFF],__wh.songsOn().length]"); c(r == [[], 216], f"a phone with every tempo off plays them all {r}")
        await g("localStorage.setItem('stockroom.musoff','jazz');localStorage.setItem('stockroom.tempooff','up')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("(()=>{const w=__wh,s=w.songsOn();return[s.length,s.every(k=>!k.startsWith('jazz/')&&w.tempoOf(k)!=='up')]})()")
        c(r == [99, True], f"playlists and tempos together: Jazz off and Upbeat off leave Elevator's, LoFi's and Doppler's 99 slow and mid {r}")
        await g("localStorage.removeItem('stockroom.musoff');localStorage.removeItem('stockroom.tempooff')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(2500)
        await g("document.querySelector('#menuB').click();document.querySelector('#mO').click()"); await pg.wait_for_timeout(300)
        tq = "[...document.querySelectorAll('.opl[id^=tp]')].map(b=>[b.id,b.textContent,b.classList.contains('on')])"
        r = await g(tq); c(r == [['tpslow', '✓ Slow', True], ['tpmid', '✓ Mid', True], ['tpup', '✓ Upbeat', True]], f"Options: Tempo chips Slow, Mid and Upbeat, all on {r}")
        await g("(()=>{const m=__wh.MP,a=m.els[m.cur];a.dataset.song=a.dataset.song.replace(/\\/\\d+$/,'/03')})()")
        await pg.click('#tpup'); await pg.wait_for_timeout(1800)
        r = await g(tq + ".concat([(()=>{const m=__wh.MP;return[__wh.tempoOf(m.els[m.cur].dataset.song),__wh.tempoOf(m.els[1-m.cur].dataset.song),m.playing,localStorage.getItem('stockroom.tempooff')]})()])")
        c(r[2][2] is False and r[3][0] != 'up' and r[3][1] != 'up' and r[3][2] and r[3][3] == 'up', f"Upbeat off by its chip: an upbeat song playing hands over at once, and the next waiting isn't upbeat {r}")
        await pg.click('#tpup'); await pg.wait_for_timeout(300)
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        await g("localStorage.removeItem('stockroom.musoff')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        if await pg.locator('#hX').count(): await pg.click('#hX')
        await pg.mouse.click(200, 300); await pg.wait_for_timeout(2500)
        # the Music volume: − / + 0 to 10, 5 to start; 0 stops it, and it stays stopped after a reload
        r = await g("(()=>{const q=s=>document.querySelector(s);if(!q('#vMd')){q('#menuB').click();q('#mO').click()}return[q('#vMn').textContent,__wh.MUSV,Math.round(__wh.MUSG.gain.value*100)/100]})()")
        c(r == ['5', 5, 2], f"Music's volume starts at 5 {r}")
        await g("(()=>{const q=s=>document.querySelector(s);q('#vMu').click();q('#vMu').click()})()")
        r = await g("[document.querySelector('#vMn').textContent,__wh.MUSV,Math.round(__wh.MUSG.gain.value*100)/100,localStorage.getItem('stockroom.vmus'),__wh.MP.playing]")
        c(r == ['7', 7, 2.8, '7', True], f"+ twice: 7, louder, still playing, remembered {r}")
        await g("(()=>{const q=s=>document.querySelector(s);for(let i=0;i<7;i++)q('#vMd').click()})()"); await pg.wait_for_timeout(300)
        r = await g("[__wh.MP.els.every(a=>a.paused),localStorage.getItem('stockroom.vmus'),__wh.MP.playing,__wh.MUSV,document.querySelector('#vMn').textContent]")
        c(r == [True, '0', False, 0, '0'], f"down to 0: it stops, and the phone remembers {r}")
        await g("localStorage.setItem('stockroom.mus','jazz')")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.mouse.click(200, 300); await pg.wait_for_timeout(600)
        r = await g("[__wh.MUSV,__wh.MP.playing,localStorage.getItem('stockroom.mus')]")
        c(r == [0, False, None], f"0 stays off after a reload, taps or not; a track picked before is cleared from the phone {r}")
        await g("__wh.setMusicVol(5)"); await pg.wait_for_timeout(1200)
        r = await g("[__wh.MP.playing,!__wh.MP.els[__wh.MP.cur].paused]")
        c(r == [True, True], f"up from 0, it plays again {r}")
        await g("__wh.setMusicVol(5);__wh.setSfxVol(5)"); await pg.mouse.click(200, 300); await pg.wait_for_timeout(2700)
        r = await g("(()=>{const m=__wh.MP,a=m.els[m.cur],G=__wh.SONG_GAIN,s=a.dataset.song,v=Object.values(G);return[Math.abs(m.g[m.cur].gain.value-__wh.MUS_VOL*G[s])<1e-3,v.length,Math.max(...v)<=2]})()")
        c(r == [True, 216, True], f"each song plays at its own gain, one for each of the 216, none raised past +6 dB {r}")
        # ---- the ambience, behind the music or on its own: Storm, with - and + from 0 to 10 (0 to start); ATC, the
        # air-traffic chatter (3 to start); the PA (3 to start); Noise (0 to start)
        r = await g("(()=>{const q=s=>document.querySelector(s);if(!q('#vstormd')){q('#menuB').click();q('#mO').click()}const cr=q('.ocredit');return[q('#vstormn')&&q('#vstormn').textContent,q('#vradion')&&q('#vradion').textContent,q('#vpan')&&q('#vpan').textContent,q('#vnoisen')&&q('#vnoisen').textContent,__wh.AMBV.storm,__wh.ATCV,__wh.NOISEV,__wh.AP.storm.playing,Object.keys(__wh.AP),[...document.querySelectorAll('.ovol>i')].map(e=>e.textContent),!!cr&&/icmusic/.test(cr.textContent)&&/inchadney/.test(cr.textContent)&&/CC BY 4.0/.test(cr.textContent)&&cr.querySelectorAll('a').length]})()")
        c(r == ['0', '3', '3', '0', 0, 3, 0, False, ['storm'], ['Sound', 'Music', 'Playlists', 'Tempo', 'Rated', 'Soundscape', 'Storm', 'ATC', 'PA', 'Noise'], 3], f"☰ → Options: Sound, Music, Playlists, Tempo, Rated, Soundscape, Storm − 0 + (off to start), ATC − 3 +, PA − 3 +, Noise − 0 +, and the storm's credit (icmusic and inchadney, CC BY 4.0, linked) {r}")
        r = await g("[__wh.STORM.claps.length,__wh.STORM.bed,__wh.STORM.claps.every(([s,d],i,A)=>d>=8&&d<=36&&(!i||s>=A[i-1][0]+A[i-1][1]+0.99)),Math.abs(__wh.AMB_VOL.storm-__wh.MUS_VOL*10**((-28.9-__wh.STORM.lufs)/20))<1e-4,__wh.STORM.clapGain,__wh.STORM_FILES]")
        c(r[0] == 27 and 300 <= r[1] <= 340 and r[2] and r[3] and abs(r[4] - 1.2589) < 1e-3 and r[5] == ['storm/bed', 'storm/thunder'], f"Storm's data: 27 claps of 8–36 s, a second apart in thunder.webm; a 5 min 20 s bed at the music's level for 5 {r}")
        r = await g("(()=>{const q=s=>document.querySelector(s),o=[];for(let i=0;i<8;i++){q('#vstormu').click();o.push(q('#vstormn').textContent)}return o})()")
        c(r == ['0.5', '1', '1.5', '2', '2.5', '3', '4', '5'], f"Storm, ATC and Noise step by halves up to 3, then whole steps {r}")
        await pg.wait_for_function("(()=>{const P=__wh.AP.storm,a=P.els[P.cur];return a&&a.duration>0&&!a.paused&&a.currentTime>+a.dataset.cue+0.2})()", timeout=20000, polling=50)
        r = await g("(()=>{const P=__wh.AP.storm,a=P.els[P.cur];return[__wh.AMBV.storm,P.playing,!a.paused,a.src.endsWith('music/storm/bed.webm'),Math.round(a.duration),+a.dataset.cue,+a.dataset.until-(+a.dataset.cue),Math.abs(a.currentTime-(+a.dataset.cue))<6,P.g[P.cur].gain.value<__wh.AMB_VOL.storm*0.9,Math.round(__wh.AMBG.storm.gain.value*100)/100,__wh.MP.playing,localStorage.getItem('stockroom.vstorm')]})()")
        c(r[:5] == [5, True, True, True, 320] and 0 <= r[5] <= 195 and 50 <= r[6] <= 110 and r[7] and r[8] and r[9] == 2 and r[10] and r[11] == '5', f"Storm up to 5: the rain bed plays behind the music from a spot (by the mood) for 50–110 s, still fading in as its sound starts, at the music's level for 5, remembered {r}")
        await pg.wait_for_timeout(4500)
        r = await g("(()=>{const P=__wh.AP.storm;return Math.abs(P.g[P.cur].gain.value-__wh.AMB_VOL.storm)<1e-3})()")
        c(r, f"…faded all the way in by 4 s {r}")
        r = await g("(()=>{const P=__wh.AP.storm,i=P.cur,a=P.els[i],b=P.els[1-i];return[b.paused,b.dataset.song,b.src.endsWith('music/storm/bed.webm'),+b.dataset.until-(+b.dataset.cue)]})()")
        c(r[0] and r[1] == 'storm' and r[2] and 50 <= r[3] <= 110, f"…the other copy waits at a spot of its own {r}")
        r = await g("""(()=>{const P=__wh.AP.storm,i=P.cur,a=P.els[i];a.currentTime=+a.dataset.until-0.6;return new Promise(res=>setTimeout(()=>{const j=P.cur,b=P.els[j],ga=P.g[i].gain.value,gb=P.g[j].gain.value,V=__wh.AMB_VOL.storm;
          res([i!==j,!b.paused,!a.paused,ga>0.2*V&&ga<0.98*V,gb>0.2*V&&gb<0.98*V])},3200))})()""")
        c(r == [True, True, True, True, True], f"at its time the other copy takes over from its spot, the two crossing over 8 s (both sounding partway) {r}")
        await pg.wait_for_timeout(7500)
        r = await g("(()=>{const P=__wh.AP.storm,a=P.els[1-P.cur];return[a.paused,Math.abs(P.g[P.cur].gain.value-__wh.AMB_VOL.storm)<1e-3,+a.dataset.until-(+a.dataset.cue)]})()")
        c(r[0] and r[1] and 50 <= r[2] <= 110, f"…then the first stops and waits at a new spot {r}")
        r = await g("(async()=>{const s=new Set(),P=__wh.AP.storm,wait=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<4;i++){__wh.setAmbVol('storm',0);__wh.setAmbVol('storm',5);s.add(P.els[P.cur].dataset.cue);await wait(30)}return[s.size,P.playing]})()")
        c(r[0] >= 3 and r[1], f"down to 0 and up again, it starts somewhere new each time {r}")
        # the mood: two slow waves, calm to wild
        r = await g("(()=>{const v=[];for(let t=0;t<6000;t+=10)v.push(__wh.stormMood(t));return[Math.min(...v),Math.max(...v),v.every(x=>x>=0&&x<=1),Math.max(...v.slice(1).map((x,i)=>Math.abs(x-v[i])))]})()")
        c(r[0] < 0.2 and r[1] > 0.8 and r[2] and r[3] < 0.07, f"the storm's mood swings from calm to wild and back over minutes, never more than 0.07 in 10 s {r}")
        # a clap: a copy of thunder.webm at its start, at a speed, a distance (gain and dullness) and a side
        await pg.wait_for_function("__wh.THN.els.length===2||(__wh.stormClap(),__wh.THN.els.length===2)", timeout=5000)
        await g("__wh.THN.els.forEach(a=>{a.pause();a.hushing=false})")
        r = await g("""(async()=>{const T=__wh.THN,ok=__wh.stormClap(),i=T.els.findIndex(a=>!a.paused),a=T.els[i],[s,d]=__wh.STORM.claps[T.last],wait=ms=>new Promise(r=>setTimeout(r,ms));
          for(let k=0;k<40&&a.currentTime<s+0.3;k++)await wait(100);const V=__wh.AMB_VOL.storm*__wh.STORM.clapGain,g=T.g[i].gain.value,f=T.f[i].frequency.value,pn=T.p[i].pan.value;
          return[ok,i>=0,a.src.endsWith('music/storm/thunder.webm'),a.currentTime>=s&&a.currentTime<s+5,a.playbackRate>=0.82&&a.playbackRate<=1.06,a.preservesPitch,g>=V*0.25-1e-6&&g<=V+1e-6,f>=699&&f<=8001,Math.abs(pn)<=0.5,T.end[i]===s+d]})()""")
        c(r == [True, True, True, True, True, False, True, True, True, True], f"a clap: thunder.webm from the clap's start, at 0.82–1.06 speed with the pitch, 0 to 12 dB down, dulled to 700–8000 Hz, panned up to halfway {r}")
        r = await g("""(async()=>{const T=__wh.THN,i=T.els.findIndex(a=>!a.paused),a=T.els[i];a.currentTime=T.end[i]-0.2;await new Promise(r=>setTimeout(r,1200));return[a.paused,T.g[i].gain.value]})()""")
        c(r == [True, 0], f"…at the clap's end it fades and stops {r}")
        r = await g("""(()=>{const T=__wh.THN,n=__wh.STORM.claps.length,run=k=>Array.from({length:k},()=>{__wh.stormClap();T.els.forEach(a=>{a.pause();a.hushing=false});return T.last});T.bag=[];const a=run(n-1),b=run(n-1);return[new Set(a).size,new Set(b).size,!b.includes(a[n-2]),new Set([...a,...b]).size]})()""")
        c(r == [26, 26, True, 27], f"the claps come from a bag: every one once before any again, the one that ends a time through sitting out the next {r}")
        r = await g("""(()=>{const T=__wh.THN;T.els.forEach(a=>a.play().catch(()=>{}));const ok=__wh.stormClap();T.els.forEach(a=>{a.pause();a.hushing=false});return ok})()""")
        c(r is False, f"a clap that comes while both copies are busy is skipped {r}")
        r = await g("""(async()=>{const T=__wh.THN,now=performance.now()/1000;T.seen=now;T.next=now;for(let k=0;k<30&&!T.els.some(a=>!a.paused);k++)await new Promise(r=>setTimeout(r,100));return[T.els.some(a=>!a.paused),T.next-performance.now()/1000]})()""")
        c(r[0] and 10 <= r[1] <= 1e4, f"a clap that's due comes on the bed's next tick; the next is due 12 s or more after {r}")
        r = await g("""(async()=>{const T=__wh.THN,P=__wh.AP.storm,wait=ms=>new Promise(r=>setTimeout(r,ms));Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
          document.dispatchEvent(new Event('visibilitychange'));await wait(600);const h=[P.playing,T.els.every(a=>a.paused)];Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});
          document.dispatchEvent(new Event('visibilitychange'));await wait(800);return[...h,P.playing,T.next-performance.now()/1000>=3]})()""")
        c(r == [False, True, True, True], f"hidden, the rain and the thunder stop; back, the rain carries on and the next clap waits a few seconds {r}")
        # ---- Noise: warm noise, each ear its own loop
        await g("(()=>{const q=s=>document.querySelector(s);for(let i=0;i<8;i++)q('#vnoiseu').click()})()")
        await pg.wait_for_function("!!__wh.NZ.node&&__wh.MUSG.context.state==='running'", timeout=5000, polling=50)
        try: await pg.wait_for_function("__wh.NZ.g.gain.value<__wh.NOISE_VOL*0.9", timeout=1500, polling=50)
        except Exception: pass
        r = await g("[__wh.NOISEV,__wh.NZ.on,localStorage.getItem('stockroom.vnoise'),Math.round(__wh.NZ.bus.gain.value*100)/100,__wh.NZ.g.gain.value<__wh.NOISE_VOL,document.querySelector('#vnoisen').textContent]")
        c(r == [5, True, '5', 2, True, '5'], f"Noise up to 5: it plays at the music's level for 5, fading in, remembered {r}")
        await pg.wait_for_timeout(4300)
        r = await g("Math.abs(__wh.NZ.g.gain.value-__wh.NOISE_VOL)<1e-4"); c(r, f"…faded all the way in by 4 s {r}")
        r = await g("[__wh.AW.w instanceof Worker,__wh.NZ.src.map(s=>[s.loop,Math.round(s.buffer.duration*10)/10,s.buffer.numberOfChannels]),__wh.NZ.node.constructor.name]")
        c(r == [True, [[True, 19.7, 1], [True, 23.3, 1]], 'ChannelMergerNode'], f"…from two loops made in a worker, one an ear, of lengths that don't line up, on native nodes (no worklet) {r}")
        y = await g("""(async()=>{const ctx=new OfflineAudioContext(2,48000*6,48000),bufs=await __wh.noiseBufs(ctx),
          hp=ctx.createBiquadFilter(),lp=ctx.createBiquadFilter();hp.type='highpass';hp.frequency.value=20;lp.type='lowpass';lp.frequency.value=9000;hp.Q.value=lp.Q.value=__wh.BUTTER_Q;__wh.noisePlay(ctx,bufs,hp,0,1);lp.connect(ctx.destination);hp.connect(lp);
          const b=await ctx.startRendering();return[Array.from(b.getChannelData(0).subarray(48000)),Array.from(b.getChannelData(1).subarray(48000))]})()""")
        import numpy as np, pyloudnorm as pyln
        Y = np.array(y).T; L = pyln.Meter(48000).integrated_loudness(Y)
        f = np.fft.rfftfreq(len(Y), 1 / 48000); S = np.abs(np.fft.rfft(Y[:, 0])) ** 2
        band = lambda a, b: 10 * np.log10(S[(f >= a) & (f < b)].mean())
        slope = [band(100 * 2 ** k, 100 * 2 ** (k + 0.5)) - band(100 * 2 ** (k + 1), 100 * 2 ** (k + 1.5)) for k in range(5)]
        corr = np.corrcoef(np.diff(Y[:, 0]), np.diff(Y[:, 1]))[0, 1]
        c(abs(L + 38.45) < 0.4 and all(3.5 < x < 5.5 for x in slope) and abs(corr) < 0.02, f"the noise falls 4.5 dB an octave (100 Hz–6 kHz: {[round(x, 2) for x in slope]}), at the loudness NOISE_VOL is set for ({L:.2f} LUFS), each ear its own (correlation {corr:.3f})")
        # the loop has no seam: the step from its end to its start is an ordinary one, and the half second faded across
        # it is as loud as the rest (the mean over eight loops, sample-to-sample steps, which the low end doesn't sway)
        r = await g("""(()=>{const R=48000,x=R/2;let step=0,ratio=0;for(let k=1;k<=8;k++){const[a]=__wh.noiseLoop(R,4,k*7919),n=a.length;
          let d=0;for(let i=1;i<n;i++)d+=(a[i]-a[i-1])**2;const rms=Math.sqrt(d/(n-1));step=Math.max(step,Math.abs(a[0]-a[n-1])/rms);
          let e=0;for(let i=1;i<x;i++)e+=(a[i]-a[i-1])**2;ratio+=(e/(x-1))/(d/(n-1))/8}return[Math.round(step*100)/100,Math.round(10*Math.log10(ratio)*100)/100]})()""")
        c(r[0] < 4 and abs(r[1]) < 0.5, f"the loop has no seam: its largest end-to-start step in steps of an ordinary size, the faded half second within 0.5 dB [step ÷ rms, dB] {r}")
        r = await g("(async()=>{__wh.setMusicVol(0);__wh.setAmbVol('storm',0);const s=__wh.AMBV.storm;await new Promise(r=>setTimeout(r,2500));return[s,__wh.NZ.on,__wh.ATCG.context.state]})()")
        c(r == [0, True, 'running'], f"Noise on its own keeps the sound awake {r}")
        r = await g("(async()=>{const q=s=>document.querySelector(s);for(let i=0;i<8;i++)q('#vnoised').click();const n=__wh.NZ.node;await new Promise(r=>setTimeout(r,600));return[__wh.NOISEV,__wh.NZ.on,n,__wh.NZ.bufs,localStorage.getItem('stockroom.vnoise')]})()")
        c(r == [0, False, None, None, '0'], f"Noise down to 0: it fades and lets its players and loops go, remembered {r}")
        await g("__wh.setMusicVol(5);__wh.setAmbVol('storm',5)"); await pg.wait_for_timeout(500)
        # ---- ATC: the bank, each clip its own file, an exchange every 22-46 s
        r = await g("(()=>{const w=__wh,X=w.ATC_X,cl=X.flat().map(t=>t[0]).filter(c=>c);return[cl.length,new Set(cl).size,Math.max(...cl),X.length,X.flat().filter(t=>!t[0]).length,X.flat().filter(t=>t[1]>=0.95).length,w.ATC_WAIT,w.ATC_GAP,w.atcSrc(7),w.ATC_SR,Math.abs(w.ATC_VOL-w.MUS_VOL*10**((-30-w.ATC_LUFS)/20))<1e-9]})()")
        c(r[0] == r[1] == r[2] and 280 <= r[0] <= 320 and r[3] >= 120 and r[4] > 0 and r[5] > 0 and r[6:] == [[22, 46], [0.2, 0.4], 'music/atc/007.webm', 24000, True], f"ATC: about 300 clips, each its own file, in exchanges with double clicks and say-agains (an unreadable call); one every 22–46 s; at 5 as loud as the music at 5 (−30 LUFS) {r}")
        # given the same random numbers, the game's radio gives the tool's samples (tools/atc/compare.py does every case)
        import sys as _s; _s.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools', 'atc'))
        import compare, numpy as np
        P = compare.atc.load_presets(); sp = compare.decode(os.path.join(compare.STOCK, 'music', 'atc', '005.webm'))
        for q, het in ((0.25, False), (0.75, True)):
            y = compare.py_tx(P, sp, q, het, 77)
            rr = await g(compare.RENDER, {'sr': 24000, 'len': len(y) / 24000 + 0.01, 'items': [{'sp': compare.b64(sp), 'q': q, 'het': het, 'seed': 77, 'at': 0}]})
            j = compare.unb64(rr['y'])[:len(y)]; snr = 10 * np.log10(np.sum(y ** 2) / max(1e-30, np.sum((j - y) ** 2)))
            c(round(rr['ends'][0] * 24000) == len(y) and snr > 60, f"q {q}{' stepped on' if het else ''}: given the same random numbers, the game's radio gives tools/atc/atc.py's samples ({len(y)} samples, the difference {snr:.0f} dB below)")
        r = await g("(()=>{const w=__wh,A=w.ATC,n=w.ATC_X.length;A.bag=[];const run=()=>Array.from({length:n},()=>w.atcNext());const a=run(),b=run();return[new Set(a).size,new Set(b).size,a.join()!==b.join(),a[n-1]!==b[0]]})()")
        c(r[0] == r[1] and r[0] >= 120 and r[2] and r[3], f"the exchanges come shuffled: every one once before any again, a new order each time through, never one twice running {r}")
        r = await g("(()=>{const w=__wh,q=[];for(let i=0;i<4000;i++)q.push(w.atcQ());const f=(a,b)=>q.filter(x=>x>=a&&x<=b).length/q.length;return[f(0,0.35),f(0.95,1),Math.min(...q),Math.max(...q)]})()")
        c(0.5 < r[0] < 0.6 and 0.03 < r[1] < 0.07 and r[2] >= 0 and r[3] <= 1, f"each transmission's quality drawn afresh from the default mix: over half clear, about 1 in 20 unreadable {r}")
        # the first tap set the exchanges coming; one due now plays its transmissions on the radio, the next due 22-46 s after
        r = await g("(()=>{const A=__wh.ATC,n=A.n;clearTimeout(A.timer);A.timer=0;A.src=[];__wh.atcKick(false);return[n>=1,!!A.timer,(A.at-performance.now())/1000]})()")
        c(r[0] and r[1] and 3.9 <= r[2] <= 12, f"the first tap set the exchanges coming (one has played since); with none coming, a tap brings the next in 4–12 s {r}")
        await g("__wh.atcDue(0)"); await pg.wait_for_function("__wh.ATC.src.length>0", timeout=10000)
        r = await g("(()=>{const w=__wh,A=w.ATC;return[A.src.length%2,0,A.end-__wh.ATCG.context.currentTime,(A.at-performance.now())/1000-(A.end-w.ATCG.context.currentTime),Math.abs(w.ATCG.gain.value-3/5*2*w.ATC_VOL)<1e-6,w.ATCG.context.state]})()")
        c(r[0] == 0 and r[2] > 0.3 and 21.5 <= r[3] <= 46.5 and r[4] and r[5] == 'running', f"an exchange plays (two sources a transmission, keyed and its tail), at 3 on the music's scale, and the next comes 22–46 s after it ends {r}")
        r = await g("(()=>{const q=s=>document.querySelector(s);for(let i=0;i<6;i++)q('#vradiod').click();return[__wh.ATCV,__wh.ATC.src.length,!!__wh.ATC.timer,localStorage.getItem('stockroom.vradio'),q('#vradion').textContent]})()")
        c(r == [0, 0, False, '0', '0'], f"ATC down to 0: it stops at once, nothing more comes, remembered {r}")
        await g("document.querySelector('#vradiou').click()"); await pg.wait_for_function("__wh.ATC.src.length>0", timeout=10000)
        r = await g("[__wh.ATCV,__wh.AP.storm.playing,__wh.MP.playing,Math.abs(__wh.ATCG.gain.value-0.5/5*2*__wh.ATC_VOL)<1e-6,localStorage.getItem('stockroom.vradio')]")
        c(r == [0.5, True, True, True, '0.5'], f"ATC up from 0 (to ½): an exchange comes at once, with Storm and the music playing {r}")
        # ---- the PA: the store's announcements, each clip its own file, put through the paging system live
        r = await g("(()=>{const w=__wh,L=w.PA_LIVE;return[L.length,[...L].filter(x=>x==='1').length,w.paSrc(7),w.PA_WAIT,w.PA_FIRST,w.PA_PHONE,Math.abs(w.PA_VOL-w.MUS_VOL*10**((-30-w.PA_LUFS)/20))<1e-9]})()")
        c(r[0] >= 120 and 0.7 * r[0] <= r[1] <= 0.9 * r[0] and r[2:] == ['music/pa/007.webm', [120, 300], [30, 90], 8000, True], f"the PA: about 140 announcements, mostly live pages and some recorded messages, each its own file; one every 2–5 minutes, the first 30–90 s in; at 5 as loud as the music at 5 (−30 LUFS) {r}")
        r = await g("(()=>{const w=__wh,A=w.PA,n=w.PA_LIVE.length;A.bag=[];const run=()=>Array.from({length:n},()=>w.paNext());const a=run(),b=run();return[new Set(a).size,new Set(b).size,a.join()!==b.join(),a[n-1]!==b[0],Math.min(...a),Math.max(...a)]})()")
        c(r[0] == r[1] == r[5] and r[2] and r[3] and r[4] == 1, f"the announcements come shuffled: every one once before any again, a new order each time through, never one twice running {r}")
        # a live page on the phone line: 8-bit μ-law, the line open before the talker, the hang-up's clunk at its end
        r = await g("""(async()=>{const w=__wh,sp=await w.paClip(3,w.PA_PHONE),{x,pre}=w.paLine(sp,w.atcRng());let off=0;for(const v of x){const k=Math.round(w.muEnc(v)*127);if(Math.abs(w.muDec(k/127)-v)>1e-9)off++}
          const rms=(a,b)=>Math.sqrt(x.slice(a,b).reduce((s,v)=>s+v*v,0)/(b-a));return[off,x.length-sp.length-pre,pre/8000,rms(0,pre)<0.01,rms(x.length-720,x.length)>0.05]})()""")
        c(r[0] == 0 and 0.25 <= r[2] <= 0.9 and r[3] and r[4], f"a live page goes over an 8 kHz μ-law phone line: every sample 8-bit μ-law, the line open a beat before the talker, quiet but for its hiss, and ending on the hang-up's clunk {r}")
        # the same chime every time; an announcement rendered offline through the speakers and the room
        r = await g("""(async()=>{const w=__wh,o=new OfflineAudioContext(2,48000*14,48000),a=w.paChime(o),b=w.paChime(o);const sp=await w.paClip(6,w.PA_REC_SR),s=w.paSched(o,o.destination,sp,w.PA_LIVE[5]==='1',0.1);
          const B=await o.startRendering(),L=B.getChannelData(0),R=B.getChannelData(1);let e=0,d=0;for(let i=0;i<L.length;i++){e+=L[i]*L[i];d+=(L[i]-R[i])**2}
          return[a===b,w.PA_CHIME.length===2,e>1,d/e>0.05,s.end>2,s.nodes.length>20]})()""")
        c(r == [True, True, True, True, True, True], f"the chime, a ding-dong, is made once and played the same every time; an announcement through 3–5 ceiling speakers (each its own delay, level and side) and the store's room comes out in stereo {r}")
        r = await g("(()=>{const A=__wh.PA;clearTimeout(A.timer);A.timer=0;A.src=[];__wh.paKick(false);return[!!A.timer,(A.at-performance.now())/1000]})()")
        c(r[0] and 29.9 <= r[1] <= 90, f"with none coming, a tap brings the next in 30–90 s {r}")
        await g("__wh.paDue(0)"); await pg.wait_for_function("__wh.PA.src.length>0", timeout=10000)
        r = await g("(()=>{const w=__wh,A=w.PA;return[A.end-w.PAG.context.currentTime,(A.at-performance.now())/1000-(A.end-w.PAG.context.currentTime),Math.abs(w.PAG.gain.value-3/5*2*w.PA_VOL)<1e-6,w.PAG.context===w.MUSG.context,w.PAG.context.state]})()")
        c(r[0] > 2 and 119.5 <= r[1] <= 300.5 and r[2] and r[3] and r[4] == 'running', f"an announcement plays, at 3 on the music's scale, on the music's context, and the next comes 2–5 minutes after its room rings out {r}")
        r = await g("(()=>{const q=s=>document.querySelector(s);for(let i=0;i<6;i++)q('#vpad').click();return[__wh.PAV,__wh.PA.src.length,!!__wh.PA.timer,localStorage.getItem('stockroom.vpa'),q('#vpan').textContent]})()")
        c(r == [0, 0, False, '0', '0'], f"PA down to 0: it stops at once, nothing more comes, remembered {r}")
        await g("document.querySelector('#vpau').click()"); await pg.wait_for_function("__wh.PA.src.length>0", timeout=10000)
        r = await g("[__wh.PAV,__wh.MP.playing,Math.abs(__wh.PAG.gain.value-0.5/5*2*__wh.PA_VOL)<1e-6,localStorage.getItem('stockroom.vpa')]")
        c(r == [0.5, True, True, '0.5'], f"PA up from 0 (to ½): an announcement comes at once, with the music playing {r}")
        await g("__wh.setPaVol(0)")
        await g("__wh.setMusicVol(0)"); await pg.wait_for_timeout(300)
        r = await g("[__wh.MP.playing,__wh.AP.storm.playing,__wh.ATC.src.length>0||!!__wh.ATC.timer]")
        c(r == [False, True, True], f"the music off, Storm and ATC play on their own {r}")
        await g("__wh.setAtcVol(0)")
        await pg.reload(); await pg.wait_for_function('!!window.__wh'); await pg.mouse.click(200, 300); await pg.wait_for_timeout(1500)
        r = await g("[__wh.AMBV.storm,__wh.ATCV,__wh.AP.storm.playing,!!__wh.ATC.timer,__wh.MP.playing]")
        c(r == [5, 0, True, False, False], f"after a reload, the first tap starts Storm at its level, alone; ATC stays at 0 {r}")
        await g("__wh.setAmbVol('storm',0);__wh.setMusicVol(5);localStorage.removeItem('stockroom.vstorm');localStorage.setItem('stockroom.vrain','4')")
        await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("__wh.AMBV.storm"); c(r == 4, f"a phone that had a Rain volume keeps it for Storm {r}")
        await g("localStorage.setItem('stockroom.vnoise','1.5');localStorage.setItem('stockroom.vradio','3.5')"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("[__wh.NOISEV,__wh.ATCV]"); c(r == [1.5, 3], f"a half step is kept (1.5); one there's no step for (3.5) isn't {r}")
        await g("localStorage.removeItem('stockroom.vnoise');localStorage.setItem('stockroom.vradio','0')")
        await g("__wh.setAmbVol('storm',0)")
        c(not errs, 'no page errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
        await b.close()
        # ---- the website: it plays each song from music/muzak/ and keeps it for offline
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, service_workers='allow')
        pg = await ctx.new_page(); g = pg.evaluate; errs2 = []; pg.on('pageerror', lambda e: errs2.append(str(e)))
        # a track kept from before that the game no longer plays (the old mix, Jams) is in the offline copy as the page first loads
        await pg.add_init_script("if(!sessionStorage.getItem('jamsKept')){sessionStorage.setItem('jamsKept','1');caches.open('mallsort-music').then(c=>c.put(location.origin+'/music/jams.webm',new Response('x',{headers:{'Content-Type':'audio/webm'}})))}")
        await pg.goto(SITE); await pg.wait_for_function('!!window.__wh'); await g("navigator.serviceWorker.ready"); await pg.reload(); await pg.wait_for_function('!!window.__wh')
        r = await g("caches.open('mallsort-music').then(c=>c.keys()).then(k=>k.map(x=>new URL(x.url).pathname))")
        c('/music/jams.webm' not in r, f"a kept track the game no longer plays is dropped from the offline copy {r}")
        if await pg.locator('#hX').count(): await pg.click('#hX')
        await pg.mouse.click(200, 300)
        r = await g("""(async()=>{for(let i=0;i<60;i++){const c=await caches.open('mallsort-music'),k=await c.keys(),s=__wh.MP.els[__wh.MP.cur].dataset.song;if(k.some(x=>x.url.endsWith('/'+s+'.webm')))return[s,k.map(x=>new URL(x.url).pathname),!!navigator.serviceWorker.controller];await new Promise(r=>setTimeout(r,500))}return['',[],!!navigator.serviceWorker.controller]})()""")
        c(r[1] and f'/music/{r[0]}.webm' in r[1] and all(x.startswith(('/music/muzak/', '/music/jazz/', '/music/lofi/', '/music/doppler/')) for x in r[1]) and r[2], f"the website plays a song from its playlist's folder and keeps a copy of its own the first time {r}")
        r = await g("fetch('/sw.js').then(r=>r.text()).then(t=>{const T=JSON.parse(/TRACKS = (\\[.*?\\]);/.exec(t)[1]);return[__wh.SONGS.every(k=>T.includes(k)),T.length,T.includes('storm/bed')&&T.includes('storm/thunder')&&!T.includes('rain'),T.filter(k=>k.startsWith('atc/')).length,T.filter(k=>k.startsWith('pa/')).length]})")
        c(r == [True, 656, True, 298, 140], f"the offline copy's list of tracks holds every song, the storm's two files, the radio's clips and the PA's (a kept one not on it is dropped) {r}")
        # on the website, a far spot, a song change and the ambience all play through the worker, before and after it
        # has kept a copy (its answers never change kind partway)
        await g("document.querySelector('#menuB').click();document.querySelector('#mO').click()"); await pg.wait_for_timeout(200)
        for i in range(8): await pg.click('#vstormu')
        await pg.wait_for_timeout(3000)
        await g("(()=>{const m=__wh.MP,a=m.els[m.cur];a.currentTime=__wh.musicEnd(a)-1})()"); await pg.wait_for_timeout(4000)
        await g("(()=>{const m=__wh.MP,a=m.els[m.cur];a.currentTime=__wh.musicEnd(a)-1})()"); await pg.wait_for_timeout(4000)
        r = await g("(()=>{const f=P=>{const a=P.els[P.cur];return[P.playing,!a.paused,a.readyState,!a.error,P.els.every(x=>!x.error),Math.abs(a.currentTime-(+a.dataset.cue))<20]};return[f(__wh.MP),f(__wh.AP.storm)]})()")
        c(r == [[True, True, 4, True, True, True], [True, True, 4, True, True, True]], f"the website: two song changes and Storm from a spot all play, no copy fails {r}")
        await g("(()=>{const P=__wh.AP.storm,a=P.els[P.cur];a.pause()})()"); await pg.wait_for_timeout(300)
        r1 = await g("__wh.AP.storm.playing"); await pg.mouse.click(200, 300); await pg.wait_for_timeout(800)
        r = await g("(()=>{const P=__wh.AP.storm;return[P.playing,!P.els[P.cur].paused]})()")
        c(r1 is False and r == [True, True], f"paused by the phone, the next tap starts it again {r1, r}")
        await g("__wh.setAmbVol('storm',0)")
        await ctx.set_offline(True)
        kept = await g("caches.open('mallsort-music').then(c=>c.keys()).then(k=>new URL(k.find(x=>__wh.PLAYLISTS.some(p=>x.url.includes('/'+p.id+'/'))).url).pathname.slice(1))")
        r = await g("""(async()=>{const x=await fetch('""" + kept + """',{headers:{Range:'bytes=100-199'}});const b=await x.arrayBuffer();return[x.status,b.byteLength,x.headers.get('content-range')]})()""")
        c(r[0] == 206 and r[1] == 100 and r[2].startswith('bytes 100-199/'), f"offline, the player's range requests are answered from that copy {r}")
        # the radio's clips: fetched once, kept for offline, then answered from that copy
        await ctx.set_offline(False); await g("__wh.setAtcVol(3);__wh.atcDue(0)"); await pg.wait_for_function("__wh.ATC.src.length>0", timeout=15000)
        r = await g("""(async()=>{for(let i=0;i<20;i++){const k=(await (await caches.open('mallsort-music')).keys()).map(x=>new URL(x.url).pathname).filter(p=>p.includes('/atc/'));if(k.length)return k;await new Promise(r=>setTimeout(r,250))}return[]})()""")
        c(len(r) >= 1 and all(x.startswith('/music/atc/') and x.endswith('.webm') for x in r), f"the website keeps each radio clip it plays for offline {r}")
        await ctx.set_offline(True)
        rr = await g("(async()=>{const x=await fetch('" + r[0][1:] + "');return[x.status,(await x.arrayBuffer()).byteLength>500]})()") if r else None
        c(rr == [200, True], f"…and offline it's answered from that copy {rr}")
        await g("__wh.setAtcVol(0)")
        # Options → Keep all music offline: only in the installed app (DL.force stands in for it here)
        await ctx.set_offline(False)
        await g("__wh.closeOv();document.querySelector('#menuB').click();document.querySelector('#mO').click()"); await pg.wait_for_timeout(300)
        r = await g("!!document.querySelector('#dlRow')"); c(r is False, f"in a browser tab, Options has no Keep all music offline {r}")
        await g("__wh.closeOv();__wh.DL.force=true;document.querySelector('#menuB').click();document.querySelector('#mO').click()"); await pg.wait_for_function("/tracks left/.test(document.querySelector('#dlRow').textContent)", timeout=10000)
        r = await g("[document.querySelector('#dlB').textContent,document.querySelector('#dlRow').textContent,__wh.DL.all,__wh.dlTracks().length]")
        c(r[0] == 'Keep all music offline' and r[2] == r[3] == 656 and 'about' in r[1], f"in the installed app: Keep all music offline, with how many tracks are left and about how big {r}")
        await g("document.querySelector('#dlB').click()"); await pg.wait_for_timeout(400)
        r = await g("[__wh.DL.on,document.querySelector('#dlB').textContent,/Keeping music offline: \\d+ of 656/.test(document.querySelector('#dlRow').textContent)]")
        c(r == [True, 'Stop', True], f"…a tap keeps them all, counting as it goes, with Stop {r}")
        await pg.wait_for_function("!__wh.DL.on", timeout=300000, polling=500)
        r = await g("(async()=>{const c=await caches.open('mallsort-music'),k=new Set((await c.keys()).map(x=>new URL(x.url).pathname.slice(1)));const T=__wh.dlTracks().map(t=>'music/'+t+'.webm');return[T.filter(t=>k.has(t)).length,document.querySelector('#dlRow').textContent,!!document.querySelector('#dlB')]})()")
        c(r[0] == 656 and 'All 656 tracks are kept' in r[1] and not r[2], f"…every song, the storm's files, the radio's clips and the PA's are kept; Options says so {r}")
        await ctx.set_offline(True)
        r = await g("(async()=>{const t=['jazz/54','lofi/31','doppler/54','storm/thunder','atc/150'],o=[];for(const x of t){const y=await fetch('music/'+x+'.webm',{headers:{Range:'bytes=0-99'}});o.push(y.status)}return o})()")
        c(r == [206, 206, 206, 206, 206], f"…offline, any of them plays from the copy {r}")
        await ctx.set_offline(False)
        c(not errs2, 'no page errors on the website' + (': ' + '; '.join(errs2[:3]) if errs2 else ''))
        await b.close(); c.done()
run(main)
