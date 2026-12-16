# An old shop (OLD build, 45 rushes) saved, then loaded into the NEW build and played on 15 rushes: lines and box per rush.
#   python3 tools/migrate.py OLD_URL NEW_URL
import sys, os, asyncio
OLD, NEW = sys.argv[1], sys.argv[2]; sys.argv = ['x', OLD, '0']
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'longshop.py')).read().split('async def main')[0])
async def main():
    async with async_playwright() as p:
        b, pg, errs = await open_game(p, url=OLD); g = pg.evaluate
        await g(SETUP)
        for i in range(45): r = await g(STEP + "(1)")
        await g("__wh.save()"); save = await g("localStorage.getItem('stockroom.v14')")
        d = r['del']; print('old save at rush', r['r'], 'live', d['live'], 'box', r['open']['box'])
        ctx2 = await b.new_context(viewport={'width':390,'height':844})
        await ctx2.add_init_script("(s=>{if(!sessionStorage.getItem('mig')){sessionStorage.setItem('mig','1');localStorage.clear();localStorage.setItem('stockroom.v14',s)}})(" + __import__('json').dumps(save) + ")")
        pg2 = await ctx2.new_page(); await pg2.goto(NEW)
        await pg2.wait_for_function('!!window.__wh'); g2 = pg2.evaluate
        print('loaded:', await g2("[__wh.G.rounds,__wh.liveLines().length,__wh.lineCap(),__wh.boxThings()]"))
        for i in range(15):
            r = await g2(STEP + "(1)"); d, o = r['del'], r['open']
            print(f"rush {r['r']:3d} live {d['live']:3d} gone {d['gone']:3d} | open: box {o['box']:4d} floorLines {o['flLines']:3d} stock {o['stock']:4d} truck {r['fl'].get('truck')}", flush=True)
        await b.close()
asyncio.run(main())
