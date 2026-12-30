#!/usr/bin/env python3
# TERRITORY: C
"""SNAPS, SECOND SOURCE: Sleeper weekly `off_snp` against the nflverse store.

`snaps_usage` had one publisher. Sleeper's weekly stats carry `off_snp` and
`tm_off_snp`, keyed on the Sleeper id the store already uses (no crosswalk).
`fetch_week` returns the primary's own row shape ({sid: {snaps, pct}}), so it
can stand in for a missing nflverse week.

Compare WEEK BY WEEK. Sleeper's season `tm_off_snp` counts games a player
missed, so a season share is not the nflverse mean pct.

api.sleeper.app is blocked from dev sandboxes; run this where it is reachable.
Exit 0: agree.  1: they disagree.  2: could not compare — NOT a clean result.

Run:  python3 draft/tools/snap_crosscheck.py [--season 2026] [--weeks 14 15]
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = "https://api.sleeper.app/v1/stats/nfl/regular/{season}/{week}"
SNAP_TOL = 2        # snaps; a stat correction, not a different game
PCT_TOL = 0.02
MIN_JOIN = 0.95     # nflverse rows that Sleeper also has
MIN_AGREE = 0.95    # joined rows within both tolerances


def sleeper_rows(raw: dict) -> dict:
    """Sleeper week payload -> the primary's row shape. Absent stays absent."""
    out = {}
    for sid, s in (raw or {}).items():
        snaps = (s or {}).get("off_snp")
        if snaps is None:
            continue
        team = s.get("tm_off_snp")
        out[str(sid)] = {"snaps": float(snaps),
                         "pct": round(snaps / team, 4) if team else None}
    return out


def fetch_week(season: int, week: int) -> dict:
    req = urllib.request.Request(URL.format(season=season, week=week),
                                 headers={"User-Agent": "maga-league/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return sleeper_rows(json.load(r))


def compare(primary: dict, second: dict) -> dict:
    """One week. A primary row with 0 snaps counts as joined if Sleeper omits
    it: Sleeper drops zero-valued stats."""
    joined, diffs, pct_diffs, agree = 0, [], [], 0
    for sid, p in primary.items():
        s = second.get(sid)
        if s is None:
            if p["snaps"] == 0:
                joined, agree = joined + 1, agree + 1
            continue
        joined += 1
        d = abs(p["snaps"] - s["snaps"])
        pd = (abs(p["pct"] - s["pct"])
              if p.get("pct") is not None and s.get("pct") is not None else None)
        diffs.append(d)
        if pd is not None:
            pct_diffs.append(pd)
        agree += d <= SNAP_TOL and (pd is None or pd <= PCT_TOL)
    return {"rows": len(primary), "joined": joined,
            "compared": len(diffs), "exact": sum(d == 0 for d in diffs),
            "max_snap_diff": max(diffs, default=None),
            "max_pct_diff": round(max(pct_diffs), 4) if pct_diffs else None,
            "join_share": round(joined / len(primary), 4) if primary else 0.0,
            "agree_share": round(agree / joined, 4) if joined else 0.0}


def verdict(r: dict) -> int:
    if not r["compared"]:
        return 2
    return 0 if r["join_share"] >= MIN_JOIN and r["agree_share"] >= MIN_AGREE else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--weeks", nargs="*", type=int)
    a = ap.parse_args()
    path = ROOT / "draft" / "backtest" / f"snap_counts_{a.season}.json"
    weeks = json.loads(path.read_text())["weeks"]
    worst = 0
    for w in a.weeks or sorted(int(k) for k in weeks):
        try:
            r = compare(weeks[str(w)], fetch_week(a.season, w))
        except Exception as e:  # noqa: BLE001
            print(f"week {w}: COULD NOT COMPARE ({type(e).__name__}: {e})")
            worst = 2
            continue
        code = verdict(r)
        worst = max(worst, code)
        print(f"week {w}: {('OK', 'DISAGREE', 'NO OVERLAP')[code]} {r}")
    return worst


if __name__ == "__main__":
    sys.exit(main())
