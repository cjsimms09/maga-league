/* THE FLOOR AND THE CEILING ARE COHORT STATISTICS, AND THE WAR ROOM SAID THEY
 * WERE FORECASTS.
 *
 * Register E16. `showWhy` printed "Projection 323 (floor 2, ceiling 479)" with
 * nothing to say what those two numbers are. Since 2026-08-17 they are
 * `proj_mean x the measured p10/p90 ratio of the player's (position,
 * projection-rank band) CELL` — projections.py:423-437 via
 * projection_error.proj_floor_for / proj_ceiling_for. Every player in a cell
 * carries the SAME multiple, so the number is a band statistic under one man's
 * name.
 *
 * WHY IT MATTERS AT THE BAND EDGE, on the live board:
 *
 *     QB16  Jaxson Dart   proj 328.5   floor 87.29
 *     QB17  Jordan Love   proj 322.5   floor  2.45    35.6x on a 6.0-pt gap
 *
 * Both are in their CORRECT cell — this is NOT the E1 population case, which
 * was RULED EXPECTED 2026-08-18 (A, projections.py:306): the build prices off
 * the FULL-UNIVERSE rank (keepers counted) because that is how the calibration
 * was fit, while the published pos_rank counts only available players. A
 * 2.45-point season floor is not a claim about Jordan Love; it is the p10 of a
 * cohort running down to quarterbacks who never take a snap.
 *
 * This file pins the LABEL, not the number. Nothing here asserts a floor should
 * change — that question is E16, owner A.
 *
 * Run: node draft/tests/floor_is_a_cohort_not_a_forecast.test.js
 */
'use strict';
const { pinPreseason } = require('./_draft_window.js');
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..', '..');

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS  ' + n))
  : (fail++, console.log('FAIL  ' + n + (d !== undefined ? '\n        -> ' + JSON.stringify(d) : ''))); };

const SRC = fs.readFileSync(path.join(ROOT, 'public', 'js', 'draft', 'app.js'), 'utf8');

/* Lift the two helpers out of app.js rather than re-implementing them: a private
 * copy here would pass forever while the shipped ones rotted. */
function lift(name) {
  const at = SRC.indexOf('function ' + name + '(');
  if (at < 0) throw new Error('helper not found in app.js: ' + name);
  let i = SRC.indexOf('{', at), depth = 0, end = -1;
  for (let j = i; j < SRC.length; j++) {
    if (SRC[j] === '{') depth++;
    else if (SRC[j] === '}') { depth--; if (!depth) { end = j + 1; break; } }
  }
  return SRC.slice(at, end);
}
const BANDS = SRC.slice(SRC.indexOf('var DISP_BANDS'),
  SRC.indexOf(']];', SRC.indexOf('var DISP_BANDS')) + 3);
const dispersionCaveat = new Function('state',
  BANDS + '\n' + lift('dispersionBand') + '\n' + lift('cohortRatios') + '\n'
  + lift('appliedCohort') + '\n' + lift('dispersionCaveat')
  + '\nreturn dispersionCaveat;')({});

// ---------------------------------------------------------------- 1. the wiring
ck('showWhy calls dispersionCaveat on the projection line',
  /\+ dispersionCaveat\(p, state\.board\) \+/.test(SRC));

// -------------------------------------------- 2-4. it names the cohort, not him
const love = { name: 'Jordan Love', position: 'QB', pos_rank: 17, proj_mean: 322.5,
  proj_floor: 2.45, proj_ceiling: 478.7,
  proj_floor_source: 'measured-2023-25-p10', proj_ceiling_source: 'measured-2023-25-p90' };
const out = dispersionCaveat(love, [love]);
ck('it names the cohort band the figure came from', /QB 17-32/.test(out), out);
ck('it says outright the figure is NOT a forecast for this player',
  /NOT a forecast for this player/.test(out), out);
ck('it says every player in the band shares the multiple',
  /same multiple/.test(out), out);

// ------------------------------------------- 5. the edge warning fires for Love
ck('a player at the TOP of his band is told the figure is harshest there',
  /TOP of that band/.test(out), out);

// ----------------------------------- 6. and does NOT fire in the band's middle
const mid = Object.assign({}, love, { name: 'Sam Darnold', pos_rank: 25 });
ck('a player mid-band gets the cohort line but NOT the edge warning',
  /QB 17-32/.test(dispersionCaveat(mid, [mid])) && !/TOP of that band/.test(dispersionCaveat(mid, [mid])),
  dispersionCaveat(mid, [mid]));

// ---------------- 6b. NEAR-TIE FAIL ARM + the 4x calibration, pinned
/* Added 2026-08-18 on the independent reviewer's first verdict
 * (ACCEPT_WITH_REQUIREMENT, run 32175940031): the relative guard needed an
 * explicit counterexample — two cells whose medians sit CLOSE, where naming
 * either cohort would be a guess — and a committed calibration note.
 *
 * CALIBRATION (measured on the v27 board, 2026-08-18): at the shipped
 * relative factor (best.d > 0.25 * second.d refuses), the warning recovers
 * EXACTLY the nine ruled full-universe repricings (checked structurally in
 * section 8 below). Loosening to 0.5 added two FALSE positives on the live
 * board (Ashton Jeanty RB6, Kyle Pitts TE8 — both within-band, mis-flagged).
 * The factor is a refusal threshold, not a tuning knob: widen it and the
 * caveat starts guessing. */
{
  // two synthetic cells whose modal ratios are close: 0.30 and 0.34. A player
  // at 0.32 sits between them — 4x-decisive for NEITHER — so no cohort may be
  // named and the generic fallback must render instead.
  const mk = (rank, ratio) => ({ position: 'RB', pos_rank: rank,
    proj_mean: 200, proj_floor: 200 * ratio,
    proj_floor_source: 'measured-2023-25-p10', proj_ceiling_source: 'measured-2023-25-p90' });
  const board = [];
  for (let r = 9; r <= 14; r++) board.push(mk(r, 0.30));   // 9-16 cell
  for (let r = 17; r <= 22; r++) board.push(mk(r, 0.34));  // 17-32 cell
  const tied = Object.assign(mk(18, 0.32), { name: 'Near Tie', proj_ceiling: 300 });
  const out = dispersionCaveat(tied, board.concat([tied]));
  ck('NEAR-TIE FAIL ARM: with two cells 4x-indistinguishable the caveat names '
    + 'NO cohort — the generic fallback renders instead of a guess',
  /not a\n    forecast for this player/.test(out) && !/COHORT's measured/.test(out), out);

  // and the same board with the cells far apart IS decisive — the refusal is
  // about closeness, not a guard that never names anything.
  const far = board.map(p => p.pos_rank <= 16 ? p : Object.assign({}, p, { proj_floor: p.proj_mean * 0.05 }));
  const clear = Object.assign(mk(18, 0.052), { name: 'Clear Case', proj_ceiling: 300 });
  const out2 = dispersionCaveat(clear, far.concat([clear]));
  ck('CONTROL: the same shape with separated cells names its cohort',
    /17-32 COHORT's measured/.test(out2), out2);

  // the two players the 0.5 factor would have falsely flagged stay unflagged
  const BOARD2 = path.join(ROOT, 'public', 'draft_data.json');
  const art2 = fs.existsSync(BOARD2) ? JSON.parse(fs.readFileSync(BOARD2, 'utf8')) : null;
  if (art2) {
    /* ⚠️ LOOKED UP IN `players` ALONE, AND ONE OF THE TWO IS A KEEPER. Ashton
     * Jeanty went to slot 1 at the 2026-08-23 lock, so he left `players` and
     * `falsePos.length === 2` could no longer be satisfied — the pin failed on
     * the man being kept, not on the guard flagging him.
     *
     * This is an IDENTITY lookup, not an availability one: the question is
     * "does the guard flag these two players", which does not stop being
     * askable because one of them is off the draftable board. So the union is
     * correct here — and it is the population the E1 ruling names anyway
     * ("full-universe rank band, players + keepers, by proj_mean"), which is
     * what `dispersionCaveat` is being asked to reproduce. Register 362. */
    const all2 = (art2.players || []).concat(art2.kept_players || []);
    const falsePos = ['Ashton Jeanty', 'Kyle Pitts']
      .map(n => all2.find(p => p.name === n)).filter(Boolean);
    /* ⚠️ SCOPED TO THE DRAFT WINDOW, 2026-12-24. This pin names TWO PLAYERS off
     * the August board, and on the December board KYLE PITTS IS NOT ON IT AT
     * ALL — so `falsePos.length === 2` fails on a population fact, not on the
     * guard. The assertion is untouched; only WHEN it is asked has changed, via
     * the same window `_draft_window.py` applies to the Python gate tests.
     * Outside the window the measurement is RECORDED with the names it found,
     * so a reader can see which player left rather than nothing at all. */
    pinPreseason(ck,
      'CALIBRATION PIN: the two players a looser (0.5) factor falsely flagged '
      + 'are NOT flagged by the shipped guard',
    falsePos.length === 2 && falsePos.every(p => !/register E1, ruled/.test(dispersionCaveat(p, all2))),
    { found: falsePos.map(p => p.name), expected: ['Ashton Jeanty', 'Kyle Pitts'] });
  }
}

// ------------------------------- 7. a Gaussian row is NOT called a cohort p10
const gauss = { position: 'K', pos_rank: 20, proj_mean: 120, proj_floor: 95,
  proj_ceiling: 155, proj_floor_source: 'gaussian_z', proj_ceiling_source: 'gaussian_z' };
const g = dispersionCaveat(gauss, [gauss]);
ck('an unmeasured band is called a Gaussian, not a measured cohort range',
  /SYMMETRIC GAUSSIAN/.test(g) && !/COHORT's measured/.test(g), g);

// ---------------------------------------------- 8. KNOWN-POSITIVE, on the BOARD
/* The controls above run on hand-built rows, so they would all pass while the
 * real board carried no such case at all. This one requires the defect the
 * caveat exists for to be PRESENT in the artifact Cory drafts from — if the
 * band cliff ever goes away, this test must be re-read, not silently kept. */
const BOARD = path.join(ROOT, 'public', 'draft_data.json');
if (!fs.existsSync(BOARD)) { console.log('SKIP  no built board'); }
else {
  const art = JSON.parse(fs.readFileSync(BOARD, 'utf8'));
  const byPos = {};
  (art.players || []).forEach(p => {
    if (p.pos_rank && p.proj_floor && /^measured-/.test(String(p.proj_floor_source || '')))
      (byPos[p.position] = byPos[p.position] || []).push(p);
  });
  const cliffs = [];
  Object.keys(byPos).forEach(pos => {
    const m = byPos[pos].sort((a, b) => a.pos_rank - b.pos_rank);
    for (let i = 1; i < m.length; i++) {
      const a = m[i - 1], b = m[i];
      if (b.pos_rank - a.pos_rank !== 1) continue;
      if (a.proj_floor / b.proj_floor > 3) cliffs.push({ pos: pos, hi: a, lo: b });
    }
  });
/* ⛔ THE COHORT THIS FILE GUARDS NO LONGER SHIPS (found 2026-08-20, from B's
 * routed report that this suite fails on main — their question was "is the
 * ruled repricing set still what the test assumes?" and the answer is no).
 *
 * Every check below filters `proj_floor_source` on /^measured-/. Measured on
 * the live board: ZERO players carry one. `attach_draftsharks.py` re-sources
 * every band, so the 617 players with a real projection now read
 *     363  "pre-DS band %, rescaled to the blended mean"
 *     247  "draftsharks_pct"
 *       7  "none — no band from Draft Sharks or the prior board"
 * and the measured cohort is gone. The three KNOWN-POSITIVE controls were
 * therefore asserting a non-empty set over an empty filter — they were not
 * detecting a defect, they were detecting their own obsolescence.
 *
 * ⚠️ THE BOARD'S FLOORS CHANGED KIND, WHICH IS THE REAL FINDING. This file's
 * premise is that a floor is a COHORT statistic rather than a per-player
 * forecast. For the 247 Draft Sharks players that is now false: those are DS's
 * own per-player floor and ceiling. The guard was not broken by a bug; it was
 * outlived by a data change nobody re-pointed it at.
 *
 * So the three controls become conditional on the cohort existing, and the
 * property that DOES matter on today's board is asserted instead, below.
 *
 * ⚠️⚠️ CORRECTED 2026-08-27 — "ZERO players carry one" STOPPED BEING TRUE AND THE
 * THREE CONTROLS WENT RED WHILE PRINTING THE WORD "SKIPPED" IN THEIR OWN LABELS.
 * They are guarded `!MEASURED_COHORT_EXISTS || <property>`, so they can only
 * fail when the cohort DOES exist — which means the label a reader saw beside
 * the failure was the opposite of what had happened.
 *
 * THE COHORT CAME BACK, AND IT IS THREE UNDRAFTABLE MEN: Jack Velling (TE103,
 * ADP 535), Dante Pettis (WR165, ADP 526), David Moore (WR181, ADP 577) — the
 * SAME three the ceiling side turned up on the 08-25 rebuild (register 355 ⑨).
 * One cause seen twice: they are new to the board, Draft Sharks carries no band
 * for them and neither did the prior board, so they fall through to the measured
 * cell — which is a live THIRD fallback in `projections.py`, not dead code, and
 * calling it gone was always one rebuild away from being wrong.
 *
 * SO THE GATE IS SCOPED TO REACH RATHER THAN EXISTENCE, exactly as
 * `ceiling_source_window.test.js` was on the same day and for the same reason:
 * what matters is whether a measured-cohort band prices anyone the league can
 * DRAFT, at the depth the board itself declares. It prices nobody. The residue
 * is PRINTED every run so a walk back toward a real cohort is visible in the log
 * before it is a failure, and the controls skip on a TRUE label instead of a
 * false one. Register 362. */
const DRAFTABLE_DEPTH = ((art.pick_order || {}).picks || []).length;
const _adpOf = p => Number(p.adjusted_adp != null ? p.adjusted_adp
  : (p.raw_adp != null ? p.raw_adp : p.adp));
const MEASURED_ROWS = (art.players || []).filter(p =>
  /^measured-/.test(String(p.proj_floor_source || '')));
const MEASURED_DRAFTABLE = MEASURED_ROWS.filter(p => {
  const a = _adpOf(p);
  return !Number.isFinite(a) || a <= DRAFTABLE_DEPTH;
});
console.log('      measured-cohort floor residue: ' + MEASURED_ROWS.length + ' of '
  + (art.players || []).length + ' board players, ' + MEASURED_DRAFTABLE.length
  + ' inside the ' + DRAFTABLE_DEPTH + '-pick draftable depth'
  + (MEASURED_ROWS.length ? ' (' + MEASURED_ROWS.map(p => p.position + p.pos_rank
    + ' @' + _adpOf(p)).join(', ') + ')' : ''));
ck('CONTROL: the board declares how deep the room drafts, so the scope below is '
  + 'derived rather than a number I chose', DRAFTABLE_DEPTH > 0, DRAFTABLE_DEPTH);
ck('no measured-cohort floor prices anyone the league can DRAFT — the cohort is '
  + 'not gone (it is a live third fallback) but it does not reach his board',
  MEASURED_DRAFTABLE.length === 0,
  MEASURED_DRAFTABLE.map(p => p.position + p.pos_rank + ' ' + p.name + ' @' + _adpOf(p)));
const MEASURED_COHORT_EXISTS = MEASURED_DRAFTABLE.length > 0;
  ck('KNOWN-POSITIVE: the live board really does contain adjacent-rank floor cliffs '
    + '(SKIPPED while no measured-cohort band reaches the draftable board; see the header)',
    !MEASURED_COHORT_EXISTS || cliffs.length > 0,
    cliffs.map(c => c.pos + ': ' + c.hi.name + ' -> ' + c.lo.name));

  /* THE FIRST VERSION OF THIS CHECK ASSERTED EVERY CLIFF SITS ON A BAND EDGE,
   * AND IT WAS WRONG — it went red and was right to. The second version
   * asserted every cliff is a band edge or an "E1 misread", and BOTH halves of
   * that rotted the same night (2026-08-18): A ruled the E1 population
   * question — pricing off the full-universe rank is CORRECT, matching the
   * calibration's fit, so "misread" was the wrong word and the on-screen
   * caveat calling it a "known defect" was itself a false statement (now
   * reworded to the ruling) — and the v27 rebuild surfaced a THIRD cliff kind:
   * RB136 Donovan Edwards floor 0.04 -> RB137 Clyde Edwards-Helaire 0.01, a
   * 4.0x ratio on floors stored to two decimals, where the mean ratio is only
   * 2.63x. Below half a point the printed figure is quantization, not a claim
   * a reader could act on. Three causes, one visible symptom — which is
   * precisely why the caveat must read the cohort off the RATIO. */
  const all = (art.players || []);
  const classified = cliffs.map(c => {
    const txt = dispersionCaveat(c.lo, all);
    return { who: c.pos + c.lo.pos_rank + ' ' + c.lo.name, txt: txt,
      edge: /TOP of that band/.test(txt),
      repriced: /register E1, ruled/.test(txt),
      penny: c.hi.proj_floor < 0.5 && c.lo.proj_floor < 0.5 };
  });
  ck('EVERY cliff is either explained on screen (band edge / full-universe '
    + 'repricing) or sits at penny scale where both printed floors round below '
    + 'half a point',
  classified.every(c => c.edge || c.repriced || c.penny),
  classified.map(c => c.who + ' edge=' + c.edge + ' repriced=' + c.repriced
    + ' penny=' + c.penny));
  ck('and both ON-SCREEN causes are actually present, so neither branch is dead '
    + 'code (SKIPPED while no measured-cohort band reaches the draftable board)',
    !MEASURED_COHORT_EXISTS || (classified.some(c => c.edge) && classified.some(c => c.repriced)),
    classified.map(c => c.who + ' edge=' + c.edge + ' repriced=' + c.repriced));

  /* The repricing warning must fire on exactly the players whose FULL-UNIVERSE
   * band (players + keepers, ranked by proj_mean, per the ruling) disagrees
   * with their published rank band — no more, no less. Recomputed here from
   * the artifact rather than hard-counted, so a rebuild moves both sides. */
  const bandLabel = r => { const b = [[1,3,'1-3'],[4,8,'4-8'],[9,16,'9-16'],
    [17,32,'17-32'],[33,Infinity,'33+']].find(x => r >= x[0] && r <= x[1]);
  return b && b[2]; };
  const uniByPos = {};
  all.concat(art.kept_players || []).forEach(p => {
    (uniByPos[p.position] = uniByPos[p.position] || []).push(p);
  });
  Object.keys(uniByPos).forEach(k =>
    uniByPos[k].sort((a, b) => b.proj_mean - a.proj_mean));
  const uniRank = p => uniByPos[p.position]
    .findIndex(x => String(x.player_id) === String(p.player_id)) + 1;
  const measuredRows = all.filter(p => p.pos_rank && p.proj_floor && p.proj_mean
    && /^measured-/.test(String(p.proj_floor_source || '')));
  const expected = new Set(measuredRows
    .filter(p => bandLabel(uniRank(p)) !== bandLabel(Number(p.pos_rank)))
    .map(p => p.position + p.pos_rank + ' ' + p.name));
  const flagged = new Set(measuredRows
    .filter(p => /register E1, ruled/.test(dispersionCaveat(p, all)))
    .map(p => p.position + p.pos_rank + ' ' + p.name));
  ck('KNOWN-POSITIVE: the ruled repricing set is non-empty on the live board '
    + '(keepers really do shift bands) — SKIPPED while no measured cohort reaches the draftable board',
    !MEASURED_COHORT_EXISTS || expected.size > 0, [...expected]);
  ck('the repricing warning fires on exactly the ruled set — every player '
    + 'whose full-universe band differs from his published band, and no other',
  expected.size === flagged.size
    && [...expected].every(w => flagged.has(w)),
  { expected: [...expected].sort(), flagged: [...flagged].sort() });
}

// ------------------------------------------------------------- 9. THE FAIL ARM
/* A caveat that cannot fail is decoration. Restore the old line — the bare
 * "(floor 2, ceiling 479)" with no dispersionCaveat call — and check 1 must go
 * red. If this arm ever passes, the pin above is measuring nothing. */
const reverted = SRC.replace(/ \+ dispersionCaveat\(p, state\.board\) \+/, ' +');
ck('FAIL ARM: with the caveat removed, the wiring check goes red',
  !/\+ dispersionCaveat\(p, state\.board\) \+/.test(reverted));

/* ── WHAT MATTERS ON TODAY'S BOARD, since three controls above now abstain ──
 *
 * A skipped guard that is not replaced is a guard deleted quietly, so the
 * property is re-asserted against the bands that actually ship. Register 140
 * is the defect: 363 players' bands were collapsed to floor = ceiling = mean
 * and published. It cannot be allowed back in through the DS-attach path. */
{
  /* Re-read the board: `art` above is block-scoped to the section that loads
   * it, and this block sits outside it. */
  const bd = fs.existsSync(BOARD) ? JSON.parse(fs.readFileSync(BOARD, 'utf8')) : { players: [] };
  const real = (bd.players || []).filter(p => (p.proj_mean || 0) > 0);
  const adp = p => {
    for (const k of ['adjusted_adp', 'raw_adp', 'adp']) {
      if (p[k] != null) return Number(p[k]);
    }
    return 9999;
  };
  const draftable = real.filter(p => adp(p) < 200);
  ck('CONTROL — there IS a draftable population to check, so the two checks '
    + 'below cannot pass by scanning an empty set', draftable.length > 100,
  { draftable: draftable.length, with_projection: real.length });

  const collapsed = draftable.filter(p => p.proj_floor != null
    && Math.abs(p.proj_floor - p.proj_mean) < 0.01);
  ck('REGISTER 140: no DRAFTABLE player has floor collapsed onto his mean — '
    + 'the defect that shipped 363 flat bands must not return through the '
    + 'Draft Sharks attach',
  collapsed.length === 0,
  collapsed.slice(0, 6).map(p => p.position + ' ' + p.name + ' ' + p.proj_mean));

  const bandless = draftable.filter(p => p.proj_floor == null || p.proj_ceiling == null);
  ck('every DRAFTABLE player carries a band at all — a missing floor renders as '
    + 'blank beside players who have one, which reads as certainty',
  bandless.length === 0, bandless.slice(0, 6).map(p => p.position + ' ' + p.name));

  /* Measured and stated rather than assumed: the collapse shape DOES exist on
   * seven undraftable rows (three kickers at 27.1, three third-string QBs, one
   * WR), earliest ADP 289 against Cory's last pick at 148. Named so nobody
   * later reports it as new, and scoped out because it cannot reach a pick. */
  const collapsedAnywhere = real.filter(p => p.proj_floor != null
    && Math.abs(p.proj_floor - p.proj_mean) < 0.01);
  ck('and the collapse that DOES exist is confined to undraftable rows, which '
    + 'is why this is scoped to the draftable pool rather than the whole board',
  collapsedAnywhere.every(p => adp(p) >= 200),
  collapsedAnywhere.map(p => p.name + ' ADP ' + Math.round(adp(p))));
}

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
