'use strict';
/* `proj_sleeper` MUST NAME A NUMBER SLEEPER ACTUALLY PUBLISHED.
 *
 * ⛔ THE DEFECT, measured on the live board 2026-12-24. `draft/build.py` has TWO
 * places that stamp `proj_sleeper`, and only one of them checked whether Sleeper
 * had published anything:
 *
 *   · `attach_sleeper_column()` refuses the stamp unless the player is in
 *     `baseline`, the PRE-FALLBACK truth. Its own docstring says why: "Stamping
 *     that as proj_sleeper would put a fabricated number under a source's name,
 *     so it is refused — absent is not zero and it is not a guess either."
 *   · the FantasyPros attachment block, thirty lines later, stamped
 *     `p["proj_sleeper"] = p["proj_baseline"]` with NO such check.
 *
 * On the 2026-12-24 build Sleeper served `rows: 0, nonzero: 0`. `baseline` was
 * empty, `attach_sleeper_column` correctly stamped 0 players — and the FP block
 * then stamped 519 of them from `proj_baseline`, which with no Sleeper
 * projections is `projections._rank_fallback`'s ADP decay. **519 players on the
 * live board carried a fabricated number wearing Sleeper's name.**
 *
 * IT REACHES A PERSON. `memberweek.js` derives the member-facing WIN ODDS from
 * `proj_sleeper`; build.py's own comment at the first stamp says so.
 *
 * AGAINST THE AUGUST BOARD AS A CONTROL (draft_day_board_2026-08-22.json):
 *   August    1901 stamped · 703/703 rows carry it · 272 sleeper-only · 77/77 K/DEF
 *   December     0 stamped · 519/829 rows carry it ·   0 sleeper-only ·  0/143 K/DEF
 * The column had become exactly co-extensive with FantasyPros — which is the
 * 77-row trap `proj_source_authority.test.js`'s history says was closed in
 * August. That suite has been red in CI saying exactly this, in its own words:
 * "if this fails, attach_sleeper_column has been lost and the 77-row trap is
 * back." It was right, and it was nearly scoped away as a stale preseason pin.
 *
 * WHY THIS FILE EXISTS SEPARATELY. `proj_source_authority` asserts that the
 * Sleeper column EXISTS and is independent of FP — which cannot be true in a
 * month when Sleeper publishes no season projections at all, so those pins are
 * scoped to the draft window. The fabrication, though, is wrong in EVERY month,
 * so it gets an unscoped guard of its own, checkable from the board's own
 * provenance rather than from a season's expectations.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..', '..');
let pass = 0, fail = 0;
function ck(name, ok, detail) {
  if (ok) { pass++; console.log('PASS  ' + name); } else {
    fail++;
    console.log('FAIL  ' + name
      + (detail === undefined ? '' : '  — ' + JSON.stringify(detail).slice(0, 400)));
  }
}

const board = JSON.parse(fs.readFileSync(
  path.join(ROOT, 'public', 'draft_data.json'), 'utf8'));
const uni = (board.players || []).concat(board.kept_players || []);
const prov = ((board.provenance || {}).projections) || {};
const sleeperRows = Number(prov.rows);
const withSleeper = uni.filter(p => p.proj_sleeper != null);

ck('the board records how many rows Sleeper served, so this is checkable at all',
  Number.isFinite(sleeperRows), { 'provenance.projections.rows': prov.rows });

/* ── THE RULE, and it holds in every month ─────────────────────────────────*/
ck('a board built from ZERO Sleeper rows carries ZERO proj_sleeper values — '
   + 'absent is not zero, and it is not the ADP-decay fallback wearing '
   + 'Sleeper\'s name either',
  !(Number.isFinite(sleeperRows) && sleeperRows === 0 && withSleeper.length > 0),
  { sleeper_rows_served: sleeperRows, rows_carrying_proj_sleeper: withSleeper.length,
    sample: withSleeper.slice(0, 5).map(p => p.name + ' = ' + p.proj_sleeper) });

/* The same rule stated the other way, so a PARTIAL fetch is covered too: a
 * stamped row count may never exceed what the provider served. */
if (Number.isFinite(sleeperRows) && sleeperRows > 0) {
  ck('  and when Sleeper DID serve rows, no more rows carry the column than it '
     + 'served',
    withSleeper.length <= sleeperRows,
    { served: sleeperRows, carrying: withSleeper.length });
}

/* ── THE SOURCE, pinned — a build that loses the check is the defect itself ──*/
const src = fs.readFileSync(path.join(ROOT, 'draft', 'build.py'), 'utf8');
const fpBlock = (() => {
  const i = src.indexOf('fp_proj.get(str(p.get("player_id")))');
  //: 4000, not 1800 — the comment explaining the fix is itself ~1800 characters,
  //: so the first version of this window ended before reaching the code it was
  //: written to inspect and reported the gate "absent". A probe window sized for
  //: the code before the change.
  return i === -1 ? '' : src.slice(i, i + 4000);
})();
ck('the FantasyPros attachment block gates its proj_sleeper stamp on `baseline` '
   + '— the same refusal attach_sleeper_column makes',
  /if\s+baseline\.get\(str\(p\.get\("player_id"\)\)\)\s+is\s+not\s+None:/.test(fpBlock)
    && /p\["proj_sleeper"\]/.test(fpBlock),
  { found_block: Boolean(fpBlock) });

ck('  and the FantasyPros column itself is still attached unconditionally — the '
   + 'fix must not cost us the second source it exists to provide',
  /p\["proj_fantasypros"\]\s*=\s*v/.test(fpBlock)
    && fpBlock.indexOf('p["proj_fantasypros"] = v')
       > fpBlock.indexOf('p["proj_sleeper"]'),
  'proj_fantasypros must be assigned OUTSIDE the baseline branch');

/* ── KNOWN POSITIVE + KNOWN NEGATIVE (rule 3f) ─────────────────────────────*/
function stampWith(baseline) {
  const rows = [{ player_id: '1', proj_baseline: 123.4 },
                { player_id: '2', proj_baseline: 99.0 }];
  const fp = { 1: 150.0, 2: 140.0 };
  for (const p of rows) {
    const v = fp[p.player_id];
    if (v != null && p.proj_baseline != null) {
      if (baseline[p.player_id] != null) p.proj_sleeper = Number(p.proj_baseline.toFixed(2));
      p.proj_fantasypros = v;
    }
  }
  return rows;
}
const empty = stampWith({});
ck('KNOWN NEGATIVE — with an empty baseline the stamp produces no proj_sleeper, '
   + 'and still produces proj_fantasypros',
  empty.every(p => p.proj_sleeper === undefined)
    && empty.every(p => p.proj_fantasypros != null),
  empty);
const partial = stampWith({ 1: 200.0 });
ck('KNOWN POSITIVE — with a baseline holding one player, exactly that player is '
   + 'stamped',
  partial[0].proj_sleeper === 123.4 && partial[1].proj_sleeper === undefined,
  partial);

/* ── AND THE AUGUST BOARD AS THE WORKING REFERENCE ─────────────────────────*/
const augPath = path.join(ROOT, 'draft', 'data', 'draft_day_board_2026-08-22.json');
if (fs.existsSync(augPath)) {
  const aug = JSON.parse(fs.readFileSync(augPath, 'utf8'));
  const au = (aug.players || []).concat(aug.kept_players || []);
  const auSleeperOnly = au.filter(p => p.proj_sleeper != null && p.proj_fantasypros == null);
  ck('CONTROL — on the August board the column was NOT co-extensive with '
     + 'FantasyPros, so "sleeper-only rows exist" is a real property a board can '
     + 'have and not an impossible bar',
    auSleeperOnly.length > 50,
    { august_sleeper_only: auSleeperOnly.length,
      august_stamped: ((aug.provenance || {}).projections || {}).sleeper_column_attached });
}

console.log('\n' + pass + ' passed, ' + fail + ' failed');
if (fail) process.exit(1);
