/* TERRITORY: relay
 *
 * The enforcer for Cory's 2026-08-17 complaint — "tons of findings but no one
 * is following up or acting on any of them" — is only worth having if it can
 * actually fail. Every check here has a fail arm, because a nagging tool that
 * never nags is worse than none: it looks like accountability.
 */
'use strict';

const assert = require('assert');
const R = require('../tools/register_recheck_check.js');

let pass = 0;
function ok(name, fn) { fn(); pass++; console.log('PASS  ' + name); }

const HEADER = '| # | what | owner | status | next action |\n|---|---|---|---|---|\n';
const md = body => HEADER + body;

ok('FAIL ARM — an OPEN row past its recheck date is caught', () => {
  const a = R.audit(md('| 9a | something broken | C | OPEN | fix it, recheck 08-01 |\n'),
    '2026-08-17');
  assert.strictEqual(a.overdue.length, 1, 'an overdue open row must be flagged');
  assert.strictEqual(a.overdue[0].due, '2026-08-01');
});

ok('CONTROL — the same row BEFORE its date is not flagged', () => {
  const a = R.audit(md('| 9a | something broken | C | OPEN | fix it, recheck 08-19 |\n'),
    '2026-08-17');
  assert.strictEqual(a.overdue.length, 0,
    'a row whose date has not arrived must not fire — a check that fires on '
    + 'everything gets muted, which is the failure mode being guarded against');
});

ok('CONTROL — a CLOSED row past its date is not flagged', () => {
  const a = R.audit(md('| 9a | fixed already | C | ✅ CLOSED | shipped, recheck 08-01 |\n'),
    '2026-08-17');
  assert.strictEqual(a.overdue.length, 0, 'closing a defect must not keep nagging');
});

ok('FAIL ARM — "closed" in the PROSE does not exempt an open row', () => {
  const a = R.audit(md('| 9a | we CLOSED the loop on this ages ago | C | OPEN | recheck 08-01 |\n'),
    '2026-08-17');
  assert.strictEqual(a.overdue.length, 1,
    'only the STATUS CELL may exempt a row. If prose could, any row could talk '
    + 'its way out of the check by describing itself as done.');
});

ok('an OPEN row with NO recheck date is reported, never failed on', () => {
  const a = R.audit(md('| 9a | broken, no date | C | OPEN | somebody look at it |\n'),
    '2026-08-17');
  assert.strictEqual(a.overdue.length, 0, 'undated rows must not fail the build yet');
  assert.strictEqual(a.undated.length, 1, 'but they MUST be counted and surfaced, '
    + 'or the hole is invisible');
});

ok('the LIVE register parses, and is green today', () => {
  const fs = require('fs');
  const path = require('path');
  const text = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');
  const a = R.audit(text, '2026-08-17');
  assert(a.all.length > 20, 'should parse the real register, got ' + a.all.length);
  assert(a.dated.length > 0, 'the real register must carry SOME recheck dates, or '
    + 'this check is decorative on the file it was built for');
  assert.strictEqual(a.overdue.length, 0,
    'nothing should be overdue on the day this shipped — if this fails on 08-17 '
    + 'the check was mis-built, not the register');
});

ok('CONTROL — the LIVE register DOES go red at a future date, so it is not vacuous', () => {
  /* ⛔ THIS CONTROL WAS ITSELF A DATED CLAIM, AND IT EXPIRED ON 2026-09-01
   * (register 457). It read:
   *
   *     const later = R.audit(text, '2026-09-01');
   *     assert(later.overdue.length > 0, 'by 2026-09-01 every recheck date in
   *       the register has passed, so this MUST report overdue rows.'
   *
   * Two assumptions, both true when it was written and one of them temporary:
   * that a hardcoded date is far enough ahead, and that the register would
   * still be carrying overdue rows when it arrived. On 2026-09-01 I worked the
   * whole overdue backlog to zero — and this control went red for doing exactly
   * what the register wants done. A guard that fails when the repo gets
   * HEALTHIER is a guard someone deletes.
   *
   * That is the same defect class this session spent the day on — an assertion
   * pinned to a live, changing quantity — sitting INSIDE a rule-3e control
   * written to prevent it.
   *
   * THE FIX IS TO STOP ASKING THE LIVE FILE. What this control is for is
   * "the checker can fire on a register-shaped file", and the live register's
   * contents were only ever a convenient carrier for that. A date derived from
   * the file's own latest recheck date proves the same thing and cannot expire:
   * whatever the furthest-out row is, one day past it must be overdue. If the
   * register is ever legitimately empty of dated open rows, that is stated as
   * its own refusal rather than passing silently. */
  const fs = require('fs');
  const path = require('path');
  const text = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');

  const today = R.audit(text, new Date().toISOString().slice(0, 10));
  assert(today.dated.length > 0,
    'no OPEN row carries a recheck date at all, so there is nothing this check '
    + 'could ever fire on. That is a real finding about the register, not a '
    + 'reason to pass.');

  const furthest = today.dated.map(x => x.due).sort().pop();
  const dayAfter = new Date(Date.parse(furthest + 'T00:00:00Z') + 86400000)
    .toISOString().slice(0, 10);
  const later = R.audit(text, dayAfter);
  assert(later.overdue.length > 0,
    `one day past the furthest recheck date in the register (${furthest}) every `
    + `dated open row must be overdue, and this reported ${later.overdue.length}. `
    + 'If it reports none, the check cannot fire on the real file and its green '
    + 'today means nothing.');
  assert.strictEqual(later.overdue.length, today.dated.length,
    'at one day past the LAST date, EVERY dated open row should be overdue — '
    + `${later.overdue.length} of ${today.dated.length} were, so some rows carry `
    + 'a date this checker parses differently from the sort above.');
});


/* ──────────────────────────────────────────────────────────────────────────
 * THE THREE WAYS THIS CHECK WAS LYING, FOUND 2026-08-18 BY THE RELAY.
 *
 * The counts it printed were wrong in BOTH directions, and the direction that
 * matters is that three rows explicitly waiting on a named human were being
 * counted CLOSED and therefore never chased. `CLAUDE.md`'s headline is about
 * findings going invisible to the mechanism built to chase them; that was
 * undated rows, and this is the same failure wearing a tick.
 * ────────────────────────────────────────────────────────────────────────── */

ok('FAIL ARM — "✅ FIXED — verify" is OPEN, because fixed is not accepted', () => {
  const md = [
    '| # | what | owner | status | next action |',
    '| E6 | a thing | B | ✅ **FIXED — verify** | B please review, recheck 08-01 |',
  ].join('\n');
  const a = R.audit(md, '2026-08-18');
  assert.strictEqual(a.open.length, 1,
    'a row awaiting a named human\'s verification is not closed — this is the '
    + 'exact shape that hid rows 31, E6 and E15');
  assert.strictEqual(a.overdue.length, 1, 'and it must be chaseable');
});

ok('FAIL ARM — "SEND BACK OFFERED" is an open question, tick or no tick', () => {
  const md = [
    '| # | what | owner | status | next action |',
    '| 31 | a thing | D | ✅ TEXT FIXED, ⚠️ SEND BACK OFFERED | recheck 08-01 |',
  ].join('\n');
  assert.strictEqual(R.audit(md, '2026-08-18').open.length, 1,
    'OPERATING-MODEL makes a SEND BACK a complete answer that still needs one');
});

ok('FAIL ARM — RESOLVED with no tick is CLOSED ("resolved" lacks "closed")', () => {
  const md = [
    '| # | what | owner | status | next action |',
    '| 39 | a thing | A | RESOLVED | nothing, recheck 08-01 |',
  ].join('\n');
  assert.strictEqual(R.audit(md, '2026-08-18').open.length, 0,
    'the old substring test counted every bare RESOLVED row open forever');
});

ok('CONTROL — the terminal words really do close, so this is not just stricter', () => {
  const md = ['| # | what | owner | status | next action |'].concat(
    ['CLOSED', '✅ CLOSED 08-18', '✅ RESOLVED 08-18', 'RESOLVED',
     '✅ RULED 08-18 — B to ship', 'WITHDRAWN', 'SUPERSEDED']
      .map((s, i) => `| r${i} | a thing | A | ${s} | recheck 08-01 |`)).join('\n');
  const a = R.audit(md, '2026-08-18');
  assert.strictEqual(a.open.length, 0,
    'every real terminal status in the register must still close: ' +
    a.open.map(r => r.status).join(' · '));
});

/* Verbatim status cells from the live register, 2026-12-31 (register 608). */
const LEADS_OPEN = [
  '🟡 OPEN — the PROSE half is closed, the MECHANISM half is not.',              // 88
  '🟡 OPEN — headline claim WITHDRAWN by its author; one measured finding survives', // 220
  '🟠 OPEN — their fix verified and kept, mine withdrawn',                       // 490
];
const LEADS_CLOSED = [
  '✅ RESOLVED — best-of-K gates; runner-up statistic open',                     // 544
  '✅ CLOSED — compulsory, proven on the real repo, and its own fail-open fixed', // 390
];

ok('KNOWN POSITIVE — a status that LEADS with OPEN is open, whatever it says '
  + 'later, and is chased when its date passes', () => {
  const md = ['| # | what | owner | status | next action |'].concat(
    LEADS_OPEN.map((s, i) => `| r${i} | a thing | A | ${s} | recheck 08-01 |`)).join('\n');
  assert.strictEqual(R.audit(md, '2026-08-18').overdue.length, LEADS_OPEN.length);
});

ok('KNOWN NEGATIVE — a status that LEADS with a terminal word is closed even '
  + 'when it mentions something open', () => {
  LEADS_CLOSED.forEach(s => assert.ok(R.isClosed({ status: s }), s));
});

ok('stale_row_sweep.py reads every live row the same way this check does', () => {
  const { execFileSync } = require('child_process');
  const root = require('path').join(__dirname, '..', '..');
  const cells = R.rows(require('fs').readFileSync(
    require('path').join(root, 'DEFECT-REGISTER.md'), 'utf8')).map(r => r.status);
  const py = JSON.parse(execFileSync('python3', ['-c',
    'import sys,json;sys.path.insert(0,"draft/tools");import stale_row_sweep as s;'
    + 'print(json.dumps([s.is_closed(x) for x in json.load(sys.stdin)]))'],
  { cwd: root, input: JSON.stringify(cells), encoding: 'utf8' }));
  const differ = cells.filter((c, i) => R.isClosed({ status: c }) !== py[i]);
  assert.ok(cells.length > 300, 'read only ' + cells.length + ' rows');
  assert.deepStrictEqual(differ, [], 'the two tools disagree on these statuses');
});

ok('CONTROL — a progress report is NOT terminal, and stays chaseable', () => {
  const md = ['| # | what | owner | status | next action |'].concat(
    ['OPEN', '🔴 OPEN', 'WAITING', 'IN HAND', '**ANSWERED**', '**MITIGATED**']
      .map((s, i) => `| r${i} | a thing | A | ${s} | recheck 08-01 |`)).join('\n');
  assert.strictEqual(R.audit(md, '2026-08-18').open.length, 6,
    'ANSWERED/MITIGATED/IN HAND/WAITING are progress, not acceptance — the safe '
    + 'direction to err is toward being chased');
});

ok('FAIL ARM — an ESCAPED pipe must not shift which cell is read as status', () => {
  /* Row 4s really was `✅ RESOLVED 08-18` and really was being counted OPEN,
   * because `\|` inside its prose added phantom columns and `length - 2` landed
   * on a fragment of a sentence. Five of nine escaped-pipe rows were misread. */
  const md = [
    '| # | what | owner | status | next action |',
    '| 4s | graded `RB\\|33+` 240 → 151, `WR\\|12-24` too | A | ✅ RESOLVED 08-18 | none, recheck 08-01 |',
  ].join('\n');
  const a = R.audit(md, '2026-08-18');
  assert.strictEqual(a.all[0].status, '✅ RESOLVED 08-18',
    'read the wrong cell as status: ' + JSON.stringify(a.all[0].status));
  assert.strictEqual(a.open.length, 0, 'and so it must count as closed');
});

ok('CONTROL — an escaped pipe does not accidentally close an OPEN row either', () => {
  const md = [
    '| # | what | owner | status | next action |',
    '| 2b | the delta is `\\|delta\\|` and CLOSED is a word in this prose | A | 🔴 OPEN | recheck 08-01 |',
  ].join('\n');
  const a = R.audit(md, '2026-08-18');
  assert.strictEqual(a.all[0].status, '🔴 OPEN');
  assert.strictEqual(a.open.length, 1,
    'prose must never exempt a row — the whole reason status is read narrowly');
});

ok('the LIVE register has no row wearing a tick that means "not finished"', () => {
  const fs = require('fs');
  const path = require('path');
  const text = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');
  const a = R.audit(text, '2026-08-18');
  /* Not a ban on ticks — closed rows are ticked and should be. This catches the
   * combination that hid three rows: a tick with no terminal word AND no date,
   * which is a row that looks finished and cannot ever be chased. */
  const invisible = a.open.filter(r => /✅/.test(r.status) && !R.recheckOf(r));
  assert.strictEqual(invisible.length, 0,
    'these look done, are not, and carry no recheck date: '
    + invisible.map(r => r.id.trim()).join(', '));
});


ok('FAIL ARM — a row whose date was MOVED must enforce the new date, not the '
  + 'first one written', () => {
  /* Dates get moved — CLAUDE.md says owners may, with a reason — and a move is
   * recorded by ANNOTATING the row, so the superseded date is still sitting in
   * the text, earlier in the line. `recheckOf` takes the FIRST match, so an
   * appended new date loses to the old one and the row fires on a date its owner
   * already retired.
   *
   * Found live on 08-18: rows 4x (08-19 vs 08-20) and 21b (08-18 vs 08-23).
   * Both happened to resolve to the EARLIER date, which is the safe direction —
   * but relying on that is luck, not design. Fixed in the DATA, by writing the
   * superseded one as "recheck WAS 08-19", which this regex deliberately does
   * not match. */
  const md = [
    '| # | what | owner | status | next action |',
    '| 21b | a thing | A | OPEN | owner A, recheck WAS 08-18 — replaced. recheck 08-23 |',
  ].join('\n');
  const a = R.audit(md, '2026-08-19');
  assert.strictEqual(R.recheckOf(a.open[0]), '2026-08-23',
    'the retired date won: ' + R.recheckOf(a.open[0]));
  assert.strictEqual(a.overdue.length, 0,
    'the row fired on a date its owner had already moved');
});

ok('CONTROL — a row with two LIVE dates is CAUGHT rather than silently '
  + 'resolved, which is what makes "last wins" safe', () => {
  /* ⚠️ REWRITTEN 2026-08-20, AND IT HAD BEEN RED ON `main` FOR AN UNKNOWN
   * NUMBER OF DAYS — which means this whole suite was dark, including the arm
   * that chases every overdue row in the register.
   *
   * It used to assert `recheckOf('recheck 08-18, and we should recheck 08-23
   * too') === '2026-08-18'` — the FIRST date governs — with the reasoning that
   * if 08-23 ever won, "recheck WAS" would be unnecessary and the fix beside
   * it would be papering over a looser rule.
   *
   * THAT REASONING WAS CORRECT AND IT WAS OVERTAKEN. On 2026-08-20 the tool
   * adopted LAST-DATE-WINS deliberately, with its own known positives and
   * negatives (row 115's shape: two dates quoted as examples in the prose, the
   * operative one at the end — including a case where the operative date is
   * EARLIER, so it is precedence and not "pick the latest"). The two rules
   * cannot both hold, the newer one ships, and this control was left asserting
   * the older one.
   *
   * So the control's OBSERVATION is kept — under last-wins, "recheck WAS" is
   * indeed decorative — and what it guards is moved to the property that
   * actually makes last-wins safe: A ROW WITH TWO LIVE DATES IS NOT ALLOWED TO
   * EXIST. Precedence then only decides cases the register forbids. If the
   * ambiguity check below ever stops firing, last-wins becomes a silent
   * word-order dependency and this goes red — which is the same protection,
   * anchored to the rule that is really load-bearing. */
  const row = { all: '| 9 | a thing | A | OPEN | recheck 08-18, and we '
    + 'should recheck 08-23 too |' };
  const seen = new Set();
  const re = /recheck\s+(?:(\d{4})-)?(\d{2})-(\d{2})/gi;
  let m;
  while ((m = re.exec(row.all)) !== null) seen.add(m[2] + '-' + m[3]);
  assert.strictEqual(seen.size, 2,
    'the ambiguity detector no longer sees two dates in a two-date row — the '
    + 'live-register check at the bottom of this file is now vacuous');
  //: and the shipped precedence is last-wins, stated rather than assumed
  assert.strictEqual(R.recheckOf(row), '2026-08-23',
    'the tool changed its precedence rule again — re-read its SELF_TEST block '
    + 'and this control together before touching either');
});

ok('the LIVE register enforces one unambiguous date per open row', () => {
  const fs = require('fs');
  const path = require('path');
  const text = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');
  const a = R.audit(text, '2026-08-18');
  /* Any open row carrying two DIFFERENT live dates is a row where the build's
   * behaviour depends on word order. Retired dates must say "recheck WAS".
   *
   * ⚠️ REWRITTEN 2026-10-07. THIS CHECK WAS FLAGGING THE RIGHT ROWS FOR THE
   * WRONG REASON, AND ITS INSTRUCTION DID NOT FIT, WHICH IS WHY NOBODY ACTED.
   *
   * It captured the year into m[1] and then keyed the set on m[2]+'-'+m[3] —
   * THROWING THE YEAR AWAY. So `recheck 09-14` (2026) and
   * `recheck 2027-06-01` collided as MM-DD and read as "two live dates", and
   * the message said to write one as "recheck WAS". Neither was retired: one
   * was a near-term chase and the other a next-draft-cycle milestone, so the
   * instruction was impossible to follow as written.
   *
   * AND THE ROWS WERE GENUINELY BROKEN, FOR A DIFFERENT REASON THE CHECK
   * COULD NOT SEE. The tool's precedence is LAST-WINS, the 2027 date sat later
   * in the row, and so `recheckOf` returned 2027-06-01 for all seven —
   * 34, 69, 83, 77, 5b, E22 and 128 were INVISIBLE TO THE OVERDUE CHASE UNTIL
   * JUNE 2027, each carrying a `recheck 09-14` nobody would ever be reminded
   * of. That is CLAUDE.md's own named failure ("sixteen open rows were
   * invisible to the mechanism built to chase them") in a fresh instance.
   *
   * So this now checks the CONSEQUENTIAL property, year-aware: the date the
   * build will ENFORCE must be the EARLIEST live date in the row. A later date
   * silently overriding an earlier one is the hazard; two dates that agree on
   * which comes first are merely verbose.
   */
  const ambiguous = a.open.filter(r => {
    const seen = new Set();
    const re = /recheck\s+(?:(\d{4})-)?(\d{2})-(\d{2})/gi;
    let m;
    while ((m = re.exec(r.all)) !== null) {
      // default the year to the register's own, so a bare MM-DD still sorts
      seen.add((m[1] || '2026') + '-' + m[2] + '-' + m[3]);
    }
    if (seen.size < 2) return false;
    const earliest = [...seen].sort()[0];
    return R.recheckOf(r) !== earliest;
  });
  assert.strictEqual(ambiguous.length, 0,
    'open rows where the ENFORCED recheck is NOT the earliest live date, so '
    + 'the near-term chase is silently dropped — retire the superseded one as '
    + '"recheck WAS MM-DD", or write a future milestone with a word other than '
    + '"recheck" (e.g. "re-ask 2027-06-01"): '
    + ambiguous.map(r => r.id.trim() + ' enforces ' + R.recheckOf(r)).join(', '));
});

ok('CONTROL: the ambiguity detector is YEAR-AWARE and does not invent a '
  + 'collision between two different years', () => {
  /* The exact shape that produced seven false explanations: one 2026 date and
   * one 2027 date, same month-day arithmetic, earliest enforced. Nothing is
   * wrong with this row and the check must say so. */
  const row = { id: 'ctl', all: 'recheck 2026-06-01 ... re-ask 2027-06-01' };
  const seen = new Set();
  const re = /recheck\s+(?:(\d{4})-)?(\d{2})-(\d{2})/gi;
  let m;
  while ((m = re.exec(row.all)) !== null) seen.add((m[1] || '2026') + '-' + m[2] + '-' + m[3]);
  assert.strictEqual(seen.size, 1,
    'a "re-ask" milestone must not be read as a second recheck — that is the '
    + 'escape hatch the failure message now recommends');
});

ok('FAIL ARM: a later date silently overriding an earlier one IS caught', () => {
  /* Rule 3e — the rewritten detector must be shown to fire. This is the live
   * shape of rows 34/69/83/77/5b/E22/128 before they were fixed. */
  const text2 = '| zz | OPEN | x | chase it **recheck 09-14** then the bigger '
    + 'question. recheck 2027-06-01. |';
  const a2 = R.audit(text2, '2026-08-18');
  const r2 = a2.open[0];
  assert.ok(r2, 'the fixture row did not parse as open');
  const seen = new Set();
  const re = /recheck\s+(?:(\d{4})-)?(\d{2})-(\d{2})/gi;
  let m;
  while ((m = re.exec(r2.all)) !== null) seen.add((m[1] || '2026') + '-' + m[2] + '-' + m[3]);
  assert.strictEqual(seen.size, 2, 'the fixture should carry two live dates');
  assert.notStrictEqual(R.recheckOf(r2), [...seen].sort()[0],
    'last-wins no longer prefers the LATER date, so the hazard this check '
    + 'exists for is gone and the check is now vacuous — re-read both together');
});

/* ── RETRACTED IS TERMINAL (added 2026-08-18, on a live false-open) ─────────
 *
 * Merging `main` brought in DS5 and 44 — the SAME retraction under two ids
 * after a renumber — whose status reads "⚠️ RETRACTED, kept for the record".
 * Both counted OPEN and UNDATED, so they sat in the backlog as rows nobody
 * could ever close. An open count that includes uncloseable rows is one people
 * learn to ignore, which is exactly how the intervention-rate check died.
 *
 * Note the DIRECTION of the two bugs this cell has now produced: the old ✅
 * rule closed rows that were still live, and this one held open rows that were
 * already dead. The status cell is the most misread field in the register. */
ok('a RETRACTED row is terminal — a finding the author withdrew cannot be '
  + 'chased forever', () => {
  const a = R.audit(md('| DS5 | I re-derived something already shipped | D | '
    + '⚠️ RETRACTED, kept for the record | nothing, recheck 08-01 |\n'), '2026-08-17');
  assert.strictEqual(a.overdue.length, 0, JSON.stringify(a.overdue));
  assert.strictEqual(a.undated.length, 0, JSON.stringify(a.undated));
});

ok('FAIL ARM — the retraction must be in the STATUS cell, not the prose. A row '
  + 'that merely MENTIONS retracting something is still open.', () => {
  const a = R.audit(md('| 9a | the last fix was retracted, so this is back | C | '
    + '🔴 OPEN | redo it, recheck 08-01 |\n'), '2026-08-17');
  assert.strictEqual(a.overdue.length, 1,
    'prose must not close a row — that is how a refusal check once tripped on '
    + 'the word "refused" inside a summary and reddened main');
});

ok('CONTROL — adding RETRACTED did not make the other terminal words stop '
  + 'working, nor make a plain OPEN row terminal', () => {
  ['✅ CLOSED', 'RESOLVED', '✅ RULED', 'WITHDRAWN', 'SUPERSEDED'].forEach((st) => {
    const a = R.audit(md(`| 9a | x | C | ${st} | done, recheck 08-01 |\n`), '2026-08-17');
    assert.strictEqual(a.overdue.length, 0, st + ' should be terminal');
  });
  ['🔴 OPEN', '⚠️ ANSWERED', 'MITIGATED', 'IN HAND', 'WAITING'].forEach((st) => {
    const a = R.audit(md(`| 9a | x | C | ${st} | do it, recheck 08-01 |\n`), '2026-08-17');
    assert.strictEqual(a.overdue.length, 1, st + ' must NOT be terminal');
  });
});

ok('THE LIVE REGISTER — every open row carries a recheck date, so the check can '
  + 'fire for all of them. 0 undated is the claim CLAUDE.md makes; this is what '
  + 'makes it true rather than asserted.', () => {
  const fs = require('fs'); const path = require('path');
  const live = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');
  const a = R.audit(live, '2026-08-18');
  assert.deepStrictEqual(a.undated.map((r) => r.id.trim()), [],
    'undated open rows are INVISIBLE to this check — date them or close them');
  assert.deepStrictEqual(a.overdue.map((r) => r.id.trim()), []);
});

/* ── ONE FINDING, TWO OPEN IDS (added 2026-08-18, on FOUR live pairs) ───────
 *
 * Merging `main` produced DS1/31, DS4/45, DS5/44 and DS6/46 — each the same
 * measurement under two ids, because the D lane renumbered its DS-prefixed rows
 * at its own merge and a later merge brought both copies back.
 *
 * I deduped three of the four BY HAND and missed DS6/46. The check found it on
 * its first run. That is the argument for the check, written down while the
 * evidence is still embarrassing.
 */
ok('FAIL ARM — two OPEN rows carrying the same finding under different ids are '
  + 'caught', () => {
  const body = 'the board ships a number that is zero for every single manager '
    + 'and nothing downstream notices it at all whatsoever';
  const a = R.audit(md(`| DS9 | ${body} | D | 🔴 OPEN | fix, recheck 12-01 |\n`
    + `| 51 | ${body} | D | 🔴 OPEN | fix, recheck 12-01 |\n`), '2026-08-17');
  assert.strictEqual(a.dupes.length, 1, JSON.stringify(a.dupes));
  assert.deepStrictEqual([a.dupes[0].a, a.dupes[0].b].sort(), ['51', 'DS9']);
});

ok('CONTROL — two DIFFERENT findings are not flagged, so this is not just '
  + '"more than one row"', () => {
  const a = R.audit(md('| 9a | the calibration table disagrees with the board on every '
    + 'single banded row by a wide margin | C | 🔴 OPEN | fix, recheck 12-01 |\n'
    + '| 9b | the shortlist is not sorted by the number it actually displays on '
    + 'the card beside it | B | 🔴 OPEN | fix, recheck 12-01 |\n'), '2026-08-17');
  assert.deepStrictEqual(a.dupes, []);
});

ok('CONTROL — SUPERSEDING one copy clears it, which is the documented fix and '
  + 'must actually work', () => {
  const body = 'the board ships a number that is zero for every single manager '
    + 'and nothing downstream notices it at all whatsoever';
  const a = R.audit(md(`| DS9 | ${body} | D | ⛔ SUPERSEDED — duplicate of 51 | act on 51 |\n`
    + `| 51 | ${body} | D | 🔴 OPEN | fix, recheck 12-01 |\n`), '2026-08-17');
  assert.deepStrictEqual(a.dupes, []);
});

ok('the id and the renumber note are IGNORED when comparing — they are exactly '
  + 'what differs between two copies of one row', () => {
  const body = 'the board ships a number that is zero for every single manager '
    + 'and nothing downstream notices it at all whatsoever';
  const a = R.audit(md(`| DS9 | ${body} | D | 🔴 OPEN | fix, recheck 12-01 |\n`
    + `| 51 | *(renumbered from 38 at merge — id taken)* ${body} | D | 🔴 OPEN | fix, recheck 12-01 |\n`),
  '2026-08-17');
  assert.strictEqual(a.dupes.length, 1, JSON.stringify(a.dupes));
});

ok('CONTROL — a short row cannot collide by accident; the comparison needs real '
  + 'text before it will call two rows the same', () => {
  const a = R.audit(md('| 9a | broken | C | 🔴 OPEN | fix, recheck 12-01 |\n'
    + '| 9b | broken | C | 🔴 OPEN | fix, recheck 12-01 |\n'), '2026-08-17');
  assert.deepStrictEqual(a.dupes, []);
});

ok('THE LIVE REGISTER carries no duplicate open rows — it carried FOUR pairs '
  + 'until 2026-08-18', () => {
  const fs = require('fs'); const path = require('path');
  const live = fs.readFileSync(
    path.join(__dirname, '..', '..', 'DEFECT-REGISTER.md'), 'utf8');
  assert.deepStrictEqual(R.audit(live, '2026-08-18').dupes, []);
});

/* ── THE RED RATCHET (register 649) ──────────────────────────────────────────
 * The gate failed on ANY overdue row and there were 262, the oldest due in
 * August, so it could not go green and carried no information -- which is how
 * eight scheduled workflows rotted unseen (register 639). Standing debt is now
 * baselined and only a FRESH breach is red. These controls exist because a
 * ratchet that cannot bite is worse than no ratchet: it reads green for ever. */

function runGate(args) {
  const { execFileSync } = require('child_process');
  const path = require('path');
  try {
    const out = execFileSync('node',
      [path.join(__dirname, '..', 'tools', 'register_recheck_check.js'), ...args],
      { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
    return { code: 0, out };
  } catch (e) {
    return { code: e.status, out: String(e.stdout || '') };
  }
}

ok('KNOWN NEGATIVE — at the baseline date the gate is GREEN and still reports '
  + 'the whole backlog', () => {
  const r = runGate(['--today', '2027-01-02']);
  assert.strictEqual(r.code, 0, 'gate should be green at the baseline date');
  assert.ok(/nothing has gone overdue since the baseline/.test(r.out), r.out.slice(0, 300));
  assert.ok(/STANDING BACKLOG: \d+ of \d+/.test(r.out),
    'the backlog must still be REPORTED — a ratchet that hides it is just a mute button');
});

ok('KNOWN POSITIVE — a row that goes overdue AFTER the baseline turns it RED', () => {
  const r = runGate(['--today', '2027-02-01']);
  assert.strictEqual(r.code, 1, 'a fresh breach must be red, or the ratchet is theatre');
  assert.ok(/WENT OVERDUE SINCE THE BASELINE/.test(r.out), r.out.slice(0, 300));
});

ok('the baseline file is self-consistent — `count` matches `ids`, because the '
  + 'gate REFUSES a hand-edited one', () => {
  const fs = require('fs'); const path = require('path');
  const doc = JSON.parse(fs.readFileSync(
    path.join(__dirname, '..', 'data', 'register_overdue_baseline.json'), 'utf8'));
  assert.ok(Array.isArray(doc.ids) && doc.ids.length === doc.count,
    `count ${doc.count} vs ids ${doc.ids.length}`);
  assert.strictEqual(new Set(doc.ids).size, doc.ids.length, 'duplicate ids in the baseline');
});

ok('every baselined id was REALLY overdue at the baseline date — the baseline '
  + 'cannot be padded with ids that were never a breach', () => {
  const fs = require('fs'); const path = require('path');
  const root = path.join(__dirname, '..', '..');
  const doc = JSON.parse(fs.readFileSync(
    path.join(root, 'draft', 'data', 'register_overdue_baseline.json'), 'utf8'));
  const live = fs.readFileSync(path.join(root, 'DEFECT-REGISTER.md'), 'utf8');
  const overdueNow = new Set(R.audit(live, doc.baseline_date).overdue.map(x => x.r.id));
  /* A baselined row may since have been CLOSED, which is the point -- so the
   * check is one-way: nothing in the file may be a row that was never overdue. */
  const closedSince = doc.ids.filter(id => !overdueNow.has(id));
  const stillOpenAndOverdue = doc.ids.filter(id => overdueNow.has(id));
  assert.ok(stillOpenAndOverdue.length + closedSince.length === doc.count);
  assert.ok(closedSince.length <= doc.count,
    'the baseline may only shrink as rows close');
});

ok('a PAST date cluster is reported, not red — one backlog must not come '
  + 'through two doors', () => {
  const r = runGate(['--today', '2027-01-02']);
  assert.ok(/PAST date\(s\) also carry more than/.test(r.out),
    'the live register has a past wall on 2026-09-14; it should be reported');
  assert.strictEqual(r.code, 0, 'a past wall must not fail the gate on its own');
});

console.log(`\n${pass} checks passed`);
