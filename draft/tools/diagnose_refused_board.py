# TERRITORY: A
"""DIAGNOSE A REFUSED CANDIDATE BOARD, IN THE ONLY PLACE IT EXISTS.

The failures that historically blocked the nightly auto-publish (a retired
player unflagged by board_activity.dormant, the replacement-sensitivity
step) reproduce ONLY against the fresh candidate board built from live
fetches. That board exists for the lifetime of one CI runner. Downloading
it for offline diagnosis turned out to be blocked from the relay sandbox
(the GitHub artifact redirect lands on Azure blob storage, which the
egress proxy 403s at CONNECT) — so the diagnosis ships TO the board
instead: the nightly workflow's failure path runs this script and the
analysis lands in the run log, which IS retrievable.

[2026-08-16] BOTH HISTORIC BLOCKERS NOW MEASURE CLEAN and this script's
old replacement-sensitivity section was itself the last place still
preaching the retired +2% coordinate pin: run 31926152660 printed
"move: +3.78 (the pinned expectation is a STEP DOWN < -5.0)" on a board
where the characterization test PASSED — the +2% probe sat 0.0036
projection points on the smooth side of the flex boundary (break-even
+2.0021%), so +3.78 was correct smooth-scaling arithmetic, not a failure.
That run's real refusals were artifact-parity / field-purpose tests (see
draft/audit/rebuild_refusal_diagnosis_2026-08-16.md). Section 2 below now
runs the same scan as the test and NAMES THE ARM the arithmetic took
(SMOOTH vs STEP) instead of asserting one arm's sign as an expectation.

MEASURES, NEVER REIMPLEMENTS: every verdict below is produced by calling
board_activity's own predicates and vorp's own replacement_levels on the
candidate board, so what this prints is what the failing tests actually
saw — not a second implementation that can drift from the first.

Run: python3 draft/tools/diagnose_refused_board.py   (from the repo root,
against whatever public/draft_data.json is on disk — in CI, the candidate)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "draft" / "backtest"))
sys.path.insert(0, str(ROOT / "draft"))

import board_activity as BA   # noqa: E402
import vorp                   # noqa: E402

RETIRED = ("Tom Brady", "Drew Brees", "Rob Gronkowski", "Julian Edelman",
           "Antonio Brown", "Larry Fitzgerald", "Todd Gurley", "Marshawn Lynch")


def main() -> int:
    board = json.loads((ROOT / "public" / "draft_data.json").read_text())
    players = board.get("players") or []
    print("== DIAGNOSIS: board built_at %s, %d players ==" % (
        board.get("built_at"), len(players)))

    # ── 1. THE RETIRED SET: which exemption spares each one present ─────────
    d = BA.dormant(board)
    flagged = {p.get("name") for p in d.get("rows", [])}
    keep_ids = BA.keeper_ids().get("ids", frozenset())
    print("\n-- dormant(): status=%s n=%s health=%s" % (
        d.get("status"), d.get("n"), (d.get("health") or {}).get("note")))
    for who in RETIRED:
        row = next((p for p in players if p.get("name") == who), None)
        if row is None:
            print("  %-18s ABSENT from the board (pruned upstream — fine)" % who)
            continue
        if who in flagged:
            print("  %-18s present and FLAGGED dormant (fine)" % who)
            continue
        # Present and unflagged — name the exemption that spared him, in
        # dormant()'s own order, using its own predicates.
        spared_by = []
        if (BA._num(row.get("years_exp")) or 0) == 0:
            spared_by.append("rookie (years_exp=0)")
        if BA._priced(row):
            spared_by.append("market-priced (adp_source=%r, adp=%r)"
                             % (row.get("adp_source"), row.get("adp")))
        if (BA._num(row.get("proj_mean")) or 0) > 0:
            spared_by.append("projected (proj_mean=%r, sleeper=%r, fp=%r)"
                             % (row.get("proj_mean"), row.get("proj_sleeper"),
                                row.get("proj_fantasypros")))
        if str(row.get("player_id")) in keep_ids:
            spared_by.append("KEPT")
        print("  %-18s PRESENT AND UNFLAGGED — spared by: %s" % (
            who, "; ".join(spared_by) or "NOTHING (detector bug, not data)"))
        print("      full row keys of interest: years_exp=%r adp_source=%r "
              "raw_adp=%r proj_mean=%r vorp=%r overall_rank=%r" % (
                  row.get("years_exp"), row.get("adp_source"), row.get("raw_adp"),
                  row.get("proj_mean"), row.get("vorp"), row.get("overall_rank")))

    # ── 1b. THE POPULATION A STRICT-SOURCE RULE WOULD CATCH ─────────────────
    #
    # REGISTER 555. `dormant()`'s docstring defines the projection vouch as
    # "either SOURCE putting a number on his 2026", and the code reads
    # `proj_mean` — the DERIVED column, which carries a manufactured constant
    # (proj_baseline 20.0, or the blend's per-position centring for kickers).
    # That is what spares eight retired players above.
    #
    # The one-line fix — require a real source — is a TRAP, and this block
    # exists to size it rather than guess. On the committed board (745 players)
    # only 4 rows have a projection with no source behind it; on a FRESH board
    # (1989) `test_actionable_board` counts 1670. Dormant rows are kept off
    # every live surface, so the question that decides the fix is whether that
    # population is retirees or ARRIVALS: a player who entered the league this
    # week has no source projection and no ADP either, which is the same
    # signature as Tom Brady on exactly the fields a strict rule would read —
    # and the ~31 arrivals per 5 days are the nightly job's entire remaining
    # purpose.
    #
    # The sandbox cannot answer it (Sleeper is 403 and the artifact host is
    # proxy-denied), and this tool already walks this exact population, so the
    # measurement is taken HERE and read off the next run's log.
    SOURCE_FIELDS = ("proj_sleeper", "proj_fantasypros", "proj_cbs", "proj_espn",
                     "proj_clay", "proj_fftoday", "proj_draftsharks", "proj_ds")

    def _has_source(row):
        return any((BA._num(row.get(f)) or 0) > 0 for f in SOURCE_FIELDS)

    manufactured = [p for p in players
                    if (BA._num(p.get("proj_mean")) or 0) > 0 and not _has_source(p)]
    print("\n-- register 555: rows projected ONLY by a manufactured number: %d "
          "of %d" % (len(manufactured), len(players)))
    if manufactured:
        buckets = {"rookie years_exp=0": 0, "scored recently": 0,
                   "veteran, no recent score": 0, "years_exp unknown": 0}
        sc = BA.scored_ids(BA.RECENT_SEASONS)
        read = bool(sc.get("seasons_read"))
        for p in manufactured:
            yrs = BA._num(p.get("years_exp"))
            if yrs is None:
                buckets["years_exp unknown"] += 1
            elif yrs == 0:
                buckets["rookie years_exp=0"] += 1
            elif read and str(p.get("player_id")) in sc["ids"]:
                buckets["scored recently"] += 1
            else:
                buckets["veteran, no recent score"] += 1
        for k, v in buckets.items():
            print("     %-26s %d" % (k, v))
        print("     seasons_read=%r  (if empty, 'scored recently' is 0 by "
              "IGNORANCE and this split cannot be trusted)" % (sc.get("seasons_read"),))
        print("     READ THIS AS: 'veteran, no recent score' is the retiree "
              "population a strict-source rule SHOULD flag; 'rookie' and "
              "'scored recently' are the arrivals it must NOT, and their size "
              "is what decides whether the fix is safe.")

        # ── THE ONE BLIND SPOT THE SPLIT ABOVE CANNOT SEE ───────────────────
        #
        # MEASURED 2026-12-05 on the fresh board: 1492 of 1989, split 1019
        # veteran-no-recent-score / 271 scored-recently / 170 rookie / 32
        # unknown. So the strict rule is feasible — 441 arrivals are separable
        # from 1019 retirees — and it is NOT yet safe, for the reason
        # dormant()'s own docstring gives when it refuses to judge on recent
        # activity: "It cannot see kickers at all — the weekly store scores
        # none, so Gostkowski, Tucker and Dan Bailey were structurally
        # invisible to it."
        #
        # A veteran kicker therefore reads as "no recent score" BY
        # CONSTRUCTION, not by fact, and would be flagged for being a kicker.
        # Same question for DEF. That is the last number needed before the rule
        # can be written, so it is printed rather than assumed.
        #
        # (The 2024-only blind spot the docstring also names is GONE: this run
        # reads seasons [2024, 2025], so a player whose last season was 2024
        # lands in 'scored recently' correctly.)
        retirees = []
        for p in manufactured:
            yrs = BA._num(p.get("years_exp"))
            if yrs and yrs > 0 and not (read and str(p.get("player_id")) in sc["ids"]):
                retirees.append(p)
        by_pos = {}
        for p in retirees:
            by_pos[p.get("position")] = by_pos.get(p.get("position"), 0) + 1
        print("     of the %d would-be-flagged veterans, BY POSITION: %s"
              % (len(retirees), dict(sorted(by_pos.items(),
                                            key=lambda kv: -kv[1]))))
        print("     K and DEF here are the structural blind spot — the weekly "
              "store scores no kickers, so a veteran K reads 'no recent score' "
              "by construction. Those counts must be exempted or handled "
              "separately, NOT flagged.")
        # A REVIEWABLE SAMPLE, best-ranked first: the rule is a judgement about
        # real people, and a count cannot be sanity-checked by eye. These are
        # the rows closest to the live part of the board, so if the rule is
        # wrong anywhere it is most expensive here.
        sample = sorted(retirees,
                        key=lambda p: BA._num(p.get("overall_rank")) or 10 ** 9)[:15]
        print("     nearest the live board (overall_rank, name, pos, years_exp):")
        for p in sample:
            print("       %-7s %-22s %-4s exp=%s" % (
                p.get("overall_rank"), p.get("name"), p.get("position"),
                p.get("years_exp")))

    # ── 2. REPLACEMENT SENSITIVITY on this exact board ──────────────────────
    # Mirrors test_replacement_sensitivity.py's scan and NAMES THE ARM.
    # Replacement is by construction the count-th ranked player scaled, so
    # both arms are derivable from the allocation:
    #   SMOOTH (allocation holds): move = base x pct, exactly.
    #   STEP  (a flex slot flips): step = RB[new] x (1+pct) - RB[old] x (1+pct-0.005).
    # The old message here hardcoded the STEP arm's sign as "the pinned
    # expectation" and misdiagnosed a correct SMOOTH board (run 31926152660).
    def scaled(pct):
        return [dict(p, proj_mean=p["proj_mean"] * (1 + pct))
                if p.get("position") == "RB" else p for p in pool]

    pool = [p for p in players if p.get("position") and p.get("proj_mean") is not None]
    cfg = {"teams": board["league"]["teams"], "starters": board["league"]["starters"]}
    base, base_diag = vorp.replacement_levels(pool, cfg)
    base_counts = base_diag["starter_counts"]
    base_rb = base_counts["RB"]
    rb_ranked = sorted((p["proj_mean"] for p in pool if p["position"] == "RB"),
                       reverse=True)

    # ── KEEPER SLATE, ADDED 2026-08-20 ──────────────────────────────────────
    #
    # Three freeze/keeper controls refused a board on 2026-08-20 and this tool
    # printed NOTHING about keepers, so the refusal was unreadable from outside
    # CI -- the candidate board is not downloadable from every sandbox (Azure
    # blob answers 403 at CONNECT from mine), so "look at the artifact" is not
    # always available. A refusal one day before KEEPER LOCK that cannot say
    # what the keeper state was is the worst possible time for that gap.
    #
    # NOTHING IS SUPPRESSED HERE. The controls still refuse. This only makes
    # the refusal legible.
    slate = board.get("keeper_slate") or {}
    print("\n-- keeper slate on the CANDIDATE board (what the freeze controls read):")
    if not slate:
        print("   keeper_slate ABSENT ENTIRELY — that alone fails "
              "test_control_the_real_board_still_reports_the_lock_as_not_passed,")
        print("   because .get('keeper_lock_passed') returns None, and the "
              "control asserts `is False`.")
    else:
        for k in ("keeper_lock_passed", "status", "confirmed", "teams_expected",
                  "teams_designated", "teams_placed", "placements_present"):
            if k in slate:
                print("   %-22s %r" % (k, slate[k]))
        if "keeper_lock_passed" not in slate:
            print("   MISSING: keeper_lock_passed — the control asserts `is False`, "
                  "and a missing key is None, which is not False.")
        for k in ("undesignated_teams", "mismatches"):
            if slate.get(k):
                print("   %-22s %r" % (k, slate[k]))

    print("\n-- replacement sensitivity (same scan as the characterization test):")
    print("   base RB replacement:   %.4f   (allocation: %r, flex slots: %r)" % (
        base["RB"], base_counts, base_diag["flex_slots_allocated"]))

    # The legacy +2% probe, kept so this log stays comparable with earlier
    # runs — but its arm is now NAMED instead of judged against one sign.
    bumped, bumped_diag = vorp.replacement_levels(scaled(0.02), cfg)
    move = bumped["RB"] - base["RB"]
    if bumped_diag["starter_counts"]["RB"] == base_rb:
        print("   +2%% probe: %.4f, move %+0.2f — ARM: SMOOTH. Allocation held "
              "(%d RB starters), so the move IS base x 0.02 = %+0.2f by "
              "construction: correct arithmetic, NOT a failure."
              % (bumped["RB"], move, base_rb, base["RB"] * 0.02))
        if base_rb < len(rb_ranked):
            next_rb = rb_ranked[base_rb] * 1.02
            print("   +2%% boundary check: next RB up scaled = %.4f — the flex "
                  "boundary was not crossed at this coordinate." % next_rb)
    else:
        print("   +2%% probe: %.4f, move %+0.2f — ARM: STEP. Allocation moved "
              "%d -> %d RB starters at or below +2%%."
              % (bumped["RB"], move, base_rb, bumped_diag["starter_counts"]["RB"]))

    # Locate the flip the way the test does, and show both arms' derivations.
    flip = None
    prev_rep = base["RB"]
    for i in range(1, 21):                       # +0.5% .. +10.0%
        pct = i * 0.005
        rep, diag = vorp.replacement_levels(scaled(pct), cfg)
        if diag["starter_counts"]["RB"] != base_rb:
            flip = (pct, rep["RB"], diag["starter_counts"]["RB"], prev_rep)
            break
        prev_rep = rep["RB"]

    if flip is None:
        print("   scan +0.5%%..+10%%: NO FLIP — replacement is smooth in the "
              "inputs on this board. The characterization test "
              "(test_a_within_error_projection_shift_moves_replacement_by_a_step) "
              "FAILS here by design: the step regime it records has vanished.")
    else:
        pct, flip_rep, flip_rb, rep_before = flip
        gap = rb_ranked[base_rb - 1] - rb_ranked[flip_rb - 1]
        smooth_inc = rb_ranked[base_rb - 1] * 0.005
        derived_step = -gap * (1 + pct) + smooth_inc
        print("   scan +0.5%%..+10%%: FLIP at +%.1f%% — allocation %d -> %d RB "
              "starters; measured step %+0.2f (from %.2f to %.2f)"
              % (pct * 100, base_rb, flip_rb, flip_rep - rep_before,
                 rep_before, flip_rep))
        print("   derived from the allocation: -gap x (1+pct) + smooth_inc = "
              "-%.2f x %.3f + %.2f = %+0.2f  (gap RB%d->RB%d; smooth "
              "increment %.2f/0.5%%)"
              % (gap, 1 + pct, smooth_inc, derived_step, base_rb, flip_rb,
                 smooth_inc))
        # ⚠️ CORRECTED 2026-08-20. THIS BLOCK BROKE THIS FILE'S OWN HEADER RULE
        # — "MEASURES, NEVER REIMPLEMENTS ... not a second implementation that
        # can drift from the first" — and then drifted, on the worst possible
        # night.
        #
        # It used to read HOLD only when the step was DOWN and larger than one
        # smooth increment. That was the characterization test's rule when this
        # was written; the test has had THREE regimes since 2026-08-19, because
        # `step == -g + s` forces a different (still exact) property depending
        # on how the crossed gap compares to one increment. On run 32425450897
        # this printed "the characterization test's properties DO NOT HOLD on
        # this board" while test_replacement_sensitivity PASSED — a false alarm
        # printed beside six real failures, on a refused rebuild two days
        # before the draft. A diagnosis tool that invents a seventh problem is
        # worse than one that says nothing.
        #
        # The partition below is the test's, derived from the same identity, so
        # the two can only disagree if someone edits one without the other —
        # which `test_the_diagnosis_tool_agrees_with_the_test_it_diagnoses`
        # now forbids.
        step_meas = flip_rep - rep_before
        g = gap * (1 + pct)
        s = smooth_inc
        if g > 2 * s:
            regime = "DOMINANT GAP (g > 2s)"
            holds = step_meas < 0 and -step_meas > s
            expect = "step DOWN, larger than one increment"
        elif g > s:
            regime = "GAP EXCEEDS ONE INCREMENT (s < g <= 2s)"
            holds = step_meas < 0 and -step_meas <= s + 1e-9
            expect = "step DOWN, no larger than one increment"
        else:
            regime = "SMALL GAP (g <= s)"
            holds = -1e-9 <= step_meas <= s + 1e-9
            expect = "step UP, no larger than one increment"
        print("   regime: %s — the identity requires %s" % (regime, expect))
        print("   verdict: flip exists, direction %s, %s — the "
              "characterization test's properties %s on this board."
              % ("DOWN (RB gained slots)" if step_meas < 0 else "UP",
                 "discontinuous" if abs(step_meas) > s else "within smooth drift",
                 "HOLD" if holds else "DO NOT HOLD"))
        if holds:
            print("   (so replacement sensitivity is NOT why a rebuild was "
                  "refused — look elsewhere in the failure list)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
