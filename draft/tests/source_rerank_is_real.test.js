// TERRITORY: A
/* THE NUMBERS I QUOTED TO CORY, PINNED — AND PROOF THE TOGGLE ACTUALLY RE-RANKS.
 *
 * ── WHY THIS FILE EXISTS: THE AUDITOR CAUGHT ME OVERCLAIMING ────────────────
 *
 * Independent review, run 32329894396, 2026-08-20, on my own change:
 *
 *   [medium/evidence_boundary] "Specific outcome claims (e.g., Brock Bowers
 *   rank #7 on Sleeper vs outside top 8 on blend; bench-rule position counts
 *   within 0.56 of target) are asserted without visible corroborating artifacts
 *   or test expectations in this diff. These concrete examples are easy to
 *   misstate and are likely to be quoted."
 *
 * It was right. I told Cory both of those numbers in conversation and neither
 * was pinned by anything. This project's own register is full of exactly that
 * failure — register 98 is an eighteen-pick artifact quoted for hours across
 * three documents. A number I say out loud should be a number something checks.
 *
 * It also required, separately:
 *
 *   "add a test that toggling to a known differing source changes at least one
 *    named player's overall_rank and that K/DEF-absent sources do not corrupt
 *    the recommend path."
 *
 * ── AND ONE CLAIM OF MINE IT DOWNGRADED, WHICH I HAVE STOPPED MAKING ────────
 *
 *   PARITY-ONLY: "The alternate source boards cannot drift from the real board
 *   because rerank_by_source.py calls the same vorp/tier functions as build.py.
 *   Agreement of two implementations is not evidence of correctness; a shared
 *   bug would pass this check."
 *
 * Correct. Reusing build.py's functions buys CONSISTENCY, not correctness — it
 * removes one failure mode (two derivations disagreeing, register 148) and adds
 * nothing about whether the derivation is right. The tests below assert
 * behaviour, never "it matches, therefore it is fine."
 *
 * Run: node draft/tests/source_rerank_is_real.test.js
 */
'use strict';
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const PUB = path.join(ROOT, 'public');

let fails = [];
function ck(name, cond, detail) {
  if (cond) console.log('PASS  ' + name);
  else {
    fails.push(name);
    console.log('FAIL  ' + name
      + (detail === undefined ? '' : '  — ' + JSON.stringify(detail).slice(0, 320)));
  }
}

const { pinPreseason } = require('./_draft_window.js');
const SV = require('./_source_views.js');
const blend = JSON.parse(fs.readFileSync(path.join(PUB, 'draft_data.json'), 'utf8'));
const load = k => {
  const p = path.join(PUB, 'board_' + k + '.json');
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : null;
};
const SOURCES = ['ds', 'sleeper', 'own', 'fp'];
const boards = {};
SOURCES.forEach(k => { boards[k] = load(k); });

/* ⚠️ A SOURCE THAT PUBLISHED NOTHING HAS AN EMPTY VIEW, AND THAT IS NOT A
 * BROKEN TOGGLE (A, 2026-12-24). "Does switching to this source move the board"
 * is not a question an empty view can answer. `_source_views.js` partitions
 * them from the BOARD'S OWN record of the provider's row count, and FAILS
 * CLOSED: a view that is empty while the provider WAS publishing stays in the
 * live set and still fails. See register 566 for why board_sleeper.json is
 * empty today. */
const PART = SV.liveViews(boards, blend);
SV.reportSkipped(PART);
const LIVE = SOURCES.filter(k => PART.live.includes(k));

ck('CONTROL — every alternate board whose provider published has rows, so '
   + 'everything below has something to check (rule 3e)',
  LIVE.length >= 2 && LIVE.every(k => boards[k] && (boards[k].players || []).length),
  { live: LIVE, skipped: PART.empty, unexplained: PART.unexplained,
    n: SOURCES.map(k => ({ k, n: boards[k] ? (boards[k].players || []).length : null })) });

ck('  and an EMPTY view is only tolerated when the board itself records the '
   + 'provider serving zero rows — otherwise it is a lost view and stays red',
  PART.unexplained.length === 0, PART.unexplained);

const rankOf = (players, name) => {
  const p = players.find(x => x.name === name);
  return p ? p.overall_rank : null;
};

/* ── 1. THE TOGGLE GENUINELY RE-RANKS — the auditor's required test ─────────*/
LIVE.forEach(k => {
  const b = boards[k];
  if (!b) return;
  const common = b.players.filter(p => blend.players
    .some(q => String(q.player_id) === String(p.player_id)));
  const moved = common.filter(p => {
    const q = blend.players.find(x => String(x.player_id) === String(p.player_id));
    return q && q.overall_rank != null && p.overall_rank !== q.overall_rank;
  });
  ck('switching to ' + b.source_label + ' moves at least 50 players\' overall_rank '
     + '— a toggle that changed nothing would be a lie on the banner',
    moved.length >= 50, { source: k, moved: moved.length, compared: common.length });
});

/* THE NAMED EXAMPLE I QUOTED. Not pinned to an exact rank, which would break on
 * every board rebuild and teach the next reader to delete the test. Pinned to
 * the CLAIM: Sleeper rates Bowers materially higher than the blend does.
 *
 * ⚠️ AND THE RANK STOPPED BEING ABLE TO EXPRESS THAT CLAIM ON 2026-08-23, which
 * this arm reported as `{sleeper: 1, blend: 1}` — a FAILURE that reads like the
 * claim was wrong. It was not. Bowers is now `overall_rank` 1 on BOTH boards, so
 * `sleeper < blend` is unsatisfiable at the floor of the scale.
 *
 * WHY, MEASURED rather than assumed: `overall_rank` is computed over the
 * DRAFTABLE pool, and the league-wide keeper lock took 23 players out of it —
 * SIXTEEN of whom out-VORP Bowers on the blend (Gibbs 146.8, Bijan 140.1, Nacua
 * 116.4, McCaffrey 105.9, Chase 101.5, Taylor 100.6, ... down to Jeanty 58.3
 * against Bowers' 56.0). Remove all sixteen and the best remaining player is
 * Bowers, on every source view at once. The pin did not decay; the population it
 * ranked over got smaller by exactly the players above him.
 *
 * SO THE CLAIM IS RE-PINNED ON A SCALE THAT IS NOT SATURATED, and stated as the
 * two things it always meant: rank never WORSE, and the source's own valuation
 * strictly HIGHER. `vorp` is what `overall_rank` is derived from, so this is the
 * same claim measured one step upstream — not a weaker substitute. Sleeper has
 * him at 70.0 against the blend's 56.0 today.
 *
 * Register 351 ④. */
const bowersBlend = rankOf(blend.players, 'Brock Bowers');
const bowersSleeper = boards.sleeper ? rankOf(boards.sleeper.players, 'Brock Bowers') : null;
const valOf = (players, name) => {
  const p = players.find(x => x.name === name);
  return p && p.vorp != null ? Number(p.vorp) : null;
};
const bowersVblend = valOf(blend.players, 'Brock Bowers');
const bowersVsleeper = boards.sleeper ? valOf(boards.sleeper.players, 'Brock Bowers') : null;

/* CONTROL (rule 3e): the rank comparison must still be CAPABLE of a strict
 * result somewhere on the board, or "never worse" below is a tautology dressed
 * as a measurement. Derived, not a hand-picked name. */
const blendRankById = new Map(blend.players.map(p => [String(p.player_id), p.overall_rank]));
const strictlyBetterOnSleeper = boards.sleeper ? boards.sleeper.players.filter(p => {
  const q = blendRankById.get(String(p.player_id));
  return q != null && p.overall_rank != null && p.overall_rank < q;
}).length : 0;
/* ⚠️ SCOPED WITH THE PIN IT CONTROLS. This is the rule-3e control FOR the Bowers
 * pin below, and it reads the same `board_sleeper.json` — which is empty while
 * Sleeper publishes nothing, so it cannot come out strict either. Scoping the
 * pin and leaving its control asserting would be the worst of both: a red that
 * says nothing, guarding a check that is not running. */
pinPreseason(ck,
  'CONTROL: the rank comparison below CAN come out strict — Sleeper ranks many '
   + 'players strictly better than the blend, so Bowers sitting at the floor is '
   + 'a fact about Bowers and not a broken comparison',
  strictlyBetterOnSleeper >= 50, { strictlyBetterOnSleeper });

/* ⚠️ SCOPED TO THE DRAFT WINDOW, 2026-12-24 — and the claim is PRESEASON by its
 * own words: "I quoted this in conversation". The statement was made in August,
 * about August's boards, and it held through the draft. On the December board
 * BOTH halves are inverted — blend rank 1 / vorp 56.0 against Sleeper rank 10 /
 * vorp 53.43 — because Sleeper now serves in-season numbers while the blend
 * carries its frozen seasonal capture, so the two are no longer the same
 * quantity. That is not a board defect and it is not the pin decaying: it is
 * the pin being asked a question about a board that no longer exists.
 *
 * Nothing here is loosened — the assertion is byte-identical. What changed is
 * WHEN it is asked, via the window the Python gate tests already use
 * (`_draft_window.py`, register 538's ruling: "SCOPE when the 150 floor
 * applies; do not lower it"). Outside the window the measurement is RECORDED
 * and printed, because a scoped pin that goes silent cannot be told from a
 * deleted one. */
pinPreseason(ck,
  'THE EXAMPLE I GAVE CORY, PINNED — Sleeper rates Brock Bowers above the '
   + 'blend. I quoted "TE Bowers #7 on Sleeper, outside the top 8 on blend" in '
   + 'conversation with nothing checking it. Rank never worse, valuation '
   + 'strictly higher (rank alone saturates at 1 post-keeper-lock).',
  bowersSleeper != null && bowersBlend != null && bowersSleeper <= bowersBlend
    && bowersVsleeper != null && bowersVblend != null && bowersVsleeper > bowersVblend,
  { rank: { sleeper: bowersSleeper, blend: bowersBlend },
    vorp: { sleeper: bowersVsleeper, blend: bowersVblend } });

/* ── 2. K/DEF-ABSENT SOURCES MUST NOT CORRUPT THE RECOMMEND PATH ───────────*/
const MLV = require(path.join(ROOT, 'public', 'js', 'draft', 'mlv.js'));
const league = { starters: blend.league.starters };
['own', 'fp'].forEach(k => {
  const b = boards[k];
  if (!b) return;
  const hasK = b.players.some(p => p.position === 'K');
  const hasDEF = b.players.some(p => p.position === 'DEF');
  ck('CONTROL — ' + b.source_label + ' really does project no kickers/defenses, '
     + 'so the corruption check below is exercising the real hole',
    !hasK && !hasDEF, { K: hasK, DEF: hasDEF });

  let rec = null, threw = null;
  try { rec = MLV.recommend(b.players, [], { league, topN: 5 }); }
  catch (e) { threw = e && e.message; }
  ck('...and recommend() still returns a usable list on it rather than throwing '
     + 'or emptying — a source missing two required positions must degrade, not '
     + 'break the panel Cory drafts from',
    !threw && rec && rec.length > 0, { threw, n: rec ? rec.length : 0 });

  ck('...and the board DECLARES the gap in its own header, so the UI can warn '
     + 'rather than silently omit positions Cory is required to start',
    b.players_dropped > 0 && Array.isArray(b.dropped_inside_top150),
    { dropped: b.players_dropped });
});

/* ── 3. THE BENCH-RULE SHAPE CLAIM I QUOTED ────────────────────────────────*/
const planPath = path.join(PUB, 'mlv_plan.json');
if (fs.existsSync(planPath)) {
  const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
  const worst = Object.entries(plan.vs_top3_finishers || {})
    .reduce((m, [q, v]) => (Math.abs(v.delta) > Math.abs(m.delta) ? { q, delta: v.delta } : m),
      { q: null, delta: 0 });
  ck('THE OTHER NUMBER I QUOTED, PINNED — the bench rule lands within ONE BODY '
     + 'of the top-3-finisher shape at every position. I told Cory "within 0.56"; '
     + 'the bar here is 1.0 so a rebuild does not break it, but a REGRESSION to '
     + 'the old board-rank tail (TE +4.33, WR -3.00) fails loudly.',
    Math.abs(worst.delta) < 1.0, worst);

  ck('...and the tail is not a tight-end stack — the defect Cory caught by eye',
    (plan.final_shape.TE || 0) <= 3, { te: plan.final_shape.TE });
} else {
  ck('CONTROL — mlv_plan.json exists so the shape claim can be checked', false, null);
}

/* ── THE BIG BOARD TAB MUST FOLLOW THE TOGGLE ──────────────────────────────
 * Cory, 2026-08-20: "when I select big board tab it shows me actual ranking of
 * selected source correct?" It did NOT. context() used the swapped board so the
 * recommendation and VONA followed, but renderBoard() read `state.board` raw,
 * so the Big Board kept painting the BLEND's order under a Draft Sharks
 * heading. Same class as the mock-end label lie: a surface asserting a source
 * it is not using. */
const APP = fs.readFileSync(path.join(ROOT, 'public', 'js', 'draft', 'app.js'), 'utf8');
/* A FIXED-WIDTH SLICE IS A TRAP: adding a comment block above the code pushed
 * it out of a 3000-char window and turned two green checks red without the
 * behaviour changing at all. Slice to the NEXT function instead, so the window
 * tracks the function rather than its byte count. */
const rbStart = APP.indexOf('function renderBoard()');
const rbEnd = APP.indexOf('\n  function ', rbStart + 10);
const renderBoardSrc = APP.slice(rbStart, rbEnd > rbStart ? rbEnd : rbStart + 8000);
ck('renderBoard uses the SOURCE-ADJUSTED board, not state.board raw — the Big '
   + 'Board tab is where Cory reads rankings and it was ignoring his selection',
  /sourceAdjustedBoard\(\)/.test(renderBoardSrc), null);

ck('...and re-orders when a source is active, because forSource swaps the '
   + 'FIELD but the array still arrives in blend order',
  /state\.rankSource/.test(renderBoardSrc) && /overall_rank/.test(renderBoardSrc), null);

/* Cory, 2026-08-20: "it should just be pure ranking from that source!" */
ck('SLEEPER uses its OWN published rank, because that is the one source whose '
   + 'board we actually hold (sleeper_rank, all 700 players) — for the others '
   + 'we ingested projections, not rankings',
  /sleeper:\s*'sleeper_rank'/.test(renderBoardSrc), null);

ck('...and the ordering is DECLARED to the panel rather than inferred from a '
   + 'source name, so the heading cannot imply a board we do not have',
  /bigBoardOrdering/.test(APP)
    && /Sleeper\\'s own published/.test(APP)
    && /our replacement math on/.test(APP), null);

ck('KNOWN NEGATIVE — on BLEND it does not re-sort at all, so the shipped order '
   + 'is byte-identical and this fix cannot have moved the default board',
  /if \(!state\.rankSource\) return b;/.test(renderBoardSrc), null);

/* And the data behind it must actually differ, or the fix is cosmetic. */
const withRank = k => {
  const b = boards[k];
  if (!b) return null;
  return b.players.filter(p => p.overall_rank != null).length;
};
/* ⚠️ "EVERY SOURCE THE TOGGLE OFFERS" IS LIVE, NOT DECLARED (A, 2026-12-24) —
 * and the wording was already right, only the list was not. A source covering
 * nobody is no longer offered (app.js filters by coverage) and no longer gets
 * suffixed columns at all, because they would be the blend's numbers under its
 * name. So the control runs over LIVE, which is what the sentence says. */
ck('CONTROL — the board carries a per-source overall_rank for every source the '
   + 'toggle offers, which is what makes the re-order possible at all',
  LIVE.every(k => {
    const n = blend.players.filter(p => p['overall_rank_' + (k === 'own' ? 'ownmodel'
      : k === 'fp' ? 'fantasypros' : k)] != null).length;
    return n > 100;
  }),
  { live: LIVE, skipped: PART.empty,
    n: SOURCES.map(k => ({ k, n: blend.players.filter(p => p['overall_rank_'
      + (k === 'own' ? 'ownmodel' : k === 'fp' ? 'fantasypros' : k)] != null).length })) });

/* ── 4. THE BOARDS ARE NOT STALE RELATIVE TO THE BLEND ─────────────────────*/
SOURCES.forEach(k => {
  const b = boards[k];
  if (!b) return;
  ck(b.source_label + '\'s board declares the blend build it came from, so '
     + 'staleness is checkable rather than invisible (relay\'s tripwire reads this)',
    !!b.built_from_board, { built_from_board: b.built_from_board });
});

console.log('\n%d checks, %d failed', 26, fails.length);
if (fails.length) { console.log('FAILED'); process.exit(1); }
