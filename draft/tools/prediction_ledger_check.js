/* TERRITORY: relay — a prediction nobody grades, and a grade that changes nothing.
 *
 * Cory, 2026-08-18: "Still don't think we are making predictions, grading and
 * closing the loop. No one is in charge of it.."
 *
 * He is right about the ownership. Preregistrations were being written and some
 * were being graded, but NOTHING connected the two or noticed when a grade never
 * arrived. `register_recheck_check.js` already proved the mechanism that works
 * here — a date, and a build that FAILS when the date passes — so this is that
 * same mechanism pointed at PREDICTION-LEDGER.md.
 *
 * IT FAILS ON TWO THINGS, AND THE SECOND IS THE ONE THAT MATTERS.
 *
 *   1. A row past its `grade by` date still marked OPEN. The prediction nobody
 *      came back for.
 *   2. A row marked GRADED whose `what changed` cell is EMPTY. Cory, 2026-08-17:
 *      "a grade that moved nothing." A measurement with no consequence is a note,
 *      not a closed loop. `NOTHING — <reason>` is a real consequence and passes;
 *      silence does not.
 *
 * WHAT IT DELIBERATELY DOES NOT DO: judge whether the prediction was good, or
 * whether the consequence was the right one. Both are human calls. It enforces
 * only that the loop CLOSED — measured, and something recorded as a result.
 *
 * Reading discipline, copied from register_recheck_check.js for the same reason:
 * status and consequence are read from FIXED CELLS, never from the prose. A row
 * cannot talk its way out by containing the word "graded" somewhere in its text.
 * That guard exists because a refusal check once tripped on the word "refused"
 * inside a summary and reddened main.
 *
 * Run: node draft/tools/prediction_ledger_check.js [--today YYYY-MM-DD]
 * Exit 1 = at least one prediction is overdue, or graded without a consequence.
 */
'use strict';

const fs = require('fs');
const path = require('path');

const LEDGER = path.join(__dirname, '..', '..', 'PREDICTION-LEDGER.md');
const YEAR = 2026;

/* The floor on the OPEN backlog. Not a target to game — a tripwire for the
 * program going quiet. Raise it if the lanes are keeping up. */
const MIN_OPEN = 6;

/* Days without a NEW prediction before the programme counts as stalled. */
const MAX_QUIET_DAYS = 14;

/* Columns: | # | prediction | made | owner | grade by | status | result | what changed | */
const COL = { id: 0, prediction: 1, made: 2, owner: 3, gradeBy: 4, status: 5, result: 6, changed: 7 };
const WIDTH = 8;

/* Split on UNESCAPED pipes only. The register checker learned this the hard
 * way: five of its nine `\|`-carrying rows had their status read from a
 * fragment of prose. Same parser, same discipline. */
function splitCells(t) {
  return t.slice(1, -1).split(/(?<!\\)\|/).map((c) => c.trim());
}

function rows(text) {
  const out = [];
  for (const line of text.split('\n')) {
    const t = line.trim();
    if (!t.startsWith('|') || !t.endsWith('|')) continue;
    const cells = splitCells(t);
    if (cells.length !== WIDTH) continue;              // not the ledger table
    if (/^-+:?$/.test(cells[0]) || cells[0] === '') continue;   // separator
    if (/^#$/.test(cells[0])) continue;                          // header
    out.push(cells);
  }
  return out;
}

/* ── A ROW THAT DOES NOT PARSE MUST NOT SILENTLY VANISH (added 2026-08-18) ──
 *
 * `rows()` skips any line that does not split into exactly WIDTH cells. Right
 * for headers and separators — WRONG as the only handling for a line that
 * carries a prediction id: one stray pipe in the prose and the row leaves the
 * ledger without a trace, and the zero-rows guard only fires when EVERYTHING
 * vanishes. Demonstrated live before fixing (rule 3e): a P-row containing
 * `(a \| b)` parsed to 0 rows and its overdue date was never chased. */
function lostRows(text) {
  const lost = [];
  for (const line of text.split('\n')) {
    const t = line.trim();
    if (!t.startsWith('|')) continue;
    const first = splitCells(t.endsWith('|') ? t : t + '|')[0] || '';
    if (!/^\**P\d+\**$/.test(first)) continue;         // not a prediction id
    if (!t.endsWith('|') || splitCells(t).length !== WIDTH) lost.push(first.replace(/\*/g, ''));
  }
  return lost;
}

/* An em-dash or a bare hyphen is how this file writes "nothing here yet". It must
 * NOT count as a consequence, or every row closes itself by being punctuated. */
function isEmptyCell(c) {
  return !c || /^[-—–\s]*$/.test(c);
}

/* ── THE STATUS IS THE FIRST WORD, EXACTLY (reviewer requirement, 08-18) ────
 *
 * The first cut of the vocabulary check was a SUBSTRING regex, so "ABANDONMENT"
 * and "GRADED-LATER" read as valid — the independent reviewer (gpt-5, run
 * 32179350309) caught it and named those exact costumes. Bare equality is
 * wrong in the other direction: live statuses legitimately read "✅ GRADED
 * 08-18" and "**GRADED — TRUE**". So: strip emphasis, take the FIRST token
 * containing letters, and require THAT token to equal one of the three words.
 * "GRADED — TRUE" passes (token "GRADED"); "GRADED-LATER" is one token and
 * fails; "REOPENED" fails; "ABANDONMENT" fails. */
const VOCAB = ['OPEN', 'GRADED', 'ABANDONED'];
function statusWord(cell) {
  const cleaned = String(cell || '').replace(/[*_~`]/g, ' ');
  for (const tok of cleaned.split(/\s+/)) {
    if (/[A-Za-z]/.test(tok)) return tok.toUpperCase();
  }
  return '';
}

/* ⚠️ `year` IS REQUIRED AND HAS NO DEFAULT — ON PURPOSE, AND IT STILL BIT ME.
 * `Date.UTC(undefined, ...)` is an Invalid Date, which is TRUTHY, so a caller
 * that forgets the argument gets a date-shaped object that fails every
 * comparison silently. Both blocks added on 08-18 (successor, cadence) called
 * `parseDate(cell)` with no year; the successor rule then exempted EVERY row and
 * reported a clean ledger. Rule 3e exactly — a null that meant "asked wrong".
 * Callers now go through `made()`/an explicit YEAR; this throws rather than
 * hand back a lie. */
/* ── A FULL YYYY-MM-DD CELL WAS READ AS MM-DD (found 2026-09-15, GO sweep) ──
 *
 * The bare `/(\d{2})-(\d{2})/` regex was written for cells like "08-23" but
 * most of the ledger's later rows write the grade-by cell as a full ISO date
 * ("2026-09-06"). Unanchored, the regex's first 2-digit-dash-2-digit match
 * inside "2026-09-06" is "26-09" (the tail of the year plus the month) — it
 * silently parsed as month 26, which `Date.UTC` normalizes forward by two
 * years. Every YYYY-MM-DD row in the ledger was therefore reading as due
 * around 2028, so the checker reported a clean "none overdue" while the
 * actual majority-format cells were never checked at all — exactly the
 * Rule 3e shape this project keeps finding elsewhere (a probe that returns
 * a confident, clean, wrong answer). No unit fixture used a YYYY-MM-DD cell,
 * so nothing caught it. Full-year cells are now matched first and used
 * directly; bare MM-DD cells fall through to the old path unchanged. */
function parseDate(cell, year) {
  if (!Number.isFinite(year)) {
    throw new TypeError('parseDate: year is required — see the note above this line');
  }
  const s = String(cell || '');
  const full = s.match(/(\d{4})-(\d{2})-(\d{2})/);
  if (full) {
    const d = new Date(Date.UTC(Number(full[1]), Number(full[2]) - 1, Number(full[3])));
    return Number.isFinite(d.getTime()) ? d : null;
  }
  const m = s.match(/(\d{2})-(\d{2})/);
  if (!m) return null;
  const d = new Date(Date.UTC(year, Number(m[1]) - 1, Number(m[2])));
  return Number.isFinite(d.getTime()) ? d : null;
}

/* ── MM-DD WRAPS AT NEW YEAR (added 2026-08-18) ─────────────────────────────
 *
 * YEAR is pinned 2026, so a January grade-by (P19 grades fortnightly into
 * January) parsed as ALREADY EIGHT MONTHS OVERDUE the day it was filed. Loud
 * rather than silent, but wrong — and a checker that cries wolf on the first
 * 2027 row gets its date "fixed" by deletion. A grade-by can never precede its
 * own `made` date, so a due date earlier than made rolls into the next year. */
function dueDate(gradeByCell, madeCell) {
  const due = parseDate(gradeByCell, YEAR);
  if (!due) return null;
  const made = parseDate(madeCell, YEAR);
  if (made && due < made) return new Date(Date.UTC(YEAR + 1, due.getUTCMonth(), due.getUTCDate()));
  return due;
}

function check(text, todayStr, opts) {
  /* `minOpen` is OPT-IN so unit fixtures (which are deliberately tiny) are not
   * judged by a floor meant for the real backlog. main() passes MIN_OPEN. */
  const minOpen = (opts && typeof opts.minOpen === 'number') ? opts.minOpen : 0;
  const today = new Date(todayStr + 'T00:00:00Z');
  const problems = [];
  const warnings = [];
  const seen = [];
  for (const cells of rows(text)) {
    const id = cells[COL.id];
    const status = statusWord(cells[COL.status]);
    const changed = cells[COL.changed];
    const owner = cells[COL.owner];
    const due = dueDate(cells[COL.gradeBy], cells[COL.made]);
    seen.push(id);

    if (isEmptyCell(owner)) {
      problems.push(`${id}: NO OWNER. A prediction nobody owns is a wish.`);
    }
    /* A status outside the vocabulary dodges EVERY rule here: a past-due row
     * marked "DEFERRED" produced zero problems (demonstrated before fixing).
     * That is the register's "✅ that did not mean closed" in a new costume —
     * a word nobody agreed on, treated as an exit from the loop. */
    if (!VOCAB.includes(status)) {
      problems.push(
        `${id}: UNKNOWN STATUS "${cells[COL.status]}". The vocabulary is OPEN, GRADED, ` +
        `ABANDONED — anything else is a row that no rule can chase.`);
    }
    if (!due) {
      problems.push(`${id}: NO GRADE-BY DATE. An ungraded date is an ungraded prediction.`);
    }
    if (status === 'OPEN' && due && due < today) {
      problems.push(
        `${id}: OVERDUE — grade by ${cells[COL.gradeBy]}, still OPEN. Owner ${owner}. ` +
        `Grade it, or move the date WITH A REASON.`);
    }
    if (status === 'GRADED' && isEmptyCell(changed)) {
      problems.push(
        `${id}: GRADED BUT NOTHING CHANGED. Cory: "a grade that moved nothing." ` +
        `Write the consequence — "NOTHING — <reason>" is a real answer, blank is not.`);
    }
    if (status === 'ABANDONED' && isEmptyCell(changed)) {
      problems.push(`${id}: ABANDONED with no reason recorded.`);
    }
    /* ── THE THREE-PART STANDARD (Cory, 08-20, verbatim in ADAPTATION-POLICY):
     * "predicting the right things to learn, grading it the right way to
     * actually capture skill not luck, and using that info to either explore
     * new ideas or if we found an edge, implement it." Enforced MECHANICALLY
     * from P283: a new row's claim must carry all three labeled parts (the
     * P282 exemplar shows the form). Prose standards decay; gates do not —
     * this project's own history, five times over. */
    const idNum = parseInt(String(id).replace(/\D/g, ''), 10);
    if (status === 'OPEN' || (idNum >= 283 && status === 'GRADED')) {
      const claim = String(cells[COL.prediction] || '');
      const missing = ['LEARNING TARGET', 'SKILL DESIGN', 'CONSEQUENCE ROUTE']
        .filter(part => !claim.toUpperCase().includes(part));
      if (missing.length) {
        const msg =
          `${id}: MISSING ${missing.join(' + ')}. The three-part standard ` +
          `(ADAPTATION-POLICY, Cory 08-20) — copy P282's form: what the grade ` +
          `DECIDES, what separates skill from luck, where TRUE/FALSE route.`;
        /* New rows (P283+) fail immediately. The 88-row back-catalog gets a
         * GRACE window: warnings until 2026-09-10, fatal after — Cory's
         * back-audit order ("current processes ... need to be changed so
         * they do"), made mechanical without redlining every lane at once.
         * Owners upgrade their own rows; the relay's Wednesday sweep tracks
         * the burn-down. */
        if (idNum >= 283 || today >= new Date('2026-09-10T00:00:00Z')) {
          problems.push(msg);
        } else {
          warnings.push(msg);
        }
      }
    }
    /* ── AND WHERE THE EVIDENCE LIVES. See EVIDENCE_RE's note: 59 of 96 overdue
     * rows named no artifact, which is why the backlog was a wall. */
    if (status === 'OPEN' || status === 'GRADED') {
      const claim = String(cells[COL.prediction] || '');
      const changedCell = String(changed || '');
      if (!EVIDENCE_RE.test(claim) && !EVIDENCE_RE.test(changedCell)) {
        const msg =
          `${id}: NAMES NO ARTIFACT. Cite in backticks the store, script, ` +
          `workflow or prereg that settles this — \`draft/data/x.json\`, ` +
          `\`draft/backtest/y.py\`. A row whose date arrives without saying ` +
          `where to look gets graded from memory or not at all ` +
          `(draft/tools/ledger_triage.py sorts the backlog by exactly this).`;
        if (idNum >= EVIDENCE_FROM) problems.push(msg); else warnings.push(msg);
      }
    }
    /* ── THE CROSS-PROPAGATION RULE (Cory, 08-21: "Make it a rule!") ──────
     * A graded finding propagates as a HYPOTHESIS (a new prereg'd row), never
     * as a direct edit; implementation waits for a SECOND grade on different
     * data. Mechanically: from P298 (post the 08-21 renumber), a changed-cell
     * that claims an implementation must name its second grade, declare it
     * pending, or carry a labeled exemption. One explicit marker beats a
     * silent direct-edit — which is the contamination Cory asked about. */
    if (idNum >= 298 && /\bIMPLEMENT/i.test(String(changed || ''))) {
      const c = String(changed);
      if (!/second-grade:\s*P\d+/i.test(c) && !/pending-second-grade/i.test(c) &&
          !/\bexempt:/i.test(c)) {
        problems.push(
          `${id}: IMPLEMENTATION CLAIMED WITHOUT ITS SECOND GRADE. The ` +
          `cross-propagation rule (ADAPTATION-POLICY, Cory 08-21): a pattern ` +
          `ships only after winning twice on different data. Mark ` +
          `"second-grade:P<n>", "pending-second-grade", or "exempt: <reason>".`);
      }
    }
  
    /* ── THE FALSE-SUCCESSOR RULE (Cory, 08-31: false predictions "are not
     * good if we arent still learning from them, trying new versions of
     * things that might have promise, but also not chasing things that
     * obviously arent going to give edge"). A FALSE grade must do one of two
     * things, EXPLICITLY: spawn the next version of the idea, or retire the
     * line with the reason no more versions are worth buying. Silence — a
     * dead idea with neither a successor nor a tombstone — is the un-learning
     * Cory named. Enforced from P348 (grades before this rule keep their
     * form; the stale-row sweep chases those the slow way). */
    if (idNum >= 348 && statusWord(cells[COL.status]) === 'GRADED' &&
        /\bFALSE\b/.test(String(cells[COL.result] || '') + ' ' +
                          String(cells[COL.status] || ''))) {
      const c = String(changed || '');
      if (!/successor:\s*P\d+/i.test(c) && !/line retired:/i.test(c)) {
        problems.push(
          `${id}: GRADED FALSE WITH NEITHER A SUCCESSOR NOR A TOMBSTONE. ` +
          `Cory 08-31: a false prediction we do not learn from is not good. ` +
          `Write "SUCCESSOR: P<n>" (the next version, preregistered) or ` +
          `"LINE RETIRED: <why no further version is worth buying>".`);
      }
    }
  }
  /* CORY, 2026-08-18: "we need to be adding things and trying things and adapting
   * until we find the right blend ... no stone unturned."
   *
   * A ledger can be satisfied by grading everything and then filing nothing new,
   * which looks like discipline and IS the program quietly ending. So an EMPTY
   * BACKLOG is itself a failure: below this many OPEN predictions, we have stopped
   * looking, and the build says so. */
  if (minOpen > 0) {
    const open = rows(text).filter((c) => statusWord(c[COL.status]) === 'OPEN');
    if (open.length < minOpen) {
      problems.push(
        `ONLY ${open.length} OPEN PREDICTIONS (minimum ${minOpen}). An empty backlog is ` +
        `not success — it is the program stopping. File new hypotheses.`);
    }
  }

  /* ── THE SUCCESSOR RULE — THIS IS WHAT MAKES THE LOOP SELF-FEEDING ────────
   *
   * Cory, 2026-08-18: "structured, organized, self-feeding ... I don't have to
   * ask for more predictions, projections, improvements."
   *
   * THE GAP THIS CLOSES, MEASURED THE SAME DAY. The ledger held 76 predictions
   * of which 71 were filed on ONE day. Every rule above was green throughout,
   * because every rule above is about predictions that ALREADY EXIST — overdue
   * ones, ungraded ones, a floor on the backlog. **Nothing required a grade to
   * produce anything.** Grade thirty, file zero, stay above the floor: green.
   * That is a program ending politely, and the build would have applauded.
   *
   * SO: A GRADE MUST NAME WHAT COMES NEXT. Grading is the moment we know the
   * most we will ever know about a line of enquiry — it is the cheapest possible
   * moment to ask the next question, and the only one at which the answer is
   * fresh. Two forms count, in the `what changed` cell:
   *
   *   "-> P77"    this grade spawned that prediction (the line continues)
   *   "RETIRES"   this line is closed on purpose, and the cell says why
   *
   * A grade that does neither is a dead end nobody declared. It is not that the
   * work was wrong — it is that nothing was asked next, and no mechanism noticed.
   *
   * ⚠️ DELIBERATELY NOT RETROACTIVE. Rows graded before this rule existed are
   * exempt by date: punishing past work for a rule invented today teaches people
   * to argue with the checker instead of using it. From SUCCESSOR_FROM onward,
   * every grade carries one. */
  const SUCCESSOR_FROM = Date.parse('2026-08-19');
  for (const c of rows(text)) {
    const id = c[COL.id];
    if (statusWord(c[COL.status]) !== 'GRADED') continue;
    /* ⚠️ `parseDate` returns a DATE, and an unparseable cell returns an INVALID
     * DATE — which is truthy. The first version of this guard read
     * `if (!made || made < SUCCESSOR_FROM) continue` with a STRING bound, so a
     * Date-vs-string comparison was always false and an Invalid Date sailed past
     * the null check. Result: it flagged all 40 pre-existing grades — exactly the
     * retroactive punishment the comment above promises not to inflict. Caught by
     * running it, one minute after writing it. */
    const made = parseDate(c[COL.made], YEAR);
    const ms = made ? made.getTime() : NaN;
    /* An UNDATED grade is NOT exempt. Exempting it would make "delete the date"
     * the cheapest way out of the rule, which is the one escape hatch a
     * self-feeding loop must not have. */
    if (Number.isFinite(ms) && ms < SUCCESSOR_FROM) continue;    // pre-rule, exempt
    const changed = c[COL.changed];
    /* ⚠️ THE EMPHASIS MARKERS SIT BETWEEN THE ARROW AND THE NUMBER, AND THIS
     * REGEX COULD NOT SEE PAST THEM. Hit 08-19: five graded rows written
     * "-> **P171**" were every one reported as having no successor. This is the
     * SECOND guard in this repo defeated by markdown bold — the first made
     * sixteen register rows invisible on 08-18. That one failed SILENTLY and
     * this one fails LOUDLY, which is the only reason it cost minutes instead
     * of weeks. Both are fixed and both now carry a self-test. */
    const hasSuccessor = SUCCESSOR_RE.test(changed);
    const retires = RETIRES_RE.test(changed);
    if (!hasSuccessor && !retires) {
      problems.push(
        `${id}: GRADED WITH NO SUCCESSOR. A grade is the cheapest moment to ask ` +
        `the next question. Name the prediction it spawned ("-> P77") or RETIRE ` +
        `the line and say why. A dead end nobody declared is how the programme ends.`);
    }
  }

  /* ── CADENCE — A LEDGER THAT STOPPED GROWING HAS STOPPED WORKING ───────────
   *
   * 71 of 76 predictions were filed on a single day and every check passed. A
   * burst is not a programme. If nothing new has been filed in this many days,
   * the loop is not feeding itself whatever the backlog count says.
   *
   * Opt-in like `minOpen`, so unit fixtures are not judged by it. */
  if (opts && typeof opts.maxQuietDays === 'number' && opts.today) {
    /* `.sort()` with no comparator sorts by STRING — on Dates that is
     * "Fri Aug 21..." vs "Mon Aug 17...", i.e. alphabetical by weekday name.
     * The newest row would have been whatever day-name sorts last. */
    const made = rows(text)
      .map((c) => parseDate(c[COL.made], YEAR))
      .filter((d) => d !== null)
      .sort((a, b) => a.getTime() - b.getTime());
    const newest = made[made.length - 1];
    if (newest) {
      const days = Math.round(
        (Date.parse(opts.today) - newest.getTime()) / 86400000);
      if (days > opts.maxQuietDays) {
        problems.push(
          `NO NEW PREDICTION IN ${days} DAYS (limit ${opts.maxQuietDays}). The ` +
          `backlog may be full and the programme still stalled — nothing has been ` +
          `ASKED since ${newest}. File a hypothesis or say why the search is over.`);
      }
    }
  }

  /* ── TWO ROWS, ONE ID (added 2026-08-18, on a live collision) ──────────────
   *
   * `seen` was an ARRAY and nothing ever looked at it twice, so the ledger could
   * carry the same id on two different predictions and this checker would print
   * "67 predictions, none overdue" — a check that cannot fail, reported as a check
   * that passed, which is this session's recurring defect in its purest form.
   *
   * IT HAD ALREADY HAPPENED. A filed the three V7-candidate preregs as P62/P63/P64
   * at 04:43:53 (a195f440e); the relay filed three unrelated predictions under the
   * SAME three ids at 04:52, 05:34 and 05:38. Nine minutes apart, two authors, no
   * shared allocator — which is the whole mechanism, and no amount of care fixes
   * it because neither author could see the other's uncommitted work.
   *
   * WHY THIS IS WORSE THAN A COSMETIC CLASH: every other rule in this file is
   * keyed by id. "Grade P63" addresses two rows with different owners, different
   * grade-by dates (08-18 vs 09-05) and opposite statuses. One of them was already
   * GRADED FALSE while the other sits OPEN, so the ledger simultaneously said the
   * loop was closed and that it was not. Resolved by FIRST ALLOCATION WINS — A
   * kept P62-64, the relay's three graded rows became P65-67 (nothing referenced
   * them outside this file; checked before renumbering).
   *
   * A hard failure, not a ratchet: unlike the ROUTES backlog there is no legacy
   * pile to work off, and the fix is always a rename that costs nothing. */
  const dupes = [...new Set(seen.filter((id, i) => seen.indexOf(id) !== i))];
  for (const id of dupes) {
    problems.push(
      `${id}: TWO ROWS SHARE THIS ID. Every rule here is keyed by id, so "grade ${id}" ` +
      `is ambiguous and one row can be GRADED while the other is OPEN. ` +
      `First allocation wins — renumber the LATER row to the next free id.`);
  }

  for (const id of lostRows(text)) {
    problems.push(
      `${id}: LOOKS LIKE A PREDICTION ROW BUT DID NOT PARSE into ${WIDTH} cells — ` +
      `a stray unescaped pipe in the prose, or a missing trailing pipe. Escape prose ` +
      `pipes as \\| or the row silently leaves the ledger and is never chased.`);
  }

  if (!seen.length) {
    problems.push('NO PREDICTION ROWS PARSED — the ledger table shape changed, and a ' +
                  'check that silently matches nothing is worse than no check.');
  }
  return { problems, warnings, count: seen.length };
}

/* ── WHERE THE EVIDENCE LIVES (A, 2026-12-24) ─────────────────────────────
 * THE FOURTH PART OF THE STANDARD, and it comes from a measurement rather
 * than a preference. On 2026-12-24 this check was red with 96 overdue rows and
 * `draft/tools/ledger_triage.py` sorted them: 33 could be graded that day
 * because every artifact they name is on disk, 4 were blocked on a build that
 * never happened — and **59 NAMED NO FILE AT ALL**. A row whose grade-by date
 * arrives and whose text does not say where to look gets graded from memory or
 * not at all, and this programme has measured what grading from memory costs
 * (register 5h, five times; the five confident wrong probes of 08-18).
 *
 * So a new row must cite at least one repo artifact in backticks — the store,
 * the script, the workflow or the prereg that settles it. It is one token per
 * row and it is the difference between a backlog and an agenda.
 *
 * FORWARD-ONLY from P384. The 59-row back-catalog warns rather than fails:
 * redlining every lane's history at once is how the three-part standard nearly
 * died, and the GO sweep now burns it down by naming the workable rows daily. */
const EVIDENCE_RE = /`[A-Za-z0-9_./-]+\.(?:py|js|json|jsonl|md|yml|yaml|sh)`/;
const EVIDENCE_FROM = 384;

const EVIDENCE_SELF_TEST = [
  ['graded off `draft/data/grades_2026.json`', true],
  ['the arm is `draft/backtest/usage_trend_arm.py`', true],
  ['`weekly-props-fetch.yml` fires on Thursday', true],
  ['see `PROJECTION-PROGRAM-2027.md`', true],
  ['`draft/tools/go_status.py` and nothing else', true],
  ['a claim with no artifact named anywhere', false],
  ['mentions draft/data/grades_2026.json without backticks', false],
  ['`a backticked phrase that is not a file`', false],
  ['`engine.js:826`', false],
];

function evidenceSelfTest() {
  const bad = [];
  for (const [text, want] of EVIDENCE_SELF_TEST) {
    const got = EVIDENCE_RE.test(text);
    if (got !== want) bad.push(`  "${text}" -> ${got} (expected ${want})`);
  }
  if (bad.length) {
    console.error('\u26d4 evidence PARSER SELF-TEST FAILED \u2014 refusing to audit:');
    bad.forEach(b => console.error(b));
    process.exit(1);
  }
}

const SUCCESSOR_RE = /(?:->|\u2192)\s*[*_~`]*\s*P\d+/;
const RETIRES_RE = /\bRETIRES?\b|\bRETIRED\b/i;

/* ── KNOWN POSITIVE, RULE 3e ──────────────────────────────────
 * A guard that stops recognising a valid successor turns the build red on
 * CORRECT rows until someone reformats them by trial and error, which trains
 * people to reformat rather than to answer the question the guard is asking. */
const SUCCESSOR_SELF_TEST = [
  ['spawned -> P77', true],
  ['spawned -> **P77**', true],
  ['spawned **-> P77**', true],
  ['spawned \u2192 **P77**', true],
  ['spawned -> `P77`', true],
  ['RETIRES: nothing left to ask', true],
  ['this went nowhere and nobody said so', false],
  ['P77 was mentioned but nothing points at it', false],
];

function successorSelfTest() {
  const bad = [];
  for (const [text, want] of SUCCESSOR_SELF_TEST) {
    const got = SUCCESSOR_RE.test(text) || RETIRES_RE.test(text);
    if (got !== want) bad.push(`  "${text}" -> ${got} (expected ${want})`);
  }
  if (bad.length) {
    console.error('\u26d4 successor PARSER SELF-TEST FAILED \u2014 refusing to audit:');
    bad.forEach(b => console.error(b));
    process.exit(1);
  }
}

/* The predictions already past their grade-by date on the baseline date.
 * Standing debt: reported every run, never red. Register 649. */
const LEDGER_BASELINE_FILE = path.join(__dirname, '..', 'data',
  'prediction_overdue_baseline.json');
const [LEDGER_BASELINE, LEDGER_BASELINE_COUNT, LEDGER_BASELINE_DATE] = (() => {
  let doc;
  try {
    doc = JSON.parse(fs.readFileSync(LEDGER_BASELINE_FILE, 'utf8'));
  } catch (e) {
    /* ⚠️ REFUSE rather than default to empty, which would make all 97 standing
     * rows read as fresh breaches and bury the one that is real -- and must
     * never be able to turn the gate green either. */
    console.error('PREDICTION LEDGER: cannot read prediction_overdue_baseline.json ('
      + e.message + '). REFUSING rather than judging every standing row as fresh.');
    process.exit(2);
  }
  if (!Array.isArray(doc.ids) || doc.ids.length !== doc.count) {
    console.error('PREDICTION LEDGER: the overdue baseline\'s `count` does not match its '
      + '`ids` length — it has been hand-edited. REFUSING.');
    process.exit(2);
  }
  return [new Set(doc.ids), doc.count, doc.baseline_date];
})();

function main() {
  successorSelfTest();   // rule 3e — before it can report a null
  evidenceSelfTest();    // same, for the evidence-citation parser
  const argv = process.argv.slice(2);
  const i = argv.indexOf('--today');
  const today = i >= 0 && argv[i + 1]
    ? argv[i + 1]
    : new Date().toISOString().slice(0, 10);

  /* MAX_QUIET_DAYS: a ledger that stopped growing has stopped working, however
   * full its backlog. 14 days spans the fortnightly grade cadence the program
   * commits to (P19, first grade 09-15) with a week of slack — tight enough to
   * catch a stall, loose enough that a normal quiet week is not an alarm. */
  const { problems, warnings, count } = check(fs.readFileSync(LEDGER, 'utf8'), today,
                                    { minOpen: MIN_OPEN, maxQuietDays: MAX_QUIET_DAYS,
                                      today: today });
  if (warnings && warnings.length) {
    /* ⚠️ ONE BUCKET, TWO FAULTS — and a single hardcoded headline over both is
     * register 319 ("a notification that cannot distinguish two faults trains
     * its reader to stop opening it"). When the evidence-citation warning was
     * added on 2026-12-24 this line immediately read "160 rows missing
     * three-part-standard parts", which was false for most of them. Count by
     * kind. */
    const byKind = {
      'missing a three-part-standard part (P282 is the form)':
        warnings.filter(w => /MISSING .*(LEARNING TARGET|SKILL DESIGN|CONSEQUENCE ROUTE)/.test(w)).length,
      'naming no artifact (where does the grader look?)':
        warnings.filter(w => /NAMES NO ARTIFACT/.test(w)).length,
    };
    const other = warnings.length - Object.values(byKind).reduce((a, b) => a + b, 0);
    if (other) byKind['other'] = other;
    console.log(`⚠️  ${warnings.length} warning(s) on OPEN back-catalog rows ` +
                `(grandfathered — fatal only for new rows):`);
    for (const [kind, n] of Object.entries(byKind)) {
      if (n) console.log(`      ${String(n).padStart(4)} ${kind}`);
    }
  }
  /* ── THE RED RATCHET (register 649) ──────────────────────────────────────
   * 97 rows were past their grade-by date, the oldest by four months, so this
   * gate could not go green and `ci.yml` on main had been red for 114 days --
   * and a gate that is always red is read by nobody, which is how eight
   * scheduled workflows rotted in plain sight (register 639).
   *
   * An OVERDUE row that was already overdue at the baseline is standing debt:
   * listed every run, never red. One that goes overdue AFTER it is a fresh
   * breach and is red. EVERY OTHER PROBLEM KIND STAYS RED REGARDLESS -- a
   * GRADED row whose "what changed" cell is empty, a malformed row, a missing
   * learning target. Measured when this shipped: all 97 problems were OVERDUE
   * and none were of another kind, so nothing else is being quietened. */
  const freshProblems = problems.filter(x => {
    const m = /^(P\d+): OVERDUE/.exec(x);
    return !(m && LEDGER_BASELINE.has(m[1]));
  });
  const standingProblems = problems.length - freshProblems.length;
  if (standingProblems) {
    console.log(`🟡 STANDING BACKLOG: ${standingProblems} of ${LEDGER_BASELINE_COUNT} `
      + `baselined predictions are still past their grade-by date `
      + `(baseline ${LEDGER_BASELINE_DATE}).`);
    console.log('   Reported, not red. This number may only go DOWN. Grade one, or move '
      + 'its\n   date WITH A REASON — both close the loop; silence does not.\n');
  }
  if (freshProblems.length) {
    console.error(`PREDICTION LEDGER — ${freshProblems.length} problem(s) as of ${today} `
      + 'that are NOT standing debt:\n');
    for (const p of freshProblems) console.error('  ✗ ' + p);
    console.error('\nA prediction that is never graded, or a grade that changes nothing,');
    console.error('is the loop Cory says nobody is in charge of. This check is in charge.');
    console.error('\n  Do NOT add an id to prediction_overdue_baseline.json to silence '
      + 'one of these:\n  that file is for debt that predates the ratchet.');
    return 1;
  }
  console.log(`PREDICTION LEDGER OK — ${count} predictions, no FRESH breach` +
    (standingProblems ? `, ${standingProblems} standing (baseline ${LEDGER_BASELINE_DATE})` : ', none overdue') +
    `, every grade carries a consequence (as of ${today}).`);
  return 0;
}

module.exports = { check, rows, lostRows, isEmptyCell, parseDate, dueDate, MIN_OPEN, MAX_QUIET_DAYS };
if (require.main === module) process.exitCode = main();
