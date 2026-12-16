# Builds Stockroom from src:   python3 tools/build.py [--site DIR]
# The files in ORDER are joined inside one function scope (HANDOFF.md). Two builds come out of them; the game knows which
# by FILE (main/app.js):
# - the website, in DIR (by default this folder): index.html, game.js, app/*.png, manifest.webmanifest, sw.js (it keeps
#   the page, the script, the icons and the flower papers, so the game plays with no connection once visited) and
#   Stockroom.html (☰ → Download the game). The flower papers are prints/; the music is music/. Both are served from
#   beside the page.
# - the single file, dist/Stockroom.html: everything built in (the papers small), no fetches, no music; its script and its
#   styles minified with esbuild (names and spacing; the strings, the pictures' and icons' paths among them, unchanged).
import base64, glob, io, json, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DIST = os.path.join(ROOT, 'src'), os.path.join(ROOT, 'dist')
SITE = sys.argv[sys.argv.index('--site') + 1] if '--site' in sys.argv else ROOT
PRINTS = os.path.join(ROOT, 'prints')
ESBUILD = 'esbuild@0.24.0'
read = lambda p: open(os.path.join(SRC, p), encoding='utf-8').read()
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w', encoding='utf-8').write(text)

# the game's files, in the order they're joined (a file's top-level constants may use only those before it)
ORDER = '''
data/icons.js data/pictures.js data/music.js data/scapes.js data/storm.js data/atc.js data/pa.js
core/base.js core/rng.js core/sound.js core/room.js rules/catalogue.js
view/ui.js view/tiles.js view/look.js view/icons.js
rules/floor.js rules/state.js rules/box.js rules/market.js rules/orders.js rules/day.js rules/lines.js rules/seasons.js rules/museum.js
rules/powerups.js rules/store.js rules/charges.js rules/fixtures.js rules/marks.js rules/moves.js rules/tidy.js rules/relayout.js rules/hint.js
robots/robots.js robots/clunk.js robots/clink.js robots/clank.js robots/beacons.js robots/path.js
view/layout.js view/input.js view/wide.js view/panel.js view/fx.js view/bar.js view/feel.js view/music.js view/atc.js view/pa.js view/confetti.js view/floor.js view/bots.js view/cards.js
view/store.js view/gif.js view/album.js view/photo.js view/player.js view/warm.js
main/app.js main/loop.js main/start.js main/hooks.js
'''.split()
parts = [os.path.join(SRC, p) for p in ORDER]
left = set(glob.glob(os.path.join(SRC, '*', '*.js'))) - set(parts) - {os.path.join(SRC, 'sw.js')}
assert not left, f'not in ORDER: {sorted(left)}'
game = "(() => {\n'use strict';\n" + '\n'.join(open(p, encoding='utf-8').read().rstrip() + '\n' for p in parts) + '})();\n'
BUILD = re.search(r"BUILD = '([^']+)'", game).group(1)
OFF = json.loads(re.search(r"PAPER_OFF = (\[[^\]]*\])", game).group(1).replace("'", '"'))
FILE0, PAPERS0 = 'const FILE = false', "const PAPER_SRC = 'prints/', PAPER_DATA = null;"
assert game.count(FILE0) == 1 and game.count(PAPERS0) == 1
shell, css = read('shell.html'), read('style.css').rstrip()
assert shell.count('/*STYLE*/') == 1 and shell.count('/*SCRIPT*/') == 1
INLINE = '<script>\n/*SCRIPT*/\n</script>'
assert INLINE in shell
def head(p, extra): return p.replace('<title>Stockroom</title>', extra + '<title>Stockroom</title>', 1)
def esbuild(text, loader):
    r = subprocess.run(['npx', '--yes', ESBUILD, f'--loader={loader}', '--minify', '--charset=utf8', '--legal-comments=none']
                       + (['--target=es2020'] if loader == 'js' else []), input=text.encode(), capture_output=True)
    if r.returncode: sys.exit(r.stderr.decode())
    return r.stdout.decode().rstrip()

# the papers in use (the stack less those muddy on Mocha), small, for the single file: {name: data URL}
def small_papers():
    try: from PIL import Image
    except ImportError: return {}
    out = {}
    for f in sorted(glob.glob(os.path.join(PRINTS, '*.webp'))):
        name = os.path.basename(f)[:-5]
        if name in OFF: continue
        b = io.BytesIO(); Image.open(f).convert('RGB').resize((120, 168), Image.LANCZOS).save(b, 'WEBP', quality=50, method=6)
        out[name] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    return out

# ---- the single file
icon = lambda n: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(SRC, 'app', n), 'rb').read()).decode()
small = small_papers()
papers_js = json.dumps(small) if small else 'null'
script = esbuild(game.replace(FILE0, 'const FILE = true', 1).replace(PAPERS0, f"const PAPER_SRC = '', PAPER_DATA = {papers_js};", 1), 'js')
assert '</script' not in script.lower()
style = esbuild(css, 'css')
one = head(shell, f'<meta name="theme-color" content="#313244">\n<link rel="icon" href="{icon("favicon.png")}">\n')
one = one.replace('/*STYLE*/', style).replace(INLINE, '<script>' + script + '</script>')
write(os.path.join(DIST, 'Stockroom.html'), one)
# its size by part: the papers, the pictures' and icons' data and the favicon are left as they are
size = lambda s: len(s.encode())
data = sum(size(esbuild(read(p), 'js')) for p in ('data/icons.js', 'data/pictures.js'))
favicon = size(icon('favicon.png'))
parts_kb = {'code': size(script) - size(papers_js) - data, 'css': size(style), 'papers': size(papers_js), 'pictures + icons': data,
            'favicon': favicon, 'page': size(one) - size(script) - size(style) - favicon}
print(f"built dist/Stockroom.html: {size(one):,} bytes ({len(small)} papers) = " + ', '.join(f'{k} {v / 1000:.1f} kB' for k, v in parts_kb.items()))

# ---- the website
site = head(shell.replace('/*STYLE*/', css), '<meta name="theme-color" content="#313244">\n'
    '<meta name="description" content="Stockroom: sort a one-screen warehouse, fill the orders, keep the floor tidy. Plays offline.">\n'
    '<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="app/favicon.png">\n'
    '<link rel="apple-touch-icon" href="app/apple-touch-icon.png">\n<meta name="apple-mobile-web-app-capable" content="yes">\n'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n<meta name="apple-mobile-web-app-title" content="Stockroom">\n')
js = f'game.js?v={BUILD}'
site = site.replace(INLINE, f'<script src="{js}"></script>')
write(os.path.join(SITE, 'index.html'), site)
write(os.path.join(SITE, 'game.js'), '/* Stockroom: built from src by tools/build.py (do not edit here). */\n' + game)
shutil.copy(os.path.join(DIST, 'Stockroom.html'), os.path.join(SITE, 'Stockroom.html'))
os.makedirs(os.path.join(SITE, 'app'), exist_ok=True)
for f in glob.glob(os.path.join(SRC, 'app', '*.png')):
    d = os.path.join(SITE, 'app', os.path.basename(f))
    if os.path.abspath(f) != os.path.abspath(d): shutil.copy(f, d)
write(os.path.join(SITE, 'manifest.webmanifest'), json.dumps({
    'name': 'Stockroom', 'short_name': 'Stockroom', 'id': './', 'start_url': './', 'scope': './',
    'display': 'standalone', 'orientation': 'portrait', 'background_color': '#313244', 'theme_color': '#313244',
    'description': 'Sort a one-screen warehouse, fill the orders, keep the floor tidy.',
    'icons': [{'src': f'app/icon-{s}.png', 'sizes': f'{s}x{s}', 'type': 'image/png', 'purpose': 'any'} for s in (192, 512)] +
             [{'src': f'app/icon-{s}.png', 'sizes': f'{s}x{s}', 'type': 'image/png', 'purpose': 'maskable'} for s in (192, 512)],
}, indent=1, ensure_ascii=False) + '\n')
names = [os.path.basename(f)[:-5] for f in sorted(glob.glob(os.path.join(PRINTS, '*.webp')))]
files = ['./', 'index.html', js, 'manifest.webmanifest'] + [f'app/{os.path.basename(f)}' for f in sorted(glob.glob(os.path.join(SRC, 'app', '*.png')))] + \
    [f'prints/{n}.webp' for n in names if n not in OFF]
# the tracks the offline copy may keep: every playlist's songs ('muzak/01' …), the storm's two files, the radio's
# clips ('atc/001' …) and the PA's ('pa/001' …)
tracks = [f'{p}/{i + 1:02d}' for p, g in re.findall(r"\{ id: '(\w+)', name: '[^']*', gain: \[([^\]]*)\]", game) for i, x in enumerate(g.split(',')) if x.strip() != 'null']
assert len(tracks) >= 45, 'no songs found in PLAYLISTS'
tracks += re.findall(r"'(storm/\w+)'", re.search(r'STORM_FILES = (\[.*?\])', game).group(1))
assert len(tracks) >= 47, 'no storm files found'
tracks += [f'atc/{c:03d}' for c in sorted({c for x in json.loads(re.search(r'const ATC_X = (\[.*?\]);\n', game).group(1)) for c, q, h in x if c})]
tracks += [f'pa/{i + 1:03d}' for i in range(len(re.search(r"const PA_LIVE = '([01]*)'", game).group(1)))]
sw = read('sw.js').replace('/*BUILD*/', BUILD).replace('/*FILES*/', json.dumps(files, indent=1)).replace('/*TRACKS*/', json.dumps(tracks))
write(os.path.join(SITE, 'sw.js'), '/* Stockroom: built from src/sw.js by tools/build.py (do not edit here). */\n' + sw)
print(f'built the website in {SITE} (build {BUILD}; the offline copy holds {len(files)} files)')
