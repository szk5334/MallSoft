#!/usr/bin/env python3
"""The store's PA: write made-up announcements and speak them with Kokoro into clean clips. The game garbles them live
(view/pa.js): a live page goes through the phone, the paging limiter, the ceiling speakers and the store's room. See
README.md.

  python3 pa.py script -o lines.json            # the announcements (live pages and recorded messages)
  python3 pa.py speak lines.json -o clips --opus   # clean clips + clips/manifest.json
"""
import argparse, json, os, random, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'atc'))
from atc import write_wav  # noqa: E402

# Kokoro's American voices, less the novelty ones (af_nicole whispers, am_puck and am_santa are characters)
LIVE_VOICES = ['af_alloy', 'af_aoede', 'af_bella', 'af_heart', 'af_jessica', 'af_kore', 'af_nova', 'af_river', 'af_sarah',
               'af_sky', 'am_adam', 'am_echo', 'am_eric', 'am_fenrir', 'am_liam', 'am_michael', 'am_onyx']
REC_VOICE = 'af_heart'          # the store's recorded voice: one voice for every recorded message
LIVE_SPEED = [0.92, 1.28]       # from a careful page to a rushed one
REC_SPEED = [0.9, 0.96]

NUM = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
NAMES = ['Linda', 'Marcus', 'Darlene', 'Trevor', 'Gloria', 'Dwayne', 'Keisha', 'Ray', 'Patty', 'Hector', 'Bonnie', 'Glen', 'Tammy',
         'Curtis', 'Rhonda', 'Luis', 'Sheila', 'Dale', 'Yvonne', 'Jerome', 'Becky', 'Andre', 'Connie', 'Wes', 'Lorraine', 'Terrell']
# departments and goods from the game's own pictures
DEPTS = ['housewares', 'the garden center', 'sporting goods', 'hardware', 'seasonal', 'the bakery', 'the deli', 'seafood',
         'produce', 'pet supplies', 'kitchenware', 'outdoor living', 'footwear', 'camping', 'the pharmacy counter', 'electronics']
GOODS = [('teapots', 'housewares'), ('watering cans', 'the garden center'), ('beach balls', 'seasonal'), ('lanterns', 'camping'),
         ('sun hats', 'seasonal'), ('coffee mugs', 'kitchenware'), ('rolling pins', 'kitchenware'), ('garden gloves', 'the garden center'),
         ('flip-flops', 'footwear'), ('birdhouses', 'outdoor living'), ('flowerpots', 'the garden center'), ('toasters', 'housewares'),
         ('backpacks', 'camping'), ('binoculars', 'sporting goods'), ('rain boots', 'footwear'), ('swim goggles', 'sporting goods'),
         ('soup ladles', 'kitchenware'), ('umbrellas', 'seasonal'), ('sushi platters', 'seafood'), ('pretzel rolls', 'the bakery'),
         ('watermelons', 'produce'), ('jars of honey', 'produce'), ('aprons', 'kitchenware'), ('beanies', 'seasonal')]
CARS = ['blue sedan', 'silver minivan', 'red pickup', 'white hatchback', 'green station wagon', 'tan SUV', 'black coupe', 'gold sedan']
LETTERS = 'A B C D E F G H J K L M N P R S T V W X Y Z'.split()


def live(r):
    """One live page, as staff say them over the phone: who it's for, the ask, often the ask again, sometimes thanks."""
    n = lambda a, b: NUM[r.randint(a, b)]
    name, name2, reg, aisle, line = r.choice(NAMES), r.choice(NAMES), n(1, 14), n(2, 20), n(1, 4)
    dept = r.choice(DEPTS)
    T = [
        lambda: f'Price check on register {reg}. Price check, register {reg}.',
        lambda: f'Can I get a price check on aisle {aisle}, please? Price check, aisle {aisle}.',
        lambda: f'Front end backup, please. Front end backup.',
        lambda: f'Can I get some cashiers to the front, please? Cashiers to the front.',
        lambda: f'We are opening register {reg}, register {reg} is now open.',
        lambda: f'{name}, please open register {reg}. {name}, register {reg}.',
        lambda: f'Clean up on aisle {aisle}, please. Clean up, aisle {aisle}.',
        lambda: f'Can I get a clean up in {dept}? Clean up, {dept}, thank you.',
        lambda: f'Customer assistance needed in {dept}. Customer assistance, {dept}.',
        lambda: f'Code three in {dept}. Code three, {dept}.',
        lambda: f'Can I get somebody on carts, please? Carts, please. Thank you.',
        lambda: f'Code seventy five, code seventy five, thank you.',
        lambda: f'{name}, you have a call holding on line {line}. {name}, line {line}.',
        lambda: f'{name}, call on line {line}. {name}, line {line}, please.',
        lambda: f'{name}, please call the front desk. {name}, the front desk.',
        lambda: f'{name} to the service desk, please. {name}, service desk.',
        lambda: f'Manager to the front, please. Manager to the front.',
        lambda: f'Can I get a manager to register {reg}? Manager, register {reg}.',
        lambda: f'Associate to the electronics counter with a key, please. Electronics, with a key.',
        lambda: f'Can I get an associate to {dept} with a key? {dept[0].upper() + dept[1:]}, with a key, please.',
        lambda: f'{name}, {name2}, please come to the stockroom. {name}, {name2}, the stockroom.',
        lambda: f'Carry out to register {reg}, please. Carry out, register {reg}.',
        lambda: f'Can I get a carry out at the front? Carry out, please.',
        lambda: f'Customer pickup is waiting at the service desk. Pickup, service desk, please.',
        lambda: f'{name}, your delivery is at the back door. {name}, back door, please.',
        lambda: f'Would the owner of a {r.choice(CARS)}, plate starting with {r.choice(LETTERS)} {r.choice(LETTERS)}, your headlights are on.',
        lambda: f'Attention shoppers, a pair of {r.choice(["reading glasses", "car keys", "sunglasses", "gloves"])} has been turned in at the service desk.',
        lambda: f'{name}, line {line}. {name}, line {line}.',
        lambda: f'Bakery to the front, please. Bakery, to the front.',
        lambda: f'Can I get a runner to register {reg}? Runner, register {reg}, thank you.',
        lambda: f'{name}, your party is waiting at {dept}. {name}, {dept}.',
        lambda: f'Go-backs at the front, please. Go-backs, front end.',
    ]
    return r.choice(T)()


def recorded(r):
    """One recorded message in the store's own voice."""
    g, d = r.choice(GOODS); pct = r.choice(['twenty', 'twenty five', 'thirty', 'forty', 'fifty'])
    mins = r.choice(['fifteen', 'thirty'])
    T = [
        lambda: f'Attention shoppers. For the next fifteen minutes, all {g} in {d} are {pct} percent off. That\'s {g}, {pct} percent off, in {d}.',
        lambda: f'Attention shoppers. The store will be closing in {mins} minutes. Please bring your final selections to the front registers. Thank you for shopping with us.',
        lambda: f'Good evening, shoppers. The store will close in {mins} minutes. Please make your final selections. Thank you, and good night.',
        lambda: f'Thank you for shopping with us today. Don\'t forget to check out this week\'s specials in {d}.',
        lambda: (lambda b: f'Fresh {b[0]} {b[1]} coming out of the oven now in our bakery. Stop by while {b[2]} warm.')(
            r.choice([('bread', 'is', "it's"), ('pretzel rolls', 'are', "they're"), ('cinnamon buns', 'are', "they're"), ('dinner rolls', 'are', "they're")])),
        lambda: f'Attention shoppers. Today only, {g} are buy one, get one free in {d}.',
        lambda: f'Looking for something? Our associates in the bright vests are happy to help. Thank you for shopping with us.',
        lambda: f'Attention shoppers. Our pharmacy will be closing in {mins} minutes.',
        lambda: f'Welcome, shoppers. Shopping carts and baskets are available at the front entrance.',
        lambda: f'Attention shoppers. Check out the new arrivals in {d}, where {g} are now in stock.',
    ]
    return r.choice(T)()


def make_script(n_live, n_rec, seed):
    r = random.Random(seed); out, seen = [], set()
    for kind, n in (('live', n_live), ('rec', n_rec)):
        k = 0
        while k < n:
            t = live(r) if kind == 'live' else recorded(r)
            if t in seen: continue
            seen.add(t); k += 1
            out.append({'kind': kind, 'v': r.choice(LIVE_VOICES) if kind == 'live' else REC_VOICE, 't': t,
                        'speed': round(r.uniform(*(LIVE_SPEED if kind == 'live' else REC_SPEED)), 2)})
    r.shuffle(out)
    return out


def speak(lines, outdir, model, voices, opus=False, part=None):
    """Each line spoken as it's written, trimmed, at 24 kHz: clips/<nnn>.wav (and .webm with --opus). part 'i/n' speaks
    every n-th line from i (so two processes can share the work)."""
    from kokoro_onnx import Kokoro
    k = Kokoro(model, voices); os.makedirs(outdir, exist_ok=True); t0 = time.time()
    i0, step = (int(part.split('/')[0]), int(part.split('/')[1])) if part else (0, 1)
    for i in range(i0, len(lines), step):
        l = lines[i]; name = f'{i + 1:03d}'
        s, sr = k.create(l['t'], voice=l['v'], speed=l['speed'], lang='en-us')
        s = np.asarray(s, dtype=np.float64); nz = np.nonzero(np.abs(s) > 0.008)[0]; s = s[max(0, nz[0] - 480):nz[-1] + 960]
        write_wav(os.path.join(outdir, name + '.wav'), s / max(1e-9, np.max(np.abs(s))) * 0.9, sr)
        if opus:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(outdir, name + '.wav'), '-c:a', 'libopus', '-b:a', '16k',
                            os.path.join(outdir, name + '.webm')], check=True)
        print(f'{i + 1:3d} {l["kind"]:4s} {l["v"]:10s} {l["speed"]:.2f} {len(s) / sr:4.1f} s  {l["t"]}', flush=True)
    print(f'spoke in {time.time() - t0:.0f} s -> {outdir}')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--model', default=os.path.join(HERE, '..', 'atc', 'models', 'kokoro-v1.0.int8.onnx'))
    a.add_argument('--voices', default=os.path.join(HERE, '..', 'atc', 'models', 'voices-v1.0.bin'))
    s = a.add_subparsers(dest='cmd', required=True)
    p = s.add_parser('script'); p.add_argument('--live', type=int, default=112); p.add_argument('--rec', type=int, default=28)
    p.add_argument('--seed', type=int, default=136); p.add_argument('-o', default='lines.json')
    p = s.add_parser('speak'); p.add_argument('lines'); p.add_argument('-o', default='clips'); p.add_argument('--opus', action='store_true')
    p.add_argument('--part', help='i/n: every n-th line from i')
    o = a.parse_args()
    if o.cmd == 'script':
        L = make_script(o.live, o.rec, o.seed); json.dump(L, open(o.o, 'w'), indent=1); print(f'{len(L)} announcements -> {o.o}')
    else:
        speak(json.load(open(o.lines)), o.o, o.model, o.voices, o.opus, o.part)


if __name__ == '__main__':
    main()
