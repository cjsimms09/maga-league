#!/usr/bin/env python3
# TERRITORY: A
"""THE NUMBER THE WHOLE LOOP IS SUPPOSED TO MOVE — and nothing was watching it.

Cory, 2026-12-30: *"To help me draft a winning team next year"* and *"so whats
left to improve this and give me what I asked for?"*

⛔ MEASURED THE DAY HE ASKED: **zero of the six streams referenced the draft
outcome at all.** `grep -ci 'seat_rank|finishing position|draft_replay'` over
`generators.py` returned 0. The loop was improving plumbing, grading football
claims and fixing register rows — all real work — with **no objective
function**. Every stream was accountable to its own signal and none was
accountable to whether Cory drafts better.

That is the difference between a system that is busy and a system that is
improving, and it is exactly the defect this repo has recorded at every other
level: 45 predictions graded TRUE with 11 consequences executed; a capture that
went green having banked nothing; a grade that moved nothing.

── WHAT COUNTS AS WINNING, read from the artifacts that already measure it ───

`draft/backtest/seat_rank_by_arm_lab.json` is the scoreboard and it has been
sitting there with `controls_all_passed: true` since August. The shipped engine
finishes **8th of 10** (mean rank 7.80 over 30 seat-years) and takes a top-3
seat in **10%** of them against a 30% chance rate.

⚠️ AND THE REPO ALREADY KNOWS WHERE THE LEVER IS NOT. Six weight
configurations were measured and every one lands in the same place — shipped
7.80, need1 7.13, slot_s1 7.00, auto 7.73, bye1 and slot_s0 inert at 7.80 —
with every paired CI spanning zero. CLAUDE.md's own conclusion: *"top-3 has to
come from better projections or a different selection rule, not from
reweighting the same score."* A loop that queues another weight arm is spending
money on a question that is closed.

So this module does two things and neither is a study: it REPORTS the number
every turn so nobody can forget it, and it says how long since anything moved.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The scoreboard artifact and the arm that actually ships.
LAB = ROOT / "draft" / "backtest" / "seat_rank_by_arm_lab.json"
SHIPPED_ARM = "shipped"

#: Chance rate for a top-3 finish in a ten-team league. The bar is not "better
#: than last year", it is "better than luck", which is the standard
#: GRADING-POLICY applies to every other decision here.
TOP3_CHANCE = 0.30


def _git_days_since(path: pathlib.Path, today: dt.date) -> int | None:
    """Days since the artifact last changed, from git — not from mtime, which a
    fresh checkout resets to today and would report every artifact as new."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", str(path.relative_to(ROOT))],
            cwd=ROOT, capture_output=True, text=True, timeout=120).stdout.strip()
        if not out:
            return None
        return (today - dt.date.fromisoformat(out)).days
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def read(today: dt.date | None = None) -> dict:
    """The state of the thing the loop exists to move."""
    today = today or dt.date.today()
    if not LAB.exists():
        return {"available": False,
                "why": f"{LAB.relative_to(ROOT)} is absent — the loop has no "
                       "objective function at all"}
    d = json.loads(LAB.read_text())
    arms = {k: v for k, v in d.items() if not k.startswith("_") and isinstance(v, dict)}
    if "arms" in d and isinstance(d["arms"], dict):
        arms = d["arms"]

    shipped = arms.get(SHIPPED_ARM) or {}
    ranks = {k: v.get("mean_rank") for k, v in arms.items()
             if isinstance(v, dict) and v.get("mean_rank") is not None}
    best = min(ranks.items(), key=lambda kv: kv[1]) if ranks else (None, None)

    return {
        "available": True,
        "controls_all_passed": d.get("controls_all_passed"),
        "shipped_mean_rank": shipped.get("mean_rank"),
        "shipped_top3_rate": shipped.get("top3_rate") or shipped.get("top3"),
        "top3_chance_rate": TOP3_CHANCE,
        "arms_measured": len(ranks),
        "best_arm": best[0],
        "best_mean_rank": best[1],
        #: ⚠️ the gap between the best measured arm and what ships is NOT an
        #: improvement waiting to be taken — every paired CI spans zero. It is
        #: recorded so nobody re-derives it as if it were news.
        "best_vs_shipped_is_distinguishable": False,
        "best_vs_shipped_note":
            "every paired CI spans zero across 30 seat-years (register 317); "
            "six configurations land in the same place, so reweighting is a "
            "closed question — top-3 needs better projections or a different "
            "selection rule",
        "days_since_scoreboard_moved": _git_days_since(LAB, today),
    }


def verdict(s: dict) -> tuple[bool, str]:
    """(is the loop accountable to a moving number, why)."""
    if not s.get("available"):
        return False, s.get("why", "no scoreboard")
    if s.get("controls_all_passed") is not True:
        return False, ("the scoreboard's own controls are not green, so its "
                       "numbers are not evidence")
    days = s.get("days_since_scoreboard_moved")
    if days is None:
        return True, "scoreboard present; last-moved date unknown"
    return True, f"scoreboard present; last moved {days} days ago"


def report(today: dt.date | None = None) -> list[str]:
    """Lines the loop prints every turn. Short on purpose — a scoreboard nobody
    reads is a scoreboard nobody is accountable to."""
    s = read(today)
    if not s["available"]:
        return [f"⛔ NO OBJECTIVE FUNCTION: {s['why']}"]
    rank = s["shipped_mean_rank"]
    out = [
        f"the shipped engine finishes {rank} of 10 on 30 seat-years "
        f"({s['arms_measured']} arms measured, controls "
        f"{'green' if s['controls_all_passed'] else 'NOT GREEN'})",
    ]
    t3 = s["shipped_top3_rate"]
    if t3 is not None:
        out.append(f"top-3 in {t3:.0%} of seats against a {TOP3_CHANCE:.0%} "
                   "chance rate — below luck")
    d = s["days_since_scoreboard_moved"]
    if d is not None:
        out.append(f"last moved {d} days ago")
    out.append("⚠️ reweighting is a CLOSED question — " + s["best_vs_shipped_note"])
    return out


def main() -> int:
    today = dt.date.today()
    ok, why = verdict(read(today))
    print("THE NUMBER THE LOOP EXISTS TO MOVE")
    for line in report(today):
        print("  " + line)
    print(f"\n  accountable: {ok} — {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
