#!/usr/bin/env python3
# TERRITORY: A
"""K1 / P384 — does a team's PASS RATE OVER EXPECTATION add anything to the props line at WR and TE?

FUTURE-PROOF-2027 §2, K1. The claim as queued is "PROE + pace"; the pace half is
dead twice (WHAT-STUCK #8) and is NOT run here. PROE is a play-calling tendency:
how much more a team drops back than down, distance, score and clock say it
should. It is not tempo — season-level r with neutral seconds/play is -0.51,
-0.54, +0.01, -0.32 (2021, 22, 24, 25; team_pace_2021_2025.json), so tempo
explains at most ~29% of it.

THE BAR IS THE PROPS ARM, never the champion (registers 463, 471).

⛔ 2023 IS NOT READ, AND NEITHER IS ITS PLAY-BY-PLAY. (props_weekly, 2023) is
P347's blind fold. The feature is therefore WITHIN-SEASON ONLY: a prior-season
term would need 2023 pbp for the 2024 fold and would treat the two folds
differently. 2026 is not read either — it is the reserved confirmation fold.

EVERYTHING BELOW WAS FIXED BEFORE THE FOLD WAS READ (P384, committed first).

FEATURE   proe_hat(team, week w) = (S - m*N) / (N + KAPPA) over that team's own
          REG games in weeks < w, where S = sum of nflverse `pass_oe` (as a
          fraction), N = plays, m = the league's PROE to date. KAPPA = 120 plays
          minimises next-game squared error on 2021-22 (no props exist there;
          MSE x1e4: 62.9 at 0, 59.7 at 120, 77.8 at infinity).
ARM       props x (1 + k * proe_hat / 0.606), WR and TE only. 0.606 is the
          2021-22 dropback rate, so k = 1 is the full mechanistic effect: a team
          that drops back 5% more often gives its receivers 5% more of the ball.
          Grid k in {0.25, 0.5, 1.0}; the multiplicity is paid by a max-statistic
          null, not ignored.
DECISION  the frozen pairwise start/sit metric (start_sit_metric.py) at WR + TE,
          on the harness's own shared population (props ∩ own_v6:v1 ∩ actuals),
          weeks 2-17 of 2024 and 2025. Statistic = accuracy(arm) - accuracy(props)
          on IDENTICAL pairs, pooled.
NULL      the 32 teams' whole-season PROE paths re-dealt among the 32 teams, per
          season. Season-long, so a team's week-to-week autocorrelation survives.
VERDICT   TRUE iff ALL of: max-stat p < 0.05 · the best k's week-clustered 95% CI
          excludes zero · that k is positive in BOTH folds.
          FALSE iff it does not fire AND the 95% CI's upper end is below MATERIAL
          (+0.005) at every k: a gain worth having is excluded. +0.005 is about a
          tenth of the props arm's own edge over the champion at WR/TE (+0.030 to
          +0.056 in registers 463/471).
          UNRESOLVED otherwise.
POWER     printed, not hidden: on synthetic outcomes the TRUE rule catches g = 1
          (books price NONE of PROE) in only about a third of draws, so a FALSE
          here means "no gain that matters", NEVER "the books price all of it".
          `unpriced_fraction` is the reading that speaks to pricing.
⚠️ NOT FULLY BLIND, and said so: the first --synthetic dry run replaced the pair
          outcomes but not the league's own points, so the LINEUP panel was seen
          once before P384 was filed (k=1: +0.081 pts/owner-week, CI -0.255 to
          +0.398, on a props-only fallback). It is a secondary reading, decides
          nothing, and the leak is closed. No pair, slope or oracle number was seen.

CONTROLS (they gate the exit code)
  C1 k = 0 is exactly zero, and the fast metric here equals pairwise_accuracy
  C2 the props arm reproduces the committed WR/TE accuracy of registers 463/471
  C3 JOIN: pbp dropbacks track the stat store's own team pass attempts by
     team-week (r > 0.85) and re-dealt team labels do not (|r| < 0.15)
  C4 FEATURE: proe_hat predicts the NEXT game's PROE in each fold (r > 0.2)
  C5 KNOWN-POSITIVE: with an effect of g = 8 injected into the outcomes, the full
     verdict rule fires in >= 95% of draws
  C6 KNOWN-NEGATIVE: fresh independent re-deals of the teams are called TRUE by
     the full rule in <= 8% of draws, and sit at the null's centre
Reported, not gating: the ORACLE (that game's own actual PROE, hindsight) — what
perfect foresight of play-calling would be worth here.

Run:  python3 draft/backtest/proe_props_lab.py --build-features   (network, once)
      python3 draft/backtest/proe_props_lab.py --synthetic 0      (no outcomes read)
      python3 draft/backtest/proe_props_lab.py                    -> proe_props_lab.json
"""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
import tempfile
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BT = ROOT / "draft" / "backtest"
for _p in (BT, ROOT / "draft", ROOT / "draft" / "tools"):
    sys.path.insert(0, str(_p))

from blind_folds import refuse_if_blind                      # noqa: E402
from start_sit_metric import DECISION_FLOOR, pairwise_accuracy  # noqa: E402

FEATURES = BT / "team_week_proe.json"
OUT = BT / "proe_props_lab.json"
FEATURE_SEASONS = (2021, 2022, 2024, 2025)
FOLDS = (2024, 2025)
WEEKS = tuple(range(2, 18))
POS = ("WR", "TE")
KAPPA = 120.0
PASS_RATE = 0.606
GRID = (0.25, 0.5, 1.0)
SEED = 20261230
N_PERM, N_BOOT, N_SIM = 2000, 2000, 300
N_PERM_LINEUP = 300
INJECT = (0.5, 1.0, 2.0, 3.0, 4.0, 8.0)
ALPHA = 0.05
MATERIAL = 0.005
WORKERS = 4
PBP = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{y}.parquet"


# ── feature store ─────────────────────────────────────────────────────────────

def build_features() -> int:
    import pandas as pd
    from fetch_component_stats import _download
    seasons = {}
    for y in FEATURE_SEASONS:
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "pbp.parquet"
            if not _download(PBP.format(y=y), dest):
                print(f"⛔ {y} play-by-play did not download; nothing written", file=sys.stderr)
                return 1
            d = pd.read_parquet(dest, engine="fastparquet", columns=[
                "week", "season_type", "posteam", "play_type", "qb_kneel", "qb_spike", "pass_oe", "pass"])
        d = d[(d.season_type == "REG") & d.play_type.isin(["pass", "run"]) & (d.qb_kneel != 1)
              & (d.qb_spike != 1) & d.pass_oe.notna()]
        teams: dict = {}
        for (t, w), g in d.groupby(["posteam", "week"]):
            teams.setdefault(str(t), {})[str(int(w))] = [round(float(g.pass_oe.sum()) / 100, 5),
                                                         int(len(g)), int(g["pass"].sum())]
        if len(teams) != 32:
            print(f"⛔ {y}: {len(teams)} teams, expected 32; nothing written", file=sys.stderr)
            return 1
        seasons[str(y)] = teams
    FEATURES.write_text(json.dumps({
        "_territory": "TERRITORY: A — produced by draft/backtest/proe_props_lab.py --build-features",
        "_what": "nflverse pass rate over expectation per team-week, regular season: "
                 "[sum of pass_oe as a fraction, plays, dropbacks]. Pass/run plays only, no kneels, spikes or penalties-only rows.",
        "_2023_absent_by_design": "(props_weekly, 2023) is P347's blind fold; this store carries no 2023 row so no reader can route around it.",
        "source": PBP, "seasons": seasons}, separators=(",", ":")) + "\n")
    print("wrote", FEATURES.relative_to(ROOT), {y: sum(len(v) for v in t.values()) for y, t in seasons.items()})
    return 0


def proe_tables(season: int):
    """(teams, hat[week, team], own[week, team], dropbacks[week, team]).
    hat is strictly prior to the week; own is that week's own game (oracle only)."""
    store = json.loads(FEATURES.read_text())["seasons"][str(season)]
    teams = sorted(store)
    S, N, DB = (np.zeros((19, 32)) for _ in range(3))
    for j, t in enumerate(teams):
        for w, (s, n, db) in store[t].items():
            S[int(w), j], N[int(w), j], DB[int(w), j] = s, n, db
    hat, own = np.zeros((19, 32)), np.zeros((19, 32))
    for w in range(1, 19):
        s, n = S[:w].sum(0), N[:w].sum(0)
        if n.sum():
            hat[w] = (s - s.sum() / n.sum() * n) / (n + KAPPA)
        league = S[w].sum() / N[w].sum()
        own[w] = np.where(N[w] > 0, S[w] / np.maximum(N[w], 1) - league, 0.0)
    return teams, hat, own, DB


# ── the folds, once, as flat arrays ───────────────────────────────────────────

class Folds:
    """Player-weeks and within-(season, week, position) pairs as numpy arrays."""

    def __init__(self, synthetic: float | None = None):
        import game_env_lab as G
        rng = np.random.default_rng(SEED + 99)
        self.rows, self.frozen, self.lineup, self.base_check = [], [], [], {}
        P, C, A, T, Y, W, Q = [], [], [], [], [], [], []
        I, J, CELL, PQ = [], [], [], []
        self.hat, self.own, self.teams, joins = {}, {}, {}, []
        for yi, season in enumerate(FOLDS):
            refuse_if_blind("props_weekly", season)
            H = G.harness(season)
            D = H.load()
            byes = H.byes_by_week(D["vegas"])
            teams, hat, own, DB = proe_tables(season)
            self.teams[yi], self.hat[yi], self.own[yi] = teams, hat, own
            tix = {t: j for j, t in enumerate(teams)}
            slots = H.slot_counts(D["hist"]["roster_positions"])
            check_rows = []
            for w in H.WEEKS:
                tp = H.team_pos_for_week(D["comp"], w)
                implied = {H.VEGAS_TO_STATS.get(k, k): v
                           for k, v in H.implied_from_vegas_store(D["vegas"], season, w).items()}
                byes_w = {H.VEGAS_TO_STATS.get(t, t) for t in byes[w]}
                arms = H.season_prior_arms(D["priors"], tp, implied, byes_w, w,
                                           H.realized_lists(D["act"], w) if w >= 2 else None)
                props, _ = H.props_arm(D["props"].get(w, {}), D["names"], tp, D["scoring"])
                act_real = D["act"][w]
                pop = H.shared_population({"v1": arms["own_v6:v1"], "props": props}, act_real, tp)
                if synthetic is None:
                    act = act_real
                    check_rows.append({p: {"pos": tp[p][1], "actual": act[p], "proj": {"props": props[p]}} for p in pop})
                else:                       # outcomes replaced; the fold is NOT read
                    act = {p: props.get(p, 0.0) * (1 + synthetic * hat[w, tix[tp[p][0]]] / PASS_RATE)
                           + float(rng.normal(0, 6)) for p in tp if tp[p][0] in tix}
                for t, j in tix.items():
                    att = sum(float(r.get("pass_att") or 0) for r in D["comp"][w].values() if r.get("team") == t)
                    if DB[w, j]:
                        joins.append((season, w, j, DB[w, j], att))
                if w not in WEEKS:
                    continue
                champ = arms["blend:v1_pull3"]
                idx: dict[str, list] = {q: [] for q in POS}
                frozen = {}
                for p in pop:
                    team, q = tp[p]
                    if q not in POS or team not in tix:
                        continue
                    idx[q].append(len(P))
                    P.append(props[p]); A.append(act[p]); T.append(tix[team]); Y.append(yi); W.append(w)
                    Q.append(POS.index(q)); C.append(champ.get(p, np.nan))
                    frozen[p] = {"pos": q, "actual": act[p], "i": len(P) - 1}
                self.frozen.append(frozen)
                cell = yi * len(WEEKS) + WEEKS.index(w)
                for q in POS:
                    for a, b in combinations(idx[q], 2):
                        I.append(a); J.append(b); CELL.append(cell); PQ.append(POS.index(q))
                site = H.realized_arms(D["act"], D["priors"], tp, w)["site_ours"] if synthetic is None else dict(props)
                for row in D["hist"]["weeks"].get(str(w), []):
                    if synthetic is not None:           # the league's real points are outcomes too
                        row = dict(row, players_points={str(p): act.get(str(p), 0.0) for p in row.get("players") or []})
                    self.lineup.append((yi, w, row, dict(site), props, tp, tix, slots, act, H))
            if synthetic is None:
                got = pairwise_accuracy(check_rows, ["props"])["sources"]["props"]
                ref = json.loads((BT / f"weekly_arms_{season}_backtest.json").read_text())[
                    "start_sit"]["props_shared"]["sources"]["props"]
                self.base_check[season] = {q: [got[q]["accuracy"], ref[q]["accuracy"]] for q in POS}
        f = lambda x, t=float: np.asarray(x, dtype=t)       # noqa: E731
        self.P, self.C, self.A = f(P), f(C), f(A)
        self.T, self.Y, self.W, self.Q = f(T, int), f(Y, int), f(W, int), f(Q, int)
        self.I, self.J, self.CELL, self.PQ = f(I, int), f(J, int), f(CELL, int), f(PQ, int)
        self.H = np.stack([self.hat[0], self.hat[1]])
        self.O = np.stack([self.own[0], self.own[1]])
        self.joins = np.asarray(joins, dtype=float)
        self.base_sign = np.sign(self.P[self.I] - self.P[self.J])
        self.n_cells = len(FOLDS) * len(WEEKS)

    def z(self, table, perm=None):
        """tilt per player-week; `perm` re-deals whole team paths within season."""
        t = self.T if perm is None else perm[self.Y, self.T]
        return table[self.Y, self.W, t] / PASS_RATE

    def deltas(self, z, actual=None, ks=GRID):
        """(per-cell score gain [len(ks), 2 positions, cells], per-cell pair counts)."""
        A = self.A if actual is None else actual
        da = A[self.I] - A[self.J]
        ok = np.abs(da) >= DECISION_FLOOR
        sa = np.sign(da)
        key = self.PQ * self.n_cells + self.CELL
        n = np.bincount(key[ok], minlength=2 * self.n_cells).reshape(2, -1).astype(float)
        gain = np.empty((len(ks), 2, self.n_cells))
        base = 0.5 * (1 + self.base_sign * sa)
        for m, k in enumerate(ks):
            v = self.P * (1 + k * z)
            s = 0.5 * (1 + np.sign(v[self.I] - v[self.J]) * sa)
            gain[m] = np.bincount(key[ok], weights=(s - base)[ok], minlength=2 * self.n_cells).reshape(2, -1)
        return gain, n


def pooled(gain, n):
    return gain.sum(axis=(1, 2)) / n.sum()


# ── the verdict rule, as code, before the fold is read ────────────────────────

class Rule:
    """TRUE iff max-stat p < ALPHA, the best k's week-clustered CI excludes 0, and
    the best k is positive in both folds."""

    def __init__(self, null_max, rng):
        self.null_max = np.sort(null_max)
        half = len(WEEKS)
        wts = [rng.multinomial(half, np.full(half, 1 / half), size=N_BOOT) for _ in FOLDS]
        self.boot = np.concatenate(wts, axis=1).astype(float)          # [N_BOOT, cells], stratified by season

    def ci(self, g_cell, n_cell):
        r = (self.boot @ g_cell) / (self.boot @ n_cell)
        return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))

    def __call__(self, gain, n):
        stat = pooled(gain, n)
        b = int(np.argmax(stat))
        p = float((1 + np.sum(self.null_max >= stat[b])) / (1 + len(self.null_max)))
        g_cell, n_cell = gain[b].sum(0), n.sum(0)
        half = len(WEEKS)
        folds = [float(g_cell[:half].sum() / n_cell[:half].sum()), float(g_cell[half:].sum() / n_cell[half:].sum())]
        lo, hi = self.ci(g_cell, n_cell)
        return {"k": GRID[b], "delta_accuracy": float(stat[b]), "ci95": [lo, hi], "p_max_stat": p, "folds": folds,
                "fires": bool(p < ALPHA and lo > 0 and min(folds) > 0)}


def redeal(rng):
    return np.stack([rng.permutation(32) for _ in FOLDS])


def slope(F, value, z, resid_of=None):
    """Unpriced fraction of PROE: OLS of (actual - value) on value*z inside
    season x week x position cells, SE clustered by team-season."""
    use = ~np.isnan(value)
    y, x = (F.A - value)[use], (value * z)[use]
    cell = (F.Y * 1000 + F.W * 10 + F.Q)[use]
    _, c = np.unique(cell, return_inverse=True)
    cnt = np.bincount(c)
    y = y - (np.bincount(c, y) / cnt)[c]
    x = x - (np.bincount(c, x) / cnt)[c]
    sxx = float(x @ x)
    b = float(x @ y) / sxx
    g = (F.Y * 32 + F.T)[use]
    m = np.bincount(g, x * (y - b * x), minlength=64)
    se = float(np.sqrt((m @ m) * 64 / 63) / sxx)
    return {"slope": round(b, 3), "se_team_season": round(se, 3),
            "ci95": [round(b - 1.96 * se, 3), round(b + 1.96 * se, 3)], "n": int(use.sum())}


def flips(F, z, k):
    v = F.P * (1 + k * z)
    s = np.sign(v[F.I] - v[F.J])
    fl = (s * F.base_sign) < 0
    da = F.A[F.I] - F.A[F.J]
    pts = (s * da)[fl]                                     # arm's pick minus the props' pick
    dec = np.abs(da[fl]) >= DECISION_FLOOR
    return {"pairs_flipped": int(fl.sum()), "of_pairs": int(len(fl)),
            "win_rate_when_flipped": round(float((pts[dec] > 0).mean()), 4) if dec.any() else None,
            "points_per_flip": round(float(pts.mean()), 3) if fl.any() else None}


def lineups(F, z_table, perm, k):
    """Best legal lineup per owner-week by props (unpriced men filled from the
    site's own number, as registers 463/471 do) with and without the tilt.
    Returns [cells, owner] point differences plus the props and hindsight level."""
    diff, lvl, hind = [], [], []
    for yi, w, row, site, props, tp, tix, slots, act, H in F.lineup:
        pts = {str(a): float(b) for a, b in (row.get("players_points") or {}).items()}
        ros = [str(p) for p in row.get("players") or []]
        base = dict(site); base.update(props)
        arm = dict(base)
        for p in ros:
            if p in props and p in tp and tp[p][1] in POS and tp[p][0] in tix:
                t = tix[tp[p][0]]
                t = t if perm is None else perm[yi][t]
                arm[p] = props[p] * (1 + k * z_table[yi][w, t] / PASS_RATE)
        a = sum(pts.get(p, 0.0) for p in H.best_lineup(ros, base, tp, slots, []))
        b = sum(pts.get(p, 0.0) for p in H.best_lineup(ros, arm, tp, slots, []))
        diff.append((yi * len(WEEKS) + WEEKS.index(w), b - a)); lvl.append(a)
        if perm is None:
            hind.append(sum(pts.get(p, 0.0) for p in H.best_lineup(ros, {p: pts.get(p, 0.0) for p in ros}, tp, slots, [])))
    return np.asarray(diff), np.asarray(lvl), np.asarray(hind)


# ── the simulations, split across processes. Every chunk carries its own seed,
#    so the answer does not depend on how many workers ran it. ─────────────────

_CTX: dict = {}


def _task(job):
    kind, chunk, size, arg = job
    F, rule = _CTX["F"], _CTX.get("rule")
    rng = np.random.default_rng([SEED, {"null": 1, "onull": 2, "inject": 3, "neg": 4, "line": 5}[kind],
                                 chunk, int(100 * (arg or 0))])
    out = []
    for _ in range(size):
        deal = redeal(rng)
        if kind == "null":
            out.append(pooled(*F.deltas(F.z(F.H, deal))))
        elif kind == "onull":
            out.append(pooled(*F.deltas(F.z(F.O, deal))))
        elif kind == "inject":
            zp = F.z(F.H, deal)
            gain, n = F.deltas(zp, F.A + arg * F.P * zp)
            out.append((rule(gain, n)["fires"], *pooled(gain, n)))
        elif kind == "neg":
            v = rule(*F.deltas(F.z(F.H, deal)))
            out.append((v["fires"], 1 - v["p_max_stat"]))
        else:
            out.append(lineups(F, F.hat, deal, arg)[0][:, 1].mean())
    return (kind, arg), np.asarray(out, dtype=float)


def simulate(plan):
    """{(kind, arg): stacked draws} for plan = [(kind, arg, total draws)]."""
    jobs = [(k, c, min(50, total - 50 * c), a) for k, a, total in plan for c in range((total + 49) // 50)]
    got: dict = {}
    with mp.get_context("fork").Pool(WORKERS) as pool:
        for key, arr in pool.imap(_task, jobs):
            got.setdefault(key, []).append(arr)
    return {k: np.concatenate(v) for k, v in got.items()}


def main() -> int:
    if "--build-features" in sys.argv:
        return build_features()
    synthetic = float(sys.argv[sys.argv.index("--synthetic") + 1]) if "--synthetic" in sys.argv else None
    F = _CTX["F"] = Folds(synthetic)

    # ── null and rule ────────────────────────────────────────────────────────
    null = simulate([("null", None, N_PERM)])[("null", None)]
    rule = _CTX["rule"] = Rule(null.max(1), np.random.default_rng([SEED, 0]))
    z = F.z(F.H)
    gain, n = F.deltas(z)
    verdict = rule(gain, n)

    # ── power: inject g into the outcomes along re-dealt (information-free) paths ──
    sims = simulate([("inject", g, N_SIM) for g in INJECT] + [("neg", None, N_SIM), ("onull", None, 500)]
                    + [("line", k, N_PERM_LINEUP) for k in GRID])
    power = {str(g): {"rule_fires": round(float(sims[("inject", g)][:, 0].mean()), 3),
                      "mean_gain_at_k1": round(float(sims[("inject", g)][:, 1 + GRID.index(1.0)].mean()), 5)} for g in INJECT}
    fired, pct = float(sims[("neg", None)][:, 0].mean()), float(sims[("neg", None)][:, 1].mean())

    # ── controls ─────────────────────────────────────────────────────────────
    zero, _ = F.deltas(z, ks=(0.0,))
    fast_rows = []
    v1 = F.P * (1 + z)
    for fr in F.frozen:
        fast_rows.append({p: {"pos": r["pos"], "actual": r["actual"],
                              "proj": {"props": F.P[r["i"]], "tilt": v1[r["i"]]}} for p, r in fr.items()})
    ref = pairwise_accuracy(fast_rows, ["props", "tilt"])["sources"]
    mine = gain[GRID.index(1.0)].sum(1) / n.sum(1)
    c1 = max(abs(mine[i] - (ref["tilt"][q]["accuracy"] - ref["props"][q]["accuracy"])) for i, q in enumerate(POS))
    jn = F.joins
    r_join = float(np.corrcoef(jn[:, 3], jn[:, 4])[0, 1])
    deal = redeal(np.random.default_rng([SEED, 9]))
    look = {(a, b, c): att for a, b, c, _, att in jn}
    pr = [(db, look.get((s, w, deal[FOLDS.index(int(s))][int(t)]))) for s, w, t, db, _ in jn]
    pr = np.array([x for x in pr if x[1] is not None], dtype=float)
    r_fake = float(np.corrcoef(pr[:, 0], pr[:, 1])[0, 1])
    feat = []
    for yi in range(len(FOLDS)):
        h, o = F.hat[yi][2:18], F.own[yi][2:18]
        on = o != 0
        feat.append(round(float(np.corrcoef(h[on], o[on])[0, 1]), 3))
    controls = [
        {"id": "C1", "what": "k=0 moves nothing, and the fast metric equals the frozen pairwise_accuracy",
         "ok": bool(np.all(zero == 0) and c1 <= 1.01e-4), "max_abs_gap": round(float(c1), 6)},
        {"id": "C2", "what": "props WR/TE accuracy reproduces the committed artifacts of registers 463/471 (within 0.002)",
         "ok": synthetic is not None or all(abs(a - b) <= 0.002 for f in F.base_check.values() for a, b in f.values()),
         "got_vs_committed": F.base_check},
        {"id": "C3", "what": "pbp dropbacks track the stat store's team pass attempts; re-dealt labels do not",
         "ok": r_join > 0.85 and abs(r_fake) < 0.15, "r": round(r_join, 3), "r_redealt": round(r_fake, 3)},
        {"id": "C4", "what": "proe_hat predicts the next game's PROE in each fold", "ok": min(feat) > 0.2, "r_by_fold": feat},
        {"id": "C5", "what": "known-positive: injected g=8 is called TRUE in >= 95% of draws",
         "ok": power["8.0"]["rule_fires"] >= 0.95, "rate": power["8.0"]["rule_fires"]},
        {"id": "C6", "what": "known-negative: fresh re-deals are called TRUE in <= 8% of draws and centre on the null",
         "ok": fired <= 0.08 and abs(pct - 0.5) <= 0.06, "rate": round(fired, 3), "mean_percentile": round(pct, 3)},
    ]

    # ── secondary readings ───────────────────────────────────────────────────
    half = len(WEEKS)
    by_k = {}
    for m, k in enumerate(GRID):
        lo, hi = rule.ci(gain[m].sum(0), n.sum(0))
        by_k[str(k)] = {"delta_accuracy": round(float(pooled(gain, n)[m]), 5), "ci95": [round(lo, 5), round(hi, 5)],
                        "p_shuffle_one_sided": round(float((1 + np.sum(null[:, m] >= pooled(gain, n)[m])) / (1 + N_PERM)), 4),
                        "null_sd": round(float(null[:, m].std()), 5),
                        "by_position": {q: round(float(gain[m, i].sum() / n[i].sum()), 5) for i, q in enumerate(POS)},
                        "by_fold": {str(y): round(float(gain[m][:, j * half:(j + 1) * half].sum() / n[:, j * half:(j + 1) * half].sum()), 5)
                                    for j, y in enumerate(FOLDS)},
                        "reversed_sign": round(float(pooled(*F.deltas(-z, ks=(k,)))[0]), 5),
                        **flips(F, z, k)}
    zo = F.z(F.O)
    go, no = F.deltas(zo)
    onull = sims[("onull", None)]
    oracle = {"_what": "HINDSIGHT: tilt by that game's own actual PROE — a ceiling, never available before kickoff",
              "by_k": {str(k): {"delta_accuracy": round(float(pooled(go, no)[m]), 5),
                                "ci95": [round(x, 5) for x in rule.ci(go[m].sum(0), no.sum(0))],
                                "p_shuffle_one_sided": round(float((1 + np.sum(onull[:, m] >= pooled(go, no)[m])) / 501), 4)}
                       for m, k in enumerate(GRID)},
              "slope": slope(F, F.P, zo)}
    line = {}
    for k in GRID:
        d, lvl, hind = lineups(F, F.hat, None, k)
        cell = np.bincount(d[:, 0].astype(int), d[:, 1], minlength=F.n_cells)
        cnt = np.bincount(d[:, 0].astype(int), minlength=F.n_cells).astype(float)
        lo, hi = rule.ci(cell, cnt)
        nl = sims[("line", k)]
        line[str(k)] = {"points_per_owner_week": round(float(d[:, 1].mean()), 3), "ci95": [round(lo, 3), round(hi, 3)],
                        "lineups_changed": int((np.abs(d[:, 1]) > 1e-9).sum()), "owner_weeks": len(d),
                        "null_mean": round(float(nl.mean()), 3), "null_sd": round(float(nl.std()), 3),
                        "p_shuffle_one_sided": round(float((1 + np.sum(nl >= d[:, 1].mean())) / (1 + len(nl))), 4)}
    line["_level"] = {"props_lineup": round(float(lvl.mean()), 2), "hindsight": round(float(hind.mean()), 2),
                      "left_on_bench": round(float((hind - lvl).mean()), 2)}

    excluded = all(v["ci95"][1] < MATERIAL for v in by_k.values())
    call = "TRUE" if verdict["fires"] else ("FALSE" if excluded else "UNRESOLVED")
    doc = {"_territory": "TERRITORY: A — produced by draft/backtest/proe_props_lab.py",
           "claim": "K1 / P384: team pass rate over expectation improves weekly WR/TE start/sit over the props arm",
           "graded": [] if synthetic is not None else ["P384"],
           "synthetic": synthetic, "folds": list(FOLDS), "weeks": list(WEEKS),
           "not_read": {"2023": "P347's blind fold — neither its props nor its play-by-play", "2026": "reserved as the confirmation fold"},
           "params": {"kappa_plays": KAPPA, "pass_rate": PASS_RATE, "grid": list(GRID), "seed": SEED,
                      "material": MATERIAL, "n_perm": N_PERM, "n_boot": N_BOOT, "n_sim": N_SIM},
           "controls": controls, "verdict": call, "rule": verdict,
           "power_of_the_full_rule_by_injected_g": power,
           "population": {"player_weeks": {q: int((F.Q == i).sum()) for i, q in enumerate(POS)},
                          "decided_pairs": {q: int(n[i].sum()) for i, q in enumerate(POS)},
                          "tilt_at_k1": {"sd": round(float(z.std()), 4),
                                         "abs_quantiles_50_90_99": [round(float(x), 4) for x in np.quantile(np.abs(z), [.5, .9, .99])],
                                         "points_moved_median_max": [round(float(np.median(np.abs(F.P * z))), 3), round(float(np.abs(F.P * z).max()), 2)]}},
           "by_k": by_k,
           "unpriced_fraction": {"_read_as": "0 = the line already carries all of PROE, 1 = it carries none",
                                 "props": slope(F, F.P, z), "champion_blend_v1_pull3": slope(F, F.C, z),
                                 "props_by_position": {q: _slope_pos(F, z, i) for i, q in enumerate(POS)},
                                 "position_cut_check_ADDED_AFTER_THE_READ": {q: _slope_pos_check(F, z, i) for i, q in enumerate(POS)},
                                 "props_shuffle_p_two_sided": _slope_p(F, z)},
           "oracle": oracle, "lineups_all_ten_owners": line}
    if synthetic is None:
        OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print(json.dumps(doc, indent=1))
    bad = [c["id"] for c in controls if not c["ok"]]
    print(("⛔ CONTROLS FAILED: " + ", ".join(bad) + " — this is a bug report, not a finding") if bad else f"controls green · VERDICT {call}")
    return 1 if bad else 0


def _slope_pos(F, z, i):
    v = np.where(F.Q == i, F.P, np.nan)
    return slope(F, v, z)


def _slope_pos_check(F, z, i):
    """ADDED AFTER THE READ, because one position's slope excluded zero on its
    cluster SE: the same slope against re-dealt teams, and per season."""
    rng = np.random.default_rng([SEED, 8, i])
    real = _slope_pos(F, z, i)["slope"]
    sh = np.array([_slope_pos(F, F.z(F.H, redeal(rng)), i)["slope"] for _ in range(1000)])
    per = {str(y): slope(F, np.where((F.Q == i) & (F.Y == j), F.P, np.nan), z) for j, y in enumerate(FOLDS)}
    return {"p_shuffle_two_sided": round(float((1 + np.sum(np.abs(sh - sh.mean()) >= abs(real - sh.mean()))) / 1001), 4),
            "null_sd": round(float(sh.std()), 3), "by_fold": {y: [v["slope"], v["ci95"]] for y, v in per.items()}}


def _slope_p(F, z):
    rng = np.random.default_rng([SEED, 7])
    real = slope(F, F.P, z)["slope"]
    sh = np.array([slope(F, F.P, F.z(F.H, redeal(rng)))["slope"] for _ in range(500)])
    return {"p": round(float((1 + np.sum(np.abs(sh - sh.mean()) >= abs(real - sh.mean()))) / 501), 4),
            "null_mean": round(float(sh.mean()), 3), "null_sd": round(float(sh.std()), 3)}


if __name__ == "__main__":
    raise SystemExit(main())
