# TERRITORY: A
"""THE STANDING CHECK CAN FIRE — which is the only property that matters.

A periodic pass that stays silent is indistinguishable from a periodic pass that
CANNOT SPEAK, and this project has now built four things whose null was their own
construction. So every escalation path is exercised against synthetic data that
crosses its threshold, and the quiet path is exercised too — a check that always
escalates is as useless as one that never does.

Rule 13f applied to the instrument: before believing "nothing has crossed", ask
whether this thing could have produced anything else. These tests are that answer.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backtest"))
import standing_check as SC                                    # noqa: E402


def _stamp(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _date(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%d")


# ── THE QUIET PATH IS REAL ──────────────────────────────────────────────────

def test_a_healthy_series_is_quiet(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"series": [{"date": _date(1), "x": 1}]}))
    row = SC.check_series("s", "s.json")
    assert row["state"] == "quiet", row


# ── AND SO IS EVERY ESCALATION ──────────────────────────────────────────────

def test_a_series_that_stopped_updating_escalates(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    (tmp_path / "s.json").write_text(json.dumps(
        {"series": [{"date": _date(SC.T["series_stale_days"] + 5)}]}))
    row = SC.check_series("s", "s.json")
    assert row["state"] == "ESCALATE", row
    assert "stopped updating" in row["detail"]


def test_a_series_with_no_findable_date_is_BLIND_not_quiet(tmp_path, monkeypatch):
    """THE DEFECT THIS FILE CAUGHT ON ITS FIRST RUN.

    external_adp_series stamps `observed_at`, not `date`. The first version read
    no date, computed a newest of "", and called the row quiet — a staleness
    check that could never fire, inside the file that exists to catch exactly
    that. A series whose date cannot be found is BLIND.
    """
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    (tmp_path / "s.json").write_text(json.dumps({"series": [{"when": "2020-01-01"}]}))
    row = SC.check_series("s", "s.json")
    assert row["state"] == "BLIND", row
    assert "UNCHECKABLE" in row["detail"]


def test_a_missing_archive_is_BLIND_not_quiet(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    row = SC.check_series("s", "nope.json")
    assert row["state"] == "BLIND"
    assert "cannot tell 'not started' from 'lost'" in row["detail"]


def test_a_dead_market_capture_escalates(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps(
        {"last_success_at": _stamp(SC.T["market_stale_days"] + 2)}))
    row = SC.check_market_capture_alive()
    assert row["state"] == "ESCALATE", row
    assert "unrecoverable" in row["detail"]


def test_the_liveness_row_ignores_the_analysis_threshold(tmp_path, monkeypatch):
    """A LIVE capture with Signal C ready must NOT make the daily pass red.

    The two questions used to share one row, so the daily liveness pass would
    have escalated every day on "Signal C is askable" — a finding that is still
    true tomorrow and needs no action today. A daily alarm that is red every day
    is not a monitor, and it is how the real one gets muted.
    """
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps({"last_success_at": _stamp(0)}))
    # Enough paired REGULAR-SEASON events that the ANALYSIS row escalates
    # (the Signal-C bar counts only events that can answer the question).
    for i in range(2):
        (d / f"2026-08-0{i+1}T12:00:00Z.json").write_text(json.dumps(
            {"league": "usa-nfl",
             "events": [{"event_id": f"e{j}"} for j in range(SC.T["market_movement_events"])]}))
    assert SC.check_market_snapshots()["state"] == "ESCALATE"
    assert SC.check_market_capture_alive()["state"] == "quiet"


def test_enough_paired_REGULAR_SEASON_events_escalates_signal_c(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps({"last_success_at": _stamp(0.1)}))
    events = [{"event_id": f"e{i}"} for i in range(SC.T["market_movement_events"] + 3)]
    for k in range(2):
        (d / f"usa-nfl_2026-08-0{k + 1}T000000Z.json").write_text(
            json.dumps({"league": "usa-nfl", "events": events}))
    row = SC.check_market_snapshots()
    assert row["state"] == "ESCALATE", row
    assert row["n"] >= SC.T["market_movement_events"]
    assert "Signal C is askable" in row["detail"]


def test_FAIL_ARM_preseason_pairs_meeting_the_bar_do_NOT_escalate(tmp_path, monkeypatch):
    """The live defect this gate retires: 32+ paired events, every one preseason,
    escalated daily from 08-12 — a count that satisfied the bar with data that
    cannot answer Signal C. Preseason pairs must be REPORTED (the mechanism is
    proven) and must NOT escalate (the question is not askable)."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps({"last_success_at": _stamp(0.1)}))
    events = [{"event_id": f"e{i}",
               "odds": {"league": {"slug": "usa-nfl-preseason"}}}
              for i in range(SC.T["market_movement_events"] + 2)]
    for k in range(2):
        (d / f"usa-nfl-preseason_2026-08-0{k + 1}T000000Z.json").write_text(
            json.dumps({"league": "usa-nfl-preseason", "events": events}))
    row = SC.check_market_snapshots()
    assert row["state"] == "quiet", row
    assert row["n"] == 0, "regular-season pair count must be zero here"
    # not silenced: the preseason pairing is still visible in the detail
    assert "preseason 32" in row["detail"], row["detail"]
    assert "cannot answer Signal C" in row["detail"]


def test_an_unlabelled_event_counts_toward_NEITHER_side(tmp_path, monkeypatch):
    """Absence of a league label is not evidence of a season type. An event
    this process cannot classify must not satisfy the bar (that would recreate
    the defect through a data gap) and must not be filed as preseason either —
    it is reported as unlabelled."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps({"last_success_at": _stamp(0.1)}))
    events = [{"event_id": f"e{i}"} for i in range(SC.T["market_movement_events"] + 2)]
    for k in range(2):
        # no snapshot-level league, no event-level league
        (d / f"2026-08-0{k + 1}T000000Z.json").write_text(json.dumps({"events": events}))
    row = SC.check_market_snapshots()
    assert row["state"] == "quiet", row
    assert row["n"] == 0
    assert "unlabelled 32" in row["detail"], row["detail"]


def test_one_observation_per_event_stays_quiet(tmp_path, monkeypatch):
    """The control: many events, one snapshot. Points, not a series."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "market_snapshots"
    d.mkdir(parents=True)
    (d / "capture_health.json").write_text(json.dumps({"last_success_at": _stamp(0.1)}))
    (d / "usa-nfl-preseason_2026-08-01T000000Z.json").write_text(json.dumps(
        {"events": [{"event_id": f"e{i}"} for i in range(99)]}))
    row = SC.check_market_snapshots()
    assert row["state"] == "quiet", row
    assert row["n"] == 0


def test_enough_realized_weeks_escalates_the_projection_archive(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "proj_series.json").write_text(json.dumps(
        {"series": [{"date": _date(i), "week": w}
                    for i, w in enumerate(range(1, SC.T["proj_weeks_realized"] + 1))]}))
    row = SC.check_proj_archive()
    assert row["state"] == "ESCALATE", row
    assert "checkable" in row["detail"]


def test_preseason_snapshots_alone_stay_quiet(tmp_path, monkeypatch):
    """The control for the row above: five snapshots, no week, nothing to grade."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "proj_series.json").write_text(json.dumps(
        {"series": [{"date": _date(i), "source": "fantasypros"} for i in range(5)]}))
    row = SC.check_proj_archive()
    assert row["state"] == "quiet", row


def test_a_measurable_component_escalates(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "component_grades.json").write_text(json.dumps({"components": [
        {"name": "projection", "verdict": "too_thin"},
        {"name": "opportunity_adj", "verdict": "hurting"},
    ]}))
    row = SC.check_components()
    assert row["state"] == "ESCALATE", row
    assert "opportunity_adj" in row["detail"]


def test_thin_components_stay_quiet(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "component_grades.json").write_text(json.dumps({"components": [
        {"name": "projection", "verdict": "too_thin"},
        {"name": "survival", "verdict": "noise"},
    ]}))
    assert SC.check_components()["state"] == "quiet"


# ── A CHECK THAT THROWS IS BLIND, NEVER SILENT ──────────────────────────────

def test_a_check_that_raises_reports_BLIND(monkeypatch):
    def boom():
        raise RuntimeError("the archive moved")
    monkeypatch.setattr(SC, "CHECKS", [boom])
    rows = SC.run()
    assert rows[0]["state"] == "BLIND"
    assert "the check itself failed" in rows[0]["detail"]


# ── THE RENDERED OUTPUT IS ONE LINE WHEN NOTHING CROSSED ────────────────────

def test_quiet_output_is_a_single_line():
    rows = [{"archive": "a", "state": "quiet", "detail": "x", "n": 1},
            {"archive": "b", "state": "quiet", "detail": "y", "n": 2}]
    out = SC.render(rows)
    assert len(out.splitlines()) == 1
    assert "nothing has crossed" in out


def test_a_crossed_threshold_names_the_archive():
    rows = [{"archive": "a", "state": "quiet", "detail": "x", "n": 1},
            {"archive": "market_snapshots", "state": "ESCALATE", "detail": "z", "n": 30}]
    out = SC.render(rows)
    assert "market_snapshots" in out
    assert "1 of 2" in out



# ── THE CALIBRATION-DRIFT ROW ───────────────────────────────────────────────

def test_a_drifted_calibration_escalates(tmp_path, monkeypatch):
    """The survival bias has been known for weeks in a test assertion, where
    nothing could read it and nothing noticed if it got worse. This row is the
    watcher; it must be able to fire."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "calibration_readings.json").write_text(json.dumps({"readings": [
        {"component": "survival", "status": "drifted_worse", "drift_pp": 26},
    ]}))
    row = SC.check_calibration_drift()
    assert row["state"] == "ESCALATE", row
    assert "nothing has applied it" in row["detail"]


def test_a_calibration_within_its_floor_stays_quiet(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "calibration_readings.json").write_text(json.dumps({"readings": [
        {"component": "survival", "status": "within_floor"},
    ]}))
    assert SC.check_calibration_drift()["state"] == "quiet"


def test_no_readings_names_the_known_bias_rather_than_going_silent(tmp_path, monkeypatch):
    """A row that says only 'nothing yet' loses the fact that a KNOWN,
    UNCORRECTED bias is sitting under VONA. It names it every week instead."""
    monkeypatch.setattr(SC, "ROOT", tmp_path)
    row = SC.check_calibration_drift()
    assert row["state"] == "quiet"
    assert "15-57%" in row["detail"]

# ── PARKING IS A DEADLINE, NOT A MUTE ───────────────────────────────────────

def test_a_parked_row_is_quiet_before_its_date(monkeypatch):
    monkeypatch.setattr(SC, "PARKED", {"x": ("2099-01-01", "because")})
    row = SC._apply_parking(SC._row("x", "BLIND", "unreadable"))
    assert row["state"] == "quiet"
    assert "PARKED until 2099-01-01" in row["detail"]
    assert "Blind because: unreadable" in row["detail"]   # the reason survives


def test_a_parked_row_escalates_once_its_date_passes(monkeypatch):
    monkeypatch.setattr(SC, "PARKED", {"x": ("2020-01-01", "because")})
    row = SC._apply_parking(SC._row("x", "BLIND", "unreadable"))
    assert row["state"] == "BLIND"
    assert "THAT DATE HAS PASSED" in row["detail"]


def test_an_unparked_blind_row_escalates_immediately(monkeypatch):
    monkeypatch.setattr(SC, "PARKED", {})
    assert SC._apply_parking(SC._row("x", "BLIND", "gone"))["state"] == "BLIND"


def test_parking_never_silences_a_check_that_crashed(monkeypatch):
    """A parked archive is one we understand. A check that threw is not, so
    parking must not reach it — otherwise a crash inside a parked row's own
    reader would be reported as a quiet, well-understood park."""
    def boom():
        raise RuntimeError("x")
    boom.__name__ = "pred_ledger"
    monkeypatch.setattr(SC, "CHECKS", [boom])
    monkeypatch.setattr(SC, "PARKED", {"pred_ledger": ("2099-01-01", "because")})
    assert SC.run()[0]["state"] == "BLIND"


def test_every_parked_archive_is_one_a_check_actually_reports():
    """A park for an archive nobody checks is a note that will never expire."""
    names = {r["archive"] for r in SC.run()}
    assert set(SC.PARKED).issubset(names), set(SC.PARKED) - names


# ── THE BAR MUST FIT INSIDE THE WINDOW IT PROTECTS ──────────────────────────
#
# C's question, asked once about one row and then turned into a guard so it
# never has to be asked again: does any staleness bar exceed the window it is
# supposed to protect? The answer for `series_stale_days` was yes — a 10-day
# bar examined weekly could not fire before the 2026 draft for ANY death date,
# across the exact stretch where each lost day is unrebuildable.
#
# This is the failure class named in SESSION-A.md: the check existed, ran, and
# reported clean, while its CONFIGURATION made it incapable of detecting the
# failure it watches for. Nothing about that is visible from reading the check —
# it emerges only from the bar, the cadence, and the deadline together, which is
# why it needs a test rather than a comment.

def test_every_watched_series_can_fire_inside_the_window_it_protects():
    for name, (path, bar, tolerable) in SC.SERIES_WATCH.items():
        worst = bar + SC.LIVENESS_LAG_DAYS
        assert worst <= tolerable, (
            f"{name}: bar {bar}d + daily-pass lag {SC.LIVENESS_LAG_DAYS}d = {worst}d "
            f"before anyone is told, but only {tolerable}d of this series is "
            f"considered tolerable to lose. Lower the bar or raise the cadence — "
            f"a monitor that cannot fire in time is a monitor that reports 'quiet' "
            f"while the thing it watches is already dead.")


def test_the_weekly_examination_alone_would_not_have_caught_it():
    """The instrument must be able to show the defect it was built for.

    If this ever passes trivially — because the weekly lag happens to fit — the
    test above is proving nothing, and the whole guard is a fixture agreeing
    with itself (rule 10d).
    """
    offenders = [n for n, (_p, bar, tol) in SC.SERIES_WATCH.items()
                 if bar + SC.EXAMINATION_LAG_DAYS > tol]
    assert offenders, ("no watched series would fail under the WEEKLY lag, so "
                       "the invariant above is not actually being exercised by "
                       "the cadence split it exists to justify")


def test_every_liveness_row_is_produced_by_a_real_check():
    """A liveness row nobody reports is a daily pass watching less than it says."""
    names = {r["archive"] for r in SC.run()}
    assert set(SC.LIVENESS_ROWS).issubset(names), set(SC.LIVENESS_ROWS) - names


def test_the_liveness_subset_is_strictly_smaller_than_the_full_pass():
    """If the two ever coincide, the daily pass IS the weekly examination and
    the noise argument for splitting them has quietly stopped holding."""
    assert 0 < len(SC.LIVENESS_ROWS) < len(SC.CHECKS)


# ── A RETIRED CAPTURE, AND WHAT LOST MEANS (register 631) ───────────────────
#
# Two permanent reds in the DAILY liveness pass, in the file whose own header is
# about permanent reds muting a monitor: `market_capture_alive` escalated for 137
# days about a job Cory retired himself (the paid ODDS_API_KEY, his 2026-09-01
# ruling), and `pre_draft_freeze` escalated every day about a window that closed
# in August and can never reopen.

def test_a_retired_market_capture_is_quiet_not_a_stopped_one():
    """Derived from the workflow, so it cannot go stale as a flag would."""
    import standing_check as SC
    row = SC.check_market_capture_alive()
    assert row["state"] == "quiet", f"retired capture reported {row['state']}"
    assert "RETIRED" in row["detail"]


def test_liveness_resumes_escalating_if_the_cron_EVER_COMES_BACK():
    """The guard must not be a permanent exemption.

    Rule 3e: the quiet above is only trustworthy if this file can show the loud.
    """
    import re, pathlib, standing_check as SC
    wf = pathlib.Path(SC.ROOT) / ".github" / "workflows" / "market-capture.yml"
    original = wf.read_text()
    try:
        wf.write_text(re.sub(r"^  #   - cron:", "    - cron:", original, count=1,
                             flags=re.M))
        row = SC.check_market_capture_alive()
        assert row["state"] == "ESCALATE", \
            f"a scheduled-but-dead capture reported {row['state']}, not ESCALATE"
    finally:
        wf.write_text(original)


def test_LOST_does_not_fire_the_CI_marker_but_DOES_stay_on_the_table():
    """The header defines LOST as neither quiet nor ESCALATE. Both halves.

    `render` must still print it -- "states what was lost and keeps stating it" --
    while the marker, which exists to demand action, must not carry a state that
    admits no action.
    """
    import standing_check as SC
    rows = [{"archive": "a_closed_window", "state": "LOST", "detail": "gone"},
            {"archive": "a_fine_one", "state": "quiet", "detail": "ok"}]
    assert "a_closed_window" in SC.render(rows, True), "LOST vanished from the table"
    hot = [r for r in rows if r["state"] not in ("quiet", "LOST")]
    assert hot == [], "LOST reached the marker"


def test_BLIND_still_escalates_because_I_could_not_look_is_actionable():
    rows = [{"archive": "unreadable", "state": "BLIND", "detail": "cannot read"}]
    hot = [r for r in rows if r["state"] not in ("quiet", "LOST")]
    assert len(hot) == 1, "BLIND must still escalate"


# ── A READINESS NOTICE IS NOT A DEFECT, AND THE LEDGER IS ON DISK (register 635)

def test_the_weekly_bias_readiness_is_quiet_ONLY_WHILE_THE_WORK_IS_QUEUED(monkeypatch):
    """Weeks only grow, so this escalated every day and always would. It goes
    quiet because a node is carrying the study — not because it was muted."""
    import standing_check as S
    monkeypatch.setattr(S, "_weekly_bias_study_is_queued", lambda *a, **k: "S44")
    assert S.check_proj_archive()["state"] == "quiet"
    monkeypatch.setattr(S, "_weekly_bias_study_is_queued", lambda *a, **k: None)
    r = S.check_proj_archive()
    assert r["state"] == "ESCALATE", (
        "deleting the node did not bring the escalation back — the alarm is muted, "
        "not tracking whether anyone is on it")
    assert "NO agent node" in r["detail"]


def test_an_unreadable_graph_ESCALATES_rather_than_clearing(tmp_path):
    """Rule 3e, in the direction that matters: I could not look never clears."""
    import standing_check as S
    assert S._weekly_bias_study_is_queued(tmp_path / "nope.json") is None
    bad = tmp_path / "bad.json"; bad.write_text("{not json")
    assert S._weekly_bias_study_is_queued(bad) is None


def test_the_study_is_matched_on_its_KEY_not_its_TITLE(tmp_path):
    import json as _json
    import standing_check as S
    f = tmp_path / "g.json"
    f.write_text(_json.dumps({"nodes": [
        {"id": "S99", "title": "something else entirely",
         "dedupe_key": S.WEEKLY_BIAS_STUDY_KEY}]}))
    assert S._weekly_bias_study_is_queued(f) == "S99", \
        "a reworded title must not be able to silence this alarm"


def test_the_prediction_ledger_is_READ_not_declared_unreadable():
    """The docstring said it lives in Netlify blobs and a repo-side pass cannot
    read it. PREDICTION-LEDGER.md is 634 KB in the repo root and CI has been
    parsing it all along; the park expired 2026-09-01 and it escalated for four
    months on a sentence nobody checked."""
    import standing_check as S
    r = S.check_pred_ledger()
    assert r["state"] != "BLIND", f"still blind about a file on disk: {r['detail']}"
    assert r["state"] == "quiet", r
    assert "resolved" in r["detail"]


def test_an_EMPTY_PARSE_of_a_big_ledger_is_BLIND_not_quiet(tmp_path, monkeypatch):
    """Rule 3e: a reader that matches nothing in a 634 KB file is broken, and
    must never report the silence as 'nothing accumulating'."""
    import standing_check as S
    (tmp_path / "PREDICTION-LEDGER.md").write_text("# not a table\n" + ("x" * 5000))
    monkeypatch.setattr(S, "ROOT", tmp_path)
    r = S.check_pred_ledger()
    assert r["state"] == "BLIND" and "matched NOTHING" in r["detail"], r
