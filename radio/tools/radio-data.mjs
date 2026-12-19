// Writes the radio's data from the game's own (mallsort/src/data/music.js, scapes.js, atc.js and pa.js) into the app's
// assets as radio-data.json: every song's id, title, playlist, gain, tempo, tempo group and key; the playlists; the
// soundscapes, also as the lines the engine reads (cpp/engine/scape.h); and ATC's and the PA's data as the lines
// cpp/engine/speech.h reads.
// Run by `npm run sync` before every build.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const data = join(here, '..', '..', 'mallsort', 'src', 'data');
const load = (file, name) => new Function(readFileSync(join(data, file), 'utf8') + `\nreturn ${name};`)();
const PLAYLISTS = load('music.js', 'PLAYLISTS'), SCAPES = load('scapes.js', 'SCAPES');
const ATC = load('atc.js', '{ ATC_R, ATC_MIX, ATC_GAP, ATC_CLICK_GAP, ATC_WAIT, ATC_HET, ATC_LUFS, ATC_X }');
const PA = load('pa.js', '{ PA_LIVE, PA_LUFS }');
const TIER = { s: 'slow', m: 'mid', u: 'up' };
// The radio's own soundscapes over the game's: Mall plays as a worn 70s background-music tape on the mall's ceiling
// speakers (cpp/engine/worn.h), its room fed by the speakers, at the loudness of the game's Mall.
const RADIO_SCAPES = { mall: { chain: [['oldtape'], ['cones']], roomDb: -10.24, gain: 1.122 } };
for (const S of SCAPES) Object.assign(S, RADIO_SCAPES[S.id] || {});
// the game's soundscapes the radio leaves out
const RADIO_SKIP = new Set(['lobby']);
SCAPES.splice(0, SCAPES.length, ...SCAPES.filter(S => !RADIO_SKIP.has(S.id)));

const songs = [];
for (const p of PLAYLISTS) {
  p.gain.forEach((gain, i) => {
    if (gain === null) return;
    songs.push({
      id: `${p.id}/${String(i + 1).padStart(2, '0')}`,
      title: (p.titles && p.titles[i]) || `${p.name} ${i + 1}`,
      list: p.name,
      gain,
      bpm: p.bpm[i],
      key: p.keys ? p.keys[i] : null,
      tempo: TIER[p.tiers && p.tiers[i]] || 'up',
    });
  });
}
const scapeLines = S => {
  const L = [`scape ${S.id} ${S.gain} ${S.rate || 1} ${S.roomDb || 0}`];
  for (const [k, a, b, c] of S.chain) {
    if (k === 'tape') L.push(`tape ${a} ${b}` + (c ? ' ' + c.join(' ') : ''));
    else L.push([k, a, b, c].filter(v => v !== undefined).join(' '));
  }
  const R = S.room;
  if (R) {
    L.push(`room ${R.rt} ${R.pre} ${R.scale} ${R.apScale} ${R.apG} ${R.hf} ${R.erLp} ${R.erGain} ${R.tail}`);
    for (const e of R.er) L.push('er ' + e.join(' '));
  }
  return L.join('\n');
};
// ATC and the PA as the lines the engine reads (cpp/engine/speech.h)
const R = ATC.ATC_R;
const speech = [
  ['atc_r', ...R.cutoff_hz, ...R.highpass_hz, ...R.hiss, ...R.drive, ...R.voice, R.flutter_from_q, R.flutter_depth,
    R.dropouts_from_q, R.crackle_per_s, R.burst, R.click, ...R.tail_s, ...R.carrier_lead_s, R.heterodyne.hz,
    R.heterodyne.wobble_hz, R.heterodyne.level, R.master].join(' '),
  ...ATC.ATC_MIX.map(m => 'atc_mix ' + m.join(' ')),
  ['atc', ...ATC.ATC_GAP, ATC.ATC_CLICK_GAP, ...ATC.ATC_WAIT, ATC.ATC_HET, ATC.ATC_LUFS].join(' '),
  ...ATC.ATC_X.map(ex => 'atc_x ' + ex.map(t => t.join(' ')).join(' ')),
  `pa ${PA.PA_LIVE} ${PA.PA_LUFS}`,
].join('\n');
const scapes = SCAPES.map(S => ({ id: S.id, name: S.name }));
const playlists = PLAYLISTS.filter(p => songs.some(s => s.id.startsWith(p.id + '/'))).map(p => ({ id: p.id, name: p.name }));
const out = join(here, '..', 'android', 'app', 'src', 'main', 'assets', 'radio-data.json');
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify({ songs, playlists, scapes, scapeText: SCAPES.map(scapeLines).join('\n'), speechText: speech }));
console.log(`radio-data.json: ${songs.length} songs`);
