// ---------- the Robots path ----------
// One tile in the store's Upgrades, Robots, buys every robot and everything they learn, a step at a time. Each step
// raises one card: a kind's level (clunk, clink, clank: what every robot of that kind knows), a bay's own robot
// (clunk2 … clink5, at its kind's level), Robot lifts or the robots' beacons. A step is done once its card has reached
// its level. The order follows what's left for you to do as the shop grows: at first you sort and the robots only
// carry; then they keep each line together while you gather colors; then they gather colors to your beacons; then they
// lay the floor out while you run the seasons and the tables; at the last they keep up through rushes while you serve.
// A step with a gate (a bay full, a shelf rack) waits without blocking: the tile offers the first step not yet done whose
// gate is open and whose card's level before it is done, so a step skipped past comes back first once ready. A step's
// price is its place's (RB_P0, RB_GROW more a step, × the store's multiplier), so the order of buying doesn't change
// the total.
// [card, level, what it does in a few words, gate (a bay that must be full, or 'rack'), what it does in full]
const RB_STEPS = [
  // you sort everything; the robots carry
  ['clunk', 1, 'Hire Clunk', 0, `Clunk unpacks the ${ic('box')} box between rushes, setting each load down on the nearest free spot by his square. He has no idea where things go, and he fumbles.`],
  ['clink', 1, 'Hire Clink', 0, "Clink tidies the floor between rushes: he merges a line's part-full piles into full ones."],
  ['clunk', 2, 'Clunk: beside its line', 0, 'Clunk sets each load down beside the rest of its line, and carries strays back to it. He walks faster.'],
  ['clank', 1, 'Hire Clank', 0, `Clank rolls about the ${ic('box')} box swapping piles until it's sorted by color.`],
  // you gather colors; the robots keep each line together
  ['clink', 2, 'Clink: gathers a line', 0, "Clink brings each line's piles together, and tends the display tables. He walks faster."],
  ['clunk', 3, 'Clunk: tops off', 0, 'Clunk tops off part-full piles of a line first, then sets the rest beside them. He carries 8, walks faster and fumbles less.'],
  ['clank', 2, 'Clank: by picture, faster', 0, 'Clank sorts each color by thing too, and rolls twice as fast.'],
  ['clink2', 1, 'Hire Clink 2', 2, "Bay 2's own Clink, knowing what Clink knows. The robots share the work: each takes what's nearest it."],
  ['clunk2', 1, 'Hire Clunk 2', 2, "Bay 2's own Clunk, knowing what Clunk knows. The robots share the work: each takes what's nearest it."],
  ['lifts', 1, 'Robot lifts', 2, 'The robots step into any robot square and out of any other, when that makes their way shorter.'],
  // you place the beacons; the robots gather each color to them
  ['clink', 3, 'Clink: gathers colors', 0, 'Clink gathers each color together, working toward whole colors and the beacons (✦), and swaps piles to do it. He walks faster.'],
  ['clunk', 4, 'Clunk: knows colors', 0, "Clunk starts a new line beside its color's beacon (✦) or biggest group, fills empty display tables first, and never fumbles."],
  ['clank', 3, 'Clank: faster', 0, 'Clank rolls faster still.'],
  ['clink3', 1, 'Hire Clink 3', 3, "Bay 3's own Clink, knowing what Clink knows."],
  ['clunk3', 1, 'Hire Clunk 3', 3, "Bay 3's own Clunk, knowing what Clunk knows."],
  // you run the seasons, the tables and what to keep; the robots lay the floor out
  ['clink', 4, 'Clink: rainbow', 0, 'Within each bay, Clink lays the colors out in rainbow order, red at the left to cream at the right, where he can. He walks faster.'],
  ['bcnbot', 1, 'Robots: manage beacons', 0, "The robots keep a beacon (a silver ✦) on the heart of each color's biggest group, and move it as the group moves. A color with a beacon of yours is left to you; tap ✦, then a silver one, to make it yours."],
  ['clink', 5, 'Clink: moves racks', 'rack', 'Clink shoves shelf racks to their beacons (✦).'],
  ['clank', 4, 'A second Clank', 0, `A second Clank in the ${ic('box')} box.`],
  ['clink4', 1, 'Hire Clink 4', 4, "Bay 4's own Clink, knowing what Clink knows."],
  ['clunk4', 1, 'Hire Clunk 4', 4, "Bay 4's own Clunk, knowing what Clunk knows."],
  // you serve; the robots keep up, rushes too
  ['clunk', 5, 'Clunk: night shift', 0, 'Clunk works during rushes too, and carries 12.'],
  ['clink5', 1, 'Hire Clink 5', 5, "Bay 5's own Clink, knowing what Clink knows."],
  ['clunk5', 1, 'Hire Clunk 5', 5, "Bay 5's own Clunk, knowing what Clunk knows."],
];
// what a card's level does, in its step's words
const rbWords = (id, l) => (RB_STEPS.find(s => s[0] === id && s[1] === l) || [])[4] || '';
const RB_P0 = 40, RB_GROW = 1.2;
const rbDone = i => lvl(RB_STEPS[i][0]) >= RB_STEPS[i][1];
// a step is open once its gate is, and the step before it on its own card is done (Clink: rainbow waits for Clink:
// moves racks, so a card's level always counts its steps)
const rbBefore = i => RB_STEPS.findIndex(s => s[0] === RB_STEPS[i][0] && s[1] === RB_STEPS[i][1] - 1);
const rbGate = i => { const g = RB_STEPS[i][3]; return !g || (g === 'rack' ? fixCount('rack') > 0 : W >= g * BAY); };
const rbOpen = i => rbGate(i) && (RB_STEPS[i][1] === 1 || lvl(RB_STEPS[i][0]) >= RB_STEPS[i][1] - 1);
// the step the tile offers (-1: none ready), and whether any is left at all
function rbNext() { for (let i = 0; i < RB_STEPS.length; i++) if (!rbDone(i) && rbOpen(i)) return i; return -1; }
const rbLeft = () => RB_STEPS.some((_, i) => !rbDone(i));
// the steps the tile has skipped past, waiting (all those left when none is ready), in words: "Clunk 2 (Bay 2 full)",
// "Clink: rainbow (after Clink: moves racks)"
const rbWaiting = () => { const n = rbNext(); return RB_STEPS.map((s, i) => [s, i]).filter(([, i]) => !rbDone(i) && !rbOpen(i) && (n < 0 || i < n))
  .map(([s, i]) => `${s[2].replace(/^Hire /, '')} (${!rbGate(i) ? (s[3] === 'rack' ? 'a shelf rack' : `Bay ${s[3]} full`) : `after ${RB_STEPS[rbBefore(i)][2]}`})`); };
// a step's price before the store's multiplier: its place's
const rbCost = i => RB_P0 * Math.pow(RB_GROW, i);
// the robot a step is about, for the tile's picture
const rbIcon = i => { const id = RB_STEPS[i][0]; return id === 'lifts' ? 'lift' : id === 'bcnbot' ? 'bcnbot' : id.startsWith('clank') ? 'clank' : id.startsWith('clink') ? 'clink' : 'clunk'; };
// Buying the next step: its card goes up a level (a new robot rolls in at its square; Clank into the box), and the robots
// it teaches sparkle and sing.
function rbBuy() {
  const i = rbNext(); if (i < 0) return false;
  const id = RB_STEPS[i][0]; ensureBayCards(); takeCard(id); rbCheer(id); return true;
}
function rbCheer(id) {
  if (id === 'clank') { for (const b of ckBots()) clankSay(b, '♪'); return; }
  const kind = id.replace(/\d+$/, ''), all = kind === 'lifts' || kind === 'bcnbot';
  if (kind === 'bcnbot') bcnTendNow();
  for (const [b] of robots()) if (botLv(b) && (all || (kind === 'clink') === !!b.clink)) { botSay(b, '', null, 'sparkle'); botSay(b, '♪'); }
}
