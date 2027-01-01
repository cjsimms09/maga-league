# TERRITORY: C
"""append_snapshot's raw_by_id side-channel — TERRITORY-GRANT: C on
proj_series.py/weekly_proj_snapshot.py, ROUTES.md 2026-08-19 ("the Sleeper
weekly archiver's raw-fields gap is yours to fix IN MY FILE").

weekly_proj_snapshot.py stored SCORED POINTS ONLY (its own prior comment:
"the archive stores POINTS rather than raw lines... because that is what a
strategy reads") -- which meant a corrected scoring table could never
re-score history, only re-fetch it, and the raw vendor fields this repo's
own scoring.py rule requires ("a provider's precomputed points are never
trusted") were archived nowhere for the weekly series. `raw_by_id` closes
that gap with the SAME side-channel shape `situation_by_id`/`dist_by_id`
already use -- same population as `proj`, so a raw entry can never describe
a player the snapshot does not price.
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "draft"))

import proj_series as PS  # noqa: E402


def test_raw_by_id_absent_when_not_supplied():
    """Every existing caller (fantasypros preseason, D-lane callers) keeps
    working unchanged -- raw is additive, not required."""
    s = PS.append_snapshot([], "2026-08-11", "fantasypros", {"1": 20.0})
    assert "raw" not in s[0]


def test_raw_by_id_stored_beside_scored_points():
    s = PS.append_snapshot([], "2026-09-06", "sleeper_weekly", {"1": 20.0},
                           week=1, raw_by_id={"1": {"rec": 5.0, "rec_yd": 60.0}})
    assert s[0]["raw"] == {"1": {"rec": 5.0, "rec_yd": 60.0}}
    assert s[0]["proj"] == {"1": 20.0}


def test_raw_by_id_same_population_as_proj_not_wider():
    """A raw entry for a player top_n trimmed out of `proj` must not leak in
    -- the same rule situation/dist already enforce."""
    s = PS.append_snapshot([], "2026-09-06", "sleeper_weekly", {"1": 20.0},
                           week=1, top_n=1,
                           raw_by_id={"1": {"rec": 5.0}, "2": {"rec": 1.0}})
    assert set(s[0]["raw"]) == {"1"}


def test_raw_by_id_only_covers_players_it_was_given_not_all_of_proj():
    """A player in `proj` but absent from `raw_by_id` (the provider served a
    stat line with no readable fields, say) is simply absent from `raw` --
    not backfilled with an empty dict that would misread as 'we have his
    raw line and it is empty'."""
    s = PS.append_snapshot([], "2026-09-06", "sleeper_weekly",
                           {"1": 20.0, "2": 15.0}, week=1,
                           raw_by_id={"1": {"rec": 5.0}})
    assert set(s[0]["raw"]) == {"1"}


def test_week_over_week_raw_dedupes_with_the_rest_of_the_snapshot():
    s = PS.append_snapshot([], "2026-09-06", "sleeper_weekly", {"1": 20.0},
                           week=1, raw_by_id={"1": {"rec": 5.0}})
    s = PS.append_snapshot(s, "2026-09-06", "sleeper_weekly", {"1": 21.0},
                           week=1, raw_by_id={"1": {"rec": 5.2}})
    assert len(s) == 1
    assert s[0]["raw"] == {"1": {"rec": 5.2}}


def test_preseason_shape_still_unaffected_by_raw_addition():
    """The existing preseason-shape guarantee (test_weekly_proj_snapshot.py's
    own pin) must survive this change untouched."""
    s = PS.append_snapshot([], "2026-08-11", "fantasypros", {"1": 20.0})
    assert "week" not in s[0]
    assert "raw" not in s[0]


# ── THE FROZEN-WEEK GUARD (register 629) ────────────────────────────────────
#
# `sleeper_weekly week=1` reached 84 dated rows sharing ONE payload, one a day,
# in a store that cannot be repaired (exp33). The guard lives in
# `append_snapshot` -- the one chokepoint every writer passes -- because three
# rounds of reasoning and a purpose-built AT CHECKOUT/AFTER BUILD bisection never
# named the writer. These controls exist so the guard cannot be removed or
# narrowed without a red suite, and so the NEGATIVES are nailed down: the value of
# this guard is entirely in NOT catching a real capture.

_P = {"1": 20.0, "2": 10.0}


def _ps():
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    import proj_series as PS
    return PS


def test_KNOWN_POSITIVE_a_frozen_week_re_read_every_day_appends_once():
    """The defect itself: the same week, the same bytes, three dates."""
    PS = _ps()
    s = []
    for d in ("2026-10-07", "2026-10-08", "2026-12-31"):
        s = PS.append_snapshot(s, d, "sleeper_weekly", _P, week=1)
    assert len(s) == 1, f"a frozen week re-read 3x wrote {len(s)} rows"
    assert s[0]["date"] == "2026-10-07", "the FIRST capture is the one kept"


def test_KNOWN_NEGATIVE_a_weekly_number_that_actually_moved_still_appends():
    """The guard is worthless if it also swallows a real refresh."""
    PS = _ps()
    s = PS.append_snapshot([], "2026-10-07", "sleeper_weekly", _P, week=1)
    s = PS.append_snapshot(s, "2026-10-08", "sleeper_weekly",
                           {"1": 21.0, "2": 10.0}, week=1)
    assert len(s) == 2, "a changed weekly projection must still be recorded"


def test_KNOWN_NEGATIVE_a_different_week_is_a_different_key():
    PS = _ps()
    s = PS.append_snapshot([], "2026-10-07", "sleeper_weekly", _P, week=1)
    s = PS.append_snapshot(s, "2026-10-08", "sleeper_weekly", _P, week=2)
    assert len(s) == 2, "week 2 is not a re-record of week 1"


def test_KNOWN_NEGATIVE_the_preseason_shape_is_untouched():
    """`week=None` is the preseason record; the guard must not reach it."""
    PS = _ps()
    s = PS.append_snapshot([], "2026-08-01", "sleeper", _P)
    s = PS.append_snapshot(s, "2026-08-02", "sleeper", _P)
    assert len(s) == 2, "the guard must only apply to rows carrying a week"


def test_KNOWN_NEGATIVE_a_same_day_re_run_still_REPLACES_rather_than_doubling():
    """The behaviour that was already there, pinned so the guard cannot break it."""
    PS = _ps()
    s = PS.append_snapshot([], "2026-10-07", "sleeper_weekly", _P, week=1)
    s = PS.append_snapshot(s, "2026-10-07", "sleeper_weekly", {"1": 99.0}, week=1)
    assert len(s) == 1 and s[-1]["proj"] == {"1": 99.0}
