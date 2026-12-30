"""THE CAPTURE THAT IS THE EXPERIMENT MUST NOT LOSE DAYS QUIETLY.

── WHY THIS FILE EXISTS ───────────────────────────────────────────────────────

`draft/data/proj_series.json` is the frozen record of what Sleeper and
FantasyPros projected, day by day, before anyone knew the answers. Tracing
`PREDICTION-LEDGER` P39 on 2026-08-18 established what rests on it:

**We have never once measured our own model against Sleeper.** Not at any
position, on any season. `model_accuracy_v5/v6`'s promotion bar is *"beat BOTH
NAIVE baselines"* — Sleeper is not in it — and v5 records `api.sleeper.app: "no
route"` with the consequence stated outright: the bar *"first becomes measurable
at the January 2027 grade of the frozen 2026 proj_series, which prices Sleeper,
FP and own_v5 on the same season."*

**So this file is not an input to the experiment. It IS the experiment**, and it
is the only one that can ever settle `CORY-ASKS` A2 — the source ruling Cory has
been waiting on. A day lost here is not a day of data; it is a permanent hole in
the only evidence that can answer the question, and retroactive fetches leak
(exp33), so it cannot be backfilled.

── WHAT IT ALREADY LOST ───────────────────────────────────────────────────────

**2026-08-10 has a `sleeper` row and no `fantasypros` row.** Nine of ten dates
are complete; that one is not, and **nothing reported it.** It happened during
the easiest possible conditions — preseason, daily cadence, no game-week timing
pressure — which is why the in-season risk is worth a check rather than a hope.

That is register row 41's failure mode in the concrete: the capture job ends with
`git diff --cached --quiet && echo "no change" && exit 0`, so "nothing new to
capture" and "the fetch returned nothing" are the same green.

── WHAT THIS CHECKS, AND WHAT IT DELIBERATELY DOES NOT ────────────────────────

Three questions, because any one alone passes on a broken series:

  1. **Is a captured date missing a source?** A RATCHET, not a wall — one hole
     exists and cannot be backfilled, so failing outright would be a red nobody
     can clear (the `intervention-rate` epitaph). It fails when the count GROWS,
     and it NAMES the known hole so a swap cannot hide behind the same count.
  2. **Is a whole day missing?** The cadence is daily (`draft-data.yml`,
     `0 8 * * *`), so captured dates must be contiguous.
  3. **Is anything still being written?** A contiguous, complete series can be a
     DEAD one — that is the vacuous pass this whole file is about.
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERIES = ROOT / "draft" / "data" / "proj_series.json"

#: Both sources must be present on a captured date, because the January 2027
#: grade prices them against each other ON THE SAME DAY. One without the other
#: is not half a comparison — it is none.
REQUIRED = {"sleeper", "fantasypros"}

#: Measured 2026-08-18: 2026-08-10 is missing `fantasypros`. Retroactive fetches
#: leak (exp33), so this can never go to zero — lower it only if a date is
#: legitimately removed, never by relaxing REQUIRED.
KNOWN_INCOMPLETE = 1


def _by_date():
    """{date: {source}} for the DAILY season-projection series only.

    ⚠️ TWO DIMENSIONS LIVE IN THIS FILE AND ONLY ONE OF THEM IS DAILY.
    `weekly_proj_snapshot.py` appends `sleeper_weekly` rows keyed by WEEK — a
    declared part of the artifact, not a stray. They are a different series: one
    row per week, not one per day, and nothing requires FantasyPros beside them.

    Counting them here made 2026-10-07 read as "a captured date missing a
    source" the moment the weekly snapshot started succeeding again (its /v1 bug
    was fixed that morning; before that it had never written, so this never
    surfaced). The ratchet was riding on a broken capture.

    A weekly row carries `week`; a daily row does not. Measured on the live
    series: 2 rows with `week` (all `sleeper_weekly`), 109 without (all
    `sleeper`/`fantasypros`), so the split is clean rather than heuristic.
    """
    doc = json.loads(SERIES.read_text(encoding="utf8"))
    out = collections.defaultdict(set)
    for row in doc.get("series", []):
        if row.get("week") is not None:
            continue                      # weekly dimension — see the note above
        if row.get("date") and row.get("source"):
            out[row["date"]].add(row["source"])
    return out


def _weekly_rows():
    """The other dimension, so a test can assert it is actually being written."""
    doc = json.loads(SERIES.read_text(encoding="utf8"))
    return [r for r in doc.get("series", []) if r.get("week") is not None]


def test_CONTROL_the_two_dimensions_are_separable_and_BOTH_are_present():
    """If the weekly rows vanish, the exclusion above would hide it — so assert
    they exist. And if a daily row ever gains a `week`, the daily series would
    silently shrink, so assert the daily side still carries both sources."""
    weekly = _weekly_rows()
    assert weekly, ("no weekly rows in proj_series — weekly_proj_snapshot has "
                    "stopped writing, and excluding them above now hides that")
    assert {r.get("source") for r in weekly} == {"sleeper_weekly"}, \
        sorted({r.get("source") for r in weekly})
    daily_sources = {s for v in _by_date().values() for s in v}
    assert REQUIRED <= daily_sources, sorted(daily_sources)


def test_CONTROL_the_series_exists_and_has_real_rows():
    """Every assertion below passes trivially on an empty file."""
    assert SERIES.exists(), "the series that IS the experiment is missing"
    by = _by_date()
    assert len(by) >= 5, f"only {len(by)} captured dates — the series emptied out"
    assert any(REQUIRED <= s for s in by.values()), \
        "not one date has both sources — the check has nothing to compare"


def test_no_MORE_dates_are_missing_a_source_than_already_were():
    """The ratchet. A new hole fails at the commit that lands it."""
    by = _by_date()
    bad = sorted(d for d, s in by.items() if not REQUIRED <= s)
    detail = ", ".join(f"{d} has only {sorted(by[d])}" for d in bad)
    assert len(bad) <= KNOWN_INCOMPLETE, (
        f"{len(bad)} captured dates are missing a source (baseline "
        f"{KNOWN_INCOMPLETE}): {detail}\n"
        "This series cannot be backfilled — retroactive fetches leak (exp33) — "
        "so a new hole is permanent, and it is a hole in the ONLY evidence that "
        "can settle CORY-ASKS A2.")


def test_the_known_hole_is_STILL_the_one_we_think_it_is():
    """A ratchet that does not name its exemption can hide a swap.

    If 2026-08-10 were quietly backfilled and a different date broke, the count
    would still be 1 and the ratchet would pass. Naming it stops that.
    """
    by = _by_date()
    bad = sorted(d for d, s in by.items() if not REQUIRED <= s)
    if len(bad) == KNOWN_INCOMPLETE:
        assert bad == ["2026-08-10"], (
            f"the incomplete date changed from 2026-08-10 to {bad} — same count, "
            "different hole, which a bare ratchet cannot see")


def test_FAIL_ARM_the_detector_can_actually_fail():
    """Rule 3e: a check never seen to fail is not known to work."""
    fake = {"2026-09-01": {"sleeper", "fantasypros"}, "2026-09-02": {"sleeper"}}
    bad = [d for d, s in fake.items() if not REQUIRED <= s]
    assert bad == ["2026-09-02"], bad
    clean = {"2026-09-01": {"sleeper", "fantasypros"}}
    assert not [d for d, s in clean.items() if not REQUIRED <= s]


def test_no_WHOLE_DAY_is_missing_from_the_span():
    """CLOSES THE LIMIT THIS FILE SHIPPED WITH AN HOUR AGO.

    The first version compared sources WITHIN a captured date and said outright
    that a day the job never ran leaves no row and is invisible. That is the
    bigger hole, and it turned out not to need "a calendar the series does not
    carry" after all — the cadence is knowable from the workflows.
    `draft-data.yml` runs `0 8 * * *`, DAILY, and is what appends these rows;
    `weekly-proj-snapshot.yml` adds the Sunday one. So the expectation is simply
    that captured dates are contiguous.

    Measured 2026-08-18: 2026-08-09 → 2026-08-18, ten calendar days, ten
    captured, ZERO whole days missing. The only defect is the source-level hole
    on 08-10 that the ratchet above pins.
    """
    import datetime as _dt
    dates = sorted(_by_date())
    assert dates, "no dates at all"
    lo, hi = _dt.date.fromisoformat(dates[0]), _dt.date.fromisoformat(dates[-1])
    span = {(lo + _dt.timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)}
    missing = sorted(span - set(dates))
    new_gaps = [d for d in missing if d not in KNOWN_GAPS]
    assert not new_gaps, (
        f"{len(new_gaps)} whole day(s) never captured: {new_gaps}\n"
        "A daily job produced these rows, so a gap is a run that did not happen "
        "or did not write. This series cannot be backfilled (exp33).")


#: KNOWN, EXPLAINED, AND PERMANENT — not forgiven, RECORDED. A gap here is a day
#  of an unbackfillable series that the January 2027 experiment will not have.
#  Adding a row is an admission, and each one must say what happened.
KNOWN_GAPS = {
    "2026-08-20": (
        "EVERY draft-data run on this date was REFUSED by the publish gate — "
        "fourteen of them; the last successful run was 2026-08-19T08:46Z. The "
        "capture RAN on the 20th and the job that commits it never completed, "
        "so the row was discarded with the rest of the refused board. That is "
        "register 155's shape (a capture thrown away by an unrelated failure) "
        "costing a day of a series whose own docstring says it cannot be "
        "backfilled. Register 170."
    ),
    "2026-08-23": (
        "THE SAME DEFECT AS 08-20, NOW UNDERSTOOD AS A RATCHET — register 343. "
        "Two draft-data runs on this date, zero successes; the capture ran and "
        "was discarded with the refused board. What 170 did not say is that the "
        "gap FEEDS the next refusal: the day becomes an interior hole in the "
        "span, this very test fails on it, and the gate refuses again — so a "
        "refused board manufactures the reason for the next refusal, one "
        "permanent hole per day. MEASURED: 08-22 1 success (captured), 08-23 0 "
        "of 2, 08-24 0 of 1, 08-25 0 of 5. Fixed at the cause by a rescue step "
        "in draft-data.yml that commits these series even when the board is "
        "refused; these two days were already gone when it landed."
    ),
    "2026-08-24": (
        "Second day of the register 343 ratchet — one run, refused, capture "
        "discarded. Recorded rather than forgiven: exp33 says this series "
        "cannot be backfilled, so 2026-08-23 and 2026-08-24 are two days the "
        "January 2027 experiment will not have, and the cost is stated here "
        "rather than absorbed."
    ),
    #: ── THE FOUR BELOW ARE DECEMBER'S, AND THEY HAVE **TWO DIFFERENT CAUSES**.
    #  Recorded 2026-12-30 while chasing why the nightly board had refused to
    #  publish for 103 days (register 553). These four interior gaps were four
    #  of its five blocking failures, which is the register 343 ratchet exactly
    #  as written: a refused board manufactures the reason for the next refusal.
    #  Measured per day from the Actions API, with a control on the neighbouring
    #  days to prove the query returns positives (rule 3e):
    #      2026-11-30 -> 1 run     2026-12-09 -> 1 run
    #      2026-12-02 -> 2 runs    2026-12-11 -> 1 run
    "2026-09-21": (
        "THE RESCUE RAN AND COULD NOT PUSH. One draft-data run (35616062893), "
        "conclusion failure: 'Build the draft artifact' failed, and the rescue "
        "step reported SUCCESS beside it. It did not succeed — a rebase cannot "
        "merge two independent appends to one JSON array, so the push race was "
        "unresolvable and the capture died with the runner. Fixed at the cause "
        "2026-12-30 by union_series.py; this day was already gone."
    ),
    "2026-12-01": (
        "GITHUB NEVER FIRED THE CRON. **NO RUNS AT ALL** on this date — not a "
        "failure, an absence. Scheduled workflows are best-effort and GitHub "
        "drops fires under load; nothing in this repo can prevent it, and a "
        "dropped fire on an unbackfillable daily series is a permanent hole. "
        "Verified against neighbours (11-30: 1 run, 12-02: 2 runs) so this is "
        "a measured absence and not a query that asks the wrong question."
    ),
    "2026-12-10": (
        "THE SECOND DROPPED CRON, same shape as 12-01 and nine days later — "
        "which is what makes it a RATE rather than an anecdote: two fires lost "
        "in one December. Neighbours 12-09 and 12-11 both show 1 run."
    ),
    "2026-12-14": (
        "THE RESCUE RAN AND COULD NOT PUSH — and this is the run that gave up "
        "the whole mechanism. Run 49210613238: the build was FINE and only the "
        "acceptance gate refused, which is precisely the case the rescue step "
        "exists for. Its log: '! [rejected] (non-fast-forward)' then 'CONFLICT "
        "(content): Merge conflict in draft/data/proj_series.json' then 'could "
        "not apply d27bb518... Rescue the daily capture'. The retry loop's "
        "`git pull --rebase || break` left the loop on that first conflict, so "
        "three attempts were really one. Reproduced in a scratch repo and fixed "
        "by union_series.py, with the old loop kept as the known-negative: it "
        "loses the 12-14 row from origin every time."
    ),
}


#: Gaps whose CAUSE is fixed and the fix VERIFIED — history, not live breakage.
#  Being on this list does not forgive the day; the day is still gone and still
#  listed above with what happened. It only says the same cause cannot take
#  another one. Adding a date here requires a fix you have seen work, with a
#  known-negative: the August three sat in a "fixed" state for four months on
#  the strength of a guard that did not actually push, and 2026-09-21 and
#  2026-12-14 are what that cost.
GAPS_FIXED_AT_THE_CAUSE = {
    "2026-08-20", "2026-08-23", "2026-08-24",   # the rescue step exists
    "2026-09-21", "2026-12-14",                 # and now it can actually push
}


def test_the_known_gaps_are_still_REAL_gaps_and_stay_few():
    """AN ALLOWLIST THAT OUTLIVES ITS ENTRIES BECOMES A PERMISSION SLIP.

    Two ways this file could rot into uselessness, both closed here: a row left
    behind after the day somehow reappears (then it is silently excusing a day
    that is fine), and the list growing until "contiguous" means nothing. A
    daily series that tolerates many holes is not a series."""
    dates = set(_by_date())
    stale = sorted(d for d in KNOWN_GAPS if d in dates)
    assert not stale, (
        f"{stale} is listed as a known gap but the series HAS it — remove the "
        "row rather than leaving it to excuse a future gap on the same date")
    #: ⛔ THE CAP NOW COUNTS **UNFIXED** CAUSES, AND THAT IS A NARROWING, NOT A
    #  LOOPHOLE. The original read `len(KNOWN_GAPS) <= 3` with the right
    #  instinct — "past three, the honest move is to say the series is broken
    #  rather than to keep listing the days it is missing" — and on 2026-12-30
    #  it tripped at seven, correctly. But a flat count cannot tell a day whose
    #  cause is fixed and verified from a day whose cause is still live, so it
    #  would have been satisfied either by raising the number (a permission
    #  slip, exactly what the docstring above warns against) or by deleting
    #  history. Neither says anything true.
    #
    #  What IS true, measured: of the seven, FIVE were a capture the rescue step
    #  could not save and are fixed at the cause — the August three by the
    #  rescue step itself, 09-21 and 12-14 by union_series.py, which is proven
    #  against a scratch-repo reproduction of run 49210613238 with the old loop
    #  kept as a known-negative. TWO are GitHub silently dropping a scheduled
    #  fire (12-01, 12-10), and nothing in this repo prevents that.
    #
    #  So the pressure belongs on the open causes, and it stays sharp: the cap
    #  on those is TWO, which is where it sits today. A third dropped fire turns
    #  this red, and the answer then is redundancy or an honest "this series
    #  cannot be kept daily" — not another row.
    #
    #  ⚠️ A row may be marked fixed ONLY with a verified fix behind it. "We
    #  added a guard" is not a fix: the August three were called fixed on
    #  2026-08-25 and the guard did not work, which is how 09-21 and 12-14
    #  happened with it in place.
    open_cause = sorted(d for d in KNOWN_GAPS if d not in GAPS_FIXED_AT_THE_CAUSE)
    assert len(open_cause) <= 2, (
        f"{len(open_cause)} known gaps whose cause is still OPEN: {open_cause}. "
        "Each one is a day the 2027 rerun will not have. Past two, the honest "
        "move is to say the series cannot be kept daily rather than to keep "
        "listing the days it is missing.")
    assert GAPS_FIXED_AT_THE_CAUSE <= set(KNOWN_GAPS), (
        f"{sorted(GAPS_FIXED_AT_THE_CAUSE - set(KNOWN_GAPS))} is marked fixed "
        "but is not a known gap — a stale exemption that would silently excuse "
        "a future gap on that date")
    for d, why in KNOWN_GAPS.items():
        assert len(why) > 60, f"{d} has no real explanation attached"


def test_the_series_is_still_BEING_written():
    """A contiguous series can be a DEAD one, and that is the vacuous pass here.

    If the capture stopped today, tomorrow's run would still find 2026-08-09 →
    2026-08-18 perfectly contiguous and perfectly complete, and every check above
    would pass while nothing was being captured at all. Freshness is the half
    that makes the rest mean something.

    Seven days is deliberately generous for a daily job — tight enough to notice
    a dead capture inside a week, loose enough that it cannot cry wolf over a
    single missed run or a weekend of CI trouble. A guard that fires every
    morning is a guard that gets switched off; `intervention-rate` wrote that
    epitaph and this file is not going to repeat it.
    """
    import datetime as _dt
    dates = sorted(_by_date())
    newest = _dt.date.fromisoformat(dates[-1])
    age = (_dt.date.today() - newest).days
    assert age <= 7, (
        f"the newest captured date is {dates[-1]}, {age} days old. The capture "
        "that IS the January 2027 experiment has stopped writing.")


def test_FAIL_ARM_the_gap_and_freshness_checks_can_fail_too():
    """Both new checks, exercised on synthetic input. Rule 3e applies to them
    as much as to the ratchet, and neither had been seen to fail."""
    import datetime as _dt

    # (2) a whole day missing IS detected
    dates = ["2026-08-09", "2026-08-10", "2026-08-12"]
    lo, hi = _dt.date.fromisoformat(dates[0]), _dt.date.fromisoformat(dates[-1])
    span = {(lo + _dt.timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)}
    assert sorted(span - set(dates)) == ["2026-08-11"]

    # CONTROL — a contiguous run is NOT flagged
    ok = ["2026-08-09", "2026-08-10", "2026-08-11"]
    lo, hi = _dt.date.fromisoformat(ok[0]), _dt.date.fromisoformat(ok[-1])
    span = {(lo + _dt.timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)}
    assert not span - set(ok)

    # (3) a dead capture IS detected, and a live one is not
    today = _dt.date.today()
    assert (today - (today - _dt.timedelta(days=30))).days > 7
    assert (today - (today - _dt.timedelta(days=2))).days <= 7


# ── THE SAME THREE QUESTIONS, ASKED OF THE MARKET ANCHOR ──────────────────────
# `adp_series.json` is what the board's ADP movers panel and drift checks read,
# and it is the market Cory drafts against. It had NO live-artifact guard:
# `test_adp_series.py` unit-tests the module on fixtures and never opens the real
# file, and `test_capture_registry.py` checks retention METADATA, not contiguity.
#
# It has no `source` dimension — one row per date — so the source-completeness
# ratchet does not apply. Contiguity, freshness and payload size do.

ADP_SERIES = ROOT / "draft" / "data" / "adp_series.json"

#: A floor, deliberately far below any legitimate value, rather than a fraction
#: of the median. `proj_series` payloads legitimately moved 400 → ~700 when C
#: raised the cap on 2026-08-13, so a median-relative rule would have called that
#: real fix a defect. A floor catches the failure that matters — a run that
#: succeeded and captured almost nothing — without firing on growth.
MIN_PLAYERS = 100


def _series_rows(path, payload_key):
    doc = json.loads(path.read_text(encoding="utf8"))
    return [(r["date"], len(r.get(payload_key) or {}))
            for r in doc.get("series", []) if r.get("date")]


def test_CONTROL_the_adp_series_is_real():
    assert ADP_SERIES.exists(), "the market anchor series is missing"
    rows = _series_rows(ADP_SERIES, "adp")
    assert len(rows) >= 5, f"only {len(rows)} ADP snapshots"


def test_the_adp_series_has_no_missing_days_and_is_still_being_written():
    import datetime as _dt
    dates = sorted({d for d, _ in _series_rows(ADP_SERIES, "adp")})
    lo, hi = _dt.date.fromisoformat(dates[0]), _dt.date.fromisoformat(dates[-1])
    span = {(lo + _dt.timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)}
    missing = sorted(span - set(dates))
    #: SAME KNOWN_GAPS AS THE PROJ SERIES, and for the same reason — both rides
    #  in `draft-data.yml` and both were discarded on every refused run. Fixing
    #  only the proj-series check on 08-21 left this one red and refused the
    #  next rebuild; the two series share a job, so they share the gap.
    new_gaps = [d for d in missing if d not in KNOWN_GAPS]
    assert not new_gaps, f"ADP series never captured: {new_gaps}"
    age = (_dt.date.today() - hi).days
    assert age <= 7, f"newest ADP snapshot is {dates[-1]}, {age} days old — capture has stopped"


def test_no_snapshot_in_either_series_is_near_EMPTY():
    """A run that succeeded and captured almost nothing is the failure a
    date-level check cannot see: the row is there, the day looks covered, and
    the payload is a handful of players.

    Measured 2026-08-18: adp_series is exactly 300 every day (its own top-N cap);
    proj_series runs 400-700. Both are far above the floor.
    """
    thin = [(str(p.name), d, n)
            for p, k in ((ADP_SERIES, "adp"), (SERIES, "proj"))
            for d, n in _series_rows(p, k) if n < MIN_PLAYERS]
    assert not thin, f"near-empty snapshots (floor {MIN_PLAYERS}): {thin}"


def test_FAIL_ARM_the_thin_and_gap_detectors_fire_on_the_adp_shape():
    import datetime as _dt
    assert [n for n in (300, 5, 300) if n < MIN_PLAYERS] == [5]
    ds = ["2026-08-09", "2026-08-11"]
    lo, hi = _dt.date.fromisoformat(ds[0]), _dt.date.fromisoformat(ds[-1])
    span = {(lo + _dt.timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)}
    assert sorted(span - set(ds)) == ["2026-08-10"]
