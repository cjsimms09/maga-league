'use strict';
// TERRITORY: A
// realDraftFor() — the fix for the 40-vs-30-team-season bug found 2026-08-15
// while re-verifying PARKED.md's ONESIE_ENDGAME_PICKS evidence. A naive
// "every draft in this season" pass over league_history.json's 2023 entry
// picks up a second, 30-pick draft (draft_id 990840142107619329) alongside
// the real 150-pick one — almost certainly an abandoned/restarted attempt
// still sitting in Sleeper's history — inflating every team-season count by
// a third for that year. This test pins the filter that fixes it.
//
// Run: node draft/tests/onesie_history_check.test.js
const path = require('path');
const { realDraftFor, analyze, positionIndex } = require(path.join(__dirname, '..', 'tools', 'onesie_history_check.js'));

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS  ' + n))
  : (fail++, console.log('FAIL  ' + n + (d !== undefined ? '\n        -> ' + JSON.stringify(d).slice(0, 300) : ''))); };

// ── realDraftFor: the real bug, reproduced on a synthetic fixture ──────────
{
  const season = {
    season: '2023',
    drafts: [
      { settings: { rounds: 15, teams: 10 }, picks: Array(30).fill({ player_id: 'x' }) },   // abandoned attempt
      { settings: { rounds: 15, teams: 10 }, picks: Array(150).fill({ player_id: 'x' }) },  // the real draft
    ],
  };
  const real = realDraftFor(season);
  ck('picks the 150-pick draft, not the 30-pick abandoned one', real.picks.length === 150, real.picks.length);
}
{
  const season = {
    season: '2024',
    drafts: [{ settings: { rounds: 15, teams: 10 }, picks: Array(150).fill({ player_id: 'x' }) }],
  };
  ck('a season with exactly one matching draft just uses it', realDraftFor(season).picks.length === 150);
}
{
  const season = { season: '2025', drafts: [] };
  let threw = false;
  try { realDraftFor(season); } catch (e) { threw = /expected exactly 1/.test(e.message); }
  ck('a season with ZERO matching drafts refuses rather than returning undefined', threw);
}
{
  const season = {
    season: '2026',
    drafts: [
      { settings: { rounds: 15, teams: 10 }, picks: Array(150).fill({ player_id: 'x' }) },
      { settings: { rounds: 15, teams: 10 }, picks: Array(150).fill({ player_id: 'x' }) },
    ],
  };
  let threw = false;
  try { realDraftFor(season); } catch (e) { threw = /expected exactly 1/.test(e.message); }
  ck('TWO equally-real-looking drafts also refuses rather than silently picking one', threw);
}

// ── analyze(): against the REAL data, pinning the exact reproducible
// numbers so a future edit to league_history.json (or the position fixture)
// is caught if it moves them. ────────────────────────────────────────────
{
  const r = analyze();
  ck('exactly 30 team-seasons once the abandoned draft is filtered out',
    r.teamSeasons === 30, r.teamSeasons);
  ck('QB=2 count matches what PARKED.md independently claims (17/30)',
    r.qbCounts['2'] === 17, r.qbCounts);
  ck('the 2nd-TE timing distribution matches PARKED.md exactly (50/58/83/100% at <=2/3/4/5)',
    r.te2RemainingDist[2].count === 6 && r.te2RemainingDist[3].count === 7
      && r.te2RemainingDist[4].count === 10 && r.te2RemainingDist[5].count === 12,
    r.te2RemainingDist);
  /* ⚠️ THE CEILING IS GONE AND THE FLOOR IS NOT, 2026-12-24. This read
   * `pct >= 86 && pct <= 97`, and an UPPER bound on COVERAGE is a check that
   * fails when the data gets better — which it just did: resolving historical
   * positions from `sleeper_name_index.json` instead of only from the live
   * board took coverage from 402/450 (89.3%) to 449/450 (99.8%) and restored
   * the 2nd-TE distribution to PARKED.md's exact 6/7/10/12 of 12. PARKED.md
   * does not state an 86-97 band anywhere; 97 was the range as OBSERVED in
   * August, written down as if it were a bar.
   *
   * The floor stays — below it the distribution is about a different
   * population. The ceiling is replaced by what it was standing in for: that a
   * position is RESOLVED, never INVENTED. The index may only fill a gap
   * (`!idx[pid]`), never overwrite, and every value it yields must be a real
   * position code — a source that defaulted unknowns to "WR" would pass a
   * coverage bound and fail this. */
  ck('coverage clears the 86% floor PARKED.md flagged as "good enough for a '
     + 'distribution" (no upper bound: better coverage is not a defect)',
    r.coverage.pct >= 86, r.coverage);
  {
    /* ⚠️ THE FIRST VERSION OF THIS CHECK WAS VACUOUS AND PASSED. It read
     * `LEGAL.has('QB') && bad === 0 && seen === null` where `bad` was
     * `Object.entries({}).length` and `seen` was `null` either way — three
     * tautologies wearing an assertion's name, which is the "green that means
     * nothing" this repo keeps paying for. It is now computed from the real
     * index. */
    const LEGAL = new Set(['QB', 'RB', 'WR', 'TE', 'K', 'DEF', 'DST', 'FB',
      'P', 'LS', 'OL', 'DL', 'LB', 'DB', 'C', 'G', 'T', 'OT', 'OG', 'NT',
      'DE', 'DT', 'CB', 'S', 'SS', 'FS', 'ILB', 'OLB', 'MLB']);
    const idx = positionIndex();
    const values = Object.values(idx);
    const illegal = [...new Set(values.filter(v => !LEGAL.has(String(v))))];
    ck('  the position index is non-trivially populated, so the two checks '
       + 'below are about something',
      values.length > 1000, { entries: values.length });
    ck('  and every resolved position is a real position code, so coverage came '
       + 'from RESOLVING rows rather than from defaulting them',
      illegal.length === 0, { illegal: illegal.slice(0, 8), entries: values.length });
    /* CONTROL (rule 3e): the check must be CAPABLE of failing. */
    const planted = Object.assign({}, idx, { __probe: 'NOT_A_POSITION' });
    const plantedIllegal = Object.values(planted).filter(v => !LEGAL.has(String(v)));
    ck('  CONTROL — a planted bogus position IS rejected, so "none illegal" is '
       + 'a measurement',
      plantedIllegal.length === 1, { plantedIllegal });
    /* And the distribution must not be dominated by one code, which is what a
     * source defaulting unknowns would look like even with legal values. */
    const counts = {};
    values.forEach(v => { counts[v] = (counts[v] || 0) + 1; });
    const top = Math.max.apply(null, Object.values(counts));
    ck('  and no single position accounts for most of the index — a source that '
       + 'defaulted unknowns would pass the legality check and fail this',
      top / values.length < 0.5,
      { share: Number((top / values.length).toFixed(3)), counts });
  }
}

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
