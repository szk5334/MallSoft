// the purple ticket (the museum's mark)
const COL_TAG = `<svg class="ctag" viewBox="0 0 36 22" aria-hidden="true"><path d="M1 11L11.8 1H35V21H11.8Z" fill="#c5a3fe" stroke="#11111b" stroke-width="2"/><circle cx="11" cy="11" r="3" fill="#11111b"/></svg>`;
// ---------- the summary ----------
// the rush's stars, row by row; the rows add up to the total
const SUM_ROWS = [['tidy', 'Tidy floor'], ['early', 'Opened early'], ['speed', 'Quick service'], ['tip', 'Tip jar'], ['combo', 'Combo'], ['gift', 'Gift wrap'], ['lunch', 'Lunch crowd'], ['sales', 'Sales'], ['wild', 'One kind, wild order'], ['rack', 'Clearance rack'],
  ['display', 'Displays'], ['museum', 'Museum'], ['clean', 'Everyone served']];
function showSummary() {
  const r = G.lastRS, nxt = G.rounds % 3 === 0 ? 'Day off' : 'Next delivery', k = r.k || {};
  const sg = n => (n < 0 ? '−' : '+') + Math.abs(n) + '★';
  const rows = SUM_ROWS.filter(([id]) => k[id]).map(([id, l], j) => `<div class="srow" style="animation:rowin .3s ease-out ${(0.15 + j * 0.12).toFixed(2)}s both"><span>${id === 'speed' ? `${l} <small>${r.served} served · ${r.perfect} perfect</small>` : l}</span><b class="${k[id] < 0 ? 'neg' : ''}">${sg(k[id])}</b></div>`).join('');
  ov(`<h2>Closed</h2><div class="bigstars" data-n="${r.stars}">${sg(r.stars)}</div><div class="sums">${rows || '<p class="omuted">No stars this rush.</p>'}</div><div class="row"><button class="big" id="nx">${nxt}</button></div>`);
  $('#nx').onclick = () => { closeOv(); afterSummary(); };
  // the total counts up as the rows come in
  const big = $('#ovc .bigstars'), end = r.stars, T = Math.max(0.9, 0.15 + SUM_ROWS.filter(([id]) => k[id]).length * 0.12 + 0.3), t0 = performance.now();
  if (end > 0 && big) { const step = () => { if (!big.isConnected) return; const u = Math.min(1, (performance.now() - t0) / 1000 / T); big.textContent = sg(Math.round(end * (1 - (1 - u) ** 2))); if (u < 1) requestAnimationFrame(step); else { big.classList.add('pop'); sChime(); } }; big.textContent = sg(0); requestAnimationFrame(step); }
}

// pips: a level, filled
const pips = (on, of) => `<span class="pips">${'<i class="on"></i>'.repeat(on)}${'<i></i>'.repeat(of - on)}</span>`;

// ---------- the menu and how to play ----------
const HELP = `<h2>MallSort</h2><p>A new shop opens on a messy floor: your first lines lie about in little piles, ready to sell or to sort. Deliveries come in the <b>${ic('box')} box</b>: open its tray (it scrolls sideways, in the order things came), tap things out of it one at a time (press and hold a pile to take all of it). Put everything away wherever you like. Nothing has a name, so your system is the only map.</p><ul>
<li><b>Tap</b> a thing to pick one up, or <b>press and hold</b> a pile to pick up all of it. You can hold 6; they line up along the bottom in the order you picked them. Tap one in your hands to bring it, and the rest of its kind, to the front.</li>
<li><b>Tap an empty spot</b> to put down the first thing you're holding, plus any more of the same kind right behind it, as one pile. <b>Press and hold</b> a pile of the thing at the front of your hands to add more of it. Piles hold 4; shelf racks (from the ${ic('cart')} store) hold 10.</li>
<li>When you <b>open the shop</b>, orders come in. The <b>orders list</b> under the floor (${ic('orders')}) shows what each customer wants. Pick the things up, in any order, then tap their order: they take everything in your hands they still want, wherever it is in your hands, and leave the rest. Quick service earns more stars, and ${ic('flame')} on the bar counts perfect services in a row. Press and hold any order to see it up close; it stays open until you lift your finger. Customers only ask for what you have, and when a rush ends its orders close.</li>
<li><b>Wild orders</b>: now and then an order asks for <b>any</b> thing of a color (a plain swatch) or <b>any</b> color of a picture (the picture on a plain tile). Fill it with any mix of them; fill it all with one kind of thing for ${WILD_BONUS}★ more.</li>
<li><b>Stuck?</b> After ${HINT_S} s with nothing picked up or handed over, the piles of the next thing the first order still needs glow gold. If they're in another bay the scroll bar glows there; if some are in the box and it's shut, ${ic('box')} glows. For a wild order, every pile that fits glows.</li>
<li>Rushes bring surprises: returns and free extras land in the box. As the days go on the shop gets busier: a third counter opens at rush 4 and a fourth at rush 16, and from rush 9 (and again from 19) customers are in more of a hurry.</li>
<li><b>The bar</b> at the top: the phase and its clock, your stars, and ${ic('stopwatch')} how long you've played your shop (it steps aside when the bar is full).</li>
<li><b>Power-ups and the ${ic('cart')} store</b>. Now and then, as you earn stars, the game pauses and gives you a power-up: a lasting upgrade (now and then two), picked for you (likelier to help with what's been hard lately: the floor, hurried customers), and every 5th one is a big one; tap Continue to play on. They come further apart as more of the deck is dealt. Tap ${ic('cart')} beside ☰ any time and the game waits while the store is open. Tap a tile to read what it does; tap it again to buy it. It sells upgrades by level (<b>Ceiling lights</b>, <b>Bigger arms</b>, <b>Taller stacks</b>, and the robots), and everything else (shelf racks, unload squares, charges like Sweep, one-time help and timed effects). Prices rise as your shop grows. The store spends your stars.</li>
<li><b>New pictures</b>: your shop starts with 16 pictures, and every other power-up brings 8 more, up to ${NPIC}.</li>
<li><b>The clearance rack</b> (${ic('tag')}, the bottom row under the six rows of storage): what you put on it sells by itself while the shop is open, about one thing every 10 s while the crowds are small and every 5 s once they grow, and customers also tack 2–4 of it on to their orders. Either way it sells for two thirds of the price: a way to get things off the floor.</li>
<li><b>Floor columns</b> (from the ${ic('cart')} store): each adds a column of storage on the right of the floor; every 7 make a bay on its own paper, up to 5 bays. Scroll with the bar under the floor: drag its thumb, tap the track to jump, or tap an arrow; drag a pile or a sleeping robot to the floor's side and it scrolls along. The clearance rack stays put, under whatever columns are on screen. Once a bay is full, its own Clunk and Clink come on the Robots path, at its corners; the robots split the work by who's nearest. <b>Unload squares</b> (one for each bay) are more places the robots unpack the box; set one down like a shelf rack, and pick it back up the same way. <b>Robot lifts</b> (a step on the Robots path) let the robots step into any robot square and out of any other.</li>
<li>Between rushes a delivery comes. It brings about what you sold since the last one (not what the clearance rack sold), and a bit more, more as the days go on. What doesn't fit stays in the box; the put-away clock counts everything in it. The bit more only tops the box up to ${BOX_PAR} things: with more than that still waiting in the box, the truck brings back that much less than you sold. A display table's crates come inside the truck, not on top. The supplier picks the lines customers want from what you already have, free. Supply is limited, and sometimes a line runs short. Each order shows what it pays.</li>
<li><b>New lines</b>: with the first five deliveries, then every other one (and when new pictures come in), you pick ${DRAFT_TAKE} of ${DRAFT_DEAL} new lines for the truck.</li>
<li>Every third rush is followed by a <b>day off</b> to tidy up and spend stars: the ${ic('cart')} store opens by itself. Tap Next delivery when you're ready.</li>
<li><b>The lunch peak</b>: a rush starts slow, gets busy in the middle and tails off at the end. Now and then an <b>early truck</b> ${ic('truck')} comes mid-rush with about half the next delivery; the next delivery brings that much less.</li>
<li><b>Discontinued lines</b>: now and then the supplier drops one of your older, less popular lines for good, on a day off. Its last ones carry a purple ticket and still sell while you have them (mark a pile ✕ to keep them for the museum); once they're gone, nobody asks for it. <b>Your shop stocks at most one line for every ${LINE_SPOTS} spots of floor</b> (never fewer than ${LINE_MIN}; more as you buy floor columns): once you're near it, new lines come once a day (after a day off), and for each one past it you pick an older, less popular line to discontinue (never one on a display table, in the season or a Grapevine pick); ${ic('curate')} marks a line you've never sold to the museum.</li>
<li><b>${ic('album')} The album</b> (☰ → Album): selling a line's last ones to the museum puts its sticker in, one for each color and picture, kept even when you start your shop over. Each shop you sell it in raises its sticker a tier: plain, silver, gold, rainbow. A line whose sticker is silver, gold or rainbow shows it on its picture and sells for half again, twice or three times as much. A page for each group of six pictures, 66 stickers to fill it; Share sends a page as a picture.</li>
<li><b>${ic('camera')} Photos</b> (${ic('camera')} on the bar or ☰ → Photo): the floor on screen or the whole floor, the robots stepped out, stamped with the day; or a GIF of 5 or 10 seconds while you play, robots and all (${ic('camera')} turns red and counts down; tap it to stop). After the connected floor, Spotless or a whole color, a ${ic('camera')} by the floor for a few seconds: a photo of it, or a GIF of the glow.</li>
<li><b>Robots</b>: one ${ic('robot')} Robots tile in the ${ic('cart')} store buys them all, a step at a time: each step hires a robot or teaches one something, and its card says what. They start simple and earn their smarts, so the early floor is yours to sort. A step that's waiting (on a full bay, say) doesn't hold the rest up: the tile offers the next one, and the waiting step comes back first once it can.</li>
<li><b>Clunk the robot</b> unpacks the box from his own square (top right). Hired, he sets each load down on the nearest free spot; as he learns, beside its line, then topping off its part-full piles, then by its color's beacon. He's clumsy at first, so check his work.</li>
<li><b>Clink</b> is a careful tidying robot from the bottom-left square. While you put away and on days off he rearranges the floor, your piles too. Hired, he only merges part-full piles of a line; as he learns, he gathers each line, then each color (round its beacon), lays each bay's colors out in rainbow order, and at the last shoves shelf racks to their beacons. ${ic('robot')} switches all the robots on or off.</li>
<li><b>Clank</b> lives in the ${ic('box')} box: a robot who rolls about it swapping piles until it's sorted by color, and later by thing too, so like sits by like; he never touches the floor, and waits while your finger is on the screen. Later steps: faster, then a second Clank.</li>
<li><b>Night Crew</b> (a charge from the ${ic('cart')} store): when the floor gets away from you, buy it between rushes and the robots rebuild it from scratch: shelf racks at the back, display tables in front of them, everything else in rainbow order with aisles, ✕ piles at the far right. What doesn't fit waits in the box. That day's tidy floor pays nothing.</li>
<li><b>${ic('rehome')} Rehome a color</b> (a charge from the ${ic('cart')} store): buy it, then tap a pile, and every pile of its color comes together in one block beside it at once (piles on tables and racks, and ✕ piles, stay where they are). Tap its button again to let it go for free. Each one you buy in a day costs half as much again.</li>
<li><b>${ic('repack')} Repack a bay</b> (a charge from the ${ic('cart')} store): between rushes, buy it, then tap a bay, and the robots lay just that bay out the Night Crew's way from what's on it (what doesn't fit goes in the box). Your tidy floor still pays that day. Each one you buy in a day costs half as much again.</li>
<li><b>${ic('reissue')} Reissue</b> (a charge from the ${ic('cart')} store): a discontinued line whose last ones all sold before you got them to the museum can come back. Pick it from the card: it costs every star that line earned this shop, and comes on the next delivery.</li>
<li><b>Charges work the moment you buy them</b> (Sweep, Flash sale, Freeze, Rush delivery, the Night Crew, Clearout, Happy hour): one that can't work right now is dimmed, and says why. <b>Shelf racks, display tables and unload squares</b> land in the ${ic('box')} box as tiles. Carry them like anything else and stack them on the floor. To use one, <b>press and hold an empty spot</b> with it first in your hands: the spot takes it. A <b>shelf rack</b> ${icFx('rack')} holds a bigger pile of any one thing. The pile on a rack is always in reach, and it shoves along with it. None of them go on the clearance rack. Tap a tile in your hands to read it or trash it.</li>
<li><b>Beacons</b>: tap ✦ in the tool row, then a pile, to make it a beacon (a gold ✦); do the same to stop. It stands for its color and its picture, one beacon to each: Clink gathers things of its color round it (or, with no beacon of their color, things with its picture), and Clunk takes a new line of its color beside it. The robots leave a beacon's pile where it is; shoved, the beacon goes with it. Once the robots manage beacons, they keep one (a silver ✦) on each color that has none of yours, at the heart of its biggest group; tap ✦, then a silver one, to make it yours.</li>
<li><b>Keep a pile where it is</b>: tap ✕ beside ✦, then a pile, to mark it (a red ✕); do the same to stop. It's not for sale: customers never ask for what's in it. The robots never move it (they may still add to it), and Sweep leaves it be. A pile is a beacon or marked ✕, not both.</li>
<li><b>Dig</b>: on the floor, a pile you can't get at, you can't see. One needs a free side (an empty spot beside it: an empty shelf rack counts) to be reached. What's on a shelf rack is always in reach; walled in, it fades from view over 90 s (<b>Ceiling lights</b>, from the store, slow that, then stop it at half, then stop it). Swipe from a thing to shove it along, with whatever's in its way, and steer it round corners as you go (a pile shoved into a pile of the same thing tops it up instead, and a line with nowhere to go squeezes like piles together); swipe from an empty spot to pull the line behind it in, and it follows your finger like a snake. Lines go onto the clearance rack and back like anywhere else (but never a shelf rack), and stop at robots' squares. Shove down against the clearance rack's bottom edge and the last thing hangs over it as your finger goes on; a whole spot past the edge, it goes back to the ${ic('box')} box (bring your finger back up and it stays). The clearance rack is always in reach, and the robots reach anything. <b>A robot asleep on the floor</b> in a rush can be dragged anywhere on the floor, turning as you go, over the piles; it carries on from there when it wakes.</li>
<li><b>Hard to tell colors apart?</b> ☰ → Options → Color patterns gives every color its own pattern.</li>
<li><b>Timers off</b> (☰ → Options): no clocks. Customers wait as long as it takes; open when you're ready, and the rush ends when everyone's served (or tap Close up). The store still costs stars. It takes effect at once. It's the calm way to play, and the easy way to show someone the game.</li>
<li><b>${ic('sparkle')} Tidy floors sparkle.</b> A thing is sorted when all of it is on the floor in the fewest piles, all touching. Sorted things of one color that touch glow together; a row in rainbow order or everything sorted with each color in one group (Spotless) gets a bigger show. When every pile on the floor links to the next beside it by a shared color or picture, sorted or not, the whole floor floods with color. A tidy floor is worth stars: a star for every two sorted things, a star more for every two in their color's biggest touching group of sorted things, and a star more for every two in their like items' biggest group; more for whole colors, rainbow rows, Spotless and a connected floor. Break a pile or a group and those stars come back off. While you put away, your stars show what the floor's worth; when you open the shop, they're banked: selling things off the floor never costs you any, and the next put-away scores the floor again.</li></ul>`;
// on the website, how to play without a connection
const HELP_APP = `<li><b>No connection needed</b>: once you've opened MallSort here, it plays offline. ☰ → ${ic('install')} <b>Install as an app</b> puts it on your phone's home screen. On a computer or Chromebook, ☰ → ${ic('disk')} <b>Download the game</b> saves it as one file to open any time; that file keeps its own save.</li>`;
// once seasons are on, a line for them
const HELP_SEA = `<li><b>Seasons</b> (from day 4): the year turns through four buying seasons, two days each with a prep day between. A season has colors, pictures and things of its own, more of each as you unlock more pictures: anything in its colors or pictures, or one of its things, is a thing of the season. On the bar, the season's colors, the days it has left and how many display tables are set (dimmed on a prep day: the season coming). Tap the season mark for the season card: its colors, pictures and things, and the things your tables are set to. <b>Display tables</b> ${icFx('table')} (from the ${ic('cart')} store, set down like a shelf rack) take any thing of the season. <b>The first thing you set on a table is its thing for the season</b>: it shows on the table, it's in season (a green ticket) whether the table is full or empty, so it sells for half as much again and customers want more of it and add it to their orders, and every delivery brings a crate of it (3 when every table has its thing). <b>Dress the tables before you open</b>: each table full to its pile's top when the shop opens pays 3★ (5★ each when every table is full). On a prep day the tables let their things go and take the next season's; a pile left on a table that no longer wants it gets a red ticket. A pile on a table can be a beacon too. The robots refill a table with its thing (Clink, once he gathers lines) and clear a wrong pile off, but setting a table's thing is yours.</li>
<li><b>${ic('grape')} The Grapevine</b> (from the ${ic('cart')} store, once seasons start) puts a <b>yellow ticket</b> on one pile of each thing it hears the next season will bring, from the day a season opens: watch for them. Things from a ticketed pile carry the ticket, and so does any pile they go onto. It's often right, and more often with each level you buy: gather a yellow thing together, and it's ready for its table when its season comes. <b>Head start</b> (the store): on the prep day, a crate of each of the coming season's things.</li>
<li><b>${icFx('promo')} Promotions</b>: once seasons start and the power-ups run out, now and then a Promotion comes in their place: your dressed display tables pay double for the next 3 openings they pay at.</li>`;
// once your shop has last ones, a line for the museum
const HELP_MUS = `<li><b>${COL_TAG} The museum</b> (in the ${ic('cart')} store, any time you hold last ones) buys them: stars a thing, and pluses or minuses for how good the offer is. Tap a line in its section to sell every last one of it you have, wherever it is. A last one starts at its shop price and is worth more every day you keep it (up to 20 times), while the offers change every rush; ${ic('cart')} wears a purple ticket when one is +++.</li>`;
const helpText = () => { let h = !FILE ? HELP.replace('</ul>', HELP_APP + '</ul>') : HELP; if (G && seaOn()) h = h.replace('</ul>', HELP_SEA + '</ul>'); if (G && (G.gone || []).length) h = h.replace('</ul>', HELP_MUS + '</ul>'); return h; };
function showHelp() { ov(helpText() + `<div class="row"><button class="big" id="hX">Let's sort</button></div>`); $('#hX').onclick = () => { G.help = false; save(); closeOv(); }; }
// a yes/no card before something that clears a game (its buttons #{id}N and #{id}Y)
function confirmCard(id, title, text, yes, yesL = 'Start over') {
  ov(`<h2>${title}</h2><p>${text}</p><div class="row"><button id="${id}N">Keep going</button><button class="big" id="${id}Y">${yesL}</button></div>`);
  $(`#${id}N`).onclick = closeOv; $(`#${id}Y`).onclick = yes;
}
function showMenu() {
  menuUp = true;
  ov(`<h2>MallSort</h2><p>Rush ${G.rounds + 1} · ★ ${G.stars} to spend · ★ ${G.life} earned in all · ${G.served} customers served</p>
    <div class="row" style="justify-content:flex-start"><button id="mRc">${ic('medal')} Records</button><button id="mA">${ic('album')} Album</button><button id="mPh">${ic('camera')} Photo</button><button id="mH">How to play</button><button id="mO">${ic('gear')} Options</button>${radioPhone() ? `<button id="mRd">${ic('play')} MallCore Radio${radioNowHTML()}</button>` : MP.src() ? `<button id="mMp">${ic('play')} Media Player</button>` : ''}${appButtons()}<button id="mN">Start my shop over</button></div>
    <div class="row"><button class="big" id="mX">Back</button></div>`);
  const tap = (id, f) => { const el = $(id); if (el) el.onclick = f; };
  tap('#mX', closeOv);
  tap('#mH', () => { ov(helpText() + `<div class="row"><button class="big" id="hX">Back</button></div>`); $('#hX').onclick = closeOv; });
  tap('#mO', showOptions);
  tap('#mMp', mpOpen);
  tap('#mRd', radioOpen);
  tap('#mRc', showRecords);
  tap('#mA', () => showAlbum());
  tap('#mPh', photoOpen);
  appTaps(tap);
  tap('#mN', () => confirmCard('n', 'Start over?', 'This clears your shop, stars and upgrades. Your album stays.', () => { store.del(KEY); closeOv(); newGame(); }));
}
// ☰ → 🏅 Records: a place kept for your shops' history
function showRecords() {
  ov(`<h2>${ic('medal')} Records</h2><p class="omuted">Your shops' history will be kept here.</p><div class="row"><button class="big" id="rcX">Back</button></div>`);
  $('#rcX').onclick = closeOv;
}
// ☰ → Options: every switch kept on this phone
const volCtl = (id, name, v) => `<span class="ovol"><i>${name}</i><button id="${id}d" aria-label="${name} down">−</button><b id="${id}n">${v}</b><button id="${id}u" aria-label="${name} up">+</button></span>`;
// a playlist's chip: pressed in with a ✓ while it plays
const plChip = p => { const on = !MUS_OFF.has(p.id); return `<button id="pl${p.id}" class="opl${on ? ' on' : ''}" aria-pressed="${on}">${on ? '✓ ' : ''}${p.name}</button>`; };
const tpChip = ([id, name]) => { const on = !TEMPO_OFF.has(id); return `<button id="tp${id}" class="opl${on ? ' on' : ''}" aria-pressed="${on}">${on ? '✓ ' : ''}${name}</button>`; };
// a rating's chip in Rated: its thumb (Undecided none) and name
const rtChip = ([id, name]) => { const on = !RATE_OFF.has(id); return `<button id="rt${id}" class="opl${on ? ' on' : ''}" aria-pressed="${on}">${on ? '✓ ' : ''}${id === 'up' ? ic('thumbup') + ' ' : id === 'down' ? ic('thumbdown') + ' ' : ''}${name}</button>`; };
const optRow = html => `<div class="row" style="justify-content:flex-start">${html}</div>`;
const chipRow = (name, chips) => optRow(`<span class="ovol ows"><i>${name}</i>${chips}</span>`);
const STORM_CREDIT = `<p class="omuted ocredit">Storm: <a href="https://freesound.org/s/37564/" target="_blank" rel="noopener">Thunderstorm 1</a> by icmusic and <a href="https://freesound.org/s/19037/" target="_blank" rel="noopener">Thunderstorm</a> by inchadney, from Freesound, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>; cut up and reshuffled.</p>`;
// what the music plays and what plays beside it, shared by Options and the Media Player: the playlists, tempos and
// ratings, the soundscape, Storm, ATC and the PA (where there's music), and Noise
function soundRows() {
  return (MP.src() ? `${PLAYLISTS.length > 1 ? chipRow('Playlists', PLAYLISTS.map(plChip).join('')) : ''}
    ${chipRow('Tempo', TEMPOS.map(tpChip).join(''))}
    ${chipRow('Rated', RATES.map(rtChip).join(''))}
    ${chipRow('Soundscape', SCAPES.map(x => `<button id="sc${x.id}" class="opl${x.id === SCAPE ? ' on' : ''}" aria-pressed="${x.id === SCAPE}">${x.name}</button>`).join(''))}
    ${AMBS.map(([id, n]) => optRow(volCtl('v' + id, n, AMBV[id]))).join('')}
    ${optRow(volCtl('vradio', 'ATC', ATCV))}
    ${optRow(volCtl('vpa', 'PA', PAV))}` : '') + optRow(volCtl('vnoise', 'Noise', NOISEV)) + (MP.src() ? STORM_CREDIT : '');
}
const optTap = (id, f) => { const el = $(id); if (el) el.onclick = f; };
// − / +: a step each tap (fine: by halves below VOL_FINE); past 0 or 10 the button shakes; Sound plays a put-down blip
// at its new level
const optVol = (id, get, set, blip, fine) => ['d', 'u'].forEach((s, k) => optTap(`#${id}${s}`, e => {
  const n = fine ? volStep(get(), k) : get() + (k ? 1 : -1); if (n < 0 || n > VOL_MAX) { shake(e.currentTarget); sErr(); return; }
  set(n); $(`#${id}n`).textContent = n; if (blip) { ensureAudio(); beep(480, 0.08, 'triangle', 0.08, 0.7); }
}));
// a chip that turns a choice on or off (setter false: the last one on, which shakes), then again() redraws
const optChip = (sel, on, set, again) => optTap(sel, e => { if (!set(!on())) { shake(e.currentTarget); sErr(); return; } again(); });
function soundWire(again) {
  PLAYLISTS.forEach(p => optChip('#pl' + p.id, () => !MUS_OFF.has(p.id), v => setPlaylist(p.id, v), again));
  TEMPOS.forEach(([id]) => optChip('#tp' + id, () => !TEMPO_OFF.has(id), v => setTempo(id, v), again));
  RATES.forEach(([id]) => optChip('#rt' + id, () => !RATE_OFF.has(id), v => setRated(id, v), again));
  // a soundscape's chip picks it; the one playing stays pressed in
  SCAPES.forEach(x => optTap('#sc' + x.id, () => { setScape(x.id); again(); }));
  AMBS.forEach(([id]) => optVol('v' + id, () => AMBV[id], n => setAmbVol(id, n), false, true));
  optVol('vradio', () => ATCV, setAtcVol, false, true);
  optVol('vpa', () => PAV, setPaVol, false, true);
  optVol('vnoise', () => NOISEV, setNoiseVol, false, true);
}
function showOptions() {
  ov(`<h2>Options</h2><p>Kept on this phone.</p>
    ${optRow(volCtl('vS', 'Sound', SNDV))}
    ${MP.src() ? optRow(volCtl('vM', 'Music', MUSV)) : ''}
    ${soundRows()}
    ${dlShown() ? `<div class="row dlrow" id="dlRow" style="justify-content:flex-start">${dlHTML()}</div>` : ''}
    <div class="row" style="justify-content:flex-start"><button id="mP">Color patterns: ${PATON ? 'on' : 'off'}</button><button id="mCf">Tap confetti: ${CONFETTI ? 'on' : 'off'}</button><button id="mTm">Timers: ${NOTIME ? 'off' : 'on'}</button></div>
    ${radioPhone() ? `<div class="row" style="justify-content:flex-start"><button id="mRl">Radio on start: ${RADIO.launch ? 'on' : 'off'}</button><button id="mRp">Pause radio when I leave: ${RADIO.pauseOnLeave ? 'on' : 'off'}</button></div>` : ''}
    <div class="row"><button class="big" id="oX">Back</button></div>`);
  optTap('#oX', showMenu);
  optVol('vS', () => SNDV, setSfxVol, true);
  optVol('vM', () => MUSV, setMusicVol, false);
  soundWire(showOptions); dlShow(); dlCheck();
  optTap('#mP', () => { PATON = !PATON; store.set('stockroom.pat', PATON ? '1' : '0'); repaint(); refresh(); showOptions(); });
  optTap('#mCf', () => { CONFETTI = !CONFETTI; store.set('stockroom.tapcf', CONFETTI ? '1' : '0'); showOptions(); });
  optTap('#mTm', () => { setTimers(!NOTIME); showOptions(); });
  optTap('#mRl', () => { setRadioLaunch(!RADIO.launch); showOptions(); });
  optTap('#mRp', () => { setRadioPause(!RADIO.pauseOnLeave); showOptions(); });
}

// ---------- the power-up card ----------
const KINDN = { boost: 'Boost', score: 'Score', tool: 'Tool', deal: 'Deal', gift: 'Gift' };
// each kind's tile, in the tiles' own colors: Tool green, Boost blue, Score yellow, Deal pink, Gift mauve
const KINDT = { boost: '#89b4fa', score: '#f9e2af', tool: '#a6e3a1', deal: '#f287a3', gift: '#c5a3fe' };
// a card's icon in the page: a fixture's or a charge's silhouette, the rest their own icon, if any
const hasSil = id => id === 'rack' || id in FIX_SVG;
const cardIc = c => hasSil(c.id) ? icFx(c.id) : c.icon ? ic(c.icon) : '';
// a dealt card: its kind's tile with the icon, the kind (new, how many levels this power-up brought), the name with its
// level as pips, what it does at level l
const cardFace = (id, fresh = isNew(CARD[id]), ups = 1, l = lvl(id) + 1) => {
  const c = CARD[id], pp = c.max > 1 && c.max < 9 ? pips(l, c.max) : '';
  return `<div class="lcard"><span class="ltile" style="background:${KINDT[c.kind]}">${cardIc(c)}</span><span class="lt"><span class="lk">${KINDN[c.kind]}${fresh ? ' · <b>new</b>' : ''}${ups > 1 ? ` · ${ups} levels` : ''}</span><span class="ln">${c.name}${pp}</span><small>${c.lv(l)}</small></span></div>`;
};
// A power-up: everything freezes and the card shows what was dealt (taken at once), floating in one after another,
// and the pictures a level brings; Continue takes no tap for its first half second.
function showLevelUp() {
  const u = levelUp();
  const faces = u.got.map(g => cardFace(g.id, g.fresh, g.ups, lvl(g.id))).concat(u.promo ? [cardFace('promo')] : [])
    .map((f, i) => f.replace('<div class="lcard">', `<div class="lcard deal" style="animation-delay:${(0.12 + 0.35 * i).toFixed(2)}s">`)).join('');
  const news = u.tier ? `<p class="omuted">New pictures on the truck from now on:</p><div class="newp">${picsAt(u.tier).map(g => `<span><img src="${iconURL(wholeId(CREAM_B, g), 96)}" alt=""><small>${GLN[g]}</small></span>`).join('')}</div>` : '';
  ov(`<h2${u.big ? ' class="biglv"' : ''}>${u.big ? `${ic('party')} Big power-up!` : 'Power-up!'}</h2>${news}${faces ? '' : '<p class="omuted">Nothing left to deal.</p>'}<div class="lcards">${faces}</div>
    <div class="row"><button id="luS">Continue</button></div>`);
  const go = $('#luS'); go.classList.add('wait'); setTimeout(() => go.classList.remove('wait'), 500);
  go.onclick = () => { hideOv(); if (G.pending > 0) showLevelUp(); };
  feel('level', u.big);
}

// ---------- the season card ----------
// a picture alone, white on a tile face (the season card's pictures, which are any color)
function picURL(g, px = 96) {
  const key = 'pic' + g + '@' + px; let u = ICON.get(key);
  if (!u) { const c = document.createElement('canvas'); c.width = c.height = px; const x = c.getContext('2d'); x.fillStyle = FIX_FACE; rr(x, px * 0.06, px * 0.06, px * 0.88, px * 0.88, px * 0.16); x.fill(); drawGlyph(x, g, FIX_INK, px / 2, px / 2, px * 0.7); ICON.set(key, u = c.toDataURL()); }
  return u;
}
// On the day off before a season opens, and any time from the bar's season mark (live: on a prep day the season
// coming): its colors, pictures and lines, and the lines your tables are set to. Continue opens the store on a day off.
function seaCard(s, first, live) {
  const S = seaS(), a = seaAt(), sw = b => `<i class="seasw" style="background:${COLS[b]}"></i>`, img = p => `<img src="${iconURL(p, 96)}" alt="">`;
  const how = 'Set any of its things on a display table, and it stays that table\'s thing all season.';
  const line = first ? 'Seasons start: a thing on a display table sells for more while its season lasts. Display tables are in the store.'
    : !live ? 'A new season. ' + how : a && a.prep ? 'Coming next. ' + how : `${plural(a ? a.left : 0, 'day')} left. ` + how;
  const set = [...new Set(tblSpots().map(tblLock).filter(l => l >= 0))];
  ov(`<h2>Season ${s + 1}</h2><p>${line}</p><div class="seac">${S.pal[s].map(sw).join('')}${S.kind[s].map(g => `<img src="${picURL(g)}" alt="">`).join('')}${S.spec[s].filter(p => !isGone(p)).map(img).join('')}</div>
${set.length ? `<p class="omuted seat">${icFx('table')} On your tables</p><div class="seac">${set.map(img).join('')}</div>` : ''}<div class="row"><button class="big" id="seaX">Continue</button></div>`);
  $('#seaX').onclick = () => { closeOv(); if (!live) storeSlide(1); };
}

// ---------- the museum's card, its ticket and signs ----------
const colSignHTML = p => { const s = colSigns(p); return `<b class="cs ${s[0] === '+' ? 'cs-up' : 'cs-dn'}">${s}</b>`; };
function colCard() {
  G.musSeen = true;
  ov(`<h2>${COL_TAG} The museum</h2><p>The museum buys last ones (purple tickets), any time, in the store. The longer you keep them, the more they're worth; its offers change every rush.</p>
<div class="row"><button class="big" id="colX">Continue</button></div>`);
  $('#colX').onclick = () => { closeOv(); storeSlide(1); };
}

// ---------- picking lines: the draft, the leaving card, Reissue ----------
// A card of line tiles to pick n of: a tap picks one (pressed in), again lets it go; the button lights once n are picked.
function pickCard(id, title, line, lines, n, btn, mark, foot, done) {
  const tile = p => `<button class="dpk" data-p="${p}"><img src="${iconURL(p, 96)}" alt="">${mark(p)}</button>`;
  ov(`<h2>${title}</h2><p>${line}</p><div class="dft">${lines.map(tile).join('')}</div>${foot}<div class="row"><button class="big" id="${id}X" disabled>${btn}</button></div>`);
  const x = $('#' + id + 'X'), picked = [];
  for (const b of $('#ovc').querySelectorAll('.dpk')) b.onclick = () => {
    const p = +b.dataset.p, i = picked.indexOf(p);
    if (i >= 0) picked.splice(i, 1); else if (picked.length < n) picked.push(p); else { shake(b); sErr(); return; }
    setCls(b, 'on', i < 0); x.disabled = picked.length !== n; sTick();
  };
  x.onclick = () => { if (picked.length !== n) return; closeOv(); done(lines.filter(p => picked.includes(p))); };
  save();
}
const draftCard = (lines, done) => pickCard('dft', 'New lines', `Pick ${DRAFT_TAKE} for the truck.`, lines, DRAFT_TAKE, `Take these ${DRAFT_TAKE}`, () => '', '', done);
// the leaving card: each tile with how many you hold, and the museum's mark on a line never sold to it
function leaveCard(pl, done) {
  const st = stockCounts(), one = pl.n === 1;
  pickCard('lvo', 'Lines leaving', `You're at your line limit. Pick ${one ? 'one' : pl.n} to discontinue: ${one ? 'its' : 'their'} last ones get a purple ticket, for the museum.`, pl.c, pl.n,
    one ? 'Discontinue it' : `Discontinue these ${pl.n}`, p => `<b class="dn">×${st[p] || 0}</b>${musNew(p) ? `<i class="dmus">${ic('curate')}</i>` : ''}`,
    pl.c.some(musNew) ? `<p class="omuted dleg">${ic('curate')} new to the museum</p>` : '', done);
}
// Reissue's card: the missed lines, cheapest first, each with its price; one too dear shakes
function reissueCard() {
  const ls = missedLines(); if (!ls.length) return false;
  const tile = p => `<button class="dpk${reissueCost(p) > G.stars ? ' dear' : ''}" data-p="${p}"><img src="${iconURL(p, 96)}" alt=""><b class="dn">★${reissueCost(p)}</b></button>`;
  ov(`<h2>${ic('reissue')} Reissue</h2><p>Pick a line to bring back. It costs every star it earned this shop, and comes on the next delivery.</p><div class="dft">${ls.map(tile).join('')}</div>
<div class="row"><button id="reiN">Not now</button><button class="big" id="reiY" disabled>Reissue it</button></div>`);
  let pick = -1; const y = $('#reiY');
  for (const b of $('#ovc').querySelectorAll('.dpk')) b.onclick = () => {
    const p = +b.dataset.p;
    if (reissueCost(p) > G.stars) { shake(b); sErr(); starDip(); return; }
    pick = pick === p ? -1 : p;
    $('#ovc').querySelectorAll('.dpk').forEach(x => setCls(x, 'on', +x.dataset.p === pick));
    y.disabled = pick < 0; y.textContent = pick < 0 ? 'Reissue it' : `Reissue it: ★${reissueCost(pick)}`; sTick();
  };
  $('#reiN').onclick = closeOv;
  y.onclick = () => {
    if (pick < 0 || reissueCost(pick) > G.stars) return;
    spend(reissueCost(pick)); reissue(pick); sKaching(); starDip(); feel('bought'); panelDirty(); save();
    closeOv(); if (stoOpen()) stoRender();
  };
  return true;
}

// ---------- a tile's card (tap it in your hands) ----------
const fixIcon = v => isRackT(v) ? icFx('rack') : isUldT(v) ? icFx('uld') : isTblT(v) ? icFx('table') : '';
function fixCard(v) {
  const what = isRackT(v) ? `Press and hold an empty spot to set it down: it holds ${rackCap()} of one thing, always in reach.`
    : isUldT(v) ? 'Press and hold an empty spot to set it down: the robots unpack the box there too, each at the one nearest to it. Press and hold it again to pick it up.'
    : 'Press and hold an empty spot to set it down. It takes any thing of the season; the first one you set on it is its thing until the next prep day, and it\'s in season. Press and hold it again, empty, to pick it up.';
  ov(`<h2>${fixIcon(v)} ${cap1(fixName(v))}</h2><p class="tts"><img class="tti" src="${iconURL(v)}" alt=""> ${what}</p>
<div class="row"><button id="fxTrash">Trash</button><button class="big" id="fxX">Back</button></div>`);
  $('#fxTrash').onclick = () => { fixTrash(v); sTick(); closeOv(); };
  $('#fxX').onclick = closeOv;
}
