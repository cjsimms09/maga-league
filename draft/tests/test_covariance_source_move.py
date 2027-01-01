"""nflverse moved the weekly asset; the repair had to not change the study.

Register 632. `nfl_data_py` requests `player_stats/player_stats_{year}.parquet`,
which 404s from 2025 onward, so `measure_covariance.py` refused to run -- loudly
and correctly -- for months. The live asset is `stats_player/stats_player_week_
{year}.parquet`, and it is NOT a drop-in: different columns, and a row for every
ROSTERED player-week rather than only weeks with play-by-play involvement.

EVERY CONTROL HERE IS OFFLINE, ON A SYNTHETIC FRAME. A network test in this
suite can refuse the nightly board publish, which is the failure register 631 was
about -- so the normalisation logic is tested without egress.
"""
from __future__ import annotations

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "measure_covariance.py is a learning study; it writes covariance.json and "
    "COVARIANCE.md and touches no field on the player board."
)

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft" / "backtest"))
import measure_covariance as MC  # noqa: E402


def _frame(rows):
    """A frame shaped like the LIVE asset: new column names throughout."""
    base = {"season": 2024, "week": 1, "team": "KC", "opponent_team": "BUF",
            "position": "WR", "season_type": "REG", "player_display_name": "A",
            "passing_interceptions": 0, "attempts": 0, "carries": 0, "targets": 0,
            "passing_yards": 0, "passing_tds": 0, "rushing_yards": 0,
            "rushing_tds": 0, "receiving_yards": 0, "receiving_tds": 0,
            "receptions": 0, "rushing_fumbles_lost": 0, "receiving_fumbles_lost": 0}
    return pd.DataFrame([{**base, **r} for r in rows])


def _normalise(df):
    """Run fetch()'s own transform without touching the network."""
    out = df.rename(columns={k: v for k, v in MC._RENAMES.items()
                             if k in df.columns and v not in df.columns})
    inv = [c for c in ("attempts", "carries", "targets") if c in out.columns]
    return out[out[inv].fillna(0).abs().sum(axis=1) > 0]


def test_the_live_asset_url_is_the_one_that_actually_serves():
    """Pinned so a future edit cannot quietly return to the 404 path."""
    assert "stats_player/stats_player_week_" in MC.NFLVERSE_WEEKLY
    assert "player_stats/player_stats_" not in MC.NFLVERSE_WEEKLY


def test_the_two_renamed_columns_are_restored_to_what_readers_expect():
    out = _normalise(_frame([{"targets": 3}]))
    assert "recent_team" in out.columns and "team" not in out.columns
    assert "interceptions" in out.columns


def test_KNOWN_POSITIVE_a_rostered_week_with_no_involvement_is_DROPPED():
    """The defect: 181 of 525 players gained 0.0 weeks they did not feature in."""
    out = _normalise(_frame([{"week": 1, "targets": 2}, {"week": 2}]))
    assert list(out["week"]) == [1], "an all-zero rostered week survived the filter"


def test_KNOWN_NEGATIVE_a_real_zero_point_week_with_involvement_is_KEPT():
    """A player who was targeted and caught nothing really did play."""
    out = _normalise(_frame([{"week": 3, "targets": 4, "receiving_yards": 0}]))
    assert list(out["week"]) == [3], "a genuine scoreless week was dropped"


@pytest.mark.parametrize("col", ["attempts", "carries", "targets"])
def test_each_involvement_column_on_its_own_keeps_a_row(col):
    out = _normalise(_frame([{col: 1}]))
    assert len(out) == 1, f"{col} alone did not count as involvement"


def test_the_opponent_map_is_SYMMETRIC_and_comes_from_the_weekly_frame():
    """No schedules fetch: the join is derived from the rows being scored.

    It replaced `nfl_data_py.import_schedules`, which downloads plain HTTP from
    one third-party domain. Symmetry is the control that the derivation is sound.
    """
    df = _normalise(_frame([
        {"week": 1, "team": "KC", "opponent_team": "BUF", "targets": 1},
        {"week": 1, "team": "BUF", "opponent_team": "KC", "targets": 1},
        {"week": 2, "team": "KC", "opponent_team": "DEN", "targets": 1},
    ]))
    opp = MC.fetch_schedules([(2024, df)])
    assert opp[(2024, 1)]["KC"] == "BUF" and opp[(2024, 1)]["BUF"] == "KC"
    assert opp[(2024, 2)]["DEN"] == "KC", "the reverse direction was not recorded"
    for key, m in opp.items():
        for a, b in m.items():
            assert m.get(b) == a, f"{key}: {a}->{b} but not back"


def test_a_frame_with_no_opponent_column_REFUSES_rather_than_dropping_the_arm():
    df = _normalise(_frame([{"targets": 1}])).drop(columns=["opponent_team"])
    with pytest.raises(SystemExit):
        MC.fetch_schedules([(2024, df)])


def test_the_same_game_threshold_is_STILL_UNSATISFIABLE_and_that_is_recorded():
    """Not a fix -- a pin on a known defect, so it cannot be forgotten.

    `met >= MIN_WEEKS` needs two OPPOSING players to have met in MIN_WEEKS weeks,
    and opponents meet at most twice a season. If someone lowers MIN_WEEKS to 2 or
    reworks the arm, this test is meant to fail and be rewritten with the ruling.
    """
    assert MC.MIN_WEEKS > 2, (
        "MIN_WEEKS is now satisfiable for opposing pairs — the same-game arm may "
        "be live; re-read register 632 and update this control with the ruling"
    )
