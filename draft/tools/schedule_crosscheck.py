#!/usr/bin/env python3
# TERRITORY: C
"""DOES THE COMMITTED SCHEDULE STILL SAY WHEN THE GAMES ARE?

`nfl_schedule_<season>.json` is captured once from Ball Don't Lie and nothing
re-runs it, so every flexed game and every TBD slot stays as it was that day
(TBD is stored as 00:00 ET Sunday, which reads as a real kickoff). This compares
it, game by game, with nflverse's free `games.csv`.

Exit 0: every upcoming game agrees.  1: an upcoming game disagrees.
Exit 2: could not compare (fetch failed or the join broke) — NOT a clean result.

Run:  python3 draft/tools/schedule_crosscheck.py [--season 2026] [--csv PATH] [--json]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
URL = "https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv"
ET = ZoneInfo("America/New_York")  # nflverse gameday/gametime are Eastern
ALIAS = {"LA": "LAR", "WAS": "WSH"}  # nflverse code -> ours
HORIZON_DAYS = 8       # one full NFL week ahead; later slots are still TBD
TOLERANCE_MIN = 15
MIN_JOIN = 0.95        # below this the team codes or the season are wrong


def primary_games(doc: dict) -> dict:
    return {(int(r["week"]), r["home"], r["away"]):
            datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
            for r in doc.get("rows") or [] if not r.get("postseason")}


def nflverse_games(text: str, season: int) -> dict:
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        if r.get("season") != str(season) or r.get("game_type") != "REG":
            continue
        if not r.get("gameday") or not r.get("gametime"):
            continue
        key = (int(r["week"]), ALIAS.get(r["home_team"], r["home_team"]),
               ALIAS.get(r["away_team"], r["away_team"]))
        out[key] = datetime.fromisoformat(
            f"{r['gameday']}T{r['gametime']}").replace(tzinfo=ET)
    return out


def compare(primary: dict, second: dict, now: datetime) -> dict:
    both = sorted(set(primary) & set(second))
    share = len(both) / max(len(primary), 1)
    out = {"primary_games": len(primary), "second_games": len(second),
           "joined": len(both), "agree": 0, "disagree": [], "upcoming": []}
    for k in both:
        a, b = primary[k], second[k]
        minutes = int((b - a).total_seconds() // 60)
        if abs(minutes) <= TOLERANCE_MIN:
            out["agree"] += 1
            continue
        row = {"week": k[0], "home": k[1], "away": k[2], "minutes": minutes,
               "committed": a.astimezone(ET).strftime("%a %m-%d %H:%M"),
               "nflverse": b.astimezone(ET).strftime("%a %m-%d %H:%M")}
        out["disagree"].append(row)
        # upcoming: the EARLIER claim has not gone stale by more than a day
        if now - timedelta(days=1) <= min(a, b) <= now + timedelta(days=HORIZON_DAYS):
            out["upcoming"].append(row)
    if share < MIN_JOIN or not out["agree"]:
        out["verdict"] = "cannot_say"
    else:
        out["verdict"] = "disagree" if out["upcoming"] else "agree"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--csv", help="read nflverse games.csv from disk instead")
    ap.add_argument("--schedule", help="override the committed schedule path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--now", help="ISO time with offset (for tests)")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    path = Path(a.schedule or ROOT / "draft" / "data" / f"nfl_schedule_{a.season}.json")
    try:
        primary = primary_games(json.loads(path.read_text()))
        if a.csv:
            text = Path(a.csv).read_text()
        else:
            with urllib.request.urlopen(URL, timeout=60) as r:
                text = r.read().decode("utf-8")
        res = compare(primary, nflverse_games(text, a.season), now)
    except Exception as e:  # noqa: BLE001 — any failure is "could not compare"
        print(f"⚠️ CANNOT COMPARE — {type(e).__name__}: {e}")
        return 2
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        print(f"committed {res['primary_games']} · nflverse {res['second_games']} · "
              f"joined {res['joined']} · agree {res['agree']} · "
              f"disagree {len(res['disagree'])} (upcoming {len(res['upcoming'])})")
        for r in res["upcoming"]:
            print(f"DIFFERS wk{r['week']} {r['away']} at {r['home']}: "
                  f"committed {r['committed']} ET, nflverse {r['nflverse']} ET")
        print({"agree": "✅ every upcoming game agrees",
               "disagree": "🔴 the committed schedule is wrong for upcoming games — "
                           "re-run bdl-schedule-capture.yml",
               "cannot_say": "⚠️ CANNOT SAY — the join broke"}[res["verdict"]])
    return {"agree": 0, "disagree": 1, "cannot_say": 2}[res["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
