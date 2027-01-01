# TERRITORY: A
"""THE PRUNE EXISTED FOR A DAY WITH ZERO CALL SITES.

`board_activity.dormant` was written, documented, tested, imported by
`build.py` — and never called. Every test passed. The board kept shipping 1,158
players who have not taken an NFL snap since 2023, including Tom Brady.

That is this repo's own named failure class: **intention with no trigger**. A
function that is correct, guarded, covered by its own unit tests, and wired to
nothing looks exactly like a function that is working.

── WHY A TEST AND NOT A COMMENT ─────────────────────────────────────────────

The held block carried a careful explanation of why it was held and what would
un-hold it. That explanation is what a reader trusts, and it cannot tell you
whether the code beside it runs. The same shape has hit this repo four times in
a week: a pre-draft anchor whose comment promised behaviour the body had
stopped having, a header claiming one scoring rule differed when two did, a
bye fallback whose comment said "all 564 gaps fill" while zero did, and this.

So the wiring is asserted, not described.

── WHAT THIS FILE DOES NOT DO ───────────────────────────────────────────────

It does not run the build — Sleeper is unreachable from here, and C said the
same when handing this over. It asserts the CALL SITE and re-measures the
SAFETY PROPERTY against the shipped artifact, which is the exact input the
prune receives. The one thing still unverified end to end is the wiring
executing inside a real build, and that happens at the next 08:00 rebuild.

Run: python -m pytest draft/tests/test_prune_wired.py -q
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft"))
sys.path.insert(0, str(ROOT / "draft" / "backtest"))

import board_activity as BA                                     # noqa: E402

#: When `dormant` stopped accepting a manufactured `proj_mean` as a projection
#: vouch. Boards built before this carry rows the current rule flags, by
#: construction — the build that made them could not have known.
DORMANT_SOURCE_VOUCH_FIX_LANDED = "2026-12-05T00:00:00Z"
#: Measured on the committed 2026-09-10 board: Rondale Moore, and only him.
#: A bound, not a tolerance — if a pre-fix board would lose more than this,
#: somebody re-measures instead of widening it.
KNOWN_PRE_FIX_DORMANT_ROWS = 1

BUILD = (ROOT / "draft" / "build.py").read_text()
BOARD_PATH = ROOT / "public" / "draft_data.json"


# ── 1. IT IS CALLED. THAT IS THE WHOLE POINT OF THIS FILE. ──────────────────
def test_the_prune_has_a_call_site_at_all():
    """The assertion that would have failed for the entire day it was held."""
    assert "board_activity.dormant(" in BUILD, (
        "board_activity.dormant is imported but never called — the prune is "
        "inert and the board still ships retired players"
    )


def test_it_is_imported_rather_than_reimplemented():
    """One definition of dormant, not two that drift — the defect this repo has
    paid for repeatedly. If build.py ever grows its own conditions, the module's
    exemptions stop protecting the board while its tests keep passing."""
    assert re.search(r"^import board_activity", BUILD, re.M)
    # the conditions themselves must not be restated here
    assert "scored_recently" not in BUILD
    assert "search_rank" not in BUILD.split("board_activity.dormant(")[1][:2000]


def test_it_runs_AFTER_projections_attach():
    """WHERE IT RUNS IS THE DESIGN, not a detail. Before projections exist there
    is no market ADP and no projection to exempt anybody with, and running it in
    `load_players` — the obvious place — takes 7 rows FFC actually prices."""
    call = BUILD.index("board_activity.dormant(")
    proj = BUILD.index("FantasyPros projections skipped")
    assert proj < call, (
        "the prune runs before projections attach, so the two exemptions that "
        "stop it deleting a real player are not populated yet"
    )


def test_a_failure_can_never_break_the_build():
    """Hygiene is never a build dependency. A prune that can fail the nightly
    rebuild is worse than the eight retired players it removes."""
    tail = BUILD[BUILD.index("board_activity.dormant(") - 400:]
    assert "try:" in BUILD[:BUILD.index("board_activity.dormant(")][-400:]
    assert "except Exception" in tail[:1500]
    assert "the board keeps every row it had" in tail[:1500]


def test_it_REFUSES_rather_than_pruning_when_the_stores_are_unreadable():
    """An absence of evidence must never read as evidence of absence. If the
    weekly points stores cannot be read, `dormant` cannot know who played, and
    dropping the board on that basis would be catastrophic and silent."""
    tail = BUILD[BUILD.index("board_activity.dormant("):][:1200]
    assert '_act["status"] == "measured"' in tail, "prunes without checking status"
    assert "NOT APPLIED" in tail, "a refusal must announce itself in the build log"


def _pre_fix_stale(affected, what):
    """None when the board is current; a skip reason when it predates the fix.

    ONE DEFINITION for both artifact arms below. A board built before
    DORMANT_SOURCE_VOUCH_FIX_LANDED legitimately contains rows the current rule
    flags — the build that made it accepted a manufactured `proj_mean` as a
    projection vouch — so "the shipped board is already clean" is a claim about
    boards built by the CURRENT rule. The bound is asserted rather than assumed,
    so a pre-fix board can be stale but not arbitrarily stale.
    """
    built = str(json.loads(BOARD_PATH.read_text()).get("built_at") or "")
    if not built or built >= DORMANT_SOURCE_VOUCH_FIX_LANDED:
        return None
    assert len(affected) <= KNOWN_PRE_FIX_DORMANT_ROWS, (
        "the board predates the source-vouch fix (%s < %s) and %s %d rows, more "
        "than the %d known: %s. A pre-fix board may be stale, but not "
        "arbitrarily — re-measure before raising this."
        % (built, DORMANT_SOURCE_VOUCH_FIX_LANDED, what, len(affected),
           KNOWN_PRE_FIX_DORMANT_ROWS, [q.get("name") for q in affected[:6]]))
    return ("board built %s, BEFORE the source-vouch fix landed %s — %s %d "
            "row(s) %s, which is staleness and not failure. This enforces from "
            "the next rebuild."
            % (built, DORMANT_SOURCE_VOUCH_FIX_LANDED, what, len(affected),
               [q.get("name") for q in affected]))


# ── 2. THE SAFETY PROPERTY, RE-MEASURED RATHER THAN REMEMBERED ──────────────
def _split():
    if not BOARD_PATH.exists():
        pytest.skip("no built board in this checkout")
    import board_activity  # noqa: PLC0415

    board = json.loads(BOARD_PATH.read_text())
    rows = board.get("players") or []
    act = board_activity.dormant({"players": rows})
    if act["status"] != "measured":
        pytest.skip(f"dormant could not measure: {act.get('note')}")
    drop = {str(p.get("player_id")) for p in act["rows"]}
    return rows, [p for p in rows if str(p.get("player_id")) not in drop], drop


def test_NOTHING_DRAFTABLE_IS_LOST_at_any_position():
    """Each exemption asserted separately rather than as one count. A single
    number passes while any one of them has quietly stopped applying, and each
    is a different way to delete somebody who is genuinely being drafted."""
    rows, kept, drop = _split()
    lost = [p for p in rows if str(p.get("player_id")) in drop]
    assert not [p for p in lost if (p.get("adp") or 999) <= 225], "market-priced inside the relevant board"
    assert not [p for p in lost if (p.get("vorp") or 0) > 0], "positive VORP"
    # BA._source_projects, not `proj_mean > 0` — the FOURTH copy of this
    # definition in the repo and the last one still reading the derived column.
    # `projections._rank_fallback` manufactures a proj_mean for every unpriced
    # row (`max(20.0, base * (1 - 0.0035 * raw_adp))`, which floors at exactly
    # 20.0 at the unpriced raw_adp of 950), so by the old reading EVERY dormant
    # row "carries a projection" and this guarantee forbade the prune from
    # dropping anything at all. That is why the board shipped 1,989 players with
    # Tom Brady among them. One definition, shared with the detector, so the
    # guarantee and the rule can never disagree about what a projection is.
    assert not [p for p in lost if BA._source_projects(p)], "carries a projection"
    assert not [p for p in lost if p.get("rookie")], "a rookie"

    # ⚠ THE OLD CONTROL HERE WAS `len(kept) < len(rows)` — "the prune actually
    # removes something" — asserted against the SHIPPED BOARD. It could only pass
    # while the shipped board still CONTAINED prunable rows, which is precisely
    # the bug the prune exists to remove. The first real build to run the wiring
    # (2026-08-14T09:15Z, 1,841 -> 686 rows) made it false and turned main red.
    #
    # A control that depends on the defect still being present is not a control.
    # The two things actually worth asserting are split apart below: the shipped
    # board is CLEAN (the fix worked), and `dormant` still DISCRIMINATES (proved
    # on a constructed row, where the answer cannot drift with the artifact).
    stale = _pre_fix_stale(lost, 'would lose')
    if stale:
        pytest.skip(stale)
    assert not lost, (
        "the shipped board is already pruned, so re-running dormant over it must "
        "drop nothing; anything here is a row the build failed to remove")


def test_the_prune_DISCRIMINATES_on_a_constructed_row():
    """The control the artifact can no longer provide.

    Once the build prunes correctly the shipped board has nothing left to drop,
    so it cannot demonstrate that `dormant` still works — an always-empty result
    and a broken detector look identical there. This asks the question on a board
    we construct, where the right answer is known and stays known.
    """
    import board_activity  # noqa: PLC0415

    board = json.loads(BOARD_PATH.read_text())
    live = [p for p in (board.get("players") or []) if (p.get("proj_mean") or 0) > 0][:40]
    if len(live) < 20:
        pytest.skip("not enough projected rows to build the fixture")

    # Nobody vouches for this man: no ADP, no projection, not a rookie, not kept.
    # `years_exp` MUST be set: dormant skips a row with 0/blank experience
    # because "a rookie's blank is correct". My first fixture left it out and the
    # ghost was correctly spared — the detector was right and the fixture wrong.
    ghost = {"player_id": "ghost-0", "name": "Retired Guy", "position": "WR",
             "team": "FA", "proj_mean": 0, "years_exp": 9}
    act = board_activity.dormant({"players": live + [ghost]})
    assert act["status"] == "measured", act.get("note")
    dropped = {str(p.get("player_id")) for p in act["rows"]}
    assert "ghost-0" in dropped, (
        "a row with no market price, no projection, no rookie flag and no keeper "
        "designation is exactly what dormant exists to find")
    assert not (dropped - {"ghost-0"}), (
        "and it dropped ONLY him — the projected rows beside him are vouched for")


def test_the_defences_survive_intact():
    """DEF is the position the weekly store cannot see, so it is the one most
    at risk of being mistaken for dormant."""
    rows, kept, _ = _split()
    before = [p for p in rows if p.get("position") == "DEF"]
    after = [p for p in kept if p.get("position") == "DEF"]
    assert len(after) == len(before), {"before": len(before), "after": len(after)}


def test_real_kickers_survive_and_only_the_sentinel_ones_go():
    """Kickers are the thinnest real position on the board and the easiest to
    delete by accident."""
    _, kept, _ = _split()
    ks = [p for p in kept if p.get("position") == "K" and (p.get("adp") or 999) < 900]
    assert len(ks) >= 20, len(ks)


# ── 3. THE CLAIM I PUT IN THE COMMENT, CHECKED ──────────────────────────────
# The restored block asserts in prose that this fixes a name-collision hazard
# and cuts search noise. Prose beside data is exactly what this repo keeps
# getting wrong, so the checkable half is checked.
def test_it_removes_the_boards_only_name_collision():
    """`Frank Gore` appears twice at RB. Two rows with the same name and the
    same position are indistinguishable on a search result and in a crosswalk,
    and Cory reported a duplicate on screen as a defect."""
    rows, kept, _ = _split()
    def collisions(rs):
        seen, dup = set(), set()
        for p in rs:
            k = (p.get("name"), p.get("position"))
            if k in seen:
                dup.add(k)
            seen.add(k)
        return dup
    # WAS: `assert collisions(rows)` — "the collision exists before the prune",
    # asserted against the SHIPPED board. Like the control above it, that could
    # only pass while the shipped board still carried the defect. The first real
    # build to run the prune removed it and the control fired.
    #
    # The end state is the thing worth guarding, and it is guarded directly: the
    # board Cory searches on the clock has no two rows sharing a name and a
    # position. Whether some earlier board did is history, not a property.
    assert not collisions(rows), collisions(rows)
    assert not collisions(kept), collisions(kept)


def test_it_removes_the_duplicate_NAMES_too():
    """Same name at DIFFERENT positions still reads as a duplicate to a human
    typing on the clock."""
    rows, kept, _ = _split()
    def dupe_names(rs):
        seen, dup = set(), set()
        for p in rs:
            n = p.get("name")
            if n in seen:
                dup.add(n)
            seen.add(n)
        return dup
    # Same correction as the collision control above: assert the SHIPPED board
    # is clean, not that it is still dirty enough for the prune to have work.
    assert not dupe_names(rows), dupe_names(rows)
    assert not dupe_names(kept), dupe_names(kept)


def test_it_cuts_real_search_noise_not_just_row_count():
    """Cory: "The search for player tool is not working and not convenient."
    A row only costs him anything if it can SURFACE in a search for somebody he
    can actually take, which means sharing a surname with a draftable player.
    Row count alone would be a number without a consequence."""
    rows, _, drop = _split()
    def surname(p):
        parts = str(p.get("name") or "").split()
        return parts[-1].lower() if parts else ""
    draftable = {surname(p) for p in rows
                 if str(p.get("player_id")) not in drop and (p.get("adp") or 999) <= 150}
    noisy = [p for p in rows if str(p.get("player_id")) in drop and surname(p) in draftable]
    # WAS: `assert len(noisy) >= 50` — it demanded that fifty noisy rows still be
    # ON the board waiting to be dropped, so it measured how DIRTY the artifact
    # was and passed only while the prune had not run. That number was a one-time
    # measurement of a board that no longer exists.
    stale = _pre_fix_stale(noisy, 'carries noisy prunable')
    if stale:
        pytest.skip(stale)
    assert not noisy, noisy[:5]

    # WHAT IS CHECKABLE NOW, and is the stronger claim: every noisy-looking row
    # that SURVIVES is spared by a NAMED exemption, not by accident. Nothing is on
    # this board because the prune failed to notice it.
    #
    # My first attempt asserted no such row could survive at all, and it found 13
    # — every one of them correctly spared. Four have `years_exp == 0` (a rookie's
    # blank is the right history) and the rest carry a real ADP outside the
    # relevant board, which still means somebody is drafting them. The detector
    # was right and the assertion was wrong.
    survivors = [p for p in rows if str(p.get("player_id")) not in drop]
    unexplained = []
    for p in survivors:
        if surname(p) not in draftable:
            continue
        # Same correction as the "carries a projection" clause above: a
        # manufactured proj_mean is not a reason to call a row genuinely
        # draftable, or every deep-pool row qualifies and this check is empty.
        if (p.get("adp") or 999) <= 225 or BA._source_projects(p):
            continue                                   # genuinely draftable himself
        spared_rookie = (p.get("years_exp") or 0) == 0
        spared_priced = p.get("adp") is not None       # the market prices him at all
        if not (spared_rookie or spared_priced):
            unexplained.append(p)
    assert not unexplained, (
        f"{len(unexplained)} rows share a surname with a draftable player, carry "
        "neither a relevant price nor a projection, and are spared by NO named "
        "exemption — they are on the board because nothing looked, which is the "
        "search noise this prune exists to remove: "
        + str([p.get("name") for p in unexplained[:5]])
    )


# ── 3. AND THE PRUNE MUST STILL BE APPLIED TO THE BOARD THAT ACTUALLY SHIPS ──
#
# Register 593, Cory's ruling 2026-12-30 ("fix it"). The tests above read the
# COMMITTED board, which for months was not the board the acceptance gate
# approved: the gate grades the builder's artifact and the post-processing chain
# then rewrites projections, ranks and VORP before the commit. So these
# guarantees passed in the gate and failed on `main`, and the failure read as a
# permanently-red Python suite rather than as the board defect it was.
#
# `prune_post_chain.py` closes that by re-applying the verdict where the fields
# it reads are final. These three assertions exist because a tool that is
# deleted from a workflow leaves no trace anywhere else — the board simply
# starts carrying dormant rows again and nothing goes red until somebody reads
# this file.
WORKFLOW = ROOT / ".github" / "workflows" / "draft-data.yml"


def _chain():
    """The post-processing step's body, as a list of command lines."""
    text = WORKFLOW.read_text()
    start = text.index("Re-apply the blend, the Draft Sharks bands and the source sheet")
    end = text.index("- name: Commit the artifact", start)
    return [ln.strip() for ln in text[start:end].splitlines()
            if ln.strip() and not ln.strip().startswith("#")]


def test_the_post_chain_prune_is_actually_wired():
    assert any("prune_post_chain.py" in ln for ln in _chain()), (
        "prune_post_chain.py is not called in the post-processing chain, so the "
        "board that ships is no longer the board the prune approved — the exact "
        "state register 593 measured (75 dormant kickers on the published board).")


def test_the_prune_runs_where_the_vouch_fields_are_FINAL_and_before_the_fingerprint():
    """Placement is the whole point, so it is pinned, not left to a comment.

    AFTER alt_source_rankings.py: that is the last tool that writes the board's
    columns, and a kicker is spared by carrying a SOURCE PROJECTION — judge him
    before the projections are attached and the verdict is about a board that
    never shipped.

    BEFORE the final conditional_value.py: that re-run exists to stamp
    `input_fingerprint.board` on the finished artifact (its own comment explains
    why it runs twice). Prune after it and the stamp describes a board with 75
    rows the published one does not have — re-creating the provenance defect
    that re-run was added to fix.
    """
    chain = _chain()
    idx = {name: [i for i, ln in enumerate(chain) if name in ln]
           for name in ("alt_source_rankings.py", "prune_post_chain.py",
                        "conditional_value.py")}
    for name, hits in idx.items():
        assert hits, f"{name} vanished from the post-processing chain"
    prune = idx["prune_post_chain.py"][0]
    assert idx["alt_source_rankings.py"][0] < prune, (
        "the prune runs BEFORE alt_source_rankings.py, so it judges kickers on "
        "projections that have not been attached yet")
    assert any(c > prune for c in idx["conditional_value.py"]), (
        "no conditional_value.py run follows the prune, so the board "
        "fingerprint describes the pre-prune artifact")


def test_the_prune_tool_refuses_rather_than_writes_when_its_guarantees_break():
    """KNOWN-NEGATIVE for the tool itself, from the test suite's side.

    A prune that can only ever say yes is not a safety mechanism. Handed a
    market-priced player as a casualty, `guarantees` must complain -- and handed
    every kicker on the board, it must refuse on Cory's 2026-09-02 ruling that a
    K is REQUIRED because nobody else can start in that slot.
    """
    sys.path.insert(0, str(ROOT / "draft" / "tools"))
    import prune_post_chain as P  # noqa: PLC0415

    if not BOARD_PATH.exists():
        pytest.skip("no built board in this checkout")
    cfg = json.loads((ROOT / "draft" / "config" / "league_config.json").read_text())
    rows = json.loads(BOARD_PATH.read_text()).get("players") or []

    priced = dict(rows[0], player_id="t-priced", adp=10.0, adp_source="fantasypros")
    assert any("market-priced" in b for b in P.guarantees(rows, [priced], cfg)), (
        "the guarantee did not fire on a market-priced casualty")

    every_k = [p for p in rows if p.get("position") == "K"]
    if every_k:
        assert any("REQUIRED" in b for b in P.guarantees(rows, every_k, cfg)), (
            "dropping every kicker was permitted; Cory's K ruling is not guarded")


def test_the_rankers_RE_RUN_after_the_prune_because_a_rank_is_about_a_population():
    """A rank is a fact about a population, and the prune changes it.

    MEASURED, which is why this is pinned rather than trusted to the comment:
    pruning 75 rows and stopping there turned THREE green tests red —
    `test_attach_draftsharks_ranking` ("a clean 1..N with no gaps or
    duplicates"), `test_qb_scoring_arbitrage` (recomputed 711 against a stored
    712) and `test_alt_source_rankings` (re-running the precompute no longer
    reproduced the committed vorp_ds/tier_ds). All three were right: the columns
    described a board of 806 rows that no longer existed.

    Delete either re-run and the published board goes back to carrying
    population-derived columns computed over a population it does not have —
    which is the same class of defect as register 593 itself, one layer down.
    """
    chain = _chain()
    prune = [i for i, ln in enumerate(chain) if "prune_post_chain.py" in ln][0]
    for tool in ("rerank_by_source.py", "alt_source_rankings.py"):
        after = [i for i, ln in enumerate(chain) if tool in ln and i > prune]
        assert after, (
            f"{tool} does not re-run after the prune, so the board ships "
            f"per-pool columns computed over 75 rows it no longer carries")


#: ── register 625: the prune must renumber pos_rank, not only the overall ranks
def test_densify_restamps_pos_rank_within_position_by_proj_mean():
    """The prune removed rows and restamped pool_rank/overall_rank but left
    pos_rank -- a DENSE rank within position -- with the chain's pre-prune
    numbering. Harmless while the pruned board was discarded; the moment register
    594 made it the board that SHIPS, the 12-31 nightly published kickers that
    skipped pos_rank 25 and ran one high from there down."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
    import prune_post_chain as PP
    rows = [
        {"player_id": "1", "position": "K", "proj_mean": 120.0, "pos_rank": 1,
         "vorp": 1.0},
        {"player_id": "2", "position": "K", "proj_mean": 100.0, "pos_rank": 3,
         "vorp": 0.5},   # the row between them was pruned; 3 must become 2
        {"player_id": "3", "position": "WR", "proj_mean": 200.0, "pos_rank": 7,
         "vorp": 9.0},
    ]
    PP.densify(rows)
    got = {r["player_id"]: r["pos_rank"] for r in rows}
    assert got == {"1": 1, "2": 2, "3": 1}, got


def test_pos_rank_is_proj_mean_order_NOT_the_vorp_order_used_for_pool_rank():
    """The two ranks are different orderings. Stamping the overall (onesie,-vorp)
    key into pos_rank would turn barbell_policy green while making the board
    wrong, which is worse than the defect it replaced."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
    import prune_post_chain as PP
    #: proj_mean and vorp deliberately disagree on the order
    rows = [
        {"player_id": "hi_proj_low_vorp", "position": "RB", "proj_mean": 300.0,
         "vorp": 1.0, "pos_rank": 99},
        {"player_id": "lo_proj_high_vorp", "position": "RB", "proj_mean": 100.0,
         "vorp": 50.0, "pos_rank": 99},
    ]
    PP.densify(rows)
    by_id = {r["player_id"]: r for r in rows}
    assert by_id["hi_proj_low_vorp"]["pos_rank"] == 1, (
        "pos_rank followed vorp, not proj_mean")
    assert by_id["lo_proj_high_vorp"]["pos_rank"] == 2
    #: and the overall rank DOES follow vorp, so the two are provably distinct
    assert by_id["lo_proj_high_vorp"]["pool_rank"] == 1
