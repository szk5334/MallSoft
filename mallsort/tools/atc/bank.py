#!/usr/bin/env python3
"""The radio's clips for the game, from a spoken bank:

  python3 atc.py script -n 140 --seed 128 -o bank/lines.json
  python3 atc.py speak bank/lines.json -o bank/clips --opus
  python3 bank.py bank/lines.json bank/clips            # -> music/atc/NNN.webm and src/data/atc.js

Each spoken line's 16 kbps Opus clip is copied as music/atc/<nnn>.webm (001 on, in the lines file's order).
src/data/atc.js gets the exchanges (each a list of transmissions [clip, lowest q, highest q]: clip 0 for a double mic
click; a q range where the script set a quality (a say-again's unreadable call, its repeat, the controller's reply, an
ATIS: the script's own ranges), −1 to draw one from the default mix; the game draws afresh each play, and which call is
stepped on), the chance of a stepped-on call, presets.json's radio values, its default quality mix, the game's timing, and ATC_LUFS: the
chatter's loudness on the radio, measured by putting every clip, decoded from its Opus, through this tool's own radio
(atc.render, the default mix) and ffmpeg's ebur128 (the silences between gate out).
"""
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import atc

STOCK = os.path.dirname(os.path.dirname(HERE))
GAME_WAIT = [22, 46]      # s between exchanges in the game (the presets' wait is for samples)
# the q ranges make_script draws a set quality from: a say-again's unreadable first call, its repeat; the controller's
# reply and an ATIS
def q_range(q):
    return [-1, -1] if q is None else [0.95, 1.0] if q >= 0.95 else [0.6, 0.85] if q >= 0.6 else [0.0, 0.3]

def main(lines_path, clips):
    P = atc.load_presets(); L = json.load(open(lines_path)); out = os.path.join(STOCK, 'music', 'atc')
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    tmp = tempfile.mkdtemp(); n = 0; X = []; man = []
    for i, l in enumerate(L):
        if l.get('new') or not X: X.append([])
        if l['who'] == 'clicks': X[-1].append([0, *q_range(l.get('q'))]); man.append(l); continue
        f = f'{i:03d}-{l["who"]}-{l["acc"]}'; src = os.path.join(clips, f + '.webm'); assert os.path.exists(src), src
        n += 1; shutil.copy(src, os.path.join(out, f'{n:03d}.webm'))
        # decoded as the game hears it: Opus, back at the tool's rate
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', str(atc.SR), os.path.join(tmp, f + '.wav')], check=True)
        X[-1].append([n, *q_range(l.get('q'))]); man.append({**l, 'file': f + '.wav'})
    y, _ = atc.render(man, tmp, P, 'default', seed=5); w = os.path.join(tmp, 'all.wav'); atc.write_wav(w, y); lufs = atc.lufs(w)
    shutil.rmtree(tmp)
    R = {k: v for k, v in P['radio'].items() if not k.startswith('_')}
    js = f"""// ---------- the radio's data ----------
// Made by tools/atc/bank.py from the spoken bank and tools/atc/presets.json; made again, not edited by hand.
// ATC_X: the exchanges, each a list of transmissions [clip, lowest q, highest q]: clip, music/atc/<clip>.webm
// (001 on), or 0 for a double mic click (no voice); its radio quality (0 the clearest to 1 unreadable) drawn afresh
// each play from that range, or from ATC_MIX where it's −1 (a say-again's first call stays unreadable, its repeat
// rough). ATC_HET: the chance an exchange has a call stepped on (the whine). ATC_R: the radio (presets.json's "radio");
// ATC_MIX: [weight, lowest q, highest q] (its default mix); ATC_GAP: s between a call and its readback;
// ATC_CLICK_GAP: s between a double click's two keyings; ATC_WAIT: s between exchanges; ATC_LUFS: the chatter's
// loudness on the radio.
const ATC_R = {json.dumps(R, separators=(',', ':'))};
const ATC_MIX = {json.dumps(P['quality_mixes']['default'], separators=(',', ':'))}, ATC_GAP = {json.dumps(P['timing']['gap'])}, ATC_CLICK_GAP = 0.09, ATC_WAIT = {json.dumps(GAME_WAIT)},
  ATC_HET = {P['events']['heterodyne']}, ATC_LUFS = {lufs};
const ATC_X = {json.dumps(X, separators=(',', ':'))};
"""
    open(os.path.join(STOCK, 'src', 'data', 'atc.js'), 'w').write(js)
    print(f'{n} clips, {len(X)} exchanges, {sum(len(x) for x in X)} transmissions; on the radio {lufs} LUFS -> {out}, src/data/atc.js')

if __name__ == '__main__':
    main(*sys.argv[1:3])
