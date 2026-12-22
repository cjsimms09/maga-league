// TERRITORY: A
'use strict';
/* THE WRITER AND ITS READERS MUST AGREE ABOUT THE KEY (A, 2026-12-22).
 *
 * `src/component_write.js` emits `{ rows: [...] }`. `graduation_gate.py` reads
 * `doc.get("rows")`. `commit_verify.js` read `d.components` and
 * `standing_check.py` read `rows.get("components")` — a key the writer has
 * never written. Both got None, both reported a graded surface as an empty
 * one, and commitment `component-grading-live` has read OVERDUE since
 * 2026-09-22 on the strength of "0 row(s)" while the artifact on disk carried
 * six rows, one of them a real verdict (projection = noise, 3,175 observations
 * over 14 weeks).
 *
 * EVERY HALF HAD TESTS AND EVERY HALF PASSED. The reader fixtures in
 * test_standing_check.py were hand-written in the reader's own wrong shape, so
 * they tested the invention rather than the join — register 121 exactly. The
 * one thing nothing exercised was a REAL artifact reaching a REAL reader.
 *
 * That is what this file is: the writer's actual output, parsed by every
 * reader's actual expression. No fixtures.
 */
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 260) : ''))); };

const ART = path.join(ROOT, 'draft', 'data', 'component_grades.json');
ck('the committed artifact exists', fs.existsSync(ART), ART);
if (!fs.existsSync(ART)) { console.log(`\n${pass} passed, ${fail} failed`); process.exit(1); }

const doc = JSON.parse(fs.readFileSync(ART, 'utf8'));

/* WHAT THE WRITER SAYS IT WROTE. `declared` and `graded` are the writer's own
 * counts, so they are the control: if the file carries rows but says it graded
 * none, the artifact is stale rather than the readers being wrong. */
ck('CONTROL — the artifact is not an empty one, so "a reader found rows" below '
  + 'is a real test and not a tautology',
  Array.isArray(doc.rows) && doc.rows.length > 0,
  { rows: Array.isArray(doc.rows) ? doc.rows.length : null, declared: doc.declared });

ck('CONTROL — at least one row carries a verdict above no_data, so the '
  + '"carries evidence" readers below are exercised rather than short-circuited',
  (doc.rows || []).some(r => r && r.verdict && r.verdict !== 'no_data'
    && r.verdict !== 'too_thin'),
  (doc.rows || []).map(r => r.name + '=' + r.verdict));

ck('the writer stamps itself, so a reader that finds nothing can say WHO wrote '
  + 'the file it could not read', doc.written_by === 'src/component_write.js',
  doc.written_by);

/* ── EVERY READER, BY ITS OWN EXPRESSION ─────────────────────────────────── */
const READERS = [
  ['draft/tools/commit_verify.js (component-grading-live)',
    d => (Array.isArray(d) ? d : (d.rows || d.components)) || []],
  ['draft/tools/commit_verify.js (ledger-to-gate-path)',
    d => (Array.isArray(d) ? d : (d.rows || d.components)) || []],
  ['draft/backtest/graduation_gate.py',
    d => d.rows || []],
  ['draft/backtest/standing_check.py',
    d => { let r = d; if (r && !Array.isArray(r)) r = r.rows || r.components; return r || []; }],
];
READERS.forEach(([who, read]) => {
  const got = read(doc);
  ck(who + ' reads the rows the writer actually wrote',
    Array.isArray(got) && got.length === (doc.rows || []).length,
    { got: Array.isArray(got) ? got.length : got, writer: (doc.rows || []).length });
});

/* ── THE SOURCE, NOT A COPY OF IT ────────────────────────────────────────
 * The expressions above are transcriptions, and a transcription drifts. So
 * the files themselves are read: none of them may ask for `components`
 * WITHOUT also accepting `rows`. This is what fails if somebody re-introduces
 * the single-key read, in either language. */
const SOURCES = [
  'draft/tools/commit_verify.js',
  'draft/backtest/standing_check.py',
  'draft/backtest/graduation_gate.py',
];
SOURCES.forEach(rel => {
  const src = fs.readFileSync(path.join(ROOT, rel), 'utf8');
  // every line that mentions the legacy key, outside a comment, must also
  // mention the real one somewhere in the same statement.
  const bad = src.split('\n').filter((ln, i) => {
    const t = ln.trim();
    if (/^(\/\/|\/\*|\*|#)/.test(t)) return false;           // comments explain it
    if (!/\bcomponents\b/.test(ln)) return false;
    if (!/(get\(["']components["']\)|\.components\b|\["components"\]|\['components'\])/.test(ln)) return false;
    /* ⚠️ THIS WAS `!/\brows\b/.test(ln)` AND IT WAS BLIND. The line it has to
     * catch is `const rows = (Array.isArray(d) ? d : d.components) || [];` —
     * which contains the word `rows` as the VARIABLE BEING ASSIGNED, so the
     * guard read its own target as compliant. Found by running the control
     * (put the single-key read back, watch nothing fail) rather than by
     * reading it, which is rule 3f in one line: the probe you wrote to
     * answer a question needs the question you already know the answer to.
     * It must be `rows` as a KEY ACCESS, the same shapes checked above. */
    return !/(get\(["']rows["']\)|\.rows\b|\["rows"\]|\['rows'\])/.test(ln);
  });
  ck(rel + ' never reads `components` without also accepting `rows`',
    bad.length === 0, bad.map(b => b.trim().slice(0, 100)));
});

/* ── THE WRITER STILL EMITS `rows` ──────────────────────────────────────── */
const W = fs.readFileSync(path.join(ROOT, 'src', 'component_write.js'), 'utf8');
ck('src/component_write.js still emits `rows:` — if this ever becomes '
  + '`components:` the readers above are the ones that must change, not this file',
  /\brows:\s*rows\b/.test(W));

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
