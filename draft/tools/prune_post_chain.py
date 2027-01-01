#!/usr/bin/env python3
"""Re-run the activity prune AFTER the post-processing chain, so the board that
ships is the board the prune approved.

⛔ WHY THIS EXISTS (register 593, Cory's ruling 2026-12-30: "fix it").

`draft-data.yml` step 19 is named "Acceptance gate on the FRESH board — nothing
untested is published". Step 24 then runs twelve tools that rewrite projections,
ranks and VORP, and step 25 commits. So the gate grades artifact A, the chain
turns it into artifact B, and B is what Cory drafts from.

THE ORDERING IS DELIBERATE AND THE REASON IS GOOD — the chain ran BEFORE the gate
once (2026-08-20) and the very next build refused with 18 blocking failures,
because the gate's suite is written against the builder's board and two tests pin
raw-build values to the decimal. So this tool does NOT reorder anything. It
restores the one invariant that the reordering dropped on the floor.

MEASURED on the 2026-12-30 publish, which is what made this a defect rather than
a theory: `board_activity.dormant` re-run over the SHIPPED artifact flagged 75
rows, ALL kickers, every one carrying zero provider projections and the unpriced
ADP sentinel of 950. `test_prune_wired` asserts exactly that this cannot happen;
it passes at the gate and fails on `main`, which is why it survived register
553's sweep and read for months as a permanently-red Python suite nobody could
act on.

⛔ WHAT THIS TOOL MUST NEVER BECOME. A blanket K/DEF exemption in
`board_activity` is FORBIDDEN and `test_a_PROJECTION_IS_WHAT_SPARES_A_KICKER_
not_his_position` names it as that test's mutation: it was tried, and it made
Gostkowski, Tucker and Dan Bailey permanently invisible. A kicker is spared by
carrying a SOURCE PROJECTION, never by his position. This tool changes nothing
about who is dormant; it only applies the existing verdict at the point where
the fields that verdict reads are final.

🪪 CORY'S KICKER RULING IS A HARD GUARD HERE, not a hope (2026-09-02: a K is
REQUIRED because nobody else can start in that slot, and belongs to the dead-last
pick). `MIN_KICKERS` refuses the whole write if the prune would leave the board
unable to supply one.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft"))
sys.path.insert(0, str(ROOT / "draft" / "backtest"))

import board_activity as BA  # noqa: E402
import vorp as V  # noqa: E402

BOARD = ROOT / "public" / "draft_data.json"
CFG = ROOT / "draft" / "config" / "league_config.json"

#: Cory ruled a K is REQUIRED (2026-09-02). A prune that leaves fewer than this
#: many kickers has found something other than retired placekickers, and the
#: right response is to refuse and be looked at, not to ship a board he cannot
#: complete a roster from. Measured on the 2026-12-30 board: 36 survive.
MIN_KICKERS = 10


def _levels(players, cfg):
    out = V.replacement_levels(players, cfg)
    return out[0] if isinstance(out, tuple) else out


def _rank_key(p):
    """⚠️ A DELIBERATE COPY OF `attach_draftsharks.py`'s `_rank_key`, AND THE
    PARITY CONTROL BELOW IS WHAT MAKES THE COPY SAFE.

    `attach_draftsharks.py` is the main board's dense ranker — it sorts by this
    key and stamps `pool_rank`/`overall_rank` as 1..N. It cannot be imported,
    because that module does its work at import time: importing it would re-run
    the whole Draft Sharks attach, which deliberately RE-SOURCES proj_ceiling,
    so a second pass would compound a band transformation.

    This repo's standing objection to a copy is dual maintenance, so the copy is
    pinned rather than trusted: `controls()` re-densifies the UNPRUNED live board
    with this key and asserts it reproduces the committed `overall_rank` for
    every row. If the two ever drift, that control fails before anything is
    written.

    Why re-densifying is needed at all: ranks are stamped EARLY in the
    post-processing chain and the vouch fields that spare a kicker
    (`proj_cbs`/`espn`/`fftoday`/`clay`) are written LATE, by
    attach_multisource.py. So the prune has to run after the fields and
    therefore after the ranks — and simply deleting 75 rows from a dense 1..806
    leaves holes. Measured: `test_attach_draftsharks_ranking` demands "a clean
    1..N with no gaps or duplicates", and `test_qb_scoring_arbitrage`
    recomputes a rank and compares (711 vs 712). Both are right to.
    """
    v = p.get("vorp")
    if v is None:            # genuinely absent — not the same thing as 0.0
        v = -1e9
    return (p.get("position") in V.ONESIE_POSITIONS, -v)


def densify(players):
    """Restamp pool_rank/overall_rank as a dense 1..N. Mutates and returns.

    ⛔ AND pos_rank TOO, SINCE 2027-01-01 (register 625). This restamped only the
    two OVERALL ranks, and `pos_rank` -- a dense rank WITHIN position -- kept
    whatever the chain stamped before the prune removed rows. It went unnoticed
    for as long as the pruned board was thrown away; the moment register 594 made
    the pruned board the board that SHIPS, the 12-31 nightly published a board
    whose kickers skipped pos_rank 25 and ran one high from there down, and
    `barbell_policy` went red on main.

    ⚠️ pos_rank IS NOT THE SAME ORDERING AS pool_rank AND MUST NOT REUSE
    `_rank_key`. The overall ranks sort by (onesie, -vorp); `pos_rank` is
    proj_mean DESCENDING within position, because that is the ordering the
    calibration's bands were fitted on and the ordering `barbell_policy` derives
    its check from. Stamping vorp order into pos_rank would turn a red test green
    while making the board wrong, which is worse than the defect.
    """
    for i, p in enumerate(sorted(players, key=_rank_key), 1):
        p["pool_rank"] = i
        p["overall_rank"] = i
    by_pos = {}
    for p in players:
        by_pos.setdefault(p.get("position"), []).append(p)
    for rows in by_pos.values():
        for i, p in enumerate(
                sorted(rows, key=lambda q: -(float(q.get("proj_mean") or 0))), 1):
            p["pos_rank"] = i
    return players


def guarantees(rows, lost, cfg):
    """The prune's own safety contract, re-asserted at the point of writing.

    These are the four exemptions `test_prune_wired` pins, plus two this tool
    adds because it runs AFTER the chain and therefore after everything that
    could depend on the population. Returned as a list of complaints so the
    caller can print all of them rather than die on the first.
    """
    bad = []
    if [p for p in lost if (p.get("adp") or 999) <= 225]:
        bad.append("would drop a market-priced player (adp <= 225)")
    if [p for p in lost if (p.get("vorp") or 0) > 0]:
        bad.append("would drop a player with positive VORP")
    if [p for p in lost if BA._source_projects(p)]:
        bad.append("would drop a player somebody projects")
    if [p for p in lost if p.get("rookie")]:
        bad.append("would drop a rookie")

    kept = [p for p in rows if p not in lost]
    ks = sum(1 for p in kept if p.get("position") == "K")
    if ks < MIN_KICKERS:
        bad.append(f"would leave {ks} kickers (< {MIN_KICKERS}); Cory's ruling "
                   "is that a K is REQUIRED")

    #: THE ONE THAT MATTERS MOST HERE. This tool removes rows after every
    #: population-dependent tool in the chain has already run, so a removal that
    #: MOVED a replacement level would leave the board's own `replacement` block
    #: describing a pool that no longer exists. Measured once (806 -> 731: every
    #: level identical to the decimal) and then asserted forever, because
    #: "it did not move last time" is not a property.
    before, after = _levels(rows, cfg), _levels(kept, cfg)
    if isinstance(before, dict) and isinstance(after, dict):
        moved = {k: (round(before[k], 3), round(after[k], 3))
                 for k in before if k in after
                 and abs(before[k] - after[k]) > 1e-9}
        if moved:
            bad.append(f"would move a replacement level: {moved}")
    return bad


def apply(board, cfg):
    """-> (new_players, lost, note). Does not write."""
    rows = board.get("players") or []
    act = BA.dormant({"players": rows})
    if act["status"] != "measured":
        return rows, [], f"NOT APPLIED — dormant could not measure: {act.get('note')}"
    drop = {str(p.get("player_id")) for p in act["rows"]}
    lost = [p for p in rows if str(p.get("player_id")) in drop]
    if not lost:
        return rows, [], "already clean — the chain left nothing the prune would remove"
    bad = guarantees(rows, lost, cfg)
    if bad:
        return rows, lost, "REFUSED — " + "; ".join(bad)
    kept = densify([p for p in rows if str(p.get("player_id")) not in drop])
    return kept, lost, f"pruned {len(lost)} row(s) the chain stripped the vouch from"


# ── CONTROLS (rules 3e and 3f: a probe ships with a known positive, and the
#    control is for the question, not only for the tool) ──────────────────────
def controls():
    cfg = json.loads(CFG.read_text())
    ok, fail = [], []

    def ck(label, cond):
        (ok if cond else fail).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}")

    live = json.loads(BOARD.read_text()) if BOARD.exists() else {"players": []}
    rows = list(live.get("players") or [])

    # ── PARITY: THE COPIED RANK KEY MUST REPRODUCE THE COMMITTED RANKS ──────
    # This is what licenses `_rank_key` being a copy of attach_draftsharks'.
    # Re-densify the UNPRUNED live board and every row must land on the
    # overall_rank it already carries. If the ranker upstream ever changes its
    # key, this fails and nothing is written.
    if rows:
        stamped = {str(p.get("player_id")): p.get("overall_rank") for p in rows}
        fresh = densify([dict(p) for p in rows])
        same = sum(1 for p in fresh
                   if stamped.get(str(p.get("player_id"))) == p["overall_rank"])
        ck(f"PARITY — re-densifying the unpruned board reproduces all "
           f"{len(rows)} committed ranks ({same} matched)", same == len(rows))

    # KNOWN POSITIVE — a row with no vouch at all must be removed.
    #
    # ⚠️ `years_exp` IS LOAD-BEARING AND THE FIRST VERSION OF THIS CONTROL LEFT
    # IT OUT, so the control FAILED on its first run — which is the only reason
    # the omission was ever noticed. `board_activity` skips any row whose
    # `years_exp` is missing or zero ("a rookie's blank is correct"), so an
    # unvouched row without it is SPARED, correctly, as a presumed rookie. The
    # tool was right and my control was wrong; rule 3f, where the harness has to
    # describe the thing it is testing. A real retired kicker has years of
    # experience, which is exactly why he is catchable.
    dead = {"player_id": "ctl-dead", "name": "Control Dead Kicker", "position": "K",
            "team": "FA", "adp": 950.0, "vorp": -99.0, "tier": 12, "years_exp": 9}
    kept, lost, _ = apply({"players": rows + [dead]}, cfg)
    ck("KNOWN POSITIVE — an unvouched row IS removed",
       "ctl-dead" in {str(p.get("player_id")) for p in lost})

    # KNOWN NEGATIVE ① — the same row, market-priced, must SURVIVE. This is the
    # exemption that stops the tool deleting somebody being drafted.
    #
    # ⚠️ `adp_source` IS AS LOAD-BEARING AS `years_exp`, AND THIS CONTROL ALSO
    # FAILED FIRST TIME WITHOUT IT. An ADP alone is not a market price:
    # `_priced()` rejects `adp_source` of None or "search_rank", because the
    # search-rank fallback MANUFACTURES an ADP for every unpriced row, so
    # trusting a bare number would vouch for the whole deep pool. 522 of the
    # board's 806 rows are search_rank; "fantasypros" is the real source here.
    # Two controls, two missing fields, both found by running them — which is
    # the entire argument for writing the control before trusting the tool.
    alive = dict(dead, player_id="ctl-priced", name="Control Priced Kicker",
                 adp=120.0, adp_source="fantasypros")
    kept, lost, _ = apply({"players": rows + [alive]}, cfg)
    ck("KNOWN NEGATIVE — a market-priced row is NOT removed",
       "ctl-priced" not in {str(p.get("player_id")) for p in lost})

    # KNOWN NEGATIVE ② — a projected row survives. This is the rule that makes
    # the kicker handling correct: projection, not position.
    proj = dict(dead, player_id="ctl-proj", name="Control Projected Kicker",
                proj_cbs=140.0)
    kept, lost, _ = apply({"players": rows + [proj]}, cfg)
    ck("KNOWN NEGATIVE — a row somebody projects is NOT removed",
       "ctl-proj" not in {str(p.get("player_id")) for p in lost})

    # THE GUARD ITSELF MUST BE ABLE TO FIRE, or it is decoration. Hand the
    # guarantees a `lost` list containing a priced player and it must complain.
    bad = guarantees(rows, [dict(dead, adp=10.0)], cfg)
    ck("FAIL ARM — the safety guarantee complains when handed a priced player",
       any("market-priced" in b for b in bad))

    # And the kicker floor must be able to fire too (Cory's ruling).
    bad = guarantees(rows, [p for p in rows if p.get("position") == "K"], cfg)
    ck("FAIL ARM — dropping EVERY kicker is refused by Cory's K ruling",
       any("REQUIRED" in b for b in bad))

    # IDEMPOTENCE — running twice must be a no-op, or a nightly job would chew
    # the board down over time.
    once, _, _ = apply({"players": rows}, cfg)
    twice, lost2, _ = apply({"players": once}, cfg)
    ck("IDEMPOTENT — a second pass removes nothing",
       len(twice) == len(once) and not lost2)

    print(f"\n  {len(ok)} passed, {len(fail)} failed")
    return not fail


def main(argv):
    if "--controls" in argv:
        return 0 if controls() else 1
    if not BOARD.exists():
        print("prune_post_chain: no board at public/draft_data.json — nothing to do")
        return 0
    if not controls():
        print("::error::prune_post_chain CONTROLS FAILED — refusing to touch the board")
        return 1

    cfg = json.loads(CFG.read_text())
    board = json.loads(BOARD.read_text())
    before = len(board.get("players") or [])
    kept, lost, note = apply(board, cfg)
    report_only = "--report-only" in argv

    print(f"\n  post-chain prune: {before} rows -> {note}")
    if lost:
        import collections
        by = dict(collections.Counter(p.get("position") for p in lost))
        print(f"  positions: {by}")
        print(f"  worst case among them: best adp "
              f"{min((p.get('adp') or 999) for p in lost)}, best vorp "
              f"{max((p.get('vorp') or -999) for p in lost)}")
    if note.startswith("REFUSED"):
        print("::error::post-chain prune REFUSED — the board is UNCHANGED and this "
              "needs a human. See register 593.")
        return 1
    if report_only:
        print("  --report-only: the board is UNCHANGED")
        return 0
    if len(kept) != before:
        board["players"] = kept
        BOARD.write_text(json.dumps(board, indent=1))
        ks = sum(1 for p in kept if p.get("position") == "K")
        print(f"  wrote {len(kept)} rows ({ks} kickers remain — a K is takeable)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
