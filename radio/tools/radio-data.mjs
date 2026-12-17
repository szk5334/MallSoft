// Writes the radio's data from the game's own (mallsort/src/data/music.js and storm.js) into the app's assets as
// radio-data.json: every song's id, title, playlist, gain, tempo and tempo group, the storm's recordings and the
// soundscapes (data/scapes.js), the last as the lines the engine reads (cpp/engine/scape.h).
// Run by `npm run sync` before every build.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const data = join(here, '..', '..', 'mallsort', 'src', 'data');
const load = (file, name) => new Function(readFileSync(join(data, file), 'utf8') + `\nreturn ${name};`)();
const PLAYLISTS = load('music.js', 'PLAYLISTS'), STORM = load('storm.js', 'STORM'), SCAPES = load('scapes.js', 'SCAPES');
const TIER = { s: 'slow', m: 'mid', u: 'up' };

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
const scapes = SCAPES.map(S => ({ id: S.id, name: S.name }));
const out = join(here, '..', 'android', 'app', 'src', 'main', 'assets', 'radio-data.json');
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify({ songs, storm: STORM, scapes, scapeText: SCAPES.map(scapeLines).join('\n') }));
console.log(`radio-data.json: ${songs.length} songs`);
