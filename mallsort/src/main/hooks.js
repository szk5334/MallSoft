// ---------- hooks for the tests (tests/*.py) and the tools (tools/bench.py, idle.py, twin.py) ----------
const HOOKS = {
  get G() { return G; }, get HS() { return HS; }, get RS() { return RS; }, get panel() { return panel; }, get S() { return S; }, B, get B3() { return B3; },
  get W() { return W; }, H, get N() { return N; }, get FN() { return FN; }, get VIEW() { return VIEW; }, get VIEWF() { return VIEWF; },
  get RACKK() { return RACKK; }, get RACKM() { return RACKM; }, get GLIDE() { return GLIDE; }, get NEWCOL() { return NEWCOL; },
  get FL() { return FL; }, get POP() { return POP; }, get HANG() { return HANG; }, get HINT() { return HINT; }, get rehArm() { return armed('rehome') || armed('repack') ? ARM : null; }, get AIR() { return AIR; }, get hintT() { return hintT; }, get DPR() { return DPR; },
  get stoO() { return stoO; }, get stoTo() { return stoTo; }, get NOTIME() { return NOTIME; }, get PAPER_AT() { return PAPER_AT; }, bayName, panelPaper, pagePaper,
get SNDV() { return SNDV; }, get MUSV() { return MUSV; }, get SFXG() { return SFXG; }, get SC() { return SC; }, get SCAPE_AT() { return SCAPE_AT; }, get MUSG() { return MUSG; }, get MUSF() { return MUSF; }, MUS_TOP, BUTTER_Q, warbleNode, WARBLE, WARBLE_BASE, roomNode, scapeChain, SCAPES, setScape, get SCAPE() { return SCAPE; }, get SCAPE_N() { return SCAPE_N; }, get MUSI() { return MUSI; }, get MUSO() { return MUSO; }, SCAPE_LEVEL, musRate, get AMBV() { return AMBV; }, get NOISEV() { return NOISEV; }, NZ, NOISE_VOL, NZ_SECS, setNoiseVol, noiseLoop, noiseBufs, noisePlay, audioJob, get AW() { return AW; }, STORM, STORM_FILES, THN, stormMood, stormClap, stormCue, thunderStop, get ATCV() { return ATCV; }, get ATCG() { return ATCG; }, get PAV() { return PAV; }, get PAG() { return PAG; },
  get early() { return RS.early; },
  tick: (n = 60, dt = 1 / 60) => { for (let i = 0; i < n; i++) update(dt); }, wake,
  get bcnArm() { return armed('bcn'); }, get holdArm() { return armed('hold'); },
  // a thing's name; Clunk's square; the spots a delivery could start a pile on; Clink's level's powers
  pName: p => { if (isFix(p)) return fixName(p); const d = dec(p); return !d ? 'it' : COLOR_NAMES[d.b] + ' ' + GLN[d.g]; },
  freeSpots: () => { let n = 0; for (let k = 0; k < N; k++) if (free(k)) n++; return n; },
  clinkLv: () => clinkLvOf(G.bot3 || { clink: true }),
  // one straight pull of the line behind the empty spot e (against d) into it (a drag pulls as a snake)
  digPull: (e, d) => { if (occ(e) || digWall(e)) return false; const line = lineBehind(e, d).reverse(); if (!line.length || fixBlocked(line, d)) return false; digShift(line, d); return true; },
  floorRect: () => ({ x: OX, y: OY, s: S }), spotXY, cat: () => CAT, setPat: v => { PATON = !!v; repaint(); },
  _prof: { draw, dirty: floorDirty, get drawN() { return drawN; }, get paintN() { return paintN; }, get scrN() { return scrN; } },
  kx, ky, ix, sqOf, cheb, nbrs, free, canPlace, capAt, cap, w2s, spotAt, botSq, floorThings, applied, isFix, fixName, colOf, picOf, dec, wholeId,
  GLN, GLC, COLS, FG, NPIC, PTIER, TIERS, tierOpen, picOpen, revealBatch, picsWaiting, syncBord, knownProds, stockCounts, totalStock, boxLive, boxCount, boxThings,
  bcnAt, bcnToggle, bcnSet, holdAt, holdToggle, holdSet, bcnFor, bcnColFor, bcnGather,
  seaAt, seaOn, seaFor, seaTurn, seaPool, seaFits, seaNewLines, seaExtra, tblLock, tblLockScan, tblLockSync, TBL_FIT, musValue, musSync, colBadge, colBid, colSigns, colLines, colOn, colNew, colStep, grapeDraw, grapeOn, grapeWait, ytAt, ytBox, ytHand, seaDraw, seaSize, pileInto, putNear, capacity, tblPay, dispState, inSeason, tagOf, TAG_COL, drawTag, wantImg, tblFits,
  colSell, colEarn, colHave, tblPick, tblUp, TBL_NEW, tblSpots, tblAt, tblOk, tblWrong, tblCount, tblMax, TBL_T,
  brainOf, ncQuiet, CK, clankWork, clankDue, ckDraw, renderDock, hireBot, hireClink, hireBayBot, ensureBayCards, RB_STEPS, rbNext, rbCost, rbLeft, rbWaiting, CL_LV, asClink, clinkLvOf, BAY, bcnTendNow, nowWhy, unloadSqs, nearerBot, botDist, botWalk, bfsFrom, pathTo, botLv, botCell, botPlan, botSlip, boxForBots, roomBy, partNear, clusters, botPlanDeliver, hintSliding, hintPoke, hintDue, hintWhere,
  clinkBest, clinkGather, clinkRelocations, clinkSplits, clinkMoves, rackBest, tidyWorth,
  growFloor, setViewF, mmLay, floorFull, BAYS_MAX,
  paintItem, paintTile, iconURL, drawGlyph, RACK_GL, FIX_GL, FIX_FACE, FIX_INK, APPLIED_Z, TILES, MOCHA, TH, papersOK,
  leaving, listShifting, rushPips, GONE_NEW, floorTap, floorHold, pickAt, putAt, addAt, takeBox, surprise, holdEmpty, applyAt, canApply, chargeDo, toBox, toBoxNow,
  ULD_T, RACK_T, rackCount, uldCount,
  digShove, digLook, digFade, reach, digWall, walledN, wallRoom, wallCap, keepsOpen, get ncSq() { return ncSq; },
  SQ, SHK, feel, comboNow, CF, cfStep, get CONFETTI() { return CONFETTI; }, drawEvery, fxQuiet, setPanel, closeOv, ovOpen, save, newGame, phaseText, clockText,
  startRush, endRush, rackEvery, custN, custBase, saleCount, DEMAND, openN, newRush, openOrder, placeOrder, landDelivery, autoOrder, rollSupply, forecast, truckSize, weightOf, priceOf,
  clrPrice, rackVal, RACK_PAY, putLen, PUT_CAP, peakRate, earlyPlan, earlyStep, isGone, discontinue, retire, lineCap, liveLines, nearCap, capLines, draftDeal, draftTake, leavePlan, musNew, musNote, musKey, set draftAuto(v) { DRAFT_AUTO = !!v; }, get draftAuto() { return DRAFT_AUTO; }, set albRec(o) { ALB = o ? Object.assign({ n: 0, q: 0, s: {} }, o) : null; albSave(); }, get albRec() { return alb(); }, lineTier, tierPay, keyTier, pageDone, showAlbum, albCanvas, doneGIF, albIn, floorShot, stampText, photoOpen, get PHOTO() { return PHOTO; }, get robotsOut() { return robotsOut; }, PHOTO_U, get MKEEP() { return MKEEP; }, set MKEEP(v) { MKEEP = v; }, momentGIF, chipHide, recStart, get REC() { return REC; }, REC_W, missedLines, reissueCost, reissue, lineEarn, stoRender, BOX_PAR, MARGIN0, MARGIN1, seaStand, afterSummary,
  rehome, arm, armed, rehomeable,
  newCust, serveAt, forSale, promised, nextLine, shortCheck, earn, fitsWild, fits, wildKeys, wildURL,
  clearout, fireSale, sortDock, cardStep, shareOut, spotBox, setTimers, timersOff, rushLen,
  TD, tidyScan, tidyLook, wholeMin, SHIMMER, connDepth, connected, tidyEval, tidyReset, rainbowRows, moment,
  POWER_EVERY, powerLv, picsLv, picTierAt, CARDS, CARD, HELPS, dealt, lvl, UV, cardHere, takeCard, cardPool, cardFace, showLevelUp, lvCards, levelCost, gainXP, pressStep,
  STORE, stoE, stoPrice, stoState, storeBuy, storeSlide, storeReprice, stoShown,
  MP, AP, AMBG, MUS_X, MUS_VOL, PLAYLISTS, SONGS, SONG_GAIN, SONG_TITLE, AMB_VOL, musicSrc, musicCue, musicEnd, songGain, setMusicVol, setSfxVol, setAmbVol, setPlaylist, songsOn, MUS_OFF, TEMPOS, TEMPO_OFF, tempoOf, setTempo, DL, dlTracks, dlStart, dlStop, dlCheck, dlShown, RATES, RATE, RATE_OFF, rateOf, setRating, setRated, songIn, MPL, MPV, mpOpen, mpLeave, setPlayerMusicVol, get MUSVP() { return MUSVP; }, mpHold, mpResume, mpSkip, mpBack, mpPick, songName, mpDim, mpUndim, musNow, get MPC() { return MPC; }, SONG_BPM, BPM_NEAR, bpmGap, musicNext,
  ATC, ATC_X, ATC_R, ATC_MIX, ATC_WAIT, ATC_GAP, ATC_HET, ATC_LUFS, ATC_VOL, ATC_SR, atcRng, atcTx, atcChain, atcPlayTx, atcQ, atcCurve, atcSrc, atcClip, atcNext, atcPlay, atcDue, atcKick, setAtcVol,
  PA, PA_LIVE, PA_LUFS, PA_VOL, PA_WAIT, PA_FIRST, PA_CHIME, PA_PHONE, PA_REC_SR, get PA_FEED() { return PA_FEED; }, set PA_FEED(v) { PA_FEED = v; }, paChime, paRoom, paLine, paSched, paConv, paPrepare, paSrc, paClip, paNext, paPlay, paDue, paKick, paStop, setPaVol, muEnc, muDec, WARM, warmNext, warmSoon, warmPapers, ICON, PIMG,
};
// a test touching the game wakes it (reading the counters doesn't); a sleeping game's next step starts
// from the touch, so what the test sets off plays from its start
const QUIET_HOOKS = new Set(['_prof', 'wake']);
window.__wh = new Proxy(HOOKS, { get(t, k) { if (!QUIET_HOOKS.has(k)) { if (!rafId && !running) last = performance.now(); wake(); } return t[k]; } });
init();
