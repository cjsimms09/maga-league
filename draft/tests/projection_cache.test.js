// TERRITORY: A
'use strict';
/* THE PROJECTION MEMO IS EXACT, AND IT CANNOT SERVE STALE DATA (A, 2026-12-22).
 *
 * Cory: "make site run more smoothly." Measured first, because "slow" is not
 * a finding: every page on this site answers in 3-12ms except /analyzer at
 * ~400, and a CPU profile over five loads put 2.1 of 2.8 seconds inside
 * `projectStandings` — a 4,000-iteration Monte Carlo — and nowhere else.
 *
 * (The first probe I wrote for this counted calls to `simOdds` and found
 * ZERO. That was a broken probe, not a finding — /analyzer does not use
 * simOdds at all. Rule 3e: a null from a probe that has never returned a
 * positive is a bug report. The profile is what found the real one.)
 *
 * A cache on a simulation is the easy way to turn a slow page into a WRONG
 * one, so this pins the two things that make it safe, not the speed:
 *
 *   1. IT IS EXACT. `seed` is a fixed constant and `rng` is a seeded LCG, so
 *      identical inputs already produce byte-identical output — that is the
 *      existing design, so "the arrow reflects a real change, not noise".
 *      The memo must return what the loop would have built, to the decimal.
 *   2. NEW DATA IS A NEW KEY. The key fingerprints the harvest — the locked
 *      results and every team's strength — not just (season, week). A week
 *      being scored must MISS automatically, with nothing to invalidate.
 *
 * THE FIXTURE IS SYNTHETIC ON PURPOSE. A hand-built ten-team, fourteen-week
 * season is the only way the test can change ONE number and know that is the
 * only thing that changed. It is checked against the thing that matters —
 * that the simulation actually RUNS on it — before anything is concluded: my
 * first attempt used a season with no future weeks, so nothing was simulated,
 * every arm compared two identical degenerate tables, and a "different
 * iteration count gives a different answer" check failed for a reason that
 * had nothing to do with caching.
 */
const path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const ST = require(path.join(ROOT, 'src', 'routes', 'standings.js'));

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 300) : ''))); };

/* Ten teams, fourteen weeks, deterministic scores. `bumpWeek`/`bumpTeam`
 * change exactly one scored result, which is how a "new data misses" arm
 * proves it is about the DATA and not about an argument. */
function season(bumpWeek, bumpTeam, bumpBy) {
  const weeks = {};
  for (let w = 1; w <= 14; w++) {
    const entries = [];
    for (let r = 1; r <= 10; r++) {
      let pts = 90 + ((r * 7 + w * 13) % 40) + r;
      if (w === bumpWeek && r === bumpTeam) pts += bumpBy;
      entries.push({ matchup_id: Math.ceil(r / 2), roster_id: r, points: pts });
    }
    weeks[w] = entries;
  }
  return { year: 2025, season: '2025', weeks };
}
const run = (s, opts) => ST.projectStandings(s,
  Object.assign({ throughWeek: 5, sims: 4000, spots: 4 }, opts));

const timed = (fn) => {
  const t = process.hrtime.bigint();
  const out = fn();
  return { out, ms: Number(process.hrtime.bigint() - t) / 1e6 };
};

/* ── CONTROLS: THE SIMULATION ACTUALLY RUNS ON THIS FIXTURE ──────────────── */
const first = timed(() => run(season()));
const base = first.out;
ck('CONTROL — all ten teams come back', base.projections.length === 10,
  base.projections.length);
ck('CONTROL — the probabilities are VARIED, so the loop really ran and the '
  + 'comparisons below can tell two answers apart',
  new Set(base.projections.map(p => p.playoff_prob.toFixed(3))).size >= 8,
  base.projections.map(p => p.playoff_prob.toFixed(3)));
ck('CONTROL — a cold answer costs real time, so "the repeat was faster" below '
  + 'is measuring something', first.ms > 10, { cold_ms: Math.round(first.ms) });

/* ── KNOWN NEGATIVES: WHAT MUST *NOT* BE SERVED FROM THE MEMO ─────────────── */
const scored = run(season(3, 4, 25));          // one result changed, week 3
ck('KNOWN NEGATIVE: changing ONE scored result changes the answer — the key '
  + 'fingerprints the data, so a newly scored week cannot be served stale',
  JSON.stringify(scored.projections) !== JSON.stringify(base.projections),
  { before: base.projections[0].playoff_prob, after: scored.projections[0].playoff_prob });

const laterWeek = run(season(), { throughWeek: 9 });
ck('KNOWN NEGATIVE: a different throughWeek is a different key',
  JSON.stringify(laterWeek.projections) !== JSON.stringify(base.projections));

const moreSims = run(season(), { sims: 8000 });
ck('KNOWN NEGATIVE: a different iteration count is a different key',
  JSON.stringify(moreSims.projections) !== JSON.stringify(base.projections));

const otherCut = run(season(), { spots: 6 });
ck('KNOWN NEGATIVE: a different playoff cut is a different key',
  Object.keys(otherCut.projections[0].seed_dist).length === 6,
  Object.keys(otherCut.projections[0].seed_dist).length);

/* ── THE MEMO IS EXACT, AND IT IS A MEMO ─────────────────────────────────── */
const again = timed(() => run(season()));
ck('the same inputs give a BYTE-IDENTICAL answer — the memo returns what the '
  + 'loop would have built, not an approximation of it',
  JSON.stringify(again.out) === JSON.stringify(base),
  { first: base.projections[0], second: again.out.projections[0] });
ck('...and it did not re-simulate to do it',
  again.ms < first.ms / 5,
  { cold_ms: Math.round(first.ms), warm_ms: Math.round(again.ms * 100) / 100 });
console.log(`      cold ${first.ms.toFixed(1)}ms -> warm ${again.ms.toFixed(2)}ms`);

/* ── BOUNDED ─────────────────────────────────────────────────────────────── */
/* An unbounded Map on a long-lived server is a leak with a nice name. Push
 * more distinct keys through it than it holds; the oldest must be gone. */
for (let i = 1; i <= 30; i++) run(season(7, (i % 10) + 1, i), { sims: 1000 + i });
const evicted = timed(() => run(season()));
ck('the memo is BOUNDED — after 30 further keys the original has been evicted '
  + 'and is recomputed, so this is a cache and not a leak',
  evicted.ms > again.ms * 5,
  { recomputed_ms: Math.round(evicted.ms), warm_ms: Math.round(again.ms * 100) / 100 });
ck('...and the recomputed answer is still the same answer',
  JSON.stringify(evicted.out) === JSON.stringify(base));

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
