'use strict';
/* IS A DRAFT CLOSE ENOUGH THAT DRAFT-SEASON PINS ARE UNDER TEST? — the JS twin.
 *
 * `draft/tests/_draft_window.py` is the original and its header states the case
 * in full. This file exists because the SAME failure arrived on the JS side and
 * was being handled nowhere: five suites pin claims measured over the August
 * mock-draft market and over PRESEASON full-season projections, and graded
 * against a December board they fail while nothing is wrong.
 *
 * Measured 2026-12-24, with the board rebuilt that morning:
 *
 *   source_rerank_is_real   "Sleeper rates Brock Bowers above the blend" — the
 *                           example given to Cory in August. Today the blend has
 *                           him at rank 1 / vorp 56.0 and Sleeper at rank 10 /
 *                           53.43, so BOTH halves of the pin are inverted.
 *   ceiling_source_window   pins "the 289-player population this file was
 *                           written about"; today's survivors are 128 and all in
 *                           the undraftable tail.
 *   proj_source_authority   pins FantasyPros' coverage of the top 200, which is
 *                           a preseason provider property.
 *   floor_is_a_cohort...    pins the two players a looser factor falsely flagged
 *                           on the August board.
 *
 * None of those is a board defect. Preseason both providers publish FULL-SEASON
 * totals and agree on scale; in season they publish different things, so the
 * quantity the pin was written about no longer exists.
 *
 * ⚠️ WHAT THIS IS NOT. It is not a tolerance and nothing downstream lowers a
 * band. Every pinned constant stays exactly as it is. What the scope changes is
 * WHEN the pin is asked — "while the war room is open", the only time those
 * numbers price a decision. Register 538's ruling: "SCOPE when the 150 floor
 * applies; do not lower it."
 *
 * ⚠️ AND IT MUST AGREE WITH THE PYTHON ONE. Two copies of a scope is how a scope
 * becomes a bypass — the Python header's own words. The constants are read from
 * the same `league_config.json` and the agreement is asserted across the two
 * languages by `draft/tests/draft_window_agrees.test.js`, the same way the
 * keeper name normaliser is held to its Python original.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..', '..');

/* 60 days before a draft through 21 after. Identical to the Python constants;
 * the cross-language test fails if they ever diverge. */
const WINDOW_BEFORE_DAYS = 60;
const WINDOW_AFTER_DAYS = 21;

const DAY = 86400000;

function _utc(y, m, d) { return new Date(Date.UTC(y, m - 1, d)); }

/** (inside, why) from the league's own `draft.start_date`.
 *
 * ⚠️ THE CONFIGURED YEAR IS ROLLED TO THE NEAREST ANNIVERSARY ON PURPOSE.
 * league_config.json says 2026-08-22 and will keep saying it until somebody
 * updates it for 2027. Read literally the window would shut for good once the
 * year turned — a guard that silently stops guarding, in the exact week the war
 * room reopens.
 *
 * FAILS CLOSED: an unreadable or missing draft date ENFORCES, because not
 * knowing when the draft is must never switch a check off.
 */
function draftWindow(today) {
  const now = today
    ? (today instanceof Date ? today : _utc(...String(today).split('-').map(Number)))
    : (() => { const d = new Date(); return _utc(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()); })();

  let base;
  try {
    const cfg = JSON.parse(fs.readFileSync(
      path.join(ROOT, 'draft', 'config', 'league_config.json'), 'utf8'));
    const s = String((cfg.draft || {}).start_date || '');
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    if (!m) throw new Error('unparseable');
    base = { m: Number(m[2]), d: Number(m[3]) };
  } catch (e) {
    return [true, 'no readable draft.start_date — enforcing (fail closed)'];
  }

  const y0 = now.getUTCFullYear();
  const cands = [y0 - 1, y0, y0 + 1]
    .map(y => _utc(y, base.m, base.d))
    //: a Feb-29 draft, somehow — Date.UTC rolls it to Mar 1, so drop it
    .filter(c => c.getUTCMonth() + 1 === base.m && c.getUTCDate() === base.d);
  if (!cands.length) return [true, 'draft date has no usable anniversary — enforcing'];

  const nearest = cands.reduce((a, b) =>
    Math.abs(b - now) < Math.abs(a - now) ? b : a);
  const delta = Math.round((now - nearest) / DAY);
  const inside = delta >= -WINDOW_BEFORE_DAYS && delta <= WINDOW_AFTER_DAYS;
  const iso = x => x.toISOString().slice(0, 10);
  return [inside, `draft ${iso(nearest)}, today ${iso(now)}, `
    + `${delta >= 0 ? '+' : ''}${delta} days — ${inside ? 'inside' : 'outside'} `
    + `the -${WINDOW_BEFORE_DAYS}..+${WINDOW_AFTER_DAYS} window`];
}

/** Wrap a preseason pin: ASSERT inside the window, RECORD outside it.
 *
 * `ck` is the suite's own check function, so the pin reads identically and no
 * suite grows a second reporting path. Outside the window the measurement is
 * still PRINTED — a scoped pin that goes silent is a pin nobody can tell from
 * a deleted one.
 */
function pinPreseason(ck, name, ok, detail, today) {
  const [inside, why] = draftWindow(today);
  if (inside) return ck(name, ok, detail);
  console.log('RECORDED (outside the draft window) ' + name
    + '  — ' + why
    + (detail === undefined ? '' : '  — ' + JSON.stringify(detail).slice(0, 320))
    + (ok ? '  [holds]' : '  [DOES NOT hold on today\'s board]'));
  return true;
}

module.exports = { draftWindow, pinPreseason, WINDOW_BEFORE_DAYS, WINDOW_AFTER_DAYS };
