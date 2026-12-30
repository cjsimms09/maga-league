"""Season totals or something else? A row count cannot say; the scale can.

The fixtures are real rows from committed captures (see the json's `_what`), so
the known positive and the known negative are both things that actually happened.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
sys.path.insert(0, str(HERE.parent))

import multisource_projections as M  # noqa: E402
import scoring as SC  # noqa: E402

GATE_SCOPE = "board"  # a mis-scaled source reaching the blend would make player rows wrong

FX = json.loads((HERE / "fixtures" / "multisource_scale.json").read_text())


def _players(capture):
    table, out = M.league_scoring(), {}
    for r in FX[capture]["rows"]:
        stats = {M.STAT_MAP[c]: float(v) for c, v in r["stats"].items()}
        p = out.setdefault(r["player_id"], {"position": r["position"], "by_source": {}})
        p["by_source"][r["source"]] = SC.score_stat_line(stats, table)
    return out


def _sources(players):
    return {s for p in players.values() for s in p["by_source"]}


def test_a_real_full_season_capture_passes():
    players = _players("full_season")
    assert _sources(players) == M.USABLE
    assert M.scale_problems(players, FX["sleeper"], M.USABLE) == []


def test_the_real_rest_of_season_capture_is_refused_at_every_position():
    """It had hundreds of rows per source, so a row-count check passed it."""
    players = _players("rest_of_season")
    srcs = _sources(players)
    assert srcs
    wrong = M.scale_problems(players, FX["sleeper"], srcs)
    assert len(wrong) == len(srcs) * len(M.SCALE_POSITIONS)
    assert all("outside" in w for w in wrong)


def test_one_broken_position_is_named_and_thin_overlap_does_not_pass():
    players = _players("full_season")
    for p in players.values():
        if p["position"] == "QB" and "ESPN" in p["by_source"]:
            p["by_source"]["ESPN"] *= 0.4          # e.g. a lost passing column
    wrong = M.scale_problems(players, FX["sleeper"], M.USABLE)
    assert len(wrong) == 1 and wrong[0].startswith("ESPN QB")
    assert M.scale_problems({}, FX["sleeper"], ["FFToday"])[0].endswith("(need 10)")


def test_the_freeze_does_not_outlive_its_season():
    """config still saying 2026-08-22 must not silence August 2027."""
    frozen = lambda today: M.zero_source_verdict(["CBS"], today, "2026-08-22")["frozen"]
    assert frozen("2027-01-10") is True
    assert frozen("2027-08-01") is False
