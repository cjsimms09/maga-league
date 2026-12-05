# TERRITORY: A
"""IS A DRAFT CLOSE ENOUGH THAT DRAFT-SEASON CALIBRATIONS ARE UNDER TEST?

ONE DEFINITION, because two copies of a scope is how a scope becomes a bypass.
`test_draft_market_scoping.py`'s header states the risk in its own words — "a
scope is one edit away from a bypass" — and the controls for this function live
there, not here.

WHY IT EXISTS. Several gate tests pin numbers that were derived over the
AUGUST MOCK-DRAFT MARKET and over PRESEASON FULL-SEASON projections. Graded
against a December feed they fail while nothing is wrong, and because the
nightly build runs the suite as its acceptance gate, that refused the board
every night. Measured on 2026-12-05:

    ADP dispersion rate      0.108 (Aug)  ->  0.0869      band [0.09, 0.13]
    FP/Sleeper ratio, QB     0.9998 (Sep) ->  0.735       band [0.95, 1.05]
    FP/Sleeper ratio, TE     1.0845 (Sep) ->  1.237       band [0.95, 1.20]

Preseason both providers publish FULL-SEASON totals and agree on scale (Josh
Allen: Sleeper 405.5, FP 409.2). In season they publish different things, so
the ratio is no longer the quantity the pin was written about.

⚠️ WHAT THIS IS NOT. It is not a tolerance, and nothing downstream of it lowers
a band. Every pinned constant is untouched; what the scope changes is WHEN the
pin is asked, and the answer is "while the war room is open", which is the only
time those numbers price a decision. Register 538's ruling: "SCOPE when the 150
floor applies; do not lower it."
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: 60 days before a draft through 21 after: the period mock-draft ADP is the
#: live market and preseason projections are what both providers publish.
WINDOW_BEFORE_DAYS = 60
WINDOW_AFTER_DAYS = 21


def draft_window(today=None) -> tuple[bool, str]:
    """(inside the window, why), from the league's own `draft.start_date`.

    ⚠️ THE CONFIGURED YEAR IS ROLLED TO THE NEAREST ANNIVERSARY ON PURPOSE.
    `league_config.json` says 2026-08-22 and will keep saying it until somebody
    updates it for 2027. Read literally, the window would shut for good once the
    year turned — a guard that silently stops guarding, which is this repo's
    most expensive failure class, and it would land in the exact week the war
    room reopens. Matching month/day against the nearest anniversary means a
    config nobody maintains still re-arms every August.

    FAILS CLOSED: an unreadable or missing draft date ENFORCES, because not
    knowing when the draft is must never switch a check off.
    """
    import datetime as _dt
    today = today or _dt.date.today()
    try:
        cfg = json.loads(
            (ROOT / "draft" / "config" / "league_config.json").read_text())
        base = _dt.date.fromisoformat(str((cfg.get("draft") or {})["start_date"]))
    except (OSError, ValueError, TypeError, KeyError):
        return True, "no readable draft.start_date — enforcing (fail closed)"
    anniversaries = []
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            anniversaries.append(base.replace(year=y))
        except ValueError:                      # a Feb-29 draft, somehow
            continue
    if not anniversaries:
        return True, "draft date has no usable anniversary — enforcing"
    nearest = min(anniversaries, key=lambda c: abs((c - today).days))
    delta = (today - nearest).days
    inside = -WINDOW_BEFORE_DAYS <= delta <= WINDOW_AFTER_DAYS
    return inside, (
        f"draft {nearest.isoformat()}, today {today.isoformat()}, {delta:+d} "
        f"days — {'inside' if inside else 'outside'} the "
        f"-{WINDOW_BEFORE_DAYS}..+{WINDOW_AFTER_DAYS} window")
