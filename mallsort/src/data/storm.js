// ---------- the storm's data ----------
// Made by tools/storm.py from two field recordings (never edit by hand): bed, the rain bed's length in s
// (music/storm/bed.webm, quietest rain to heaviest); lufs, its loudness as encoded; clapGain, the thunder's gain over
// the bed's (music/storm/thunder.webm); claps, each clap's [start, length] in s in thunder.webm.
const STORM = { bed: 320.1, lufs: -28.7, clapGain: 1.2589,
  claps: [[0.0,16.6],[17.6,9.4],[28.0,35.5],[64.5,27.6],[93.1,33.7],[127.8,10.0],[138.8,32.9],[172.7,33.7],[207.4,12.4],[220.8,9.4],[231.2,11.3],[243.5,15.3],[259.8,10.9],[271.7,15.1],[287.8,26.1],[314.9,24.7],[340.6,14.2],[355.8,17.3],[374.1,21.8],[396.9,20.2],[418.1,10.0],[429.1,22.0],[452.1,8.8],[461.9,11.3],[474.2,34.7],[509.9,24.4],[535.3,9.5]] };
