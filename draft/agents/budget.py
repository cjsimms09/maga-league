#!/usr/bin/env python3
# TERRITORY: A
"""WHAT THE LOOP HAS SPENT, AND WHETHER IT IS BUYING ANYTHING.

Cory, 2026-12-30: *"It should be smart and token conscious. Using highest
available model and effort when needed and lowest when not."*

The per-turn caps answer the first half — 4 nodes, 1 opus, cheapest-first, and
`policy.py` prices from the task class so no generator can award itself the big
model. **Nothing answered the second half.** A cap of 4 a day is a cap of ~28 a
week and ~120 a month, and nothing was counting, so the only way a bad week
showed up was somebody noticing.

⚠️ AND A CEILING ALONE IS THE WRONG INSTRUMENT. A loop that spends its whole
allowance on work that lands is doing exactly what it should; a loop that
spends a tenth of it on nothing is the failure. So this reports spend AGAINST
YIELD — `graph.yield_report` already groups outcomes by the signal that emitted
them — and the thing it escalates on is **cost per useful node**, not cost.

⛔ THE HONEST LIMIT OF THIS MODULE: it counts NODES AND THEIR TIER, not tokens.
Nothing here can see a session's real token spend — the dispatcher gets a
session id back and no accounting — so a tier is a proxy for cost, weighted by
the ladder. A node that runs for an hour and one that exits in a minute count
the same. That is a real gap and it is stated rather than papered over; the
counts are still the right shape for catching *more opus than the cap allows*
and *a month of spend with nothing to show*.
"""
from __future__ import annotations

import collections
import datetime as dt

#: Relative cost of one node at each ladder tier. Not prices — ratios, and
#: deliberately coarse: the point is that an opus/xhigh node is worth about
#: thirty haiku/low ones, so thirty cheap nodes that find nothing are not
#: cheaper than one study that lands.
TIER_COST = {0: 1, 1: 2, 2: 6, 3: 10, 4: 24, 5: 30}

#: Windows the loop is judged over. A day is too short to mean anything (one
#: turn) and a season is too long to act on.
WINDOW_DAYS = 7
MONTH_DAYS = 30

#: ⚠️ CEILINGS, NOT BUDGETS. These are the points at which the loop should stop
#: and say so, not targets to spend up to. Derived from the caps: 4 nodes a turn
#: with one dear slot is at most 7×(3×6 + 30) = 336 units a week, so a ceiling
#: at 400 cannot be hit by the caps working correctly — only by the caps being
#: raised or bypassed, which is the thing worth catching.
#: ⬆️ RAISED 2026-12-31 (register 623). Cory: *"I have tons of usage left ... with
#: tons of tokens left based on week/month, we might as well use them in a
#: productive way."* ⛔ **AND THE HONEST PART FIRST: NOTHING IN THIS REPO OR THIS
#: SESSION CAN SEE HIS ACTUAL PLAN QUOTA.** There is no tool here that reports
#: remaining account usage, so these numbers cannot be tuned to it and are not
#: pretending to be — this module counts NODES AND THEIR TIER, never tokens, as
#: its own docstring says. They are a throttle the loop chose for itself.
#:
#: What IS measured: the 7-day window held **100 units of the old 400** (11 nodes
#: closed, 10 useful, cost-per-useful 10.0) while **14 dear nodes queued behind a
#: one-per-turn cap** — a two-week backlog on a budget running at a quarter. The
#: ceiling was never the binding constraint; `MAX_DEAR_PER_TURN` was.
#:
#: Sized to the new caps, not guessed: a dispatch turn at 2 dear + 2 cheap costs
#: ~60, daily that is ~420; the unattended tier-4 node adds 168; ~590 a week and
#: ~2,530 a month. The ceilings sit above that with room, and the point of a
#: ceiling is to catch a RUNAWAY, not to ration ordinary work.
WEEK_CEILING = 900
MONTH_CEILING = 3600

#: ⬆️ LEEWAY, added 2026-12-31 (register 623). Cory: *"yes up the usage, also
#: allow some leeway for certain things if necessary."* A ceiling here was a
#: CLIFF -- `loop.py` filters alarms for "⛔" and returns 2, so one unit over and
#: the whole turn is held, including the dear node the turn exists for. That is
#: the wrong shape for the thing it is guarding: this module's own comment says a
#: ceiling is *"to catch a RUNAWAY, not to ration ordinary work"*, and a single
#: tier-4 node costing 24 can tip a turn over a boundary without anything being
#: wrong.
#:
#: So the band above the ceiling is LOUD BUT PASSABLE -- reported in the turn's
#: own output where anyone reading it will see it -- and the hard stop moves to
#: ceiling x (1 + BURST). A runaway still hits a wall; a turn that needs one more
#: expensive node to finish a study does not.
BURST = 0.5

#: Cost per useful node above which the loop is buying nothing. One opus study
#: that lands costs 30 and is fine; 30 cheap nodes that all come back `wasted`
#: cost the same and bought nothing. The bar is generous on purpose — an honest
#: `nothing` counts as useful here, because a graded null IS knowledge and a
#: budget that punished nulls would teach every generator to manufacture
#: positives.
MAX_COST_PER_USEFUL = 60
MIN_CLOSED_TO_JUDGE = 6


def _dispatches(d: dict) -> list[dict]:
    """Every dispatch the graph remembers, with its date and tier."""
    out = []
    for n in d.get("nodes", []):
        tier = (n.get("policy") or {}).get("tier")
        for h in n.get("history", []):
            if h.get("event") != "dispatched":
                continue
            out.append({
                "id": n["id"], "date": h.get("date", ""),
                "stream": n.get("stream"), "created_by": n.get("created_by"),
                "model": h.get("model"), "outcome": n.get("outcome"),
                "tier": tier if tier is not None else 2,
            })
    return out


def spend(d: dict, today: dt.date, days: int = WINDOW_DAYS) -> dict:
    cutoff = today - dt.timedelta(days=days)
    rows = [r for r in _dispatches(d)
            if r["date"] and _safe_date(r["date"]) and _safe_date(r["date"]) > cutoff]
    units = sum(TIER_COST.get(r["tier"], 6) for r in rows)
    by_model = collections.Counter(r["model"] for r in rows)
    closed = [r for r in rows if r["outcome"]]
    #: an honest null is useful; only `wasted` and `refused` are not
    useful = [r for r in closed if r["outcome"] in ("shipped", "found", "nothing")]
    return {
        "days": days, "nodes": len(rows), "units": units,
        "by_model": dict(by_model),
        "closed": len(closed), "useful": len(useful),
        #: ⚠️ ZERO USEFUL IS NOT "UNKNOWN", IT IS THE WORST CASE. The first
        #: version returned None here and the alarm below guarded on
        #: `is not None` — so the one situation the alarm exists for, spend that
        #: bought NOTHING, was the one situation it could not fire in. Caught by
        #: its own known-positive; it is `inf` now.
        "cost_per_useful": (round(units / len(useful), 1) if useful
                            else (float("inf") if units else None)),
        "unclosed": len(rows) - len(closed),
    }


def _safe_date(s: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def alarms(d: dict, today: dt.date) -> list[str]:
    """What should stop the loop, or be said out loud. Empty is the normal state."""
    out = []
    wk = spend(d, today, WINDOW_DAYS)
    mo = spend(d, today, MONTH_DAYS)

    wk_hard = int(WEEK_CEILING * (1 + BURST))
    if wk["units"] > wk_hard:
        out.append(
            f"⛔ WEEK CEILING: {wk['units']} units over {WINDOW_DAYS}d against a "
            f"ceiling of {WEEK_CEILING} and a hard stop of {wk_hard}. The "
            "per-turn caps cannot produce this on their own — they were raised, "
            "bypassed, or something is dispatching outside the loop.")
    elif wk["units"] > WEEK_CEILING:
        #: ⚠️ not ⛔: loop.py holds the turn only on ⛔, so this is the leeway.
        out.append(
            f"⚠️ WEEK CEILING PASSED, inside the burst band: {wk['units']} units "
            f"over {WINDOW_DAYS}d against a ceiling of {WEEK_CEILING} (hard stop "
            f"{wk_hard}). The turn is NOT held. If this is where the loop now "
            "lives rather than somewhere it visited, raise the ceiling on "
            "purpose instead of living in the band.")
    mo_hard = int(MONTH_CEILING * (1 + BURST))
    if MONTH_CEILING < mo["units"] <= mo_hard:
        out.append(
            f"⚠️ MONTH CEILING PASSED, inside the burst band: {mo['units']} units "
            f"over {MONTH_DAYS}d against a ceiling of {MONTH_CEILING} (hard stop "
            f"{mo_hard}). The turn is NOT held.")
    if mo["units"] > mo_hard:
        out.append(f"⛔ MONTH CEILING: {mo['units']} units over {MONTH_DAYS}d "
                   f"against {MONTH_CEILING}.")

    #: ⚠️ the one that matters: spending without buying
    if (mo["closed"] >= MIN_CLOSED_TO_JUDGE
            and mo["cost_per_useful"] is not None
            and mo["cost_per_useful"] > MAX_COST_PER_USEFUL):
        each = ("∞ — nothing useful at all" if mo["cost_per_useful"] == float("inf")
                else f"{mo['cost_per_useful']} units each")
        out.append(
            f"⛔ BUYING NOTHING: {mo['units']} units over {MONTH_DAYS}d bought "
            f"{mo['useful']} useful node(s) — {each} against a bar of "
            f"{MAX_COST_PER_USEFUL}. The caps are holding and the work is not "
            "landing, which a ceiling cannot catch.")

    #: nodes dispatched and never closed are spend with NO information at all —
    #: strictly worse than a `wasted` node, which at least reports
    if wk["unclosed"] >= 4:
        out.append(
            f"⚠️ {wk['unclosed']} node(s) dispatched in {WINDOW_DAYS}d and never "
            "closed. An unclosed node is spend that bought no information at "
            "all — worse than a `wasted` one, which at least reports.")
    return out


def report(d: dict, today: dt.date) -> list[str]:
    wk = spend(d, today, WINDOW_DAYS)
    out = [f"{wk['nodes']} node(s) / {wk['units']} units in {WINDOW_DAYS}d "
           f"(ceiling {WEEK_CEILING}) — {wk['by_model'] or 'nothing dispatched'}"]
    if wk["cost_per_useful"] == float("inf"):
        out.append(f"⛔ {wk['units']} units bought NOTHING useful this week")
    elif wk["cost_per_useful"] is not None:
        out.append(f"{wk['cost_per_useful']} units per useful node "
                   f"({wk['useful']}/{wk['closed']} closed were useful; an "
                   "honest null counts)")
    elif wk["closed"]:
        out.append(f"{wk['closed']} closed, NONE useful")
    out += alarms(d, today)
    return out


def controls(today: dt.date | None = None) -> list[tuple[bool, str]]:
    """Rule 3e: a budget alarm that has never fired has not been tested."""
    today = today or dt.date(2026, 12, 30)
    blank = {"nodes": []}
    out = [(alarms(blank, today) == [],
            "KNOWN NEGATIVE — an empty graph raises no alarm")]

    #: KNOWN POSITIVE — a week of opus over the HARD stop must fire.
    #: ⚠️ DERIVED, NOT HARDCODED. This was `range(20)` — 600 units — and it
    #: stopped firing the moment the ceiling was raised to 900 (register 623),
    #: because a fixture pinned to a number silently stops testing the thing it
    #: was written for. The count now follows the constants.
    n_over = int(WEEK_CEILING * (1 + BURST) / TIER_COST[5]) + 2
    over = {"nodes": [
        {"id": f"X{i}", "policy": {"tier": 5}, "outcome": "found",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "opus"}]}
        for i in range(n_over)]}
    out.append((any(a.startswith("⛔") and "WEEK CEILING" in a
                    for a in alarms(over, today)),
                f"KNOWN POSITIVE — {n_over} opus nodes in a week trips the "
                f"hard stop"))

    #: KNOWN POSITIVE — the BURST BAND warns and does NOT hold the turn, which
    #: is the whole point of the leeway (register 623).
    n_band = int(WEEK_CEILING / TIER_COST[5]) + 2
    band = {"nodes": [
        {"id": f"B{i}", "policy": {"tier": 5}, "outcome": "found",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "opus"}]}
        for i in range(n_band)]}
    band_alarms = alarms(band, today)
    out.append((any(a.startswith("⚠️") and "WEEK CEILING PASSED" in a
                    for a in band_alarms)
                and not any(a.startswith("⛔") and "WEEK CEILING" in a
                            for a in band_alarms),
                f"KNOWN POSITIVE — {n_band} opus nodes sits in the burst band: "
                f"warns, does not hold the turn"))

    #: KNOWN POSITIVE — spend that buys nothing, under the ceiling
    waste = {"nodes": [
        {"id": f"W{i}", "policy": {"tier": 2}, "outcome": "wasted",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "sonnet"}]}
        for i in range(8)]}
    als = alarms(waste, today)
    out.append((any("BUYING NOTHING" in a for a in als),
                "KNOWN POSITIVE — 8 wasted nodes under the ceiling still fires"))

    #: KNOWN NEGATIVE — the same spend that LANDS must not fire
    good = {"nodes": [
        {"id": f"G{i}", "policy": {"tier": 2}, "outcome": "found",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "sonnet"}]}
        for i in range(8)]}
    out.append((not any("BUYING NOTHING" in a for a in alarms(good, today)),
                "KNOWN NEGATIVE — the same spend that LANDS does not fire"))

    #: KNOWN NEGATIVE — a graded null must not read as waste
    nulls = {"nodes": [
        {"id": f"N{i}", "policy": {"tier": 2}, "outcome": "nothing",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "sonnet"}]}
        for i in range(8)]}
    out.append((not any("BUYING NOTHING" in a for a in alarms(nulls, today)),
                "KNOWN NEGATIVE — honest nulls are not waste; a budget that "
                "punished them would teach every generator to manufacture "
                "positives"))
    #: ⚠️ THE REGRESSION CONTROL FOR THE BUG ITS OWN SIBLING FOUND: zero useful
    #: must read as the WORST case, not as "unknown". The first version
    #: returned None for a zero denominator and the alarm guarded on
    #: `is not None`, so spend that bought nothing was exempt from the alarm
    #: about spend that buys nothing.
    s = spend(waste, today, MONTH_DAYS)
    out.append((s["cost_per_useful"] == float("inf"),
                "zero useful nodes reads as infinite cost, not as unknown"))
    return out


def main() -> int:
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    from agents import graph
    today = dt.date.today()
    ok = True
    for passed, why in controls(today):
        print(("  ✅ " if passed else "  ❌ ") + why)
        ok &= passed
    print("\nTHE LOOP'S SPEND")
    for line in report(graph.load(), today):
        print("  " + line)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
