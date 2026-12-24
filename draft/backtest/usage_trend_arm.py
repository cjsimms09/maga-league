#!/usr/bin/env python3
# TERRITORY: A
"""THE USAGE-TREND ARM: DOES A MOVING ROLE PREDICT VOLUME BETTER THAN A LEVEL?

This is the grading run for PREDICTION-LEDGER P378, preregistered blind on
2026-11-10 the same day P377 graded FALSE.

WHY THIS QUESTION AND NOT ANOTHER. P377 projected volume forward and derived
touchdowns from a position rate, and beat a player's own trailing POINTS by
+0.042 MAE — 0.9% of a 4.66 MAE, a coin flip per cell, spanning zero at WR and
QB. The measured reason is that a trailing MEAN has already removed two thirds
of the single-week noise the arm proposed to remove (WR `rec_td` sd 2.339 in one
week, 0.771 over five). So rearranging a player's own history is worth almost
nothing, and the usage axis has to carry OUTSIDE signal or be declared dead.

A usage SHARE is that outside signal: it is measured against the player's TEAM,
not against himself, so a share that is MOVING is a role change the player's own
volume history does not yet contain.

THE TWO ARMS, on identical cells, under this league's table:
  * `trailing_volume` — the NULL. Every component (volume and touchdowns alike)
    projected from the player's own trailing mean. This is P377's arm minus the
    touchdown-rate substitution, which is exactly what isolates the trend: both
    arms treat touchdowns the same way, so any difference is the trend.
  * `usage_trend`     — identical, except each VOLUME component is scaled by
    `share_hat / mean(trailing share)`, where `share_hat` is a one-week-ahead
    least-squares extrapolation of his trailing usage share.

USAGE SHARE, per position, from fields the weekly store already carries:
    QB      pass_att / team pass_att            (dropback share)
    RB      (rush_att + tgt) / team (rush_att + tgt)   (opportunity share)
    WR, TE  tgt_share                            (served directly)

WALK-FORWARD, STRICTLY. Week w is projected from weeks < w of the SAME season
only; team denominators for week w come from week w's own box score (a team's
play count is not a forecast of the player, and both arms see the same one), but
every PLAYER quantity — his shares, his volumes — comes from prior weeks.

⚠️ 2023 IS A BLIND FOLD held by P347's prereg. `FOLDS` excludes it and `main`
asserts the exclusion, same as P377.

⚠️ WHAT THIS IS NOT. It is NOT live and does not enter `DEFAULT_ARMS`.
BLEND-SEARCH-DESIGN §4 requires a full season of walk-forward grading and a
clean null before an arm prices anything Cory acts on.

THE CONTROLS, because a null here is indistinguishable from a broken probe
(Rule 3e) and this arm is the kind that returns a plausible small number either
way (Rule 3f):
  * ORACLE (known-positive) — the same arm given the week's ACTUAL share instead
    of the extrapolation. If knowing the real share does not beat the null, the
    share-to-volume link does not exist in this store and no trend of it could
    help; the run says so and stops being evidence about trends.
  * SHUFFLED SHARES (known-negative) — the trailing share series permuted within
    each player-week cell, which destroys the TREND while keeping the level and
    the marginals. The arm must collapse toward the null here.
  * FLAT SERIES (known-negative) — share held at its trailing mean, so
    `share_hat / mean = 1` exactly and the arm must equal the null to the
    decimal. This catches a scaling bug that would move cells for no reason.

Run: python3.13 draft/backtest/usage_trend_arm.py
"""
from __future__ import annotations

import collections
import json
import math
import pathlib
import random
import statistics as st

ROOT = pathlib.Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "draft" / "config" / "league_config.json").read_text())["scoring"]
BLIND_FOLDS = {2023}
FOLDS = (2021, 2022, 2024, 2025)
#: P377's constant, kept so the comparison is like-for-like. A least-squares
#: slope is defined on 3 points; MIN_TRAIL is swept in the report rather than
#: quietly raised, because raising it would also change the population.
MIN_TRAIL = 3
POSITIONS = ("QB", "RB", "WR", "TE")
#: the volume components the trend is allowed to scale, per position. Touchdowns
#: are deliberately NOT here: both arms carry them from the trailing mean, which
#: is what isolates the trend's contribution (P378's skill design).
VOLUME = {
    "QB": ["pass_att", "pass_yd", "rush_att", "rush_yd"],
    "RB": ["rush_att", "rush_yd", "rec", "rec_yd", "tgt"],
    "WR": ["rec", "rec_yd", "tgt", "rush_att", "rush_yd"],
    "TE": ["rec", "rec_yd", "tgt"],
}
#: how big a share move the arm is allowed to believe. A share that triples off
#: a two-week base is a denominator artifact, not a role change.
SCALE_CLAMP = (0.5, 2.0)


def load_weeks(season: int) -> list:
    p = ROOT / "draft" / "backtest" / f"component_stats_{season}.json"
    if not p.exists():
        return []
    out = []
    for entry in json.loads(p.read_text())["weeks"]:
        out.append((int(entry["week"]), entry.get("players") or {}))
    return sorted(out, key=lambda x: x[0])


def points(line: dict) -> float:
    """Our scoring, applied to a component line."""
    return sum(float(CFG.get(k, 0.0)) * float(line.get(k) or 0) for k in line)


def _num(v) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def team_totals(players: dict) -> dict:
    """Per-team play counts for ONE week, from that week's own box scores."""
    t: dict = collections.defaultdict(lambda: {"pass_att": 0.0, "opp": 0.0})
    for line in players.values():
        tm = line.get("team")
        if not tm:
            continue
        t[tm]["pass_att"] += _num(line.get("pass_att"))
        t[tm]["opp"] += _num(line.get("rush_att")) + _num(line.get("tgt"))
    return t


def usage_share(line: dict, totals: dict) -> float | None:
    """The player's share of his team's opportunity, by position."""
    pos = line.get("pos")
    tm = line.get("team")
    tt = totals.get(tm) if tm else None
    if pos in ("WR", "TE"):
        v = line.get("tgt_share")
        return float(v) if v is not None else None
    if pos == "QB":
        if not tt or tt["pass_att"] <= 0:
            return None
        return _num(line.get("pass_att")) / tt["pass_att"]
    if pos == "RB":
        if not tt or tt["opp"] <= 0:
            return None
        return (_num(line.get("rush_att")) + _num(line.get("tgt"))) / tt["opp"]
    return None


def slope_forecast(series: list) -> float | None:
    """One-week-ahead least-squares extrapolation of a share series."""
    n = len(series)
    if n < 2:
        return None
    xs = list(range(n))
    mx, my = st.mean(xs), st.mean(series)
    den = sum((x - mx) ** 2 for x in xs)
    if den <= 0:
        return None
    b = sum((xs[i] - mx) * (series[i] - my) for i in range(n)) / den
    return my + b * ((n - 1) + 1 - mx)


def grade_season(season: int, mode: str = "live", min_trail: int = MIN_TRAIL,
                 seed: int = 378) -> dict:
    """Walk forward through one season, scoring both arms on identical cells.

    mode: 'live' (the arm), 'oracle' (given the week's real share),
          'shuffled' (trend destroyed), 'flat' (share pinned to its own mean).
    """
    weeks = load_weeks(season)
    if not weeks:
        return {"status": f"no component store for {season}"}
    rng = random.Random(seed)
    hist: dict = collections.defaultdict(list)       # pid -> [(week, line, share)]
    rows = []
    for week, players in weeks:
        totals = team_totals(players)
        for pid, line in players.items():
            pos = line.get("pos")
            if pos not in POSITIONS:
                continue
            past = hist[pid]
            if len(past) < min_trail:
                continue
            shares = [s for _w, _l, s in past if s is not None]
            if len(shares) < min_trail:
                continue
            base = st.mean(shares)
            if base <= 0:
                continue
            actual = points({k: line.get(k) for k in line if k in CFG})

            # ── the NULL: every component from his own trailing mean
            keys = {k for _w, l, _s in past for k in l if k in CFG}
            null_line = {k: st.mean(_num(l.get(k)) for _w, l, _s in past) for k in keys}
            null_proj = points(null_line)

            # ── the ARM: identical, with VOLUME scaled by the share trend
            if mode == "oracle":
                hat = usage_share(line, totals)
            elif mode == "shuffled":
                sh = shares[:]
                rng.shuffle(sh)
                hat = slope_forecast(sh)
            elif mode == "flat":
                hat = slope_forecast([base] * len(shares))
            else:
                hat = slope_forecast(shares)
            if hat is None:
                continue
            scale = min(max(hat / base, SCALE_CLAMP[0]), SCALE_CLAMP[1])
            arm_line = dict(null_line)
            for k in VOLUME[pos]:
                if k in arm_line:
                    arm_line[k] = arm_line[k] * scale
            arm_proj = points(arm_line)

            rows.append({"pid": pid, "pos": pos, "week": week, "actual": actual,
                         "null": null_proj, "arm": arm_proj, "scale": scale})
        # ── only AFTER scoring the week does it enter history
        for pid, line in players.items():
            if line.get("pos") not in POSITIONS:
                continue
            hist[pid].append((week, line, usage_share(line, totals)))
    return {"status": "graded", "rows": rows}


def summarise(rows: list) -> dict:
    out = {}
    for pos in POSITIONS + ("ALL",):
        sub = rows if pos == "ALL" else [r for r in rows if r["pos"] == pos]
        if len(sub) < 30:
            out[pos] = {"status": f"only {len(sub)} cells"}
            continue
        n_mae = st.mean(abs(r["null"] - r["actual"]) for r in sub)
        a_mae = st.mean(abs(r["arm"] - r["actual"]) for r in sub)
        #: PAIRED on identical cells, which is the only honest comparison here
        diffs = [abs(r["null"] - r["actual"]) - abs(r["arm"] - r["actual"]) for r in sub]
        m = st.mean(diffs)
        se = st.stdev(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else 0.0
        out[pos] = {"n": len(sub), "null_mae": round(n_mae, 4), "arm_mae": round(a_mae, 4),
                    "arm_advantage": round(m, 4),
                    "ci95": [round(m - 1.96 * se, 4), round(m + 1.96 * se, 4)],
                    "arm_better_share": round(
                        sum(1 for d in diffs if d > 0) / len(diffs), 4)}
    return out


def run(mode: str, min_trail: int = MIN_TRAIL) -> tuple:
    pooled, per_fold = [], {}
    for season in FOLDS:
        g = grade_season(season, mode=mode, min_trail=min_trail)
        if g.get("status") != "graded":
            continue
        pooled += g["rows"]
        per_fold[season] = summarise(g["rows"])
    return pooled, per_fold


def main() -> int:
    assert not (set(FOLDS) & BLIND_FOLDS), "a blind fold is in FOLDS — remove it"
    print(f"folds {list(FOLDS)} (blind, excluded: {sorted(BLIND_FOLDS)})")
    print("null = every component from the player's own trailing mean")
    print("arm  = identical, VOLUME scaled by a one-week-ahead extrapolation "
          "of his usage share\n")

    pooled, per_fold = run("live")
    if not pooled:
        print("nothing graded — the store or the share fields are missing")
        return 1
    for season in FOLDS:
        if season not in per_fold:
            continue
        a = per_fold[season]["ALL"]
        print(f"{season}: n={a['n']:<6} null MAE {a['null_mae']:.3f}  "
              f"arm MAE {a['arm_mae']:.3f}  advantage {a['arm_advantage']:+.3f} "
              f"CI {a['ci95']}")
    live = summarise(pooled)
    print()
    print(f"{'pos':<5}{'n':>7}{'null MAE':>10}{'arm MAE':>9}{'advantage':>11}"
          f"{'95% CI':>22}{'arm better':>12}")
    for pos in POSITIONS + ("ALL",):
        s = live[pos]
        if "n" not in s:
            print(f"{pos:<5}{s['status']:>7}")
            continue
        print(f"{pos:<5}{s['n']:>7}{s['null_mae']:>10.3f}{s['arm_mae']:>9.3f}"
              f"{s['arm_advantage']:>+11.3f}"
              f"{str(s['ci95']):>22}{s['arm_better_share']:>11.0%}")

    print("\nCONTROLS")
    controls = {}
    for mode, must in (("oracle", "must beat the null clearly, or the "
                                  "share->volume link is absent"),
                       ("shuffled", "must collapse toward the null"),
                       ("flat", "must equal the null to the decimal")):
        rws, _ = run(mode)
        s = summarise(rws)["ALL"]
        controls[mode] = s
        print(f"  {mode:<9} n={s['n']:<6} advantage {s['arm_advantage']:+.4f} "
              f"CI {s['ci95']}   ({must})")

    flat_ok = abs(controls["flat"]["arm_advantage"]) < 1e-9
    oracle_ok = controls["oracle"]["ci95"][0] > 0
    shuffled_ok = abs(controls["shuffled"]["arm_advantage"]) <= abs(
        live["ALL"]["arm_advantage"]) + 0.01
    print(f"\n  flat == null : {flat_ok}   oracle informative : {oracle_ok}   "
          f"shuffle collapses : {shuffled_ok}")

    print("\nSENSITIVITY — trailing-window floor (the population moves with it)")
    sens = {}
    for mt in (3, 4, 5, 6):
        rws, _ = run("live", min_trail=mt)
        s = summarise(rws)["ALL"]
        sens[mt] = s
        print(f"  min_trail {mt}: n={s['n']:<6} advantage {s['arm_advantage']:+.4f} "
              f"CI {s['ci95']}")

    adv = live["ALL"]["arm_advantage"]
    lo = live["ALL"]["ci95"][0]
    verdict = ("TRUE, material" if lo > 0 and adv >= 0.15 else
               "TRUE, immaterial" if lo > 0 else "FALSE")
    print(f"\nP378 bar: >= +0.15 MAE pooled with a CI clear of zero  ->  {verdict}")

    (ROOT / "draft" / "data" / "usage_trend_arm.json").write_text(json.dumps({
        "_territory": "TERRITORY: A — draft/backtest/usage_trend_arm.py",
        "_what": ("walk-forward: does projecting VOLUME from the TREND in a "
                  "player's usage share beat his own trailing mean volume? "
                  "PREDICTION-LEDGER P378."),
        "_not_live": ("this arm is NOT in DEFAULT_ARMS and prices nothing. "
                      "BLEND-SEARCH-DESIGN §4 requires walk-forward grading and "
                      "a clean null first."),
        "_blind_folds_excluded": sorted(BLIND_FOLDS),
        "min_trailing_weeks": MIN_TRAIL,
        "scale_clamp": list(SCALE_CLAMP),
        "per_fold": per_fold,
        "pooled": live,
        "controls": controls,
        "controls_all_passed": bool(flat_ok and oracle_ok and shuffled_ok),
        "sensitivity_min_trail": {str(k): v for k, v in sens.items()},
        "verdict": verdict,
    }, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
