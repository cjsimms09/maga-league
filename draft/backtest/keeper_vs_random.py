#!/usr/bin/env python3
"""Grade the KEEPER decision against the keepers he could have made instead.

⛔ WHY THIS EXISTS (register 613, closing register 289). 289 has said since
2026-08-24: *"THE KEEPER CHOICE IS GRADED NOWHERE, AND IT IS THE HIGHEST-STAKES
DECISION CORY MAKES."* `draft_pick_vs_random.py:27` excludes keepers and is right
to — *"a keeper is not a choice made at that pick"* — but that correctness is
exactly why the decision itself fell through the floor: the pick grader skips it
and nothing else looked at it. `LEARNING-COVERAGE.md` lists four of six decisions
graded against a null; this is the fifth.

**THE NULL IS THE ONE THE HOUSE USES** (`GRADING-POLICY.md`, Cory's 08-21 ruling;
Getty et al. Test 3, not Test 4): score the DECISION against random LEGAL
alternatives, never outcome persistence. For a keeper the legal alternatives are
exact and need no modelling — **the players that owner finished the previous
season holding.** Keep Chase, and the alternatives are everyone else on last
year's roster. Pure chance puts the kept player at mean percentile 0.5 of that
pool; skill puts it above.

⚠️ WHAT THIS DOES *NOT* CLAIM. It scores WHICH player you kept out of the pool you
held. It does not score whether keeping anyone at all beat drafting at that round
— that is the price question, reported separately as `round_cost` and
deliberately not mixed into the headline, because the two answers can disagree
(a good keeper at a bad price is a real thing and collapsing them hides it).

⚠️ 2023 HAS NO KEEPERS AND IS NOT A GAP. It is the league's first season on
Sleeper: there was no prior roster to keep from, and `is_keeper` is false on all
150 of its picks. A season with nothing to grade is excluded, not counted as a
miss.

RUN:  python3 draft/backtest/keeper_vs_random.py [--json] [--controls]
"""

from __future__ import annotations

import collections
import json
import pathlib
import random
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HIST = ROOT / "draft" / "data" / "league_history.json"
OUT = ROOT / "draft" / "backtest" / "keeper_vs_random.json"

SEED = 20261231


def season_points(season: dict) -> dict[str, float]:
    """Every player's realised points for that season, from the weekly export."""
    tot: dict[str, float] = collections.Counter()
    for _wk, teams in (season.get("weeks") or {}).items():
        if not isinstance(teams, list):
            continue
        for t in teams:
            pp = t.get("players_points")
            if isinstance(pp, dict):
                for pid, pts in pp.items():
                    if isinstance(pts, (int, float)):
                        tot[pid] += pts
    return dict(tot)


def percentile(actual: float, pool: list[float]) -> float:
    """Share of the pool the choice beat; ties count half."""
    if not pool:
        return float("nan")
    below = sum(1 for p in pool if p < actual)
    tie = sum(1 for p in pool if p == actual)
    return (below + 0.5 * tie) / len(pool)


def decisions(hist: dict) -> list[dict]:
    """One row per keeper actually declared, with the pool it was chosen from."""
    seasons = {str(s["season"]): s for s in hist.get("seasons", [])}
    rows = []
    for season, s in sorted(seasons.items()):
        prev = seasons.get(str(int(season) - 1))
        if prev is None:
            continue                      #: nothing to keep FROM
        picks = [p for d in (s.get("drafts") or []) for p in (d.get("picks") or [])]
        kept = [p for p in picks if p.get("is_keeper")]
        if not kept:
            continue                      #: see the 2023 note in the docstring
        pts = season_points(s)
        #: ⚠️ roster_id is NOT stable across seasons; owner_id is. Matching on
        #: roster_id would silently grade one owner's keeper against another
        #: owner's pool, which is the quietest possible way to be wrong.
        owner_of = {r["roster_id"]: r.get("owner_id")
                    for r in (s.get("final_rosters") or [])}
        pool_of = {r.get("owner_id"): list(r.get("players") or [])
                   for r in (prev.get("final_rosters") or [])}
        by_owner = collections.defaultdict(list)
        for p in kept:
            by_owner[owner_of.get(p.get("roster_id"))].append(p)
        for owner, their in by_owner.items():
            pool = pool_of.get(owner) or []
            #: the alternatives are the pool MINUS the players they also kept:
            #: you cannot "instead" keep someone you already kept.
            kept_ids = {p.get("player_id") for p in their}
            for p in their:
                pid = p.get("player_id")
                alt = [q for q in pool if q not in kept_ids]
                alt_pts = [pts.get(q, 0.0) for q in alt]
                if pid not in pts or len(alt_pts) < 5:
                    continue
                rows.append({
                    "season": season, "owner_id": owner, "player_id": pid,
                    "round": p.get("round"), "pick_no": p.get("pick_no"),
                    "points": round(pts[pid], 2),
                    "pool_n": len(alt_pts),
                    "pct": round(percentile(pts[pid], alt_pts), 4),
                    "pool_best": round(max(alt_pts), 2) if alt_pts else None,
                    "in_pool": pid in pool,
                })
    return rows


def round_cost(hist: dict) -> dict:
    """The PRICE question — and in THIS league it is nearly unanswerable.

    ⛔ MEASURED, and it changed the design. The first version compared each
    keeper with the NON-KEEPER picks in the same round that season, and printed
    `2026: 0/0`, `2024: 0/0`, `2023: 14/30`. Both halves were wrong for
    different reasons:

    · **Rounds 1-3 of this league are almost entirely keepers.** Non-keeper
      picks in rounds 1/2/3 are 1/2/4 in 2026, 1/3/6 in 2025, 1/2/4 in 2024.
      There is no within-season comparison set at the price a keeper costs, so
      `0/0` was the honest count of a question that cannot be asked that way.
    · **2023 has TWO drafts** — a 150-pick snake with no keepers and a separate
      30-pick draft that is ALL keepers — so the old code scored 30 keeper picks
      against 2023's non-keeper rounds, which is why a season with no keepers
      reported `14/30`.

    So the comparison set is POOLED ACROSS SEASONS by round, and the season
    filter matches `decisions()` exactly. Thin pools are reported as thin, never
    as a zero.
    """
    seasons = {str(s["season"]): s for s in hist.get("seasons", [])}
    pool_by_round: dict[int, list[float]] = collections.defaultdict(list)
    kept_rows = []
    for season, s in sorted(seasons.items()):
        pts = season_points(s)
        picks = [p for d in (s.get("drafts") or []) for p in (d.get("picks") or [])]
        for p in picks:
            if not p.get("is_keeper") and p.get("player_id") in pts:
                pool_by_round[p.get("round")].append(pts[p["player_id"]])
        #: ⚠️ same gate as decisions(): a season with no prior roster has no
        #: keeper DECISION to price, whatever picks are filed under it.
        if str(int(season) - 1) not in seasons:
            continue
        for p in picks:
            if p.get("is_keeper") and p.get("player_id") in pts:
                kept_rows.append({"season": season, "round": p.get("round"),
                                  "points": pts[p["player_id"]]})

    MIN_POOL = 5
    by_season: dict[str, dict] = {}
    thin = 0
    for r in kept_rows:
        pool = pool_by_round.get(r["round"]) or []
        slot = by_season.setdefault(r["season"], {"priced": 0, "beat": 0, "thin": 0})
        if len(pool) < MIN_POOL:
            slot["thin"] += 1
            thin += 1
            continue
        slot["priced"] += 1
        slot["beat"] += percentile(r["points"], pool) > 0.5
    for s, v in by_season.items():
        v["share"] = round(v["beat"] / v["priced"], 4) if v["priced"] else None
    return {
        "_what": ("Did the kept player beat what that ROUND actually returned, "
                  "pooled across all seasons? Reported apart from the headline: "
                  "a good keeper at a bad price is a real thing and collapsing "
                  "the two hides it."),
        "_pool_sizes_by_round": {str(k): len(v) for k, v in sorted(pool_by_round.items())
                                 if k and k <= 5},
        "_keepers_with_too_thin_a_pool": thin,
        "by_season": by_season,
    }


def controls(rows_fn=decisions, out=None) -> tuple[bool, dict]:
    o = out or sys.stdout
    ok, bad, vals = [], [], {}

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    hist = json.loads(HIST.read_text())
    seasons = {str(s["season"]): s for s in hist.get("seasons", [])}
    rng = random.Random(SEED)

    #: Rebuild the same decisions but with the CHOICE replaced. Known negative:
    #: a random legal keeper must land at ~0.5. Known positive: the best player
    #: in the pool must land at ~1.0. If either misses, the percentile machinery
    #: is wrong and the headline means nothing.
    rand_pcts, oracle_pcts = [], []
    for season, s in sorted(seasons.items()):
        prev = seasons.get(str(int(season) - 1))
        if prev is None:
            continue
        picks = [p for d in (s.get("drafts") or []) for p in (d.get("picks") or [])]
        kept = [p for p in picks if p.get("is_keeper")]
        if not kept:
            continue
        pts = season_points(s)
        owner_of = {r["roster_id"]: r.get("owner_id")
                    for r in (s.get("final_rosters") or [])}
        pool_of = {r.get("owner_id"): list(r.get("players") or [])
                   for r in (prev.get("final_rosters") or [])}
        for p in kept:
            pool = pool_of.get(owner_of.get(p.get("roster_id"))) or []
            alt_pts = [pts.get(q, 0.0) for q in pool]
            if len(alt_pts) < 5:
                continue
            rand_pcts.append(percentile(rng.choice(alt_pts), alt_pts))
            oracle_pcts.append(percentile(max(alt_pts), alt_pts))

    vals["random_keeper"] = round(statistics.fmean(rand_pcts), 4) if rand_pcts else None
    vals["oracle_keeper"] = round(statistics.fmean(oracle_pcts), 4) if oracle_pcts else None
    ck(f"KNOWN NEGATIVE — a RANDOM legal keeper lands at {vals['random_keeper']} "
       "(must be 0.5 +/- 0.1)",
       vals["random_keeper"] is not None and abs(vals["random_keeper"] - 0.5) <= 0.1)
    ck(f"KNOWN POSITIVE — the BEST player in the pool lands at "
       f"{vals['oracle_keeper']} (must be >= 0.95)",
       vals["oracle_keeper"] is not None and vals["oracle_keeper"] >= 0.95)

    rows = rows_fn(hist)
    vals["n"] = len(rows)
    ck(f"KNOWN POSITIVE — real keeper decisions were found ({len(rows)})",
       len(rows) >= 40)

    #: every graded keeper must have come from the pool it is scored against,
    #: or the owner mapping is crossed.
    off = [r for r in rows if not r["in_pool"]]
    vals["kept_not_in_prior_roster"] = len(off)
    ck(f"KNOWN NEGATIVE — every kept player was on that owner's prior roster "
       f"({len(off)} exception(s))", len(off) == 0)

    #: 2023 must be absent for the stated reason, not silently dropped
    ck("KNOWN NEGATIVE — 2023 is excluded (no prior roster to keep from)",
       not any(r["season"] == "2023" for r in rows))

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return (not bad), vals


def run(write: bool = True) -> dict:
    hist = json.loads(HIST.read_text())
    rows = decisions(hist)
    passed, cvals = controls(out=sys.stderr)
    pcts = [r["pct"] for r in rows]
    n = len(pcts)
    mean = statistics.fmean(pcts) if pcts else None
    #: band from the uniform null: sd of a uniform is 1/sqrt(12)
    half = round(1.96 * (1 / 12 ** 0.5) / (n ** 0.5), 4) if n else None
    by_season = {}
    for s in sorted({r["season"] for r in rows}):
        v = [r["pct"] for r in rows if r["season"] == s]
        by_season[s] = {"n": len(v), "mean_pct": round(statistics.fmean(v), 4)}
    by_owner = {}
    for ow in sorted({r["owner_id"] for r in rows}):
        v = [r["pct"] for r in rows if r["owner_id"] == ow]
        by_owner[ow] = {"n": len(v), "mean_pct": round(statistics.fmean(v), 4)}
    doc = {
        "_territory": "TERRITORY: A — grades the keeper decision (register 613, closes 289)",
        "_what": ("Mean percentile of the player each owner KEPT within the pool "
                  "they could have kept from (their prior season's final roster). "
                  "0.5 is chance. The price question is reported separately as "
                  "round_cost and is deliberately not mixed in."),
        "controls_all_passed": passed,
        "controls": cvals,
        "n_keeper_decisions": n,
        "mean_percentile": round(mean, 4) if mean is not None else None,
        "null_95_half_width": half,
        "beats_chance": (mean is not None and half is not None
                         and abs(mean - 0.5) > half),
        "by_season": by_season,
        "by_owner": by_owner,
        "round_cost": round_cost(hist),
        "seed": SEED,
        "decisions": rows,
    }
    if write and passed:
        OUT.write_text(json.dumps(doc, indent=1) + "\n")
    return doc


def main(argv) -> int:
    if "--controls" in argv:
        passed, _ = controls()
        return 0 if passed else 1
    doc = run(write="--no-write" not in argv)
    if "--json" in argv:
        print(json.dumps({k: v for k, v in doc.items() if k != "decisions"}, indent=1))
        return 0 if doc["controls_all_passed"] else 1
    if not doc["controls_all_passed"]:
        print("\n  ⛔ controls failed — no table printed and nothing written")
        return 1
    print(f"\n  KEEPER DECISIONS GRADED AGAINST THE POOL THEY CAME FROM")
    print(f"   n = {doc['n_keeper_decisions']} · mean percentile "
          f"{doc['mean_percentile']} · chance = 0.500 "
          f"+/- {doc['null_95_half_width']}")
    print(f"   beats chance: {doc['beats_chance']}")
    print("\n   by season:")
    for s, v in doc["by_season"].items():
        print(f"     {s}: n {v['n']:>3}  mean pct {v['mean_pct']}")
    rc = doc["round_cost"]
    print("\n   the PRICE question (did the keeper beat its round, pooled?):")
    print(f"     non-keeper picks available per round: {rc['_pool_sizes_by_round']}")
    for s, v in sorted(rc["by_season"].items()):
        print(f"     {s}: {v['beat']}/{v['priced']} beat their round "
              f"({v['share']}), {v['thin']} unpriceable (pool < 5)")
    print(f"     keepers with too thin a pool to price at all: "
          f"{rc['_keepers_with_too_thin_a_pool']} of {doc['n_keeper_decisions']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
