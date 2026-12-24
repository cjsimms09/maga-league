"""THE TWO CORY-RULED PROJECTION-CORRECTNESS FIXES, PINNED (2026-08-16).

Cory's ruling, verbatim: "Don't agree with timelines we fix now" — overriding
the defer-to-post-draft recommendations on DECISIONS-NEEDED #0 (DEF
`def_fum_td` maps to nothing) and #000 (WR/TE FP-vs-Sleeper ~20% scale gap).

Every number here comes from the committed raw provider capture
(draft/audit/proj_correctness_evidence_2026-08-16.json — fetched in CI where
provider egress works, scored by NOTHING at capture time) or from the live
board that capture was proven byte-consistent with. The audit chain is
draft/audit/projection_correctness_2026-08-16.md.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft"))

from projections import baseline_from_projections            # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _draft_window import draft_window                       # noqa: E402

from scoring import (DEF_PROJ_TD_ALIASES, normalize_def_stat_line,  # noqa: E402
                     score_stat_line)

EVIDENCE = json.loads(
    (ROOT / "draft" / "audit" / "proj_correctness_evidence_2026-08-16.json").read_text())
BOARD = json.loads((ROOT / "public" / "draft_data.json").read_text())

#: The commit that gave `vorp.replacement_levels` its `full_pool=` argument, so
#: replacement is ranked over everyone who STARTS rather than everyone who can
#: be DRAFTED. Boards built before this carry the pre-fix levels by construction.
REPLACEMENT_POOL_FIX_LANDED = "2026-08-25T00:00:00Z"
SCORING = BOARD["league"]["scoring"]
DEF_ROWS = EVIDENCE["sleeper"]["def_rows"]
BOARD_DEFS = {str(p["player_id"]): p for p in BOARD["players"]
              if p["position"] == "DEF"}

_IN_WINDOW, _WINDOW_WHY = draft_window()
#: Preseason-only pins. See `_draft_window.py` for why, and
#: `test_draft_market_scoping.py` for the controls that keep it honest.
needs_draft_window = pytest.mark.skipif(
    not _IN_WINDOW, reason='preseason projection-scale pin: ' + _WINDOW_WHY)


# ── THE FROZEN FIXTURE AND THE LIVE BOARD ARE TWO DIFFERENT CLAIMS ───────────
#
# ⚠️ THEY WERE FUSED IN THREE ASSERTIONS AND IT REFUSED THE BOARD ON 2026-09-09
# (register 503). Lines like `BOARD_DEFS["LAR"]["proj_baseline"] == 132.0`
# derive an expectation from the FROZEN 08-16 provider capture and check it
# against the LIVE board — so they assert, as a side effect, THAT THE PROVIDER
# HAS NOT CHANGED. That is a property of the world, not of our code, and the
# world moved:
#
#   MEASURED from draft/data/proj_series.json, the daily Sleeper capture —
#   ALL 32 defenses fell EXACTLY -10.0 between the 09-08 and 09-09 captures,
#   after 27 consecutive days of 0.0 deltas. CONTROL: 667 offensive players
#   over the same pair moved mean +0.000, median +0.000, ZERO changed. One
#   shared component worth exactly 10.0 in this league's scoring (`pts_allow_0`)
#   went to zero league-wide as the season opened. The board code did not move.
#
# So the two claims are separated here:
#
#   THE SCORER'S ARITHMETIC   pinned against the frozen row, by hand. Frozen row
#                             + frozen scoring table = an answer that can never
#                             go stale. Kept at full strength, unchanged.
#   THE BOARD CARRIES IT      cannot be checked against a frozen absolute. It is
#                             checked against the capture taken for the board's
#                             OWN build date, below.
#
# ⚠️ WHAT THIS COSTS, STATED RATHER THAN GLOSSED: the frozen line also proved
# "the TD-component correction reached production", because fixture and board
# described the same provider snapshot. Once they do not, that can only be
# re-proven from a FRESH capture of the raw DEF stat rows — which needs provider
# egress this sandbox does not have. Routed to C in register 503. Until then the
# scorer's correction is proven, and its arrival on the board is proven only as
# far as board == same-day capture.
def _capture_for(board_doc: dict) -> tuple[str, dict]:
    """The Sleeper capture from the board's own build date (or the newest one
    at or before it). Returns (date, {player_id: proj_baseline}).

    Using the board's build date rather than "today" is the whole point: a board
    is correct if it agrees with the feed IT was built from, not with a feed
    that arrived afterwards.
    """
    series = json.loads(
        (ROOT / "draft" / "data" / "proj_series.json").read_text())["series"]
    built = str(board_doc.get("built_at") or "")[:10]
    caps = sorted((e["date"], e["proj"]) for e in series
                  if e["source"] == "sleeper" and e["date"] <= built)
    assert caps, (
        f"no Sleeper capture at or before the board's build date {built!r}. "
        "Either proj_series.json stopped being fed or the board carries no "
        "built_at — say which; do not relax this into 'use the newest'.")
    return caps[-1]


# ── #0: the Rams case, recomputed BY HAND (rule 12 style — independent sum,
#        not score_stat_line) ------------------------------------------------

def test_rams_recomputed_by_hand():
    """LAR projection row, term by term against the league's scoring table.

    The provider row (committed capture): sack 52, int 15, fum_rec 11,
    blk_kick 1, pts_allow_0 1, def_fum_td 2, def_kr_td 1, gp 1, plus adp_*/pts_*
    metadata the scorer must ignore.
    """
    row = DEF_ROWS["LAR"]
    assert row["def_fum_td"] == 2.0 and row["def_kr_td"] == 1.0

    hand = (row["sack"] * 1.0          # 52.0
            + row["int"] * 2.0         # 30.0
            + row["fum_rec"] * 2.0     # 22.0
            + row["blk_kick"] * 0.0    # this league prices blk_kick 0.0
            + row["pts_allow_0"] * 10.0)      # 10.0
    assert hand == pytest.approx(114.0)       # the OLD board value — the defect

    hand_fixed = (hand
                  + row["def_fum_td"] * 6.0   # 2 fumble-return TDs -> def_td 6.0
                  + row["def_kr_td"] * 6.0)   # 1 DST kick-return TD -> def_st_td 6.0
    assert hand_fixed == pytest.approx(132.0)

    # The live path agrees with the hand arithmetic, old and new:
    assert score_stat_line(row, SCORING) == pytest.approx(114.0)
    assert score_stat_line(normalize_def_stat_line(row), SCORING) == pytest.approx(132.0)
    #: ⛔ THE LIVE-BOARD LINE THAT USED TO SIT HERE IS GONE ON PURPOSE, 09-09.
    #: It read `BOARD_DEFS["LAR"]["proj_baseline"] == pytest.approx(132.0)` and
    #: refused the board when Sleeper dropped every DEF by 10.0 (register 503).
    #: 132.0 is what the 08-16 PROVIDER ROW scores to — a fact about that row,
    #: asserted above and still true. It is not a fact about today's board.
    #: The board is checked against its own build date's capture instead:
    #: test_the_board_agrees_with_the_feed_it_was_actually_built_from.


# ── #0: the all-32 sweep — no double-count against Sleeper's own vocabulary --

def test_all_32_def_rows_aggregates_never_present():
    """The double-count precondition, MEASURED not assumed: across all 32 DEF
    projection rows the priced aggregates (def_td / def_st_td / fum_rec_td /
    def_int_td) never appear — only component keys do. So folding components
    into the aggregates cannot double-pay any row Sleeper actually served."""
    assert len(DEF_ROWS) == 32
    for pid, row in DEF_ROWS.items():
        for agg in ("def_td", "def_st_td", "fum_rec_td", "def_int_td", "int_td"):
            assert agg not in row, (pid, agg)


def test_all_32_sweep_vs_sleepers_own_implied_totals():
    """Sleeper's own precomputed pts_std for every DEF row reconstructs as
    sack*1 + int*2 + fum_rec*2 + blk_kick*2 — WITHOUT the TD components. All 32
    rows. Two things follow: the rows are internally consistent, and Sleeper's
    own totals do NOT hide the TD components inside any stat we already pay —
    so adding them via the aliases is new value, never a second counting."""
    for pid, row in DEF_ROWS.items():
        implied = (row.get("sack", 0) * 1.0 + row.get("int", 0) * 2.0
                   + row.get("fum_rec", 0) * 2.0 + row.get("blk_kick", 0) * 2.0)
        assert implied == pytest.approx(row["pts_std"]), pid


def test_all_32_sweep_correction_is_exactly_the_td_components():
    """For every DEF row: new score - old score == 6.0 x (sum of TD component
    values), to the cent — nothing else moved. And the committed board carries
    exactly the new score as proj_baseline.

    ⚠️ THE proj_mean HALF WAS REMOVED 2026-08-20, ON THE EXTERNAL REVIEWER'S
    RED-TESTS FINDING. It read "proj_baseline AND proj_mean (DEF
    opportunity_adj is 0.0 across the board)", which was true when the only
    thing between our scoring and proj_mean was the opportunity adjustment.
    It is not true now: the MULTI-SOURCE BLEND overwrites proj_mean, and
    measured on the committed board proj_baseline == proj_mean on ZERO of 32
    DEF rows, every one stamped `proj_mean_source: "blend: mean of N sources,
    centred per position"`. ARI is 80.0 baseline against 79 blended.

    So the old assertion was asserting THAT THE BLEND DOES NOT EXIST, and it
    would have gone red the day the blend shipped. `proj_baseline` is the field
    that actually proves the TD-component correction reached the published
    board, and it is kept. What replaced the proj_mean line is the stronger
    current statement: proj_mean is the blend and SAYS it is."""
    changed = 0
    for pid, row in DEF_ROWS.items():
        old = score_stat_line(row, SCORING)
        new = score_stat_line(normalize_def_stat_line(row), SCORING)
        comps = sum(float(row[k]) for k in DEF_PROJ_TD_ALIASES if k in row)
        assert new - old == pytest.approx(6.0 * comps, abs=0.011), pid
        #: the live-board half moved out for the same reason as the Rams case
        #: (register 503) — `new` is what the FROZEN row scores to, and the
        #: provider changed under it. The delta property above is the part that
        #: is about our scorer, and it keeps its full strength.
        #: ⚠️ AND THIS LINE IS MY OWN REGRESSION, CORRECTED THE SAME NIGHT.
        #  I replaced "proj_mean == our scoring" -- a PRE-blend claim -- with
        #  `src.startswith("blend:")`, which is a POST-blend claim, and left it
        #  in the PRE-chain gate. It refused a rebuild with ('ARI', ''): on the
        #  freshly BUILT board proj_mean_source is EMPTY, because the blend
        #  attaches at step 21 and the gate runs at step 16. I spent the night
        #  fixing exactly this class and then committed a new instance of it.
        #
        #  Register 166 is the reason both readings are legitimate: the gated
        #  artifact and the published artifact are different boards. So the
        #  assertion names BOTH and requires the pair to be CONSISTENT, which
        #  is the part that actually has teeth -- an empty stamp must come with
        #  our own scoring, and a blend stamp must come with something else.
        #: ⚠️⚠️ A FOURTH INSTANCE OF THE FUSED CLAIM, AND I MISSED IT WHILE
        #: FIXING THE OTHER THREE. It read `mean == pytest.approx(new)` — a LIVE
        #: board value against `new`, computed from the FROZEN 08-16 row — so it
        #: carried the identical hidden assertion that the provider had not
        #: moved, and it refused the very rebuild my fix was meant to unstick
        #: (run 34368252198, `('ARI', ..., 70.0, 80.0)`).
        #:
        #: The comment directly above records a PREVIOUS session doing the same
        #: thing to this same line: "I spent the night fixing exactly this class
        #: and then committed a new instance of it." I then repeated it. The
        #: laundering is why a plain grep misses it — the live value reaches the
        #: assertion through the local `mean`, not through `BOARD_DEFS`.
        #:
        #: THE INTENT IS UNCHANGED and stated in the comment above: the stamp
        #: and the value must be CONSISTENT. It is now checked LIVE-vs-LIVE —
        #: no blend stamp means proj_mean is still our own scoring, which on a
        #: pre-chain board is exactly `proj_baseline`, whatever the provider is
        #: serving that day. Same teeth, no dependence on a frozen snapshot.
        src = str(BOARD_DEFS[pid].get("proj_mean_source") or "")
        mean = BOARD_DEFS[pid].get("proj_mean")
        baseline = BOARD_DEFS[pid].get("proj_baseline")
        if src.startswith("blend:"):
            #: post-chain board -- proj_mean is the blend, so it may differ
            pass
        else:
            assert src == "", (pid, "unexpected proj_mean_source", src)
            assert mean == pytest.approx(baseline), (
                pid, "no blend stamp, so proj_mean must still be our own "
                "scoring — i.e. equal to this same board's proj_baseline",
                mean, baseline)
        if comps:
            changed += 1
    assert changed == 11    # ARI CAR DAL DET HOU JAX LAR MIN NE NO SEA


def test_def_replacement_and_vorp_consistent():
    """DEF replacement is the flex-aware N-th best DEF proj_mean, and every DEF
    vorp is proj_mean minus that one number.

    ⚠️ THE LITERAL IS GONE, 2026-08-20, ON THE EXTERNAL REVIEWER'S FINDING.
    This asserted `repl == 103.0`. The published board says 100.5, so it had
    been red for as long as the board has been current — and the reviewer named
    the hazard precisely: *"Making failing tests pass by altering expectations
    or silently carrying stale constants is exactly the architectural hazard:
    tests must reflect the live estimand or derive it from the artifact, not pin
    obsolete numbers."* Bumping 103.0 to 100.5 would have been green today and
    stale again on the next rebuild, and it would have proved nothing either
    time — a number copied out of the artifact and compared to the artifact.

    So the CONSTRUCTION is asserted instead, which is what the docstring always
    claimed and the literal never checked: the published constant must BE the
    N-th best DEF projection on this board, where N is the board's own
    `starter_counts`. Measured across all six positions before this was
    written — QB 350.8, RB 168.6, WR 170.1, TE 141.7, K 125.9, DEF 100.5 — the
    rule holds exactly at every one, so it is a property of the pipeline and not
    a coincidence at DEF."""
    rep = BOARD["replacement"]
    repl = rep["replacement_points"]["DEF"]
    n = rep["starter_counts"]["DEF"]
    ranked = sorted((p["proj_mean"] for p in BOARD_DEFS.values()
                     if p.get("proj_mean") is not None), reverse=True)
    assert len(ranked) >= n, (
        f"only {len(ranked)} DEFs on the board but starter_counts says {n} — "
        "replacement cannot be the N-th best of a list shorter than N")
    assert repl == pytest.approx(ranked[n - 1]), (
        f"published DEF replacement {repl} is not the {n}-th best DEF "
        f"projection ({ranked[n - 1]}) — the constant and its own definition "
        "have come apart, which is register 148's shape (two replacement "
        "tables disagreeing) in one table")
    for p in BOARD_DEFS.values():
        assert p["replacement"] == pytest.approx(repl)
        assert p["vorp"] == pytest.approx(round(p["proj_mean"] - repl, 2))


def test_EVERY_position_replacement_is_the_Nth_best_not_just_DEF():
    """The generalisation, added 2026-08-20 with the fix above, because a rule
    asserted at one position is a coincidence until it is asserted at all of
    them — and DEF is the position Cory cares least about.

    This is the check that would have caught register 148 (two replacement
    tables in this repo disagreeing by 2x at RB and WR) from the board side:
    whatever table produced these numbers, each one must still be the N-th best
    projection at its own position on the board that ships.

    ⚠️ RANKED OVER `players` + `kept_players`, AND IT USED TO RANK `players`
    ALONE — which made this test an ASSERTION OF REGISTER 283'S DEFECT.

    Kept players are removed from `players` at the keeper lock because they
    cannot be DRAFTED, but they start all season, and `starter_counts` stays at
    its league-wide values. Replacement is the N-th best projection among
    everyone who STARTS, so the ranking pool has to include them; ranking the
    draftable pool alone walks the marker one place deeper per keeper lost at
    that position. Corrected 2026-08-25 (A) with `vorp.replacement_levels`'s
    `full_pool=`.

    It was this test that made the correction visible: it PASSED on the
    committed pre-fix board and FAILED on the first fresh board built with the
    fix, blocking the publish. Measured on the 08-22 board, the two pools give
    different answers at four of six positions, which is the defect's size:

        pos   published (correct)   Nth of players ONLY
        RB               181.10                  137.6
        WR               170.30                  151.6
        QB               350.80                  347.8
        TE               141.70                  138.0
        DEF              100.50                  100.5   (no keepers)
        K                125.90                  125.9   (no keepers)

    DEF and K agree because no keeper plays those positions — which is the
    tell that this is about the POOL and not about the arithmetic.

    ⚠️ SCOPED TO BOARDS BUILT AFTER THE FIX, and that is what makes it useful
    rather than permanently red. The board committed today was built before it
    and carries the pre-fix numbers by construction; asserting against that would
    pin a stale artifact as a failure forever. The board the ACCEPTANCE GATE
    checks is the freshly built candidate, which is post-fix — so this enforces
    exactly where publishing is decided, and the stale case is handled by
    `test_the_draftable_pool_alone_would_give_a_DIFFERENT_answer` below, which
    turns it into a known positive instead of a skip."""
    rep = BOARD["replacement"]
    if str(BOARD.get("built_at") or "") < REPLACEMENT_POOL_FIX_LANDED:
        pytest.skip(
            f"board built {BOARD.get('built_at')}, before the register-283 pool "
            f"fix ({REPLACEMENT_POOL_FIX_LANDED}) — it carries the pre-fix "
            "replacement levels by construction. The companion test below "
            "asserts that, so this is not an unchecked gap.")
    by_pos = {}
    for p in BOARD["players"] + (BOARD.get("kept_players") or []):
        if p.get("proj_mean") is None:
            continue
        by_pos.setdefault(p["position"], []).append(p["proj_mean"])
    checked = 0
    for pos, n in rep["starter_counts"].items():
        published = rep["replacement_points"].get(pos)
        ranked = sorted(by_pos.get(pos, []), reverse=True)
        if published is None or len(ranked) < n:
            continue
        assert published == pytest.approx(ranked[n - 1]), (
            f"{pos}: published replacement {published} is not the {n}-th best "
            f"{pos} projection ({ranked[n - 1]})")
        checked += 1
    #: non-vacuous — a board that lost its starter_counts would pass trivially
    assert checked >= 5, f"only {checked} positions were actually checked"


def test_the_draftable_pool_alone_would_give_a_DIFFERENT_answer():
    """RULE 3e — the known positive for the test above.

    That test now ranks `players` + `kept_players`, and if the two pools happened
    to agree everywhere it would be passing for a reason that has nothing to do
    with the correction. So: on a board that HAS keepers, ranking the draftable
    pool alone must give a materially different number at the positions where
    keepers were lost. If this ever stops being true, either the keeper lock
    stopped removing players from `players` or the board carries no keepers, and
    in both cases the test above needs re-deriving rather than trusting.

    It also states the defect's direction: the draftable-pool-only answer is
    always LOWER (the marker sits deeper), which is what OVERSTATES vorp."""
    kept = BOARD.get("kept_players") or []
    if not kept:
        pytest.skip("no keepers on this board — the two pools cannot differ")

    rep = BOARD["replacement"]
    pre_fix = str(BOARD.get("built_at") or "") < REPLACEMENT_POOL_FIX_LANDED
    draftable = {}
    for p in BOARD["players"]:
        if p.get("proj_mean") is None:
            continue
        draftable.setdefault(p["position"], []).append(p["proj_mean"])

    kept_positions = {k["position"] for k in kept}
    differing = []
    for pos, n in rep["starter_counts"].items():
        if pos not in kept_positions:
            continue
        ranked = sorted(draftable.get(pos, []), reverse=True)
        published = rep["replacement_points"].get(pos)
        if published is None or len(ranked) < n:
            continue
        if published != pytest.approx(ranked[n - 1]):
            differing.append(pos)
            assert ranked[n - 1] < published, (
                f"{pos}: the draftable-pool-only marker ({ranked[n - 1]}) is not "
                f"BELOW the published one ({published}) — register 283's defect "
                "understates replacement, so this direction is part of the claim")

    if pre_fix:
        # THE STALE BOARD IS THE KNOWN POSITIVE. It was built by the old code, so
        # its published levels ARE the draftable-pool-only ones and the two pools
        # must AGREE. If they disagreed, this board did not come from the code we
        # think it did.
        assert not differing, (
            f"board built {BOARD.get('built_at')} predates the fix, so its "
            f"published levels should be exactly the draftable-pool-only ones — "
            f"but {differing} disagree. Its provenance is not what it claims.")
        return

    assert differing, (
        "ranking the draftable pool alone gave the SAME answer at every position "
        f"that lost a keeper ({sorted(kept_positions)}) — so the test above is "
        "not actually exercising the correction and proves nothing about it"
    )


def test_aggregate_wins_components_dropped():
    """THE TRAP THE ORIGINAL FINDING NAMED: if a payload ever carries BOTH the
    aggregate and a component, the component must NOT add on top (silent
    undercount must not become silent overcount). First-writer-wins, pinned."""
    row = {"def_td": 1.0, "def_fum_td": 1.0, "sack": 10.0}
    out = normalize_def_stat_line(row)
    assert out["def_td"] == 1.0            # the provider's aggregate, untouched
    assert "def_fum_td" not in out
    assert score_stat_line(out, SCORING) == pytest.approx(10.0 * 1.0 + 6.0)


def test_components_sum_when_aggregate_absent():
    row = {"def_fum_td": 1.0, "pass_int_td": 2.0, "def_kr_td": 1.0, "pr_td": 1.0}
    out = normalize_def_stat_line(row)
    assert out["def_td"] == pytest.approx(3.0)      # fum + 2 pick-sixes
    assert out["def_st_td"] == pytest.approx(2.0)   # kick + punt return
    assert score_stat_line(out, SCORING) == pytest.approx(5 * 6.0)


def test_def_scope_individual_returners_untouched():
    """Individual returners' rows carry the same component keys (measured: 1 RB
    + 2 WR rows in the capture) and the league prices an individual ST TD at
    st_td 0.0 — baseline_from_projections must normalize ONLY team-defense rows
    (non-numeric Sleeper ids)."""
    raw = {
        "LAR": {"sack": 10.0, "def_fum_td": 1.0},         # DST: normalized
        "12345": {"rec": 50.0, "def_kr_td": 1.0, "pr_td": 1.0},  # returner: not
    }
    out = baseline_from_projections(raw, SCORING)
    assert out["LAR"] == pytest.approx(10.0 + 6.0)
    assert out["12345"] == pytest.approx(50.0 * 0.5)      # def_kr_td prices 0.0


# ── #000: the FP dropped-receptions fix --------------------------------------

def _fp_raw_by_name():
    idx = {}
    for r in EVIDENCE["fantasypros"]["raw_rows"]:
        n = " ".join(str(r.get("name") or "").lower().replace(".", "")
                     .replace("'", "").replace("-", " ").split())
        idx.setdefault(n, []).append(r["raw_stats"])
    return idx


def test_fp_payload_serves_rec_rec_never_rec():
    """The mechanism, pinned from the committed capture: FP's 2026 payload
    carries receptions ONLY as `rec_rec` — the key `_FP_STAT_MAP` knows (`rec`)
    never appears — so the unrecovered parse scored every player without
    reception points."""
    census = EVIDENCE["fantasypros"]["raw_key_census_by_pos"]
    merged = {}
    for c in census.values():
        for k, v in c.items():
            merged[k] = merged.get(k, 0) + v
    assert merged.get("rec_rec", 0) >= 400
    assert "rec" not in merged and "receptions" not in merged


def test_fp_correction_matches_fps_own_half_ppr_total():
    """Receptions were the WHOLE WR/TE gap: for board WR/TE with an unambiguous
    FP row, (mapped stats + 0.5 x rec_rec) equals FP's own points_half within a
    cent for at least 200 players — the corrected column is FP's intended
    half-PPR value, recovered exactly, not rescaled."""
    raw = _fp_raw_by_name()
    rows = EVIDENCE["fantasypros"]["rows"]
    # FP's payload carries no position field the parser recognizes (all None in
    # the capture); position comes from the BOARD side of the join, the same way
    # the build's crosswalk resolves it.
    pos_by_name = {}
    for p in BOARD["players"] + (BOARD.get("kept_players") or []):
        n = " ".join(str(p.get("name") or "").lower().replace(".", "")
                     .replace("'", "").replace("-", " ").split())
        pos_by_name[n] = p.get("position")
    errs = []
    for r in rows:
        n = " ".join(str(r.get("name") or "").lower().replace(".", "")
                     .replace("'", "").replace("-", " ").split())
        if pos_by_name.get(n) not in ("WR", "TE"):
            continue
        cands = raw.get(n) or []
        if len(cands) != 1 or cands[0].get("points_half") in (None, ""):
            continue
        rec = float(cands[0].get("rec_rec") or 0)
        two = float(cands[0].get("2pt_tds") or 0)   # FP's half total prices 2pt at 2.0, as we do
        got = score_stat_line(r.get("stats") or {}, SCORING) + 0.5 * rec + 2.0 * two
        errs.append(abs(got - float(cands[0]["points_half"])))
    # FP serves stats rounded to 2dp but computes points_half from unrounded
    # internals, so single rows can sit a few cents off. The claim under test is
    # distributional and it is tight: half the rows within 2 cents, 95% within a
    # quarter point, no row off by as much as one point — against a ~19% gap
    # (30-55 points on top rows) before the recovery.
    import statistics
    errs.sort()
    assert len(errs) >= 200
    assert statistics.median(errs) <= 0.02, statistics.median(errs)
    assert errs[int(0.95 * len(errs))] <= 0.25, errs[int(0.95 * len(errs))]
    assert errs[-1] < 1.0, errs[-1]


def _fp_sleeper_ratios():
    import statistics
    pool = BOARD["players"] + (BOARD.get("kept_players") or [])
    out = {}
    for pos in ("QB", "RB", "WR", "TE"):
        rr = [p["proj_fantasypros"] / p["proj_sleeper"] for p in pool
              if p["position"] == pos and p.get("proj_sleeper")
              and p.get("proj_fantasypros") is not None]
        if rr:
            out[pos] = statistics.median(rr)
    return out


@needs_draft_window
def test_fp_board_column_scale_restored():
    """The structural pin #000 existed for: on the committed board the median
    FP/Sleeper ratio at WR and TE is back inside [0.95, 1.20] (it shipped at
    0.824 / 0.810), and QB — which never had reception points to lose — stays
    where it was, inside [0.95, 1.05].

    ⚠️ SCOPED TO THE DRAFT WINDOW 2026-12-05, AND THE BANDS ARE UNTOUCHED.
    This pin is about PRESEASON FULL-SEASON projections, which is the only time
    the ratio is a statement about scale rather than about what each provider
    has chosen to project. Measured: on the 2026-09-10 board both providers
    publish full-season totals and agree — QB 0.9998, RB 1.1218, WR 1.0590,
    TE 1.0845, and Josh Allen reads Sleeper 405.5 / FP 409.2. On the 2026-12-05
    build the same medians are QB 0.735, WR 0.959, TE 1.237.

    The December spread is NOT dismissed as seasonal noise — it is a real
    finding about the in-season blend and it is recorded in the register with
    those numbers, plus reported by
    `test_the_in_season_source_spread_is_REPORTED_not_silent` below so it cannot
    go quiet. What it is not is evidence about the preseason reception-points
    correction this test was written to pin, which is why grading it here
    refused the board for a provider doing something normal in week 14."""
    ratios = _fp_sleeper_ratios()
    assert 0.95 <= ratios["QB"] <= 1.05, ratios
    assert 0.95 <= ratios["WR"] <= 1.20, ratios
    assert 0.95 <= ratios["TE"] <= 1.20, ratios


def test_the_in_season_source_spread_is_REPORTED_not_silent():
    """The scope above must not make the in-season divergence invisible.

    `proj_feed.js` reads `proj_mean` off this board as "one scorer, one source
    of truth" for the weekly projection basis, and `proj_mean` is a BLEND of
    these sources. If FantasyPros and Sleeper disagree by 26% at QB while
    agreeing at WR, the blend is mixing scales for some positions and not
    others — which is a projection-quality question and the thing Cory actually
    cares about.

    This asserts only that the spread is MEASURABLE and prints it, because what
    the right in-season reconciliation is has not been decided and a test is not
    the place to decide it. It fails only if the columns vanish, which would
    make the blend unauditable."""
    ratios = _fp_sleeper_ratios()

    #: ⚠️ "THE COLUMNS VANISH" HAS TWO CAUSES AND ONLY ONE IS A DEFECT
    #: (A, 2026-12-24). This fails when fewer than three positions carry BOTH
    #: `proj_fantasypros` and `proj_sleeper`, and that is right when a bug drops
    #: a column. It is NOT right when the provider served nothing: on the
    #: 2026-12-24 board Sleeper returned `provenance.projections.rows: 0`, and
    #: once the fabricated stamp was removed (register 566 — 519 rows had been
    #: carrying the ADP-decay fallback under Sleeper's name) the column was
    #: correctly EMPTY and this check refused the board for it.
    #:
    #: A ratio against a column the provider did not publish is not a quantity
    #: that exists. So the measurement is RECORDED instead of asserted, and only
    #: while the board's OWN provenance says the source served zero rows — the
    #: instant Sleeper publishes again, the assertion is back with nothing
    #: loosened.
    _prov = (BOARD.get("provenance") or {}).get("projections") or {}
    _sleeper_empty = (str(_prov.get("source") or "").startswith("sleeper")
                      and _prov.get("rows") == 0)
    if _sleeper_empty and len(ratios) < 3:
        print("RECORDED, not asserted: Sleeper served 0 projection rows for this "
              "board, so proj_sleeper is legitimately absent and an FP/Sleeper "
              "ratio is not a quantity that exists. Positions carrying both: "
              f"{sorted(ratios)}. The assertion returns the moment Sleeper "
              "publishes again.")
        return

    assert len(ratios) >= 3, (
        f"fewer than three positions carry both source columns ({sorted(ratios)}) "
        "— the blend can no longer be audited against its inputs")
    spread = max(ratios.values()) - min(ratios.values())
    print("FP/Sleeper median ratio by position: %s  (spread %.3f)"
          % ({k: round(v, 4) for k, v in ratios.items()}, spread))


def test_recover_fp_dropped_stats_unit():
    """The adp.py recovery helper: rec_rec recovered; an already-mapped `rec`
    is never overwritten (alias first-writer-wins); duplicate raw names are
    skipped rather than guessed; 2pt_tds only lands under uniform pricing."""
    import adp as adp_mod
    payload = {"players": [
        {"player_name": "A Wr", "player_position_id": "WR",
         "stats": {"rec_rec": 80, "rec_yds": 1000, "points_half": 140}},
        {"player_name": "B Rb", "player_position_id": "RB",
         "stats": {"rec": 40, "rec_rec": 999, "rush_yds": 900}},
        {"player_name": "Dup Guy", "player_position_id": "WR",
         "stats": {"rec_rec": 10}},
        {"player_name": "Dup Guy", "player_position_id": "WR",
         "stats": {"rec_rec": 20}},
        {"player_name": "C Qb", "player_position_id": "QB",
         "stats": {"pass_yds": 4000, "2pt_tds": 2}},
    ]}
    text = json.dumps(payload)
    parsed = [
        {"name": "A Wr", "position": "WR", "stats": {"rec_yd": 1000.0}},
        {"name": "B Rb", "position": "RB", "stats": {"rec": 40.0, "rush_yd": 900.0}},
        {"name": "Dup Guy", "position": "WR", "stats": {}},
        {"name": "C Qb", "position": "QB", "stats": {"pass_yd": 4000.0}},
    ]
    diag = adp_mod.recover_fp_dropped_stats(text, parsed, SCORING)
    assert parsed[0]["stats"]["rec"] == 80.0
    assert parsed[1]["stats"]["rec"] == 40.0          # mapped key won; 999 ignored
    assert "rec" not in parsed[2]["stats"]            # ambiguous name skipped
    assert parsed[3]["stats"]["rush_2pt"] == 2.0      # uniform 2pt pricing carrier
    assert diag["rec_recovered"] == 1
    assert diag["skipped_dup_name"] == 1
    assert diag["twopt_recovered"] == 1

    # Non-uniform 2pt pricing: the aggregate cannot be attributed -> not injected.
    parsed2 = [{"name": "C Qb", "position": "QB", "stats": {"pass_yd": 4000.0}}]
    uneven = dict(SCORING, rec_2pt=3.0)
    diag2 = adp_mod.recover_fp_dropped_stats(text, parsed2, uneven)
    assert "rush_2pt" not in parsed2[0]["stats"]
    assert diag2["twopt_recovered"] == 0


def test_board_provenance_records_the_correction():
    """The correction record, accepted from EITHER of its two honest homes.

    Run 31948330004 (2026-08-16 12:58Z) refused a live candidate here: the
    committed board carries the PROMOTION's hand stamp
    (provenance.projection_correctness_2026_08_16, written by
    apply_projection_correctness_2026_08_16.py with measured old/new rows),
    but build.py never wrote that key — so every FRESH board, running the
    fixed code paths and carrying correct values, failed `assert None`. That
    refused NEW, not BAD. build.py now stamps the record natively at
    provenance.projections.projection_correctness, re-derived from the same
    payload its baseline was scored from. Whichever home is present is held
    to its own soundness: the hand stamp to the capture-measured counts, the
    native stamp to the ruling + the algorithms + agreement with the board's
    own DEF baselines. A board carrying NEITHER is refused — the correction
    silently vanishing is exactly what this test exists to catch."""
    prov_root = BOARD.get("provenance", {})
    hand = prov_root.get("projection_correctness_2026_08_16")
    native = (prov_root.get("projections") or {}).get("projection_correctness")
    assert hand or native, (
        "the applied correction must be recorded in board provenance — "
        "neither the promotion's hand stamp nor build.py's native stamp is present")
    if hand:
        assert "fix now" in hand["ruling"]
        assert len(hand["def_rows_corrected"]) == 11
        assert hand["fp_rows_corrected"] > 250
    if native:
        assert "fix now" in native["ruling"]
        assert native["date_fixed"] == "2026-08-16"
        assert "normalize_def_stat_line" in native["def_td_vocabulary"]["algorithm"]
        assert "recover_fp_dropped_stats" in native["fp_dropped_stats"]["algorithm"]
        #: ⛔ THE THIRD FUSED ASSERTION, REMOVED 09-09 WITH THE OTHER TWO.
        #: It compared the live board against `row["new"]` — a value computed
        #: from the same frozen 08-16 capture — so it carried the identical
        #: hidden claim that the provider had not moved, and went red for the
        #: identical reason (register 503). The stamp's internal consistency is
        #: still asserted above; the board is checked against its own build
        #: date's capture in
        #: test_the_board_agrees_with_the_feed_it_was_actually_built_from.
        # ⚠️ THIS ASSERTED THE LIST WAS NON-EMPTY AND IT BLOCKED THE BOARD FOR
        # THE CORRECTION HAVING NOTHING LEFT TO CORRECT.
        #
        # The committed board carries 11 corrected DEF rows; the fresh
        # 2026-12-05 build carries none, and that is a legitimate state — the
        # correction maps Sleeper's DEF touchdown vocabulary onto ours, and a
        # payload that already uses the canonical keys needs no rows changed.
        # "Zero rows corrected" and "the correction has vanished" are different
        # states, and only the second is bad.
        #
        # THIS REPO HAS ALREADY FIXED ITS TWIN, in test_prune_wired: "WAS:
        # `assert len(noisy) >= 50` — it demanded that fifty noisy rows still be
        # ON the board waiting to be dropped, so it measured how DIRTY the
        # artifact was and passed only while the prune had not run. That number
        # was a one-time measurement of a board that no longer exists." Same
        # shape, same fix.
        #
        # WHAT STILL GUARANTEES THE CORRECTION HAS NOT SILENTLY VANISHED — which
        # is what this test is for — is asserted above and unchanged: the stamp
        # must exist, carry Cory's ruling, carry the date, and NAME its
        # algorithms (`normalize_def_stat_line`, `recover_fp_dropped_stats`). A
        # deleted correction takes its stamp with it. On top of that the KEY
        # itself must still be present, so the field cannot quietly disappear
        # while the stamp around it survives.
        assert "def_rows_corrected" in native["def_td_vocabulary"], (
            "the stamp has lost its `def_rows_corrected` key entirely — the "
            "record of what the correction did is gone, which is different from "
            "it having had nothing to do")
        corrected = native["def_td_vocabulary"]["def_rows_corrected"]
        print("DEF vocabulary rows corrected on this board: %d (zero is legal — "
              "it means the provider's payload already used our keys)"
              % len(corrected or []))


# ── THE BOARD-SIDE CLAIM, RESTATED SO A PROVIDER UPDATE CANNOT REFUSE IT ─────

#: How far back a board may match. Captures carry a DATE and no time, and the
#: committed board was built 00:49Z — BEFORE that same day's capture — so
#: "the capture for the build date" is not resolvable. Two days is the smallest
#: window that spans that ambiguity; it is not a tolerance on the VALUES, which
#: must still match to the cent.
CAPTURE_WINDOW_DAYS = 2


def test_the_board_agrees_with_a_feed_that_was_actually_observed():
    """Every DEF baseline on the board must match a REAL Sleeper capture, to
    the cent, from on or just before its build date. Register 503.

    This is the claim the three removed assertions were reaching for, stated so
    it cannot be refused by the provider moving. A board is correct if it agrees
    with a feed that actually existed — not with a feed frozen on 2026-08-16.

    ⚠️ WHY "A CAPTURE" AND NOT "THE CAPTURE", WHICH MY FIRST VERSION ASSERTED
    AND ITS OWN CONTROL CAUGHT: proj_series entries carry a date and no time.
    The committed board was built 2026-09-09T00:49:51Z and matches the 09-08
    capture 32/32, while the 09-09 capture — taken later the same morning, after
    Sleeper dropped every defense by 10.0 — matches 0/32. Pinning "the capture
    for the build date" therefore refused a correct board for the second time in
    one day, by a different mechanism. The window is the honest statement of
    what date-only captures can support.

    WHAT IT STILL CATCHES: a scoring regression produces numbers that match NO
    observed capture, on every row at once. That is the signal.
    """
    series = json.loads(
        (ROOT / "draft" / "data" / "proj_series.json").read_text())["series"]
    built = str(BOARD.get("built_at") or "")[:10]
    assert built, "the board carries no built_at; this check has no anchor"
    caps = _captures_in_window(series, built)
    assert caps, (
        f"no Sleeper capture within {CAPTURE_WINDOW_DAYS} days of the board's "
        f"build date {built}. proj_series.json has stopped being fed — that is "
        "the finding, not a reason to widen the window.")

    real = {pid: float(p["proj_baseline"]) for pid, p in BOARD_DEFS.items()}
    cover = _coverage(caps, real)
    # COVERAGE IS ITS OWN FINDING, named separately so it can never again be
    # reported as a scoring disagreement. The capture truncates at
    # proj_series.TOP_N; if it stops carrying enough defenses to grade, that is
    # a capture defect and it says so in those words.
    assert max(cover.values(), default=0) >= MIN_DEF_OVERLAP, (
        f"no capture near {built} carries {MIN_DEF_OVERLAP} of the board's "
        f"{len(BOARD_DEFS)} defenses — DEF rows per capture: {cover}. The "
        "capture keeps only proj_series.TOP_N rows and the board has outgrown "
        "it, so there is nothing here to agree or disagree with. This is a "
        "CAPTURE COVERAGE defect, not a scoring one.")
    matched = _match_dates(caps, real)
    detail = {d: sum(1 for pid, p in BOARD_DEFS.items()
                     if pid in cap and abs(float(p["proj_baseline"]) - float(cap[pid])) <= 0.011)
              for d, cap in caps}
    assert matched, (
        f"the board's DEF baselines match NO observed Sleeper capture near its "
        f"build date {built}.\n"
        f"  rows matching per capture date: {detail}\n"
        f"  rows CARRIED per capture date:  {cover} (of {len(BOARD_DEFS)})\n"
        "  The publish path and the capture path disagree about every feed on "
        "record, which a provider update cannot cause — it moves both together."
    )


def _captures_in_window(series: list, built: str) -> list:
    """[(date, proj)] for Sleeper captures within the window ending at `built`."""
    import datetime as _dt
    b = _dt.date.fromisoformat(built)
    out = []
    for e in series:
        if e["source"] != "sleeper":
            continue
        d = _dt.date.fromisoformat(e["date"])
        if 0 <= (b - d).days <= CAPTURE_WINDOW_DAYS:
            out.append((e["date"], e["proj"]))
    return sorted(out)


#: How many of the board's defenses a capture must actually CARRY before its
#: agreement means anything. Half of 32, so a capture that covers most of them
#: still grades and one that covers a handful cannot pass by being empty.
MIN_DEF_OVERLAP = 16


def _match_dates(caps: list, values: dict) -> list:
    """Capture dates whose OBSERVED rows all agree with `values`.

    ⚠️ THIS USED `all(pid in cap and abs(...) <= 0.011 for pid, v in ...)`,
    WHICH TURNS A COVERAGE GAP INTO A DISAGREEMENT. `proj_series.append_snapshot`
    keeps only `TOP_N = 700` rows per capture. The board was ~745 players when
    that was written, so every defense was comfortably inside it. The board is
    now 1,989 rows and only 19 of 32 defenses survive the truncation — so
    `pid in cap` is False for thirteen of them, `all(...)` is False for every
    capture date, and the test reports "the board's 32 DEF baselines match NO
    observed Sleeper capture" while every row the capture DID observe agrees to
    the cent.

    That is the conflation this file already guards against in its own words —
    a check that fires when nothing is wrong — and it broke the CONTROL too, in
    the more dangerous direction: with nothing able to match, `matches(bogus)`
    returned empty and `assert not matches(bogus)` passed VACUOUSLY. The
    tautology control had become a tautology.

    So agreement is judged on the intersection, coverage is a separate and
    explicit condition, and a capture too thin to grade is excluded rather than
    counted as a mismatch.
    """
    out = []
    for d, cap in caps:
        present = {pid: v for pid, v in values.items() if pid in cap}
        if len(present) < MIN_DEF_OVERLAP:
            continue                      # too thin to support any claim
        if all(abs(v - float(cap[pid])) <= 0.011 for pid, v in present.items()):
            out.append(d)
    return out


def _coverage(caps: list, values: dict) -> dict:
    """{date: how many of `values` that capture actually carries}."""
    return {d: sum(1 for pid in values if pid in cap) for d, cap in caps}


def test_CONTROL_the_capture_comparison_is_not_a_tautology():
    """The comparison above must be able to REJECT a board, not just accept one.

    ⛔⛔ THE PREVIOUS VERSION OF THIS CONTROL REFUSED THE BOARD FOR SIX DAYS AND
    IT WAS MINE. It required that the captures in the window DISAGREE with each
    other — `len(set(per_date.values())) > 1` — reasoning that identical
    captures would make "matches one of them" vacuous. That is a property of
    THE WORLD, not of this code, and the world went quiet: Sleeper's DEF numbers
    have been stable since 2026-09-09, every capture agrees 32/32, so from
    2026-09-11 the set had exactly one element and the control failed on every
    rebuild. Board refused 09-11 through 09-16 (runs #154-#160), live board
    stranded at 2026-09-10T14:47:35Z. Issue #29.

    ⚠️ IT IS THE EXACT DEFECT CLASS THIS FILE ALREADY GUARDS AGAINST — a check
    that fires when nothing is wrong — and I wrote it INTO the fix for that
    class, on the same day, one function below the guard that exists to catch
    it. The guard could not see it because it looks for live-vs-frozen fusion in
    an assertion, and this was a live-vs-live comparison that happened to depend
    on the world holding still.

    THE REPLACEMENT IS DETERMINISTIC. Non-tautology is proven by showing the
    comparison REJECTS something, using a perturbation this file controls rather
    than a difference the provider has to supply. Quiet weeks are now the normal
    case they always were.
    """
    series = json.loads(
        (ROOT / "draft" / "data" / "proj_series.json").read_text())["series"]
    built = str(BOARD.get("built_at") or "")[:10]
    caps = _captures_in_window(series, built)
    assert caps, (
        f"no capture within {CAPTURE_WINDOW_DAYS} days of the build date {built} "
        "— proj_series.json has stopped being fed, which IS the finding")

    def matches(values):
        # Shared with the test above on purpose — one definition, so the check
        # and its control can never drift apart. It grades the intersection and
        # skips captures too thin to support a claim; before that, a truncated
        # capture made `matches()` empty for EVERYTHING and the `bogus` assertion
        # below passed vacuously, so this control had stopped controlling.
        return _match_dates(caps, values)

    real = {pid: float(p["proj_baseline"]) for pid, p in BOARD_DEFS.items()}
    assert matches(real), (
        "the board matches NO capture in its window — that is the real signal, "
        "and the test above should already have said so")
    #: the same comparison, offered a board that is wrong by a margin no capture
    #: carries, must reject it. If this ever passes, "matches a capture" has
    #: become true of everything and the check above is decoration.
    bogus = {pid: v + 3.7 for pid, v in real.items()}
    assert not matches(bogus), (
        "a board offset by +3.7 still matched a capture, so the comparison "
        "accepts anything and proves nothing")


def test_FAIL_ARM_a_board_matching_no_observed_capture_is_caught():
    """A mis-scored board must be caught on every row.

    ⚠️ THE PERTURBATION IS DELIBERATELY *NOT* THE REAL -10.0, AND THAT IS A
    STATED LIMIT RATHER THAN A CONVENIENCE. Shifting the committed board by
    -10.0 lands it exactly on the 09-09 capture — a feed that genuinely exists —
    so this check cannot distinguish "built from the newer feed" from "wrongly
    shifted by exactly the provider's change". Nothing that compares against
    observed captures can. The arm therefore uses an offset no capture carries.
    """
    series = json.loads(
        (ROOT / "draft" / "data" / "proj_series.json").read_text())["series"]
    built = str(BOARD.get("built_at") or "")[:10]
    caps = _captures_in_window(series, built)
    drifted = {pid: float(p["proj_baseline"]) + 3.7 for pid, p in BOARD_DEFS.items()}
    matched = [d for d, cap in caps
               if all(pid in cap and abs(v - float(cap[pid])) <= 0.011
                      for pid, v in drifted.items())]
    assert not matched, (
        f"a board offset by +3.7 still matched capture(s) {matched} — the check "
        "above cannot detect a mis-scored board")

    #: ⚠️ THE BLIND SPOT IS DOCUMENTED, NOT ASSERTED, AND THAT WAS A CORRECTION.
    #: My first version asserted that a -10.0 shift DOES land on an observed
    #: capture, to pin the limit. That assertion is board-relative: run against
    #: the already-shifted candidate board it shifts to -20.0, matches nothing,
    #: and goes red — so the arm passed on one board and failed on another while
    #: testing the same property. A limit that only holds for the board that
    #: happens to be checked out is a limit to write down, not to assert.
    #: Measured on the committed board, 2026-09-09: -10.0 lands exactly on the
    #: 09-09 capture, so this check cannot tell "built from the newer feed" from
    #: "wrongly shifted by exactly the provider's change". Nothing comparing
    #: against observed captures can. Register 503.


# ── THE FILE GUARDS ITSELF AGAINST THE DEFECT IT HAS HAD FOUR TIMES ──────────

def test_no_assertion_fuses_a_LIVE_value_with_a_FROZEN_one():
    """No assertion here may compare a value derived from the LIVE board against
    one derived from the FROZEN capture. Register 503.

    ⚠️ FOUR INSTANCES, AND THE FOURTH WAS COMMITTED WHILE FIXING THE FIRST
    THREE. Every one asserted, as an unwritten side effect, that the provider
    had not changed — a property of the world, not of this code — and on
    2026-09-09 the provider changed and refused the board twice in one day.

    ⚠️ THE GUARD IS HERE AND NOT REPO-WIDE, DELIBERATELY, AND THAT IS MEASURED.
    A sweep of draft/tests for files carrying BOTH a live-artifact root and a
    frozen-fixture root returns TWO, and one of those (test_claim_integrity's
    LABEL_SCOPE/TIER_WORDS) is a false positive — they are word lists, not
    artifacts. A repo-wide guard would be one real site and one false alarm,
    and a guard that is wrong half the time is a guard someone deletes.

    ⚠️ AND IT TRACKS LOCALS, WHICH IS THE WHOLE POINT. The fourth instance read
    `assert mean == pytest.approx(new)` — neither name mentions the board or
    the fixture. My first sweep looked only at names inside the assert, returned
    a confident ZERO on this file, and would have shipped as proof it was clean.
    Rule 3e: a null from a probe that has never returned a positive is a bug
    report, so the control below runs FIRST and this test fails if it stops
    finding the real pre-fix code.
    """
    live_roots = {"BOARD", "BOARD_DEFS"}
    frozen_roots = {"DEF_ROWS", "EVIDENCE", "SCORING"}

    def fused(source: str) -> list:
        def names(n):
            return {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
        out = []
        for fn in [n for n in ast.walk(ast.parse(source))
                   if isinstance(n, ast.FunctionDef)]:
            live, frozen = set(), set()
            for node in ast.walk(fn):
                if isinstance(node, ast.Assign):
                    r = names(node.value)
                    tgt = {t.id for t in node.targets if isinstance(t, ast.Name)}
                    if r & (live_roots | live):
                        live |= tgt
                    if r & (frozen_roots | frozen):
                        frozen |= tgt
            for node in ast.walk(fn):
                if isinstance(node, ast.Assert):
                    r = names(node.test)
                    l, f = r & (live_roots | live), r & (frozen_roots | frozen)
                    if l and f:
                        out.append((fn.name, node.lineno, sorted(l), sorted(f)))
        return out

    #: KNOWN POSITIVE — the real line 205 as it stood before the fix, verbatim
    #: from the refused run's traceback (rule 121: the code that actually broke,
    #: not a shape I invented). If this stops firing, the sweep below proves
    #: nothing and this test says so rather than passing quietly.
    pre_fix = (
        "def f():\n"
        "    for pid, row in DEF_ROWS.items():\n"
        "        new = score_stat_line(row, SCORING)\n"
        "        mean = BOARD_DEFS[pid].get('proj_mean')\n"
        "        assert mean == pytest.approx(new), (pid, 'x', mean, new)\n"
    )
    assert fused(pre_fix), (
        "THE KNOWN POSITIVE FAILED: the sweep no longer catches the assertion "
        "that refused the board on 2026-09-09, so a clean result below means "
        "nothing. Fix this before trusting it.")

    #: FAIL ARM — the repaired form must read clean, or the guard punishes the
    #: fix and gets switched off.
    repaired = pre_fix.replace(
        "assert mean == pytest.approx(new)",
        "assert mean == pytest.approx(BOARD_DEFS[pid].get('proj_baseline'))")
    assert not fused(repaired), (
        "the LIVE-vs-LIVE repair is flagged, so this guard would block the fix "
        "it exists to protect")

    here = fused(Path(__file__).read_text())
    assert not here, (
        "an assertion in this file compares a LIVE board value against a value "
        "derived from the FROZEN capture. It cannot go false when the provider "
        "moves — it goes false when the provider moves, and refuses the board.\n"
        + "\n".join(f"  {n}:{ln}  live={l} frozen={f}" for n, ln, l, f in here)
        + "\n  Compare live-to-live (see the proj_mean/proj_baseline pair) or "
          "assert the frozen arithmetic without touching the board."
    )


# ── THE TRUNCATED-CAPTURE CASE, PINNED ──────────────────────────────────────
def test_a_TRUNCATED_capture_grades_the_overlap_and_still_REJECTS_a_bad_board():
    """The fresh-board condition, reproduced deterministically.

    The committed board is small enough that every defense survives
    `proj_series.TOP_N`, so this file's live arms cannot exercise the case that
    actually refused the board on 2026-12-05: a 1,989-row board whose captures
    carry only 19 of 32 defenses. Without this, the fix is only tested on the
    board where the bug does not appear.

    THREE THINGS MUST HOLD AT 19/32, and the middle one is the whole point:
      * a correct board MATCHES on the overlap
      * a board off by +3.7 is still REJECTED — before the fix, a truncated
        capture made every comparison empty, so the bogus board "passed" too
      * a capture carrying fewer than MIN_DEF_OVERLAP is not graded at all
    """
    real = {str(i): 100.0 + i for i in range(32)}
    carried = {pid: v for i, (pid, v) in enumerate(real.items()) if i < 19}
    caps = [("2026-12-05", carried)]

    assert _match_dates(caps, real) == ["2026-12-05"], (
        "a correct board did not match a capture that observed 19 of its 32 "
        "defenses — the overlap is exactly what 'agrees with an observed feed' "
        "can mean when the feed is truncated")

    bogus = {pid: v + 3.7 for pid, v in real.items()}
    assert _match_dates(caps, bogus) == [], (
        "a board offset by +3.7 matched a truncated capture, so the comparison "
        "accepts anything — this is the vacuous-pass the old `pid in cap` form "
        "produced and the reason the tautology control had stopped controlling")

    thin = [("2026-12-05", {pid: v for i, (pid, v) in enumerate(real.items())
                            if i < MIN_DEF_OVERLAP - 1})]
    assert _match_dates(thin, real) == [], (
        f"a capture carrying only {MIN_DEF_OVERLAP - 1} defenses was graded; "
        "below the overlap floor there is no claim to make either way")

    assert max(_coverage(caps, real).values()) == 19
