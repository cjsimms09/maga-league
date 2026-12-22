/* ONE KEEPER LOOKUP, BECAUSE FOUR TOOLS HAD FOUR.
 *
 * Cory's keepers are NOT in draft_data.json's `players` array. They are in
 * `kept_players`, which is disjoint from it — the same fact that made
 * draft_session.js restore an empty keeper set until its test caught it.
 *
 * boundary_walk.js looked them up in `players` alone and ended with
 * `.filter(Boolean)`, so it found ZERO keepers and RAN ANYWAY, on an empty
 * roster, and I reported findings from it. cfg_sensitivity.js and
 * lab_term_degeneracy.js had the fallback and a count check. tripwire_-
 * calibrate.js had the count check and no fallback, so it failed loudly — which
 * is how the whole thing surfaced.
 *
 * FOUR COPIES, THREE BEHAVIOURS, AND THE ONE THAT WAS SILENT IS THE ONE THAT
 * PRODUCED A REPORT. So there is one copy now, and it CANNOT return a short
 * list: a partial match throws, because an empty roster is not a smaller
 * experiment, it is a different one — stack, keeper value and the entire bench
 * branch are functions of the roster.
 *
 * ── A SUFFIX TOOK DOWN SEVENTEEN SUITES (A, 2026-12-22) ────────────────────
 * The 2026-12-05 board rebuild picked up Sleeper's current spelling and
 * `kept_players` went from `Kenneth Walker` to `Kenneth Walker III`. This
 * function compared with `===`, so a man who is ON THE BOARD, in the pool it
 * searched, read as missing — and because the refusal above is (correctly)
 * fatal, it took SEVENTEEN JS suites down with it in one commit:
 *   bench_mv · composite_roster_blindness · decisive_readout ·
 *   doctrine_lookahead · fieldability · freeze_replay_fidelity ·
 *   late_rb_wire_pricing · no_hardcoded_pick_schedule · pick_schedule ·
 *   position_timing · refusal_matches_source ·
 *   roster_awareness_is_branch_not_need · scoring_edge · slot_schedule ·
 *   taken_ids_replay · unprojected_refused · wire_one_source · wire_vs_starter
 * The refusal is not the bug and is not being softened. The bug is that the
 * repo already KNEW suffixes drift — `draft/backtest/sleeper_name_index.py`
 * says so in as many words ("a suffix mismatch is the single most common
 * reason a real player reads as absent") and has stripped them since the day
 * it was written. That knowledge lived only on the Python side. The same
 * rules are ported here, deliberately character for character, so the two
 * halves of the repo agree about who a man is.
 *
 * MATCHING IS STILL STRICT, in this order, and never guesses:
 *   1. exact name
 *   2. normalized name, but ONLY where exactly one player in the pool
 *      normalizes to it. Two men who collapse to the same key is the
 *      `Josh Allen` problem the Python index refuses by name; it refuses here
 *      too, and says which rows collided.
 * There is no fuzzy distance, no prefix match, no "closest". A keeper that is
 * genuinely gone still throws, which is the whole point of the function.
 *
 * Run nothing; require it.
 */
'use strict';

const CORY_KEEPERS = ["Ja'Marr Chase", 'Derrick Henry', 'Kenneth Walker'];

/* A port of draft/backtest/sleeper_name_index.py:normalize_name. The two must
 * agree: `Marvin Harrison Jr.` -> `marvin harrison`, `Amon-Ra St. Brown` ->
 * `amonra st brown`. Accents fold (NFKD then drop combining marks), the
 * apostrophe and hyphen are deleted rather than spaced (so `Ja'Marr` stays one
 * word and does not become `ja marr`), the period becomes a space, anything
 * left that is not a-z or space goes, THEN the generational suffix goes, then
 * runs of space collapse. Order matters: suffix stripping runs after
 * punctuation so `Jr.` and `Jr` are the same token by then. */
const _SUFFIX = /\b(jr|sr|ii|iii|iv|v)\b\.?/gi;
function normalizeName(name) {
  let s = String(name == null ? '' : name).normalize('NFKD');
  s = s.replace(/[\u0300-\u036f]/g, '').toLowerCase();
  s = s.replace(/'/g, '').replace(/-/g, '').replace(/\./g, ' ');
  s = s.replace(/[^a-z ]+/g, ' ');
  s = s.replace(_SUFFIX, ' ');
  return s.replace(/\s+/g, ' ').trim();
}

/* `alsoLookIn` names the second array explicitly rather than searching every
 * key, so a future board that renames `kept_players` fails here with a message
 * instead of silently finding nobody. */
function keepersFrom(data, names) {
  const want = names || CORY_KEEPERS;
  const pools = [
    ['players', (data && data.players) || []],
    ['kept_players', (data && data.kept_players) || []],
  ];
  const found = [];
  const missing = [];
  const ambiguous = [];
  want.forEach(n => {
    let hit = null, from = null;
    for (const [label, arr] of pools) {
      hit = arr.find(p => p && p.name === n);
      if (hit) { from = label; break; }
    }
    if (!hit) {
      // 2. normalized, and only where it is unambiguous.
      const key = normalizeName(n);
      for (const [label, arr] of pools) {
        const near = key ? arr.filter(p => p && normalizeName(p.name) === key) : [];
        if (near.length === 1) { hit = near[0]; from = label + ':normalized'; break; }
        if (near.length > 1) {
          ambiguous.push(n + ' -> ' + near.map(p => p.name).join(' | '));
          hit = null; from = null;
          break;
        }
      }
    }
    if (hit) found.push(Object.assign({}, hit, { _keeper_source: from }));
    else if (!ambiguous.some(a => a.startsWith(n + ' -> '))) missing.push(n);
  });
  if (ambiguous.length) {
    throw new Error(
      'keepersFrom: ' + ambiguous.length + ' keeper name(s) match MORE THAN ONE '
      + 'player once suffixes are folded (' + ambiguous.join('; ') + '). REFUSING '
      + 'TO PICK ONE: taking the wrong man is worse than finding nobody, because '
      + 'nobody is loud. Name the keeper exactly as the board spells him.');
  }
  if (missing.length) {
    throw new Error(
      'keepersFrom: ' + missing.length + ' of ' + want.length + ' keepers not found '
      + '(' + missing.join(', ') + '). Searched players[' + pools[0][1].length + '] '
      + 'and kept_players[' + pools[1][1].length + '], by exact name and with '
      + 'generational suffixes folded. REFUSING TO RETURN A SHORT '
      + 'LIST: an empty or partial roster is not a smaller experiment, it is a '
      + 'different one — stack, keeper value and the whole bench branch are '
      + 'functions of the roster.');
  }
  return found;
}

module.exports = { keepersFrom, CORY_KEEPERS, normalizeName };
