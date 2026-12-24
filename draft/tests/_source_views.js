'use strict';
/* WHICH PER-SOURCE BOARDS ACTUALLY CARRY NUMBERS — one definition.
 *
 * `public/board_<key>.json` is the board re-ranked as if one projection source
 * were the only one. A source that published NOTHING produces a view with zero
 * players, and that is honest: `rerank_by_source.py`'s own `_cannot` note says
 * "A player this source does not project is ABSENT, not bad."
 *
 * ⛔ WHY THIS EXISTS. Five suites iterate every source view and assert that
 * switching to it MOVES something — ranks, VONA, survival shape. Against an
 * empty view every one of those is trivially false, and on 2026-12-24 all five
 * went red at once for a single reason: `proj_sleeper` had been removed from
 * the board because it was FABRICATED (register 566 — 519 rows were carrying
 * `projections._rank_fallback`'s ADP decay under Sleeper's name, because the FP
 * attachment block stamped the column with no check on whether Sleeper had
 * published). With that gone, and Sleeper serving `provenance.projections.rows:
 * 0` for the season, `board_sleeper.json` holds 0 players.
 *
 * "Does the toggle move the board" is not a question an empty view can answer.
 * So the views are SKIPPED with the reason printed, never silently dropped and
 * never scored as a failure — and the moment the source publishes again the
 * view is non-empty and every assertion is back, with nothing loosened.
 *
 * ⚠️ IT MUST NOT HIDE A REAL LOSS. An empty view is only acceptable when the
 * BOARD ITSELF records that the provider served nothing. `liveViews()` checks
 * that, so a view that went empty because a rerank broke — while the provider
 * was publishing — still comes back as live and still fails.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..', '..');

/** The provider row counts the board recorded, keyed by the source key a view
 *  uses. Only `sleeper` is derivable today; the rest return null, meaning
 *  "unknown", which fails closed into "treat the view as live". */
function providerRows(board) {
  const prov = ((board && board.provenance) || {}).projections || {};
  const out = {};
  if (String(prov.source || '').startsWith('sleeper')) {
    out.sleeper = Number.isFinite(Number(prov.rows)) ? Number(prov.rows) : null;
  }
  return out;
}

/**
 * Partition source views into the ones worth asserting over and the ones that
 * are legitimately empty.
 *
 * @param {object} views  {key: parsedBoardOrNull}
 * @param {object} board  the blend board (for provenance)
 * @returns {{live: string[], empty: string[], unexplained: string[], why: object}}
 */
function liveViews(views, board) {
  const rows = providerRows(board);
  const live = [], empty = [], unexplained = [], why = {};
  for (const [k, v] of Object.entries(views)) {
    const n = v && Array.isArray(v.players) ? v.players.length : 0;
    if (n > 0) { live.push(k); continue; }
    if (rows[k] === 0) {
      empty.push(k);
      why[k] = `the provider served 0 projection rows for this board, so the `
        + `view is legitimately empty — absent is not zero`;
    } else {
      //: FAILS CLOSED. An empty view the board cannot explain is a real loss.
      unexplained.push(k);
      why[k] = 'EMPTY and the board does NOT record the provider serving zero — '
        + 'this is a lost view, not an absent source';
      live.push(k);
    }
  }
  return { live, empty, unexplained, why };
}

/** Print what was skipped. A skip nobody can see is a deletion. */
function reportSkipped(part) {
  for (const k of part.empty) {
    console.log(`SKIPPED [${k}] — ${part.why[k]}`);
  }
}

module.exports = { liveViews, reportSkipped, providerRows };
