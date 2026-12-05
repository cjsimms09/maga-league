"""THE ADP DRAFT MARKET IS SEASONAL, AND SCOPING FOR THAT MUST NOT BECOME A BYPASS.

Cory, 2026-11-10, on making the model useful for next year's draft. The answer
turned out not to be a new data source.

⛔ WHAT HAPPENED. `test_adp_sd_measured.py` grades our ADP-dispersion formula
against the market's published dispersion. Every row it grades is tagged
`ffc-published` — a standard deviation FantasyFootballCalculator computes from
MOCK DRAFTS. Mock drafts stop when real drafts stop. Measured in the per-source
archive:

    09-10: 187 rows · 09-11: 160 · 09-12: 157 · 09-13: 154 · then nothing

FFC did not break; it wound down. `draft/tools/ffc_adp_probe.py` returns
FFC_NO_LONGER_SERVES_2026 and PROVES ITSELF against 2024/2025, so the 2026 null
is a finding rather than a broken fetch — rule 3e the right way round.
FantasyPros, a year-round RANKING service rather than a draft market, keeps
publishing 365 rows a day beside it.

⚠️ AND IT HELD THE DRAFT BOARD SHUT FOR TWO MONTHS. The nightly build runs this
suite as its acceptance gate, so six failures in that one file counted as
BLOCKING. The board last published 2026-09-10 — three days before FFC's last
day — and was refused every night after (registers 538, 546).

THE FIX IS SCOPE, NOT A LOWERED BAR, which is what register 538 ruled:
"SCOPE when the 150 floor applies; do not lower it." Out of season the honest
verdict is UNMEASURABLE — with no market there is no such claim as "our formula
does not track the market". In season it fails exactly as loudly as before.

⚠️ THE RISK THIS FILE EXISTS FOR: a scope is one edit away from a bypass. These
tests pin all three states, because only the third one proves the teeth are
still there.

    committed board, draft-season rows present -> RUNS      (coverage kept)
    market wound down AND rows gone            -> SKIPS     (board unblocked)
    market LIVE but rows gone                  -> FAILS     (a real break)

Measured when it shipped: 12 passed/1 skipped · 2 passed/11 skipped exit 0 ·
6 failed exit 1, in that order.

Run: python -m pytest draft/tests/test_draft_market_scoping.py -q
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft" / "tests"))


def _load(monkeypatch, archive_days, board_ffc_rows):
    """Import test_adp_sd_measured with a synthetic archive and board."""
    arch = {"series": [{"source": "ffc", "observed_at": d, "rows": {"1": 10.0}}
                       for d in archive_days]}
    board = {"players": [
        {"player_id": str(i), "name": f"p{i}", "position": "RB",
         "adp": 20 + (i % 150), "adp_sd": 2.0 + (i % 97) / 10.0,
         "adp_sd_source": "ffc-published"}
        for i in range(board_ffc_rows)]}
    ap = ROOT / "draft" / "data" / "external_source_prices.json"
    bp = ROOT / "public" / "draft_data.json"
    real_read = Path.read_text

    def fake_read(self, *a, **k):
        if self == ap:
            return json.dumps(arch)
        if self == bp:
            return json.dumps(board)
        return real_read(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", fake_read)
    sys.modules.pop("test_adp_sd_measured", None)
    return importlib.import_module("test_adp_sd_measured")


def test_a_wound_down_market_with_no_rows_SKIPS():
    """The off-season state. The board must not be refused for the absence of a
    market that does not exist."""
    mp = pytest.MonkeyPatch()
    try:
        m = _load(mp, ["2026-09-13"], 0)
        assert m._LIVE is False, m._WHY
        assert m._MEASURABLE is False
        assert m.needs_live_market.args[0] is True, "should skip"
        assert "wound down" in m._WHY
    finally:
        mp.undo()


def test_a_LIVE_market_with_no_rows_still_FAILS():
    """⚠️ THE TOOTH. If this stops holding, the scope has become a bypass and a
    real capture break publishes a board with no measured dispersion behind it."""
    mp = pytest.MonkeyPatch()
    try:
        m = _load(mp, [dt.date.today().isoformat()], 0)
        assert m._LIVE is True, m._WHY
        assert m._MEASURABLE is False
        assert m.needs_live_market.args[0] is False, (
            "a live market with no measured rows MUST NOT skip — that is a "
            "capture break and the gate has to refuse it")
    finally:
        mp.undo()


def test_rows_on_the_board_keep_the_grade_RUNNING_even_out_of_season():
    """Coverage is not thrown away because the calendar moved: the committed
    board still carries draft-season dispersions and they are still graded."""
    mp = pytest.MonkeyPatch()
    try:
        m = _load(mp, ["2026-09-13"], 200)
        assert m._LIVE is False
        assert m._MEASURABLE is True
        assert m.needs_live_market.args[0] is False, "should RUN"
    finally:
        mp.undo()


def test_an_unreadable_archive_assumes_the_market_is_LIVE():
    """Fail closed. Not knowing whether the market exists must not silence a
    guard — refusing to skip is the safe direction."""
    mp = pytest.MonkeyPatch()
    try:
        ap = ROOT / "draft" / "data" / "external_source_prices.json"
        real_read = Path.read_text

        def fake_read(self, *a, **k):
            if self == ap:
                raise OSError("gone")
            return real_read(self, *a, **k)

        mp.setattr(Path, "read_text", fake_read)
        sys.modules.pop("test_adp_sd_measured", None)
        m = importlib.import_module("test_adp_sd_measured")
        live, why = m._draft_market_is_live()
        assert live is True and "assuming the market is live" in why
    finally:
        mp.undo()
        sys.modules.pop("test_adp_sd_measured", None)


AMBIGUOUS_BAND = (3, 21)   # days: above a live cadence, below a real dormancy


def test_the_threshold_cannot_fire_on_a_LIVE_market():
    """The 21-day bar must sit in the EMPTY MIDDLE of a bimodal gap
    distribution: publishing cadence on one side, dormancy on the other.

    ⚠️ THIS TEST WAS WRONG AND IT WAS MY OWN. It asserted `max(gaps) < 21`
    while its docstring claimed to measure "the longest gap between
    consecutive FFC days IN SEASON". It measured the longest gap ANYWHERE in
    the archive — which by construction includes the wind-down the threshold
    exists to detect. So it was guaranteed to fail the moment FFC went quiet
    for three weeks, and it did: it reported 72 days and refused the board as
    an unclassified failure. The name said one thing and the computation did
    another; nothing about the threshold was ever broken.

    ⚠️ AND MEASURING IT PROPERLY OVERTURNED SOMETHING I TOLD CORY. I reported
    that FFC is seasonal and "returns next summer". The real archive:

        41 FFC days, 2026-08-14 .. 2026-12-04
        gap histogram  {1: 38, 2: 1, 72: 1}
        the 72-day hole is 2026-09-13 -> 2026-11-24

    FFC resumed on 2026-11-24 and has published daily since — EIGHT MONTHS
    earlier than I said, and it is live today. The dispersion anchor we spent
    a session looking for a replacement for is back on its own.

    WHY THIS SHAPE IS THE RIGHT ASSERTION. Both sides of the threshold are now
    measurable from real data, which they were not when this was written: an
    active cadence of 1-2 days, a dormancy of 72. A single `max(gaps)` bound
    cannot express that. What the threshold needs is that NOTHING lands in the
    ambiguous band between them, so no real gap can be misread in either
    direction. This fails if someone tightens the bar toward a live cadence,
    which was the original intent, AND it now also fails if the market starts
    publishing so raggedly that live and dormant stop being distinguishable.
    """
    arch = json.loads(
        (ROOT / "draft" / "data" / "external_source_prices.json").read_text())
    ser = arch.get("series") or arch
    days = sorted({str(e.get("observed_at")) for e in ser
                   if isinstance(e, dict) and e.get("source") == "ffc"
                   and (e.get("rows") or {})})
    assert len(days) >= 10, f"only {len(days)} FFC days — cannot calibrate"
    gaps = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
            for a, b in zip(days, days[1:])]

    lo, hi = AMBIGUOUS_BAND
    straddling = sorted(g for g in gaps if lo <= g <= hi)
    assert not straddling, (
        f"FFC gaps {straddling} land between a live cadence (<{lo}d) and a "
        f"real dormancy (>{hi}d), so the {hi}-day threshold can no longer "
        f"tell the two apart. Full histogram: "
        f"{ {g: gaps.count(g) for g in sorted(set(gaps))} }")

    cadence = [g for g in gaps if g < lo]
    assert cadence, "no active-cadence gaps at all — is FFC still publishing?"
    assert max(cadence) < hi, (
        f"the active publishing cadence reaches {max(cadence)} days, which the "
        f"{hi}-day wound-down threshold would mistake for the off-season")


# ── THE SECOND SCOPE, AND THE SAME RISK ─────────────────────────────────────
#
# 2026-12-05 added `_draft_window` to the same file, scoping three REGIME checks
# (the market's dispersion rate against its August band, the shipped 0.11/2.0
# pair tracking it, and how many sub-150 rows lean on the fitted rule) to the
# draft window rather than to "is the market live". FFC resumed publishing on
# 2026-11-24 after a 72-day dormancy, so the live-market scope above correctly
# opened — and the three tests then graded a DECEMBER market against an AUGUST
# calibration and blocked the board while nothing was wrong with it.
#
# THAT SCOPE IS ONE EDIT FROM A BYPASS IN A WAY THE FIRST ONE IS NOT, because it
# reads a DATE rather than the archive. Two specific ways it could die quietly:
#
#   1. returning False forever — the three tests would be permanently off and
#      the suite would stay green, which is the shape this whole file exists to
#      prevent;
#   2. reading `draft.start_date` literally. The config says 2026-08-22 and will
#      keep saying it until somebody updates it for 2027, so a literal read
#      holds the window shut from 2027-09-12 onward. The window must re-arm from
#      a config nobody maintains.
#
# Case 2 is the one worth the test: it is invisible, it arrives a year late, and
# it lands in the exact week the war room reopens.
def _window():
    sys.modules.pop("test_adp_sd_measured", None)
    m = importlib.import_module("test_adp_sd_measured")
    return m._draft_window


@pytest.mark.parametrize("day, expect, why", [
    ("2026-08-22", True,  "draft day itself"),
    ("2026-08-10", True,  "12 days before the draft — prime mock-draft season"),
    ("2026-06-23", True,  "60 days before, the far edge of the window"),
    ("2026-09-12", True,  "21 days after, the near edge"),
    ("2026-06-22", False, "61 days before — outside"),
    ("2026-09-13", False, "22 days after — outside"),
    ("2026-12-05", False, "the day this scope was added; 105 days after"),
    ("2027-02-01", False, "deep in the off-season"),
    # ⭐ THE ONE THAT MATTERS: a config still reading 2026-08-22, a year later.
    ("2027-08-15", True,  "NEXT YEAR, stale config — the window must re-arm"),
    ("2028-08-20", True,  "two years on, same stale config"),
])
def test_the_draft_window_opens_and_shuts_on_known_days(day, expect, why):
    import datetime as _dt
    inside, reason = _window()(_dt.date.fromisoformat(day))
    assert inside is expect, f"{day} ({why}): got {inside}, said {reason}"


def test_the_window_FAILS_CLOSED_when_the_draft_date_cannot_be_read():
    """Not knowing when the draft is must ENFORCE, never skip. A guard that
    switches itself off on a missing config is the failure this file is about."""
    mp = pytest.MonkeyPatch()
    try:
        cfg = ROOT / "draft" / "config" / "league_config.json"
        real = Path.read_text

        def fake(self, *a, **k):
            if self == cfg:
                raise OSError("gone")
            return real(self, *a, **k)

        mp.setattr(Path, "read_text", fake)
        inside, reason = _window()()
        assert inside is True, reason
        assert "fail closed" in reason.lower(), reason
    finally:
        mp.undo()
        sys.modules.pop("test_adp_sd_measured", None)
