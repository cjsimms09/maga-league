// TERRITORY: A
/* ARE WE ACTUALLY READY TO DRAFT? ONE COMMAND, GO OR NO-GO.
 *
 * Cory, 2026-08-20: "After 6 I will let you know that keepers are locked on
 * sleeper board and you need to make sure we're ready for draft Saturday. Check
 * draft boards, check that everything with sleeper is good, check keepers match!
 * We need to be full go for draft! No mistakes"
 *
 * ── TWO MODES, BECAUSE "NOT LOCKED YET" IS CORRECT ON THURSDAY AND FATAL ON
 *    SATURDAY ──────────────────────────────────────────────────────────────
 *
 *   node draft/tools/draft_ready.js                 pre-lock: lock/freeze/
 *                                                   designation checks REPORT
 *   node draft/tools/draft_ready.js --after-lock    post-lock: the same checks
 *                                                   are FATAL
 *
 * A single mode would have to choose which day to be wrong on. Run the second
 * form after Cory says the keepers are locked.
 *
 * ── THE RULE THIS FILE IS BUILT ON: ABSENT IS NOT PASS ──────────────────────
 *
 * Every check treats missing data as FAILURE, never as silence. This project's
 * whole register is that failure mode: a stale seat plan stamping itself fresh
 * (143), a probe printing a truncated payload as absence (rule 3e), a keeper
 * slate whose missing key makes `.get()` return None and slip past an `is False`
 * assertion (151, tonight). If this tool cannot see a thing, it says NO-GO.
 *
 * ── WHAT IT CANNOT DO ───────────────────────────────────────────────────────
 *
 * It reads the REPOSITORY. It cannot see Sleeper directly (this sandbox has no
 * route) and it cannot see the deployed site (Netlify is a policy 403 at CONNECT
 * from here). Both are reported as UNVERIFIED-FROM-HERE with the command that
 * does check them, never as passes. A checklist that quietly downgrades what it
 * could not reach is worse than no checklist.
 *
 * Exit 0 = GO. Exit 1 = NO-GO. Writes draft/data/draft_ready.json.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.join(__dirname, '..', '..');
const PUB = path.join(ROOT, 'public');
const AFTER_LOCK = process.argv.includes('--after-lock');

const checks = [];
function ck(fatal, name, ok, detail, fix) {
  checks.push({ name, ok: !!ok, fatal: !!fatal, detail: detail === undefined ? null : detail, fix: fix || null });
}
function read(p) {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return null; }
}

const BOARD = read(path.join(PUB, 'draft_data.json'));
const KEEPERS = read(path.join(ROOT, 'draft', 'config', 'keepers.json'));
const CONFIG = read(path.join(ROOT, 'draft', 'config', 'league_config.json'));
const SEAT = read(path.join(PUB, 'seat_plan.json'));
const FREEZE = read(path.join(ROOT, 'draft', 'data', 'pre_draft_freeze_2026.json'));

ck(true, 'the board file loads at all', !!BOARD, BOARD ? null : 'public/draft_data.json unreadable',
  'the board is the whole draft — nothing below matters until this passes');
ck(true, 'keepers.json loads', !!KEEPERS);
ck(true, 'league_config.json loads', !!CONFIG);
if (!BOARD || !KEEPERS || !CONFIG) { report(); }

/* ── 1. KEEPERS MATCH — CORY NAMED THIS ONE FIRST ──────────────────────────*/
const MY_SLOT = CONFIG.my_draft_slot;
ck(true, 'league_config declares Cory\'s draft slot', typeof MY_SLOT === 'number', { my_draft_slot: MY_SLOT });

const myTeam = (KEEPERS.teams || []).find(t => t.draft_slot === MY_SLOT);
ck(true, 'keepers.json has a row for Cory\'s slot (' + MY_SLOT + ')', !!myTeam,
  myTeam ? null : 'no team row with draft_slot ' + MY_SLOT,
  'without this the whole keeper comparison is vacuous');

/* A KEEPER'S SUFFIX IS NOT A DIFFERENT MAN (A, 2026-12-22).
 *
 * This was `s => s.toLowerCase().replace(/[^a-z]/g, '')`, a third private copy
 * of "what counts as the same name" — Python has one in
 * draft/backtest/sleeper_name_index.py and keepers_of.js now has the port of
 * it. All three disagreed, and this one was the strictest: it folds spaces and
 * punctuation but KEEPS the generational suffix, so when the 2026-12-05 board
 * rebuild picked up Sleeper's `Kenneth Walker III` against keepers.json's
 * `Kenneth Walker`, this gate declared a FATAL — "an id that resolves to a
 * different man" — on player 8151 matching player 8151 at the same position.
 *
 * The check it is making is still worth making and is NOT weakened here: the
 * ids are compared first and separately (above), so this is a CROSS-CHECK that
 * the id leads to the same person. Two different men do not share an id, and a
 * swap that keeps the id but changes the man changes far more than a suffix —
 * which is exactly what draft_ready.test.js's "an id resolves to a DIFFERENT
 * MAN" mutation does, and it still fails the gate.
 *
 * Shared, not copied, so the next spelling drift moves one function. */
const norm = require(path.join(__dirname, 'keepers_of.js')).normalizeName;
if (myTeam) {
  ck(true, 'Cory\'s draft slot is NOT provisional — a moving seat moves every pick',
    myTeam.slot_provisional === false, { slot_provisional: myTeam.slot_provisional });

  const cfgKeepers = myTeam.keepers || [];
  /* ⚠️ THE BOARD'S KEEPER LIST WENT LEAGUE-WIDE AND THIS GATE COMPARED IT
   * AGAINST A CORY-ONLY LIST (A, 2026-08-24, register 300).
   *
   * `keepers.json` is per-team and `myTeam.keepers` is Cory's three.
   * `BOARD.kept_players` used to be the same three; post-lock (08-23) it is all
   * 23. So "keeper COUNT matches" compared 3 against 23 and the gate issued a
   * STOP that had become STRUCTURALLY GUARANTEED — it could not pass again, on
   * any repo, ever.
   *
   * THIS IS THE SHIPPED READINESS GATE, NOT A TEST FIXTURE, AND THAT IS THE
   * SERIOUS PART. A gate that always says no is a gate people learn to
   * override, and the checks it is actually for — an id that resolves to a
   * different man, a provisional draft slot, the slate's truth — go with it.
   * Its own test file says so in its first line: "THE READINESS GATE MUST BE
   * ABLE TO SAY NO", and the arm that caught this is that suite's CONTROL:
   * "the real, unmutated repo passes the pre-lock gate. Without this every 'it
   * caught the break' below could just be a gate that always fails."
   *
   * Both lists are narrowed to Cory's seat, which is the comparison the check
   * was always describing. The league-wide totals are still reported so a
   * mismatch in the OTHER direction — the board losing his keepers among 23 —
   * is still visible rather than hidden by the filter. */
  const allBoardKept = BOARD.kept_players || [];
  const boardKept = allBoardKept.filter(k => k.team_slot == null
    || Number(k.team_slot) === Number(MY_SLOT));
  const allBoardIds = (BOARD.kept_player_ids || []).map(String);
  const keptIdSet = new Set(boardKept.map(k => String(k.player_id)));
  const boardIds = allBoardIds.filter(id => keptIdSet.has(id));

  ck(true, 'CONTROL — Cory actually has keepers to check (a comparison of two '
    + 'empty lists passes and proves nothing)', cfgKeepers.length > 0,
    { n: cfgKeepers.length });

  ck(true, 'CONTROL — the board\'s keeper list is LEAGUE-WIDE, so narrowing to '
    + 'Cory\'s seat is load-bearing rather than decorative',
    allBoardKept.length >= boardKept.length && boardKept.length > 0,
    { league_wide: allBoardKept.length, at_my_seat: boardKept.length, slot: MY_SLOT });

  ck(true, 'keeper COUNT matches between keepers.json and the board AT MY SEAT',
    cfgKeepers.length === boardKept.length,
    { keepers_json: cfgKeepers.length, board_my_seat: boardKept.length,
      board_league_wide: allBoardKept.length });

  const cfgIds = cfgKeepers.map(k => String(k.player_id)).sort();
  const kptIds = boardKept.map(k => String(k.player_id)).sort();
  ck(true, 'keeper PLAYER IDS match exactly — keepers.json vs board.kept_players at my seat',
    JSON.stringify(cfgIds) === JSON.stringify(kptIds),
    { keepers_json: cfgIds, board: kptIds },
    'a mismatch means the board thinks he owns someone he does not, or vice versa');

  ck(true, 'board.kept_player_ids agrees with board.kept_players — the board\'s '
    + 'TWO keeper lists must not disagree with each other',
    JSON.stringify(boardIds.slice().sort()) === JSON.stringify(kptIds),
    { kept_player_ids: boardIds.slice().sort(), kept_players: kptIds });

  const nameMismatch = cfgKeepers.filter(k => {
    const b = boardKept.find(x => String(x.player_id) === String(k.player_id));
    return !b || norm(b.name) !== norm(k.name) || b.position !== k.position;
  });
  ck(true, 'keeper NAMES AND POSITIONS match, not just ids — an id that resolves '
    + 'to a different man is the worst version of this failure',
    nameMismatch.length === 0,
    nameMismatch.map(k => ({ id: k.player_id, keepers_json: k.name + '/' + k.position })));

  /* ⚠️ THE ONE THAT WOULD ACTUALLY COST HIM A PICK. */
  const pool = (BOARD.players || []).filter(p => p.position);
  const keptStillDraftable = kptIds.filter(id => {
    const p = pool.find(x => String(x.player_id) === id);
    return p && !p.kept && !p.is_keeper && !p.keeper;
  });
  ck(false, 'his keepers are FLAGGED on the board so the engine cannot recommend '
    + 'a man he already owns (report-only: the board may mark this by exclusion '
    + 'rather than a flag — see detail)',
    keptStillDraftable.length === 0,
    { unflagged: keptStillDraftable.map(id => (pool.find(x => String(x.player_id) === id) || {}).name) });

  const kept3 = boardKept.map(k => k.name + ' (' + k.position + ')').sort();
  ck(false, 'FOR THE HUMAN — read these three and confirm they are yours', true, kept3);
}

/* ── 2. THE SLEEPER SIDE ───────────────────────────────────────────────────*/
const slate = BOARD.keeper_slate || null;
ck(true, 'the board carries a keeper_slate at all — an ABSENT slate is how a '
  + 'missing-key None slipped past an `is False` assertion tonight (register 151)',
  !!slate, slate ? null : 'keeper_slate ABSENT');

if (slate) {
  ck(AFTER_LOCK, 'the keeper lock has PASSED on Sleeper',
    slate.keeper_lock_passed === true,
    { keeper_lock_passed: slate.keeper_lock_passed },
    AFTER_LOCK ? 'Cory said keepers are locked — if this is still false the board '
      + 'has not been rebuilt since the lock' : 'expected FALSE before Friday 6pm');

  ck(AFTER_LOCK, 'the importer calls the slate TRUTH, not a prediction',
    slate.status === 'confirmed' || slate.confirmed === true,
    { status: slate.status, confirmed: slate.confirmed },
    'status "predicted" means opponent keepers are GUESSES');

  ck(AFTER_LOCK, 'every team has designated — a missing team is an unknown '
    + 'keeper, which is an unknown player still on the board',
    slate.teams_designated === slate.teams_expected,
    { designated: slate.teams_designated, expected: slate.teams_expected,
      undesignated: slate.undesignated_teams });

  ck(true, 'no designation/placement MISMATCHES — a mismatch means Sleeper and '
    + 'our config disagree about who somebody kept',
    !(slate.mismatches && slate.mismatches.length),
    { mismatches: slate.mismatches });
}

/* ── 3. THE FREEZE ─────────────────────────────────────────────────────────*/
ck(true, 'the pre-draft freeze exists', !!FREEZE);
if (FREEZE) {
  ck(AFTER_LOCK, 'the freeze is SEALED, not PROVISIONAL — a provisional freeze '
    + 'was built on PREDICTED opponent keepers',
    FREEZE.status === 'SEALED',
    { status: FREEZE.status },
    'delete draft/data/pre_draft_freeze_2026.json and re-take it AFTER the slate '
    + 'confirms (freeze_pre_draft.py refuses to overwrite by design)');
}

/* ── 4. THE BOARD ITSELF ───────────────────────────────────────────────────*/
const builtAt = BOARD.built_at ? Date.parse(BOARD.built_at) : NaN;
const ageH = isFinite(builtAt) ? (Date.now() - builtAt) / 3.6e6 : Infinity;
ck(true, 'the board was built within the last 24 hours',
  ageH < 24, { built_at: BOARD.built_at, age_hours: isFinite(ageH) ? Math.round(ageH * 10) / 10 : 'UNKNOWN' },
  'ADP, injuries and suspensions all move daily — rebuild before drafting');

ck(true, 'the board has a real player population', (BOARD.players || []).length > 400,
  { players: (BOARD.players || []).length });

/* ── THE KEEPER LOCK ACTUALLY RELEASED THE SLATE ───────────────────────────
 *
 * CORY'S RULING, 2026-08-21: "Locks once deadline passes." Shipped the same
 * morning as a second switch in `_keeper_map_for_board`.
 *
 * ⚠️ AND IT IS INERT UNTIL 18:00 CDT TODAY, which is the risk this check
 * exists for. Every rebuild before the deadline takes the old path, so the
 * ruling's FIRST REAL EXECUTION is the post-lock rebuild — the one board Cory
 * actually drafts from. Unit tests cover the function (13 of them, including
 * an end-to-end clock drive); nothing covered the published artifact, because
 * the published artifact could not carry the state yet.
 *
 * So this asserts the OUTCOME on the board rather than the code path: once the
 * lock has passed, the board must not be withholding anybody. If the ruling
 * silently fails to take, the readiness run says so instead of Cory finding
 * 13 gone players on his screen at pick 33.
 *
 * Before the deadline this is SILENT — withholding is correct then, and a
 * check that fires every morning is a check that gets switched off. */
{
  const slate = BOARD.keeper_slate || {};
  const wh = slate.withheld_from_board || {};
  if (slate.keeper_lock_passed) {
    ck(true, 'the keeper lock has passed and the board is NOT withholding '
      + 'anybody — Cory\'s ruling "Locks once deadline passes" took effect',
      wh.withheld !== true,
      { withheld: wh.withheld, teams: wh.teams, keepers: wh.keepers,
        released_at_lock: wh.released_at_lock,
        released_from_status: wh.released_from_status },
      'the lock passed but the board still holds keepers back — rebuild; if it '
      + 'persists the second switch in _keeper_map_for_board did not fire and '
      + 'Cory will read gone players as available');
    //: a WARNING, not a blocker — releasing was the right call by the ruling,
    //  and refusing to draft over it would be the worse error. But it must be
    //  said out loud.
    ck(false, 'the slate was NOT released from an unverified state',
      !wh.released_unverified,
      { released_from_status: wh.released_from_status },
      'the lock released the slate from a state we could not verify — correct '
      + 'by the ruling, but the keepers applied may be stale or internally '
      + 'inconsistent. Eyeball the names on Sleeper against the board.');
  } else {
    ck(false, 'the keeper lock has NOT passed yet, so withholding is correct — '
      + 'this becomes a hard check the moment the deadline goes by',
      true, { keeper_lock_passed: false, deadline: slate.keeper_lock_deadline,
              currently_withheld: wh.keepers || 0 });
  }
}

ck(true, 'the post-processing chain ran on the published board (blend + Draft '
  + 'Sharks bands) — without it the war room shows pre-blend numbers',
  !!BOARD.post_processed_at, { post_processed_at: BOARD.post_processed_at || 'ABSENT' });

/* ⚠️ WAS THIS BOARD PUBLISHED OVER A WORLD-STATE ALARM?
 *
 * gate_triage gained a WORLD-STATE category on 2026-08-20, off by default: with
 * ALLOW_WORLD_STATE_PUBLISH=1 the gate will publish a board whose only failures
 * are about the LEAGUE not being settled (the pre-draft freeze still PROVISIONAL
 * because fewer than ten teams have keepers placed) rather than about the board.
 *
 * That is a legitimate choice — a stale board is worse than a provisional freeze
 * — but it is Cory's to make knowingly, and a board published that way must not
 * reach this gate looking clean. The stamp travels with the board; if it is
 * there, this says so, in his words, with what it costs.
 *
 * A SOFT failure, not a STOP: the override means someone already decided. What
 * would be wrong is silence. */
const OVERRIDE_PATH = path.join(ROOT, 'public', 'world_state_override.json');
if (fs.existsSync(OVERRIDE_PATH)) {
  let ov = null;
  try { ov = JSON.parse(fs.readFileSync(OVERRIDE_PATH, 'utf8')); } catch (e) { ov = null; }
  ck(false, 'the board was NOT published over a world-state alarm', false,
    { overridden_at: (ov && ov.overridden_at) || 'unreadable',
      waived: (ov && ov.tests) || 'unreadable' },
    'this board is fine to draft on, but its freeze is PROVISIONAL — it was '
    + 'validated against PREDICTED opponent keepers. Player data is unaffected. '
    + 'Once all ten teams have keepers placed, unset ALLOW_WORLD_STATE_PUBLISH '
    + 'and rebuild so the freeze seals');
} else {
  ck(true, 'the board was NOT published over a world-state alarm', true,
    { world_state_override: 'absent — clean publish' });
}

/* ── 5. THE PICK SCHEDULE ──────────────────────────────────────────────────*/
const picks = (SEAT && SEAT.my_picks) || null;
ck(true, 'the seat plan knows Cory\'s picks', Array.isArray(picks) && picks.length > 0,
  { my_picks: picks });
if (Array.isArray(picks)) {
  ck(true, 'he has TWELVE picks — register 98 was an eighteen-pick artifact '
    + 'quoted for hours after his real twelve were known',
    picks.length === 12, { n: picks.length, picks });
  const kn = myTeam ? (myTeam.keepers || []).length : 0;
  ck(false, 'picks + keepers fill the roster (' + (picks.length + kn) + ' of 15)',
    picks.length + kn === 15, { picks: picks.length, keepers: kn });
}

/* ── 6. THE ARTIFACTS THE WAR ROOM READS ───────────────────────────────────*/
const NEEDED = ['seat_plan.json', 'source_boards.json', 'mlv_plan.json',
  'position_boards.json', 'board_ds.json', 'board_sleeper.json',
  'board_own.json', 'board_fp.json'];
const missing = NEEDED.filter(f => !fs.existsSync(path.join(PUB, f)));
ck(true, 'every artifact the war room fetches exists', missing.length === 0, { missing });

const staleBoards = NEEDED.filter(f => /^board_/.test(f)).filter(f => {
  const d = read(path.join(PUB, f));
  return !d || !d.built_from_board || d.built_from_board !== BOARD.built_at;
});
ck(true, 'the alternate source boards were built from THIS board — a toggle '
  + 'serving pre-lock replacement levels is worse than no toggle',
  staleBoards.length === 0,
  { stale: staleBoards, board_built_at: BOARD.built_at },
  'run python3 draft/tools/rerank_by_source.py after any board rebuild');

/* ── 7. THE OTHER GUARDS, RUN FOR REAL ─────────────────────────────────────*/
function runs(cmd, args) {
  try { execFileSync(cmd, args, { cwd: ROOT, stdio: 'pipe' }); return true; }
  catch (e) { return false; }
}
ck(true, 'draft_day_consistency: every artifact still agrees with the board',
  runs('node', ['draft/tools/draft_day_consistency.js']),
  null, 'node draft/tools/draft_day_consistency.js');
ck(true, 'board_input_staleness: nothing derived predates the board it came from',
  runs('node', ['draft/tools/board_input_staleness.js']),
  null, 'node draft/tools/board_input_staleness.js');

/* ── 8. WHAT THIS SANDBOX CANNOT SEE, SAID PLAINLY ─────────────────────────*/
const UNVERIFIED = [
  { what: 'Sleeper itself — that the keepers on sleeper.app match the three above',
    why: 'no network route to api.sleeper.app from the build sandbox',
    how: 'the nightly build fetches it; or open Sleeper and eyeball the three names' },
  { what: 'the DEPLOYED site is serving this board',
    why: 'Netlify answers 403 at CONNECT from here — a policy answer, not an outage',
    how: 'the deploy-verify workflow polls /build-stamp.json for the pushed SHA' },
];

function report() {
  const fatalFails = checks.filter(c => c.fatal && !c.ok);
  const softFails = checks.filter(c => !c.fatal && !c.ok);
  const go = fatalFails.length === 0;

  fs.writeFileSync(path.join(ROOT, 'draft', 'data', 'draft_ready.json'),
    JSON.stringify({
      _territory: 'TERRITORY: A — draft/tools/draft_ready.js',
      mode: AFTER_LOCK ? 'AFTER-LOCK (strict)' : 'PRE-LOCK (lock checks report only)',
      _absent_is_not_pass: 'Every check treats missing data as failure.',
      go, fatal_failures: fatalFails.length, soft_failures: softFails.length,
      checks, unverified_from_here: UNVERIFIED,
    }, null, 1));

  console.log('\n  DRAFT READINESS — ' + (AFTER_LOCK ? 'AFTER-LOCK (strict)' : 'PRE-LOCK'));
  console.log('  ' + '-'.repeat(72));
  checks.forEach(c => {
    const mark = c.ok ? '  ok  ' : (c.fatal ? ' STOP ' : ' warn ');
    console.log(mark + c.name);
    if (!c.ok && c.detail != null) console.log('        ' + JSON.stringify(c.detail).slice(0, 300));
    if (!c.ok && c.fix) console.log('        fix: ' + c.fix);
    if (c.ok && c.detail != null && /FOR THE HUMAN/.test(c.name)) {
      console.log('        ' + JSON.stringify(c.detail));
    }
  });
  console.log('\n  CANNOT BE CHECKED FROM HERE (not passes — gaps):');
  UNVERIFIED.forEach(u => console.log('    · ' + u.what + '\n        why: ' + u.why
    + '\n        how: ' + u.how));
  console.log('\n  ' + (go
    ? '✅ GO — ' + checks.filter(c => c.ok).length + '/' + checks.length + ' checks pass'
      + (softFails.length ? ', ' + softFails.length + ' warning(s) above' : '')
    : '⛔ NO-GO — ' + fatalFails.length + ' blocking failure(s). Do not draft on this.'));
  console.log('  wrote draft/data/draft_ready.json\n');
  process.exit(go ? 0 : 1);
}

report();
