"""The proposer must find planted signal and refuse noise.

⛔ WHAT THIS GUARDS (register 612). Cory asked how the loop will keep looking for
new things to study and for correlations specific to THIS league. Every study
idea until now came from a human-written list, so `hypotheses.py` is the first
generator whose input is the league's own history.

⚠️⚠️ AND A SCANNER IS THE MOST DANGEROUS THING THIS REPO CAN BUILD.
`BLEND-SEARCH-DESIGN.md`: *"infinite options means infinite chances"*, and P3 and
P4 both died of it. A scanner that always finds something launders noise into
preregistered studies and spends the dear slot on them. So the control that
matters most is the NEGATIVE one: pure noise must propose nothing.
"""

from __future__ import annotations

#: a red here means the loop would study the wrong thing — never that a player
#: row is wrong. The board does not read league_history.json.
GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "proposes what to study from the league's own history; it reads "
    "draft/data/league_history.json and writes nothing the board consumes. A "
    "red here means a candidate study is mis-ranked, never that a player row "
    "is wrong."
)

import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agents import hypotheses as H  # noqa: E402


def test_its_own_controls_pass():
    assert H.controls(), "hypotheses' controls failed"


def test_pure_noise_proposes_nothing():
    """The one that matters: a scanner that always finds something is a liar."""
    rng = random.Random(99)
    noise = [{f: rng.gauss(0, 1) for f in H.FEATURES}
             | {o: rng.gauss(0, 1) for o in H.OUTCOMES} for _ in range(200)]
    assert H.scan(noise, seed=3)["survivors"] == []


def test_a_planted_signal_is_found():
    """And the bar must not be so high that nothing can ever clear it."""
    rng = random.Random(99)
    rows = []
    for _ in range(200):
        r = {f: rng.gauss(0, 1) for f in H.FEATURES}
        r |= {o: rng.gauss(0, 1) for o in H.OUTCOMES}
        r["margin"] = 0.8 * r["missed_swap"] + rng.gauss(0, 0.6)
        rows.append(r)
    got = H.scan(rows, seed=3)["survivors"]
    assert any(s["feature"] == "missed_swap" and s["outcome"] == "margin"
               for s in got)


def test_grains_are_never_crossed():
    """A season constant cannot explain a weekly outcome.

    The FIRST real run proposed waiver_position -> season_rank at r = -0.935
    over '540 owner-weeks'. Both are season-level constants repeated across 18
    weeks, so the 540 was pseudo-replication over 40 owner-seasons -- and this
    league's waiver order is inverse standings anyway (waiver_position = 11 -
    rank, in all four seasons), so the 'finding' was its own settings.
    """
    import json
    hist = json.loads(H.HIST.read_text())
    rows = H.owner_weeks(hist)
    for f in H.SEASON_FEATURES:
        assert H._is_season_constant(rows, f), (
            f"{f} is declared season-level but varies within an owner-season")
    #: and no week-grain outcome may be paired with a season-level feature
    res = H.scan([r for r in rows if r["season"] not in H.HOLDOUT_SEASONS])
    for s in res["ranked"]:
        if s["feature"] in H.SEASON_FEATURES:
            assert s["outcome"] in H.SEASON_OUTCOMES, (
                f"{s['feature']} (season) paired with {s['outcome']} (week)")


def test_the_holdout_is_never_read_when_ranking():
    import json
    hist = json.loads(H.HIST.read_text())
    rows = [r for r in H.owner_weeks(hist)
            if r["season"] not in H.HOLDOUT_SEASONS]
    assert rows, "no training rows"
    assert not any(r["season"] in H.HOLDOUT_SEASONS for r in rows)


def test_every_proposal_carries_its_K_its_bar_and_its_confound():
    """A candidate without K is a fishing report."""
    import datetime as dt
    for p in H.propose(dt.date.today().isoformat()):
        assert p["K"] >= 1 and p["best_of_k_bar"] > 0
        assert "confound_with_points" in p
        assert p["holdout"] == list(H.HOLDOUT_SEASONS)
        assert "CANDIDATE ONLY" in p["null"]
        #: it must never claim to have found anything
        assert "edge" not in p["hypothesis"].lower()


def test_one_candidate_per_feature():
    """margin and won are one idea; proposing both costs a day of the loop."""
    import datetime as dt
    props = H.propose(dt.date.today().isoformat())
    feats = [p["feature"] for p in props]
    assert len(feats) == len(set(feats)), f"duplicate feature proposed: {feats}"


def test_the_generator_emits_a_node_the_graph_will_accept():
    """register 612: the shape mismatched graph.add on the first wiring."""
    from agents import generators, graph
    cands = generators.hypothesis_candidates(graph.load())
    for c in cands:
        for k in ("stream", "task_class", "title", "prompt", "evidence",
                  "consequence"):
            assert k in c, f"candidate missing {k}"
        assert c["task_class"] == "study"
        assert c["dedupe_key"].startswith("hypothesis:")
        #: the prompt must forbid widening the search, which is how P3/P4 died
        assert "widening K" in c["prompt"] or "more pairs" in c["prompt"]


def test_the_loop_actually_runs_this_generator():
    """An unwired proposer is a script I run by hand (register 611's lesson)."""
    src = (pathlib.Path(__file__).resolve().parents[1] / "agents" / "loop.py").read_text()
    assert "hypothesis_candidates" in src, (
        "loop.py does not call hypothesis_candidates, so the proposer would "
        "never produce a node -- which is exactly the 'fix with no instrument' "
        "failure register 611 was written about")
