// Writes the radio's data from the game's own (mallsort/src/data/music.js and storm.js) into the app's assets as
// radio-data.json: every song's id, title, playlist, gain, tempo and tempo group, and the storm's recordings.
// Run by `npm run sync` before every build.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const data = join(here, '..', '..', 'mallsort', 'src', 'data');
const load = (file, name) => new Function(readFileSync(join(data, file), 'utf8') + `\nreturn ${name};`)();
const PLAYLISTS = load('music.js', 'PLAYLISTS'), STORM = load('storm.js', 'STORM');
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
const out = join(here, '..', 'android', 'app', 'src', 'main', 'assets', 'radio-data.json');
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify({ songs, storm: STORM }));
console.log(`radio-data.json: ${songs.length} songs`);
