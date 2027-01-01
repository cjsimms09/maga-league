# TERRITORY: C
"""Capture cron health -- register: page-turn dispatch, item 6 ("register
155's class must never need a human to notice again"). The
external_adp_series.json extractor test uses the real committed store's
own date-only `observed_at` shape (verified by hand before writing the
extractor, rule 3f) -- not an invented format.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import capture_cron_health as CCH  # noqa: E402


def test_parse_timestamp_handles_a_full_iso_datetime():
    dt = CCH.parse_timestamp("2026-08-20T12:00:00Z")
    assert dt.year == 2026 and dt.month == 8 and dt.day == 20
    assert dt.tzinfo is not None


def test_parse_timestamp_handles_a_real_date_only_string():
    # THE REAL SHAPE: external_adp_series.json's `observed_at` is
    # "2026-08-17", not a full datetime -- verified against the live file.
    dt = CCH.parse_timestamp("2026-08-17")
    assert dt.year == 2026 and dt.month == 8 and dt.day == 17
    assert dt.tzinfo is not None  # naive result stamped UTC, comparable to `now`


def test_parse_timestamp_returns_none_for_garbage():
    assert CCH.parse_timestamp("") is None
    assert CCH.parse_timestamp(None) is None
    assert CCH.parse_timestamp("not a date") is None


def test_latest_series_entry_extracts_the_real_shape():
    extractor = CCH._latest_series_entry("series", "observed_at")
    doc = {"series": [{"observed_at": "2026-08-11"}, {"observed_at": "2026-08-17"}]}
    assert extractor(doc) == "2026-08-17"  # the LAST entry, not sorted again


def test_latest_series_entry_returns_none_on_empty_series():
    extractor = CCH._latest_series_entry("series", "observed_at")
    assert extractor({"series": []}) is None
    assert extractor({}) is None


def test_is_healthy_accepts_ok_and_pending_rejects_everything_else():
    assert CCH.is_healthy("OK") is True
    assert CCH.is_healthy("OK (no timestamp field)") is True
    assert CCH.is_healthy("PENDING (preseason-gated)") is True
    assert CCH.is_healthy("STALE") is False
    assert CCH.is_healthy("MISSING") is False
    assert CCH.is_healthy("CONTROL_FAILED") is False


# ── real fail arm: a genuinely stale file must be caught, not just a
#    currently-passing check (rule 3e) ──────────────────────────────────

def test_check_store_flags_a_genuinely_stale_file(tmp_path, monkeypatch):
    monkeypatch.setattr(CCH, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "external_adp_series.json").write_text(json.dumps(
        {"series": [{"observed_at": "2026-08-01"}]}))
    spec = CCH.MANIFEST["external_adp_series"]
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    result = CCH.check_store("external_adp_series", spec, now)
    assert result["status"] == "STALE"
    assert result["age_days"] > 15


def test_check_store_passes_a_genuinely_fresh_file(tmp_path, monkeypatch):
    monkeypatch.setattr(CCH, "ROOT", tmp_path)
    d = tmp_path / "draft" / "data"
    d.mkdir(parents=True)
    (d / "external_adp_series.json").write_text(json.dumps(
        {"series": [{"observed_at": "2026-08-20"}]}))
    spec = CCH.MANIFEST["external_adp_series"]
    now = datetime(2026, 8, 20, 12, tzinfo=timezone.utc)
    result = CCH.check_store("external_adp_series", spec, now)
    assert result["status"] == "OK"


def test_check_store_reports_missing_as_a_real_problem_when_not_gated(tmp_path, monkeypatch):
    monkeypatch.setattr(CCH, "ROOT", tmp_path)
    (tmp_path / "draft" / "data").mkdir(parents=True)
    spec = CCH.MANIFEST["external_adp_series"]  # not preseason_gated
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    result = CCH.check_store("external_adp_series", spec, now)
    assert result["status"] == "MISSING"


def test_check_store_treats_a_preseason_gated_absence_as_pending_not_a_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(CCH, "ROOT", tmp_path)
    (tmp_path / "draft" / "backtest").mkdir(parents=True)
    spec = CCH.MANIFEST["fp_expert_ranks_weekly"]  # preseason_gated: True
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    result = CCH.check_store("fp_expert_ranks_weekly", spec, now)
    assert result["status"] == "PENDING (preseason-gated)"
    assert CCH.is_healthy(result["status"]) is True


def test_check_store_control_only_reports_failure_when_the_control_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(CCH, "ROOT", tmp_path)
    d = tmp_path / "draft" / "backtest"
    d.mkdir(parents=True)
    (d / "player_bio_capital.json").write_text(json.dumps(
        {"rule_3e_control": {"ok": False}}))
    spec = CCH.MANIFEST["player_bio_capital"]
    now = datetime(2026, 8, 20, tzinfo=timezone.utc)
    result = CCH.check_store("player_bio_capital", spec, now)
    assert result["status"] == "CONTROL_FAILED"


# ── real integration: against the ACTUAL committed weekly_projection_archive
#    output, whichever week is currently on disk ────────────────────────

def test_run_against_the_real_committed_stores_does_not_crash():
    doc = CCH.run()
    names = {r["name"] for r in doc["results"]}
    assert names == set(CCH.MANIFEST)
    assert "checked_at" in doc


# ── weekly_own_grades' TIMESTAMP IS ONE LEVEL DOWN (register 633) ───────────
#
# `_flat_field("graded_at")` was pointed at a field grades_<season>.json has
# never carried, so the check reported NO_TIMESTAMP -- its own "I could not
# look" -- and failed the run. Freshness lives in `weeks`, a dict of week
# entries each carrying its own `graded_at`.

def test_the_newest_grade_is_read_from_the_week_entries():
    from capture_cron_health import _newest_in_mapping
    doc = {"weeks": {"1": {"graded_at": "2026-09-15T00:00:00Z"},
                     "16": {"graded_at": "2026-12-29T00:00:00Z"}}}
    assert _newest_in_mapping("weeks", "graded_at")(doc) == "2026-12-29T00:00:00Z"


def test_the_MAX_is_over_values_not_the_newest_STRING_KEY():
    """The trap: sorted(weeks)[-1] is "9", not "16".

    Taking the newest KEY would report a mid-season grade as the freshest and
    read perfectly plausibly -- the shape rule 3i is about.
    """
    from capture_cron_health import _newest_in_mapping
    doc = {"weeks": {"9":  {"graded_at": "2026-11-03T00:00:00Z"},
                     "16": {"graded_at": "2026-12-29T00:00:00Z"}}}
    got = _newest_in_mapping("weeks", "graded_at")(doc)
    assert got == "2026-12-29T00:00:00Z", \
        f"read {got} — that is week 9, which sorts last as a STRING"


def test_a_missing_or_wrong_shaped_mapping_returns_None_not_a_crash():
    from capture_cron_health import _newest_in_mapping
    ex = _newest_in_mapping("weeks", "graded_at")
    assert ex({}) is None
    assert ex({"weeks": []}) is None
    assert ex({"weeks": {"1": {}}}) is None
    assert ex(None) is None


def test_the_LIVE_store_now_yields_a_timestamp():
    """Rule 3e: the unit controls above pass on a fixture either way."""
    import json, pathlib
    from capture_cron_health import _newest_in_mapping
    f = pathlib.Path(__file__).resolve().parents[1] / "data" / "weekly_own" / "grades_2026.json"
    if not f.exists():
        return
    got = _newest_in_mapping("weeks", "graded_at")(json.loads(f.read_text()))
    assert got, "the committed grades store still yields no timestamp"


# ── THE NEWEST CAPTURE IS READ FROM CONTENTS, NOT mtime (register 635) ──────
#
# `sorted(..., key=st_mtime)[-1]` made this monitor non-deterministic in the
# only place it runs: a fresh CI checkout writes every file at the same moment,
# so "newest" fell to clone order. The identical commit read weekly_projection_
# archive as 0.3d old locally and STALE (51.9d) in Actions.

def test_KNOWN_POSITIVE_tied_mtimes_still_find_the_newest_CAPTURE(tmp_path, monkeypatch):
    """Reproduces the CI condition exactly: every file stamped the same second."""
    import json as _json, os, time
    from capture_cron_health import newest_matching_file
    import capture_cron_health as H
    d = tmp_path / "draft" / "data" / "arc"
    d.mkdir(parents=True)
    # w9 sorts AFTER w17 lexically, which is the other way to get this wrong.
    for nm, ts in (("arc_2026_w17.json", "2026-12-31T22:00:00Z"),
                   ("arc_2026_w5.json",  "2026-10-05T22:00:00Z"),
                   ("arc_2026_w9.json",  "2026-11-03T22:00:00Z")):
        (d / nm).write_text(_json.dumps({"captured_at": ts}))
    stamp = time.time()
    for f in d.iterdir():
        os.utime(f, (stamp, stamp))
    monkeypatch.setattr(H, "ROOT", tmp_path)
    got = newest_matching_file("draft/data/arc/arc_*.json",
                               H._flat_field("captured_at"))
    assert got.name == "arc_2026_w17.json", (
        f"picked {got.name} — with mtimes tied the selection fell back to order, "
        "which is the defect; w9 is the lexical trap and w5 is neither")


def test_without_an_extractor_it_still_falls_back_to_mtime(tmp_path, monkeypatch):
    """The no-timestamp-field stores have nothing else to go on."""
    import capture_cron_health as H
    from capture_cron_health import newest_matching_file
    import os, time
    d = tmp_path / "draft" / "data" / "arc"; d.mkdir(parents=True)
    (d / "a.json").write_text("{}"); (d / "b.json").write_text("{}")
    os.utime(d / "a.json", (time.time() - 5000, time.time() - 5000))
    monkeypatch.setattr(H, "ROOT", tmp_path)
    assert newest_matching_file("draft/data/arc/*.json").name == "b.json"


def test_unparseable_files_do_not_hide_a_readable_newest(tmp_path, monkeypatch):
    import json as _json, capture_cron_health as H
    from capture_cron_health import newest_matching_file
    d = tmp_path / "draft" / "data" / "arc"; d.mkdir(parents=True)
    (d / "broken.json").write_text("{not json")
    (d / "good.json").write_text(_json.dumps({"captured_at": "2026-12-31T00:00:00Z"}))
    monkeypatch.setattr(H, "ROOT", tmp_path)
    got = newest_matching_file("draft/data/arc/*.json", H._flat_field("captured_at"))
    assert got.name == "good.json"
