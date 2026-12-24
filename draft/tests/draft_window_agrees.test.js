'use strict';
/* THE TWO DRAFT-WINDOW IMPLEMENTATIONS MUST AGREE, DAY BY DAY.
 *
 * `_draft_window.py`'s header says it in its own words: "ONE DEFINITION, because
 * two copies of a scope is how a scope becomes a bypass." There are now two —
 * the Python original and the JS twin — because the same failure arrived on both
 * sides. That is only safe while they agree, so this file compares them over a
 * swept calendar rather than at one convenient date.
 *
 * This is the same discipline `keepers_name_drift.test.js` applies to the keeper
 * name normaliser: a JS port of a Python function is held to its original across
 * a range of inputs, in one process, so a drift is a failing test and not a
 * silent divergence.
 *
 * WHAT IT CHECKS
 *   · the two constants are identical (read from the source, not retyped);
 *   · `inside` agrees on every day of a two-year sweep — 730 dates, which spans
 *     two anniversaries and both boundaries;
 *   · the boundary days themselves, named explicitly, so an off-by-one at
 *     -60/-61 and +21/+22 is a failure and not a rounding coincidence;
 *   · both FAIL CLOSED on an unreadable date — the one behaviour that, if it
 *     diverged, would switch checks off rather than on.
 */
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..', '..');
const JS = require('./_draft_window.js');

let pass = 0, fail = 0;
function ck(name, ok, detail) {
  if (ok) { pass++; console.log('PASS  ' + name); } else {
    fail++;
    console.log('FAIL  ' + name
      + (detail === undefined ? '' : '  — ' + JSON.stringify(detail).slice(0, 320)));
  }
}

/* ── the constants, read from each source rather than retyped here ─────────*/
const pySrc = fs.readFileSync(path.join(__dirname, '_draft_window.py'), 'utf8');
const pyBefore = Number(/WINDOW_BEFORE_DAYS\s*=\s*(\d+)/.exec(pySrc)[1]);
const pyAfter = Number(/WINDOW_AFTER_DAYS\s*=\s*(\d+)/.exec(pySrc)[1]);
ck('the window constants are identical in both languages',
  pyBefore === JS.WINDOW_BEFORE_DAYS && pyAfter === JS.WINDOW_AFTER_DAYS,
  { py: [pyBefore, pyAfter], js: [JS.WINDOW_BEFORE_DAYS, JS.WINDOW_AFTER_DAYS] });

/* ── a two-year sweep, answered by Python in ONE subprocess ────────────────*/
function datesFrom(startISO, n) {
  const out = [];
  let t = Date.parse(startISO + 'T00:00:00Z');
  for (let i = 0; i < n; i++) { out.push(new Date(t).toISOString().slice(0, 10)); t += 86400000; }
  return out;
}
const DATES = datesFrom('2026-01-01', 730);

const py = (() => {
  const script = [
    'import json, sys, datetime as dt',
    'sys.path.insert(0, "draft/tests")',
    'from _draft_window import draft_window',
    'out = {}',
    'for s in json.load(sys.stdin):',
    '    y, m, d = (int(x) for x in s.split("-"))',
    '    out[s] = bool(draft_window(dt.date(y, m, d))[0])',
    'print(json.dumps(out))',
  ].join('\n');
  const r = execFileSync('python3', ['-c', script], {
    cwd: ROOT, input: JSON.stringify(DATES), encoding: 'utf8', maxBuffer: 1 << 24,
  });
  return JSON.parse(r);
})();

const mismatches = DATES.filter(d => py[d] !== JS.draftWindow(d)[0]);
ck('the two implementations agree on all 730 days of a two-year sweep',
  mismatches.length === 0,
  { n: mismatches.length, first: mismatches.slice(0, 8),
    sample: mismatches.slice(0, 3).map(d => ({ d, py: py[d], js: JS.draftWindow(d)[0] })) });

/* CONTROL (rule 3e): the sweep must contain BOTH answers, or "they agree" is a
 * statement about a constant function. */
const insideCount = DATES.filter(d => JS.draftWindow(d)[0]).length;
ck('CONTROL — the sweep spans both answers, so agreement is not agreement on a '
   + 'constant', insideCount > 0 && insideCount < DATES.length,
  { inside: insideCount, total: DATES.length });

/* ── the boundaries, named ─────────────────────────────────────────────────*/
const cfg = JSON.parse(fs.readFileSync(
  path.join(ROOT, 'draft', 'config', 'league_config.json'), 'utf8'));
const dm = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(cfg.draft.start_date));
const bm = dm[2], bd = dm[3];      //: [full, year, MONTH, DAY] — not [, m, d]
const anchor = Date.parse(`2026-${bm}-${bd}T00:00:00Z`);
const at = off => new Date(anchor + off * 86400000).toISOString().slice(0, 10);

[[-60, true], [-61, false], [0, true], [21, true], [22, false]].forEach(([off, want]) => {
  const got = JS.draftWindow(at(off))[0];
  ck(`boundary ${off >= 0 ? '+' : ''}${off} days from the draft is `
     + `${want ? 'INSIDE' : 'OUTSIDE'} (${at(off)})`,
    got === want && py[at(off)] === want,
    { js: got, py: py[at(off)], want });
});

/* ── fail closed, in both languages ────────────────────────────────────────*/
const failClosed = (() => {
  const script = [
    'import json, sys, datetime as dt, pathlib, tempfile, shutil',
    'sys.path.insert(0, "draft/tests")',
    'import _draft_window as W',
    'p = W.ROOT / "draft" / "config" / "league_config.json"',
    'orig = p.read_text()',
    'try:',
    '    p.write_text(json.dumps({"draft": {}}))',
    '    print(json.dumps(bool(W.draft_window(dt.date(2026, 12, 24))[0])))',
    'finally:',
    '    p.write_text(orig)',
  ].join('\n');
  return JSON.parse(execFileSync('python3', ['-c', script],
    { cwd: ROOT, encoding: 'utf8' }).trim());
})();

const cfgPath = path.join(ROOT, 'draft', 'config', 'league_config.json');
const saved = fs.readFileSync(cfgPath, 'utf8');
let jsFailClosed;
try {
  fs.writeFileSync(cfgPath, JSON.stringify({ draft: {} }));
  delete require.cache[require.resolve('./_draft_window.js')];
  jsFailClosed = require('./_draft_window.js').draftWindow('2026-12-24')[0];
} finally {
  fs.writeFileSync(cfgPath, saved);
  delete require.cache[require.resolve('./_draft_window.js')];
}
ck('both FAIL CLOSED on a missing draft.start_date — not knowing when the draft '
   + 'is must never switch a check off',
  failClosed === true && jsFailClosed === true, { py: failClosed, js: jsFailClosed });

ck('the config was restored byte-for-byte after the fail-closed probe',
  fs.readFileSync(cfgPath, 'utf8') === saved);

console.log('\n' + pass + ' passed, ' + fail + ' failed');
if (fail) process.exit(1);
