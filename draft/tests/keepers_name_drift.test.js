// TERRITORY: A
'use strict';
/* A SUFFIX MUST NOT BE ABLE TO LOSE A KEEPER (A, 2026-12-22).
 *
 * The 2026-12-05 board rebuild took Sleeper's current spelling and
 * `kept_players` went from `Kenneth Walker` to `Kenneth Walker III`.
 * `keepers_of.js` compared names with `===`, so a man sitting in the pool it
 * was searching read as MISSING, and because that function refuses rather than
 * returning a short list — correctly — SEVENTEEN JS suites went red on one
 * commit and stayed red. CI's last green run on main was 2026-09-09.
 *
 * This pins the fix in both directions, because only one of them is a fix:
 *   - a suffix drift still RESOLVES (and says it had to normalize to do it)
 *   - a keeper who is genuinely gone still THROWS
 *   - two men who collapse to the same key THROW rather than one being picked
 *   - the JS normalizer agrees with the Python one it was ported from, on
 *     every name, run as a real cross-language comparison and not by eye
 *
 * KNOWN-NEGATIVE FIRST (rule 3e/3f): two arms below assert a FAILURE, and they
 * run before the arms that assert success, so a lookup that had been loosened
 * into "find anything vaguely similar" fails this file immediately instead of
 * printing a page of green.
 */
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const KEEP = require(path.join(ROOT, 'draft', 'tools', 'keepers_of.js'));

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 300) : ''))); };
const threw = fn => { try { fn(); return null; } catch (e) { return e.message; } };

// ── KNOWN NEGATIVES, FIRST ───────────────────────────────────────────────────
const gone = threw(() => KEEP.keepersFrom(
  { players: [{ name: 'Some Other Guy' }], kept_players: [] }, ['Kenneth Walker']));
ck('KNOWN NEGATIVE: a keeper who is genuinely absent still THROWS',
  !!gone && /not found/.test(gone), gone);

const collide = threw(() => KEEP.keepersFrom(
  { players: [{ name: 'Josh Allen' }, { name: 'Josh Allen Jr.' }], kept_players: [] },
  ['Josh Allen Sr.']));
ck('KNOWN NEGATIVE: two men who fold to one key THROW rather than one being picked',
  !!collide && /MORE THAN ONE/.test(collide), collide);

const nearMiss = threw(() => KEEP.keepersFrom(
  { players: [{ name: 'Kenny Walker' }], kept_players: [] }, ['Kenneth Walker']));
ck('KNOWN NEGATIVE: a DIFFERENT name is not matched — no fuzzy distance, no prefix',
  !!nearMiss && /not found/.test(nearMiss), nearMiss);

// ── THE DRIFT ITSELF ─────────────────────────────────────────────────────────
const drifted = KEEP.keepersFrom(
  { players: [], kept_players: [{ name: 'Kenneth Walker III', pos: 'RB' }] },
  ['Kenneth Walker']);
ck('a generational suffix added upstream still resolves',
  drifted.length === 1 && drifted[0].name === 'Kenneth Walker III', drifted);
ck('...and it SAYS it had to normalize, so a silent rename is never silent',
  /normalized/.test(String(drifted[0] && drifted[0]._keeper_source)),
  drifted[0] && drifted[0]._keeper_source);

const dropped = KEEP.keepersFrom(
  { players: [], kept_players: [{ name: 'Marvin Harrison' }] }, ['Marvin Harrison Jr.']);
ck('the drift resolves in the other direction too (suffix REMOVED upstream)',
  dropped.length === 1, dropped);

const exact = KEEP.keepersFrom(
  { players: [], kept_players: [{ name: 'Derrick Henry' }] }, ['Derrick Henry']);
ck('an exact name is still taken exactly, and is NOT reported as normalized',
  exact.length === 1 && exact[0]._keeper_source === 'kept_players',
  exact[0] && exact[0]._keeper_source);

// ── THE REAL BOARD, which is what actually broke ─────────────────────────────
const BOARD = path.join(ROOT, 'public', 'draft_data.json');
if (fs.existsSync(BOARD)) {
  const data = JSON.parse(fs.readFileSync(BOARD, 'utf8'));
  const got = threw(() => KEEP.keepersFrom(data));
  ck('THE LIVE PUBLISHED BOARD resolves all three of Cory\'s keepers', got === null, got);
  const names = got === null ? KEEP.keepersFrom(data).map(p => p.name) : [];
  ck('...and it is Kenneth Walker III on that board, i.e. this is the real drift',
    names.some(n => /Kenneth Walker/.test(n)), names);
} else {
  ck('THE LIVE PUBLISHED BOARD is present to test against', false, BOARD);
}

// ── THE PORT IS A PORT, checked against the original ─────────────────────────
/* The JS normalizer was written from draft/backtest/sleeper_name_index.py. A
 * port that is only eyeballed is a second implementation with a rumour of
 * agreement, so both are run over the same list and compared. The list carries
 * every rule either one applies: suffixes of each kind, the apostrophe, the
 * hyphen, the period, an accent, punctuation, double spaces, and two strings
 * where a suffix is part of a real name and must NOT be stripped mid-word. */
const CASES = [
  'Kenneth Walker III', 'Kenneth Walker', "Ja'Marr Chase", 'Marvin Harrison Jr.',
  'Amon-Ra St. Brown', 'A.J. Brown', 'D.K. Metcalf', 'Michael Pittman Jr',
  'Odell Beckham Jr.', 'Robert Griffin III', 'Patrick Mahomes II', 'Jeff Wilson V',
  'José Ramírez', 'Deebo  Samuel', ' Travis Kelce ', 'Equanimeous St. Brown',
  'Ivan Pace Jr.', 'Vince Mayle', 'Vivian Vance', 'Irv Smith Jr.',
  'DeVonta Smith', 'Chig Okonkwo', '', 'Calvin Ridley Sr',
];
let agreed = 0, disagreed = [];
try {
  const py = path.join(ROOT, 'draft', 'backtest', 'sleeper_name_index.py');
  const out = execFileSync('python3', ['-I', '-c',
    'import sys, json, importlib.util\n'
    + 'spec = importlib.util.spec_from_file_location("sni", sys.argv[1])\n'
    + 'm = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n'
    + 'print(json.dumps([m.normalize_name(n) for n in json.loads(sys.argv[2])]))',
    py, JSON.stringify(CASES)], { encoding: 'utf8', cwd: ROOT });
  const fromPy = JSON.parse(out.trim().split('\n').pop());
  CASES.forEach((n, i) => {
    const mine = KEEP.normalizeName(n);
    if (mine === fromPy[i]) agreed++;
    else disagreed.push({ input: n, js: mine, py: fromPy[i] });
  });
  ck('the JS normalizer agrees with the Python one on every case, run side by side',
    disagreed.length === 0 && agreed === CASES.length, disagreed.slice(0, 6));
  // CONTROL for the comparison itself: if the harness could not actually run
  // the Python, `agreed` would be 0 and the arm above would still be able to
  // read as "0 disagreements". Pin the count.
  ck('CONTROL: the cross-language comparison really ran (every case compared)',
    agreed + disagreed.length === CASES.length && CASES.length > 20,
    { agreed, disagreed: disagreed.length, of: CASES.length });
} catch (e) {
  ck('the JS normalizer agrees with the Python one on every case, run side by side',
    false, String(e.message).slice(0, 200));
  ck('CONTROL: the cross-language comparison really ran (every case compared)', false, 'python3 not runnable');
}

// A suffix inside a word is not a suffix. `v` is in the strip list, so a name
// ending in a standalone `V` folds — but `Vance` and `Mayle` must survive
// whole, which is what the \b in the pattern is for.
ck('a suffix letter inside a name is left alone',
  KEEP.normalizeName('Vivian Vance') === 'vivian vance'
  && KEEP.normalizeName('Ivan Pace Jr.') === 'ivan pace',
  [KEEP.normalizeName('Vivian Vance'), KEEP.normalizeName('Ivan Pace Jr.')]);

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
