// TERRITORY: A
'use strict';
/* THE ICON SET IS A SYSTEM, AND A SYSTEM CAN BE CHECKED (A, 2026-12-22).
 *
 * Cory: "make whole design of website look more professional and clean like an
 * actual professional site." The measured answer was that 286 emoji on the
 * member views were doing ICON work — first thing inside a heading, button,
 * chip or nav item. src/icons.js replaced them.
 *
 * Three things can go wrong with that, and all three are silent:
 *   1. A NAME TYPO renders nothing. `ic('monney')` is not an error, it is a
 *      blank space somebody notices in a screenshot six weeks later.
 *   2. AN ICON DRIFTS off the geometry — a different stroke width or box, and
 *      one heading's icon is visibly heavier than its neighbour's.
 *   3. AN EMOJI CREEPS BACK into chrome position, one view at a time, until
 *      the site is half one system and half the other.
 *
 * So: every name used in a view resolves, every icon shares one geometry, and
 * the emoji still sitting in chrome position are COUNTED and the count is
 * pinned. The pin is a ratchet, not a ban — adding a view with an unmapped
 * emoji is allowed, it just has to be a deliberate act rather than a drift.
 */
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const I = require(path.join(ROOT, 'src', 'icons.js'));

let pass = 0, fail = 0;
const ck = (n, c, d) => { c ? (pass++, console.log('PASS ' + n))
  : (fail++, console.log('FAIL ' + n + (d !== undefined ? '  -> ' + JSON.stringify(d).slice(0, 320) : ''))); };

const walk = (d, out = []) => {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    if (e.name === 'admin' || e.name === 'node_modules') continue;
    const p = path.join(d, e.name);
    if (e.isDirectory()) walk(p, out); else if (/\.ejs$/.test(e.name)) out.push(p);
  }
  return out;
};
const VIEWS = walk(path.join(ROOT, 'views'));

/* ── KNOWN NEGATIVES FIRST ────────────────────────────────────────────────
 * Every arm below says something resolves. If icon() resolved anything at
 * all, every one of them would pass for the wrong reason. */
ck('KNOWN NEGATIVE: an unknown icon name renders NOTHING rather than a guess',
  I.icon('definitely-not-an-icon') === '');
ck('KNOWN NEGATIVE: ...and it is RECORDED, so a typo is countable rather than '
  + 'a blank space in a screenshot', I.icon.missing['definitely-not-an-icon'] > 0,
  I.icon.missing);
ck('KNOWN NEGATIVE: an emoji with no mapping returns null, so the caller can '
  + 'leave the original character alone instead of deleting it',
  I.forEmoji('\u{1F92A}') === null);

/* ── EVERY NAME A VIEW USES ACTUALLY EXISTS ───────────────────────────────── */
const used = new Map();
const USE = /\bic\(\s*'([A-Za-z]+)'/g;
VIEWS.forEach(f => {
  const s = fs.readFileSync(f, 'utf8');
  let m; while ((m = USE.exec(s))) {
    const k = m[1];
    if (!used.has(k)) used.set(k, []);
    used.get(k).push(path.relative(ROOT, f));
  }
});
ck('CONTROL — the views really do call ic(), so the check below is not vacuous',
  used.size >= 20, { distinct_names: used.size });
const unknown = [...used.keys()].filter(k => !I.NAMES.includes(k));
ck('every icon name used in a view resolves to a real icon',
  unknown.length === 0,
  unknown.map(k => k + ' in ' + used.get(k)[0]));

/* ── ONE GEOMETRY ─────────────────────────────────────────────────────────── */
const svgs = I.NAMES.map(n => ({ n, s: I.icon(n) }));
const offBox = svgs.filter(x => !/viewBox="0 0 24 24"/.test(x.s)).map(x => x.n);
ck('every icon is drawn in the same 24x24 box', offBox.length === 0, offBox);
const offStroke = svgs.filter(x => !/stroke-width="1.75"/.test(x.s)).map(x => x.n);
ck('every icon carries the same stroke weight', offStroke.length === 0, offStroke);
const notCurrent = svgs.filter(x => !/stroke="currentColor"/.test(x.s)).map(x => x.n);
ck('every icon takes its colour from the text it sits in — so a gold heading '
  + 'gets a gold icon with no modifier class', notCurrent.length === 0, notCurrent);
/* The one legitimate fill is a solid shape INSIDE a stroked icon (the race
   flag's checks, the status dot). The wrapper must still declare fill="none",
   or an open path closes itself into a blob. */
const badFill = svgs.filter(x => !/<svg [^>]*fill="none"/.test(x.s)).map(x => x.n);
ck('every icon wrapper declares fill="none" — an unfilled open path is a blob',
  badFill.length === 0, badFill);

/* ── ACCESSIBILITY ────────────────────────────────────────────────────────── */
ck('an icon is decorative by DEFAULT — it sits beside a word that already says '
  + 'the thing, and a screen reader must not say it twice',
  /aria-hidden="true"/.test(I.icon('money')) && !/aria-label/.test(I.icon('money')));
ck('...and asking for a label gives it a real one, for an icon-only control',
  /role="img"/.test(I.icon('money', { label: true }))
  && /aria-label="money"/.test(I.icon('money', { label: true })),
  I.icon('money', { label: true }).slice(0, 90));
ck('a multi-word name is spoken as words, not camelCase',
  I.labelFor('trendUp') === 'up' && I.labelFor('heartBreak') === 'heart break',
  [I.labelFor('trendUp'), I.labelFor('heartBreak')]);

/* ── NO DANGLING MAP ENTRIES ──────────────────────────────────────────────── */
const dangling = Object.entries(I.EMOJI_MAP).filter(([, n]) => !I.NAMES.includes(n));
ck('every emoji in the map points at an icon that exists',
  dangling.length === 0, dangling);

/* ── THE RATCHET ──────────────────────────────────────────────────────────── */
const EMO = '(?:\\p{Extended_Pictographic}|\\p{Regional_Indicator}{2})\\uFE0F?';
const TAGS = 'h1|h2|h3|h4|h5|h6|button|a|span|div|summary|option|th|td|legend|li|p|strong|b|label';
const CHROME = new RegExp(`<(?:${TAGS})\\b[^>]*>\\s*(${EMO})`, 'gu');
const left = new Map();
VIEWS.forEach(f => {
  const s = fs.readFileSync(f, 'utf8');
  let m; const re = new RegExp(CHROME.source, 'gu');
  while ((m = re.exec(s))) left.set(m[1], (left.get(m[1]) || 0) + 1);
});
let leftTotal = 0; for (const n of left.values()) leftTotal += n;

/* CONTROL for the counter itself: it must see a planted one. Without this,
 * "0 remaining" and "the regex stopped matching" look identical — which is
 * rule 3e, and the reason this file counts rather than asserting zero. */
const ctl = [...'<h2>\u{1F3C8} x</h2>'.matchAll(new RegExp(CHROME.source, 'gu'))];
ck('CONTROL — the chrome-position counter can still see an emoji in a heading',
  ctl.length === 1 && ctl[0][1] === '\u{1F3C8}', ctl.length);

/* 10 is what was left after the pass, every one of them deliberate: the
 * league's own voice (😅 x3, 🤙, 💪, 💯, 💥, 🎭) and the eagle mark (🦅 x2).
 * They are personality, not chrome, and replacing them would have been a
 * find-and-replace on the league's voice. The two 🇺🇸 that used to bracket
 * the wordmark are gone — a flag that is a different picture on every device
 * is the exact thing this pass was about. Lower this number freely; raise it
 * only on purpose, saying which emoji earned a place and why. */
const RATCHET = 10;
ck(`no MORE than ${RATCHET} emoji remain in chrome position on member views `
  + `(the ratchet: lower it freely, raise it only on purpose)`,
  leftTotal <= RATCHET,
  { remaining: leftTotal, which: [...left.entries()].map(([c, n]) => c + ':' + n) });
if (leftTotal < RATCHET) {
  console.log(`      ⬇ ${leftTotal} remaining, below the ratchet of ${RATCHET} — tighten it.`);
}
console.log(`      ${I.NAMES.length} icons · ${Object.keys(I.EMOJI_MAP).length} emoji mapped · `
  + `${used.size} names used across ${VIEWS.length} views · ${leftTotal} emoji left in chrome`);

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
