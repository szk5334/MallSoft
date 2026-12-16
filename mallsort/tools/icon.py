# Draws the app's icon, a 3 × 3 patch of the stockroom floor, with the game's own tile painter, into src/app/:
# icon-512.png and icon-192.png (any, and maskable: everything that matters sits in the middle 76%), apple-touch-icon.png
# (180) and favicon.png (48). The picture: a beacon's pile (the gold ✦), a full pile, a display table set to its line with its pile, Clunk on his
# square, a pile marked ✕, two plain piles and two empty spots. The marks are drawn bigger than on the floor so they read
# small. The table is built as the game builds it: a fillable slot in its line's color, its pile on top at 80% in its own slot, its color's darker shade round it, and the green
# ticket (a set table's line is in season). Needs the built artifact page served (SR_URL) and Playwright.
import asyncio, base64, os, sys
from playwright.async_api import async_playwright
URL = os.environ.get('SR_URL', 'http://localhost:8765/sr19.html')
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'app')
JS = """(px)=>{const w=__wh,M=w.MOCHA.w,C=w.COLS,c=document.createElement('canvas');c.width=c.height=px;const g=c.getContext('2d'),u=px/100;
 g.fillStyle=M.face;g.fillRect(0,0,px,px);
 const f=12*u,s=76*u/3,x0=f,y0=f;g.fillStyle=M.dt;g.fillRect(x0,y0,s*3,s*3);
 const ln=(c,pts,lw)=>{g.strokeStyle=c;g.lineWidth=lw;g.beginPath();g.moveTo(pts[0],pts[1]);for(let i=2;i<pts.length;i+=2)g.lineTo(pts[i],pts[i+1]);g.stroke()};
 const rr=(x,y,ww,hh,r)=>{g.beginPath();g.roundRect(x,y,ww,hh,r)};
 const b=Math.max(1,u*0.8),W3=s*3,dark=hex=>{const n=parseInt(hex.slice(1),16),r=(n>>16)/255,gg=(n>>8&255)/255,bb=(n&255)/255,mx=Math.max(r,gg,bb),mn=Math.min(r,gg,bb),l=(mx+mn)/2,d=mx-mn,sa=d?d/(1-Math.abs(2*l-1)):0,h=!d?0:mx===r?((gg-bb)/d+6)%6:mx===gg?(bb-r)/d+2:(r-gg)/d+4;return `hsl(${Math.round(h*60)},${Math.round(sa*100)}%,${Math.round(l*60)}%)`};
 ln(M.sh,[x0-b,y0+W3+b,x0-b,y0-b,x0+W3+b,y0-b],b*2);ln(M.hi,[x0-b,y0+W3+b,x0+W3+b,y0+W3+b,x0+W3+b,y0-b],b*2);
 const tile=(pic,col,z)=>{const t=document.createElement('canvas');t.width=t.height=Math.round(z);w.paintItem(t.getContext('2d'),w.wholeId(col,w.GLN.indexOf(pic),0),Math.round(z));return t};
 const etch=(x,y)=>{const m=s*0.04;g.globalAlpha=0.6;ln(M.sh,[x+m,y+s-m,x+m,y+m,x+s-m,y+m],b);ln(M.hi,[x+s-m,y+m,x+s-m,y+s-m,x+m,y+s-m],b);g.globalAlpha=1};
 const slot=(x,y)=>{g.fillStyle=M.face;g.fillRect(x,y,s,s);ln(M.hi,[x+b/2,y+s,x+b/2,y+b/2,x+s,y+b/2],b);ln(M.dk,[x,y+s-b/2,x+s-b/2,y+s-b/2,x+s-b/2,y],b)};
 const count=(x,y,n)=>{const fs=s*0.27,bw=fs*0.95,bh=fs*1.15;g.fillStyle=n>=4?'#ffd23f':M.win;g.fillRect(x+s-bw,y+s-bh,bw,bh);g.fillStyle=n>=4?'#14161c':M.wtxt;g.font=`800 ${fs}px system-ui`;g.textAlign='center';g.textBaseline='middle';g.fillText(String(n),x+s-bw/2,y+s-bh/2+u*0.3)};
 const pile=(x,y,pic,col,n)=>{slot(x,y);const ins=s*0.05;g.drawImage(tile(pic,col,s),x+ins,y+ins,s-2*ins,s-2*ins);if(n>1)count(x,y,n)};
 const R=s*0.17,mx=(x,y)=>[x+R+s*0.03,y+R+s*0.03];
 const star=(x,y)=>{const [cx,cy]=mx(x,y);g.beginPath();for(let i=0;i<8;i++){const a=i*Math.PI/4-Math.PI/2,q=i%2?R*0.42:R;g.lineTo(cx+Math.cos(a)*q,cy+Math.sin(a)*q)}g.closePath();g.fillStyle='#ffd23f';g.fill();g.strokeStyle='#11111b';g.lineWidth=Math.max(1,R*0.18);g.stroke()};
 const cross=(x,y)=>{const [cx,cy]=mx(x,y),a=R*0.7;g.lineCap='round';g.beginPath();g.moveTo(cx-a,cy-a);g.lineTo(cx+a,cy+a);g.moveTo(cx+a,cy-a);g.lineTo(cx-a,cy+a);g.strokeStyle='#11111b';g.lineWidth=R*0.75;g.stroke();g.strokeStyle=w.TAG_COL.r;g.lineWidth=R*0.42;g.stroke();g.lineCap='butt'};
 const table=(x,y,pic,col,n)=>{g.fillStyle=C[col];g.fillRect(x,y,s,s);ln(M.hi,[x+b/2,y+s,x+b/2,y+b/2,x+s,y+b/2],b);ln(M.dk,[x,y+s-b/2,x+s-b/2,y+s-b/2,x+s-b/2,y],b);
  const z=s*0.8,o=(s-z)/2,px=x+o,py=y+o;g.fillStyle=M.face;g.fillRect(px,py,z,z);ln(M.hi,[px+b/2,py+z,px+b/2,py+b/2,px+z,py+b/2],b);ln(M.dk,[px,py+z-b/2,px+z-b/2,py+z-b/2,px+z-b/2,py],b);
  const t=tile(pic,col,z);w.drawTag(t.getContext('2d'),t.width*0.6,t.width*0.05,t.width*0.36,t.width*0.22,w.TAG_COL.g,col);const ti=z*0.05;g.drawImage(t,px+ti,py+ti,z-2*ti,z-2*ti);
  g.strokeStyle=dark(C[col]);g.lineWidth=Math.max(1.5,s*0.035);g.strokeRect(px-s*0.012,py-s*0.012,z+s*0.024,z+s*0.024);if(n>1)count(x,y,n)};
 const clunk=(x,y)=>{g.strokeStyle='rgba(239,138,60,.9)';g.lineWidth=Math.max(1.5,s*0.06);g.setLineDash([s*0.18,s*0.12]);g.strokeRect(x+0.07*s,y+0.07*s,s*0.86,s*0.86);g.setLineDash([]);
  const P={wheel:'#2b2d33',side:'#b85f26',body:'#ef8a3c',bolt:'#3b3f4a',head:'#d8dde6',lamp:'#ffd23f',screen:'#1c2430',eye:'#7fe3ff'},r=s*0.36;
  g.save();g.translate(x+s/2,y+s*0.6);
  g.fillStyle=P.wheel;rr(-r*0.86,r*0.42,r*0.52,r*0.5,r*0.16);g.fill();rr(r*0.34,r*0.42,r*0.52,r*0.5,r*0.16);g.fill();
  g.fillStyle=P.side;rr(-r*0.8,-r*0.28,r*1.6,r*0.92,r*0.22);g.fill();g.fillStyle=P.body;rr(-r*0.8,-r*0.34,r*1.6,r*0.82,r*0.22);g.fill();
  g.fillStyle='rgba(255,255,255,.22)';rr(-r*0.6,-r*0.26,r*1.2,r*0.14,r*0.07);g.fill();
  g.fillStyle=P.bolt;g.beginPath();g.arc(-r*0.42,r*0.12,r*0.1,0,7);g.arc(r*0.42,r*0.12,r*0.1,0,7);g.fill();
  g.strokeStyle=P.head;g.lineWidth=Math.max(1.5,r*0.1);g.lineCap='round';g.beginPath();g.moveTo(r*0.1,-r*1.12);g.lineTo(r*0.3,-r*1.45);g.stroke();
  g.fillStyle=P.lamp;g.beginPath();g.arc(r*0.3,-r*1.47,r*0.14,0,7);g.fill();
  g.fillStyle=P.head;rr(-r*0.62,-r*1.16,r*1.24,r*0.78,r*0.26);g.fill();g.fillStyle=P.screen;rr(-r*0.5,-r*1.06,r*1.0,r*0.56,r*0.18);g.fill();
  g.fillStyle=P.eye;g.beginPath();g.arc(-r*0.22,-r*0.8,r*0.1,0,7);g.arc(r*0.22,-r*0.8,r*0.1,0,7);g.fill();g.restore()};
 const X=i=>x0+i*s,Y=j=>y0+j*s;
 pile(X(0),Y(0),'cheese',2,3);star(X(0),Y(0));
 pile(X(1),Y(0),'bee',7,4);
 table(X(2),Y(0),'fish',5,3);
 etch(X(0),Y(1));clunk(X(1),Y(1));
 pile(X(2),Y(1),'teapot',4,2);cross(X(2),Y(1));
 pile(X(0),Y(2),'apple',3,2);etch(X(1),Y(2));pile(X(2),Y(2),'mushroom',6,4);
 return c.toDataURL('image/png')}"""
async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('SR_CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
        pg = await b.new_page(); await pg.goto(URL); await pg.wait_for_function('!!window.__wh')
        for name, px in [('icon-512.png', 512), ('icon-192.png', 192), ('apple-touch-icon.png', 180), ('favicon.png', 48)]:
            d = await pg.evaluate(JS, px)
            open(os.path.join(OUT, name), 'wb').write(base64.b64decode(d.split(',', 1)[1]))
        await b.close()
    print('icons in', OUT)
asyncio.run(main())
