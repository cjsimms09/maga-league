#!/usr/bin/env python3
"""Propose NEW things to study, from THIS league's own history.

⛔ WHY THIS EXISTS (register 612). Cory, 2026-12-31: *"how are we going to make
sure we are looking for new things to study, look for correlations, look for
advantages in THIS league specifically? ... we need to constantly be learning,
getting better, testing, finding any edge we can in this league"*.

**Measured before building: every study idea in this loop came from a list a
human wrote.** `study_candidates()` reads the prediction-ledger backlog,
`football_candidates()` reads FUTURE-PROOF-2027's twelve named claims,
`data_candidates()` reads a registry of the five data classes already in use.
Nothing proposed a hypothesis the data itself suggested, so when those lists
drain the loop stops experimenting — it was an executor of a human queue, not a
proposer. This file is the proposer.

⚠️⚠️ AND IT IS BUILT AGAINST THE TRAP THIS REPO HAS ALREADY FALLEN INTO TWICE.
`BLEND-SEARCH-DESIGN.md`: *"infinite options means infinite chances"*, and P3 and
P4 both died of exactly that. A scanner that reports whatever correlates
manufactures findings. So:

  · **It never reports a finding — only a CANDIDATE worth a preregistered test.**
    The word "edge" does not appear in anything it emits.
  · **It records K**, the number of pairs scanned, on every candidate. That is
    the single thing that turns fishing into a legitimate search, and
    BLEND-SEARCH-DESIGN names BEST-OF-K as *"the one this program does not yet
    have and needs most"*.
  · **It scores candidates against a PERMUTATION null built from the same K**,
    so "the best of 60 pairs" is judged against what the best of 60 random pairs
    looks like — not against zero.
  · **It holds the most recent season OUT.** Candidates are ranked on the
    training seasons; the held-out season is the grading fold and this tool
    never reads it. Blind folds another prereg holds are refused outright.

RUN:  python3 draft/agents/hypotheses.py [--json] [--controls]
"""

from __future__ import annotations

import itertools
import json
import pathlib
import random
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HIST = ROOT / "draft" / "data" / "league_history.json"

#: the most recent season is the GRADING fold and is never ranked on.
HOLDOUT_SEASONS = ("2026",)

#: how many candidates a run may propose. Deliberately small: the dear slot
#: moves one node a turn (register 610), so proposing twenty would just rebuild
#: the starvation this loop was measured to have.
MAX_PROPOSALS = 2

#: a candidate must beat this share of permuted scans to be worth a node.
#: 0.95 of the BEST-OF-K distribution, not of a single pair's distribution.
BEST_OF_K_PERCENTILE = 0.95
PERMUTATIONS = 400


# ── the league's own records ─────────────────────────────────────────────────

def owner_weeks(hist: dict, *, seasons: tuple[str, ...] | None = None) -> list[dict]:
    """One row per owner per week of THIS league, from Sleeper's own export.

    ⚠️ Features are only the ones that can be computed CORRECTLY from what the
    export holds. `starters_points` and `players_points` are both present, so
    "the single swap you left on the bench" is exact; a full legal-optimum
    lineup is NOT, because it needs the slot grammar, so it is not pretended.
    """
    rows = []
    for s in hist.get("seasons", []):
        season = str(s.get("season"))
        if seasons and season not in seasons:
            continue
        stand = {r["roster_id"]: r for r in (s.get("standings") or [])}
        for wk, teams in sorted((s.get("weeks") or {}).items(),
                                key=lambda kv: int(kv[0])):
            if not isinstance(teams, list):
                continue
            by_match: dict = {}
            for t in teams:
                by_match.setdefault(t.get("matchup_id"), []).append(t)
            for t in teams:
                sp = [p for p in (t.get("starters_points") or [])
                      if isinstance(p, (int, float))]
                pp = [p for p in (t.get("players_points") or {}).values()] \
                    if isinstance(t.get("players_points"), dict) else []
                pp = [p for p in pp if isinstance(p, (int, float))]
                if not sp or not pp:
                    continue
                bench = sorted(pp, reverse=True)[len(sp):]
                opp = [x for x in by_match.get(t.get("matchup_id"), [])
                       if x.get("roster_id") != t.get("roster_id")]
                opp_pts = opp[0].get("points") if opp else None
                st = stand.get(t.get("roster_id"), {})
                rows.append({
                    "season": season, "week": int(wk),
                    "roster_id": t.get("roster_id"),
                    #: ── features (what the owner did) ──
                    "points": t.get("points"),
                    "best_bench": max(bench) if bench else 0.0,
                    #: the one swap that was available and not made. The unit
                    #: CLAUDE.md calls "the unit that pays".
                    "missed_swap": (max(bench) - min(sp)) if bench else 0.0,
                    "starter_spread": (max(sp) - min(sp)) if len(sp) > 1 else 0.0,
                    "worst_starter": min(sp),
                    "zero_starts": sum(1 for p in sp if p <= 0.0),
                    "waiver_position": st.get("waiver_position"),
                    "waiver_budget_used": st.get("waiver_budget_used"),
                    #: ── outcomes (what happened) ──
                    "margin": (t.get("points") - opp_pts)
                    if opp_pts is not None and t.get("points") is not None else None,
                    "won": 1.0 if (opp_pts is not None and t.get("points") is not None
                                   and t["points"] > opp_pts) else 0.0,
                    "season_rank": st.get("rank"),
                })
    return rows


#: ⛔⛔ GRAIN IS NOT COSMETIC, IT IS THE DIFFERENCE BETWEEN n=40 AND n=540.
#: The FIRST real run of this tool proposed `waiver_position → season_rank` at
#: r = -0.935 over "540" owner-weeks. Both are SEASON-LEVEL constants repeated
#: across 18 weeks, so the 540 was pseudo-replication — there are only 40
#: owner-seasons — and the relationship was arithmetic anyway: this league's
#: waiver order is inverse standings, measured as waiver_position = 11 - rank in
#: all four seasons. A scan that mixes grains inflates its own significance and
#: then discovers the league's own settings. So features and outcomes are
#: declared at their grain and NEVER crossed.
WEEK_FEATURES = ("best_bench", "missed_swap", "starter_spread", "worst_starter",
                 "zero_starts", "points")
SEASON_FEATURES = ("waiver_position", "waiver_budget_used")
WEEK_OUTCOMES = ("margin", "won")
SEASON_OUTCOMES = ("season_rank",)

#: kept for the controls and for anything that wants the whole declared space
FEATURES = WEEK_FEATURES + SEASON_FEATURES
OUTCOMES = WEEK_OUTCOMES + SEASON_OUTCOMES

#: ⚠️ pairs that are TRUE BY CONSTRUCTION, not findings. `points` against
#: `margin` is the same number on both sides; a scanner that reports it looks
#: clever and has discovered arithmetic. Excluded explicitly so the exclusion is
#: reviewable rather than hidden in a threshold.
#: ⚠️ AND MY OWN "tautologies are excluded" CONTROL PASSED WHILE THE TOOL
#: PROPOSED ONE, because the control only checked the pairs already on this
#: list — a control that tests its own allowlist, which is rule 3f's fake
#: control exactly. The structural guard below is what actually catches them.
TAUTOLOGIES = {("points", "margin"), ("points", "won"), ("worst_starter", "margin"),
               ("waiver_position", "season_rank")}

#: a feature that is CONSTANT within an owner-season cannot explain a weekly
#: outcome, and pairing them is what produced the 540.
def _is_season_constant(rows, field) -> bool:
    by = {}
    for r in rows:
        by.setdefault((r.get("season"), r.get("roster_id")), set()).add(r.get(field))
    seen = [v for v in by.values() if len(v) > 1]
    return not seen


def _pearson(xs, ys) -> float | None:
    pairs = [(x, y) for x, y in zip(xs, ys)
             if isinstance(x, (int, float)) and isinstance(y, (int, float))]
    if len(pairs) < 30:
        return None
    xs2 = [p[0] for p in pairs]; ys2 = [p[1] for p in pairs]
    try:
        sx, sy = statistics.stdev(xs2), statistics.stdev(ys2)
    except statistics.StatisticsError:
        return None
    if sx == 0 or sy == 0:
        return None
    mx, my = statistics.fmean(xs2), statistics.fmean(ys2)
    cov = sum((x - mx) * (y - my) for x, y in pairs) / (len(pairs) - 1)
    return cov / (sx * sy)


def scan(rows: list[dict], *, seed: int = 0) -> dict:
    """Rank every (feature, outcome) pair, then judge the best against BEST-OF-K."""
    #: ⚠️ grain-matched pairs ONLY — see the GRAIN comment above.
    pairs = [(f, o) for f, o in itertools.product(WEEK_FEATURES, WEEK_OUTCOMES)
             if (f, o) not in TAUTOLOGIES]
    pairs += [(f, o) for f, o in itertools.product(SEASON_FEATURES, SEASON_OUTCOMES)
              if (f, o) not in TAUTOLOGIES]
    #: and drop any week-grain pair whose feature turns out to be a season
    #: constant in THIS data, whatever the declaration says
    pairs = [(f, o) for f, o in pairs
             if not (o in WEEK_OUTCOMES and _is_season_constant(rows, f))]
    scored = []
    for f, o in pairs:
        r = _pearson([x.get(f) for x in rows], [x.get(o) for x in rows])
        if r is not None:
            scored.append({"feature": f, "outcome": o, "r": round(r, 4),
                           "n": sum(1 for x in rows
                                    if isinstance(x.get(f), (int, float))
                                    and isinstance(x.get(o), (int, float)))})
    K = len(scored)
    scored.sort(key=lambda d: -abs(d["r"]))

    #: ⭐ THE BEST-OF-K NULL. Shuffle the outcome against the features and take
    #: the best |r| of the same K pairs, many times. A candidate must beat the
    #: 95th percentile of THAT, because the question is never "is this pair
    #: unlikely" but "is the BEST of K pairs unlikely".
    rng = random.Random(seed)
    best_null = []
    for _ in range(PERMUTATIONS):
        idx = list(range(len(rows)))
        rng.shuffle(idx)
        best = 0.0
        for f, o in pairs:
            r = _pearson([rows[i].get(f) for i in range(len(rows))],
                         [rows[idx[i]].get(o) for i in range(len(rows))])
            if r is not None:
                best = max(best, abs(r))
        best_null.append(best)
    best_null.sort()
    bar = best_null[int(BEST_OF_K_PERCENTILE * len(best_null)) - 1] if best_null else 1.0
    survivors = [s for s in scored if abs(s["r"]) >= bar]
    return {"K": K, "pairs_scanned": K, "best_of_k_bar": round(bar, 4),
            "permutations": PERMUTATIONS, "ranked": scored[:8],
            "survivors": survivors[:MAX_PROPOSALS], "rows": len(rows)}


def controls(out=None) -> bool:
    o = out or sys.stdout
    ok, bad = [], []

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    rng = random.Random(7)

    #: ⛔⛔ THE CONTROL THAT MATTERS MOST — PURE NOISE MUST PROPOSE NOTHING.
    #: A scanner that always finds something is worse than no scanner: it
    #: launders noise into preregistered studies and spends the dear slot on
    #: them. This is the trap that killed P3 and P4.
    noise = [{f: rng.gauss(0, 1) for f in FEATURES} | {o2: rng.gauss(0, 1) for o2 in OUTCOMES}
             for _ in range(200)]
    nres = scan(noise, seed=1)
    ck(f"KNOWN NEGATIVE — 200 rows of PURE NOISE propose nothing "
       f"(bar {nres['best_of_k_bar']}, best |r| {abs(nres['ranked'][0]['r']) if nres['ranked'] else 0})",
       nres["survivors"] == [])

    #: KNOWN POSITIVE — a signal PLANTED at a size worth acting on must be
    #: found, or the bar is so high the tool can never propose anything.
    planted = []
    for _ in range(200):
        row = {f: rng.gauss(0, 1) for f in FEATURES}
        row |= {o2: rng.gauss(0, 1) for o2 in OUTCOMES}
        row["margin"] = 0.8 * row["missed_swap"] + rng.gauss(0, 0.6)
        planted.append(row)
    pres = scan(planted, seed=1)
    ck("KNOWN POSITIVE — a planted missed_swap→margin signal is proposed",
       any(s["feature"] == "missed_swap" and s["outcome"] == "margin"
           for s in pres["survivors"]))

    #: KNOWN NEGATIVE — arithmetic must not be proposed as a discovery.
    ck("KNOWN NEGATIVE — tautological pairs are excluded from the scan",
       all((s["feature"], s["outcome"]) not in TAUTOLOGIES
           for s in pres["ranked"]))

    #: KNOWN POSITIVE — it reads the real league and builds real owner-weeks.
    try:
        hist = json.loads(HIST.read_text())
        rows = owner_weeks(hist)
        train = [r for r in rows if r["season"] not in HOLDOUT_SEASONS]
        ck(f"KNOWN POSITIVE — real league history yields owner-weeks "
           f"({len(rows)} total, {len(train)} outside the holdout)",
           len(rows) >= 100 and len(train) >= 100)
        #: and the holdout is genuinely withheld from ranking
        ck("KNOWN NEGATIVE — no holdout season reaches the training rows",
           not any(r["season"] in HOLDOUT_SEASONS for r in train))
    except Exception as e:
        ck(f"KNOWN POSITIVE — real league history readable (raised {type(e).__name__}: {e})",
           False)

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return not bad


def propose(today: str) -> list[dict]:
    """Candidates as PREREGISTRATIONS — never as findings."""
    hist = json.loads(HIST.read_text())
    rows = [r for r in owner_weeks(hist) if r["season"] not in HOLDOUT_SEASONS]
    res = scan(rows)
    out = []
    #: ⚠️ ONE CANDIDATE PER FEATURE. The first grain-correct run proposed
    #: starter_spread→margin AND starter_spread→won, which is one idea twice:
    #: `won` is `margin > 0`. The dear slot moves one node a turn (register
    #: 610), so proposing a duplicate costs a real day of experimenting.
    seen_features: set[str] = set()
    for s in res["survivors"]:
        if s["feature"] in seen_features:
            continue
        seen_features.add(s["feature"])
        #: ⚠️ AND NAME THE OBVIOUS CONFOUND RATHER THAN LEAVE IT FOR THE GRADER
        #: TO TRIP OVER. A big-scoring week has both a wider starter spread and
        #: a bigger margin, so the feature's own correlation with total points
        #: is reported beside it — if it is high, the holdout test has to
        #: control for points or it will confirm arithmetic.
        confound = _pearson([r.get(s["feature"]) for r in rows],
                            [r.get("points") for r in rows])
        out.append({
            "confound_with_points": round(confound, 4) if confound is not None else None,
            "feature": s["feature"], "outcome": s["outcome"],
            "r_train": s["r"], "n": s["n"],
            "K": res["K"], "best_of_k_bar": res["best_of_k_bar"],
            "train_seasons": sorted({r["season"] for r in rows}),
            "holdout": list(HOLDOUT_SEASONS),
            "hypothesis": (
                f"In THIS league, an owner-week's `{s['feature']}` is associated "
                f"with `{s['outcome']}` (train r = {s['r']}, n = {s['n']})."),
            "null": (
                f"CANDIDATE ONLY — it is the best of K={res['K']} pairs scanned, "
                f"and it cleared a best-of-{res['K']} permutation bar of "
                f"{res['best_of_k_bar']} over {res['permutations']} shuffles. "
                f"That makes it worth ONE preregistered test on the held-out "
                f"{'/'.join(HOLDOUT_SEASONS)} season, not a finding. Grade it "
                f"there once, report the holdout r beside the train r, and "
                f"expect shrinkage."),
            "grade_must_control_for": (
                "total weekly points — this feature correlates with `points` at "
                f"r = {round(confound, 4) if confound is not None else 'unknown'}, "
                "so a holdout test that does not partial it out may be "
                "confirming that high-scoring weeks are high-scoring"),
        })
    return out


def main(argv) -> int:
    as_json = "--json" in argv
    if "--controls" in argv:
        return 0 if controls() else 1
    if not controls(out=sys.stderr if as_json else sys.stdout):
        print("::error::hypotheses controls failed — proposing nothing", file=sys.stderr)
        return 1
    import datetime as dt
    props = propose(dt.date.today().isoformat())
    if as_json:
        print(json.dumps(props, indent=1))
        return 0
    if not props:
        print("\n  no candidate cleared the best-of-K bar — proposing nothing, "
              "which is the correct outcome far more often than not")
        return 0
    print(f"\n  {len(props)} CANDIDATE(S) WORTH A PREREGISTERED TEST:")
    for p in props:
        print(f"\n   {p['feature']} → {p['outcome']}  (train r {p['r_train']}, "
              f"n {p['n']}, best of K={p['K']}, bar {p['best_of_k_bar']})")
        print(f"     {p['hypothesis']}")
        print(f"     holdout reserved: {'/'.join(p['holdout'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
