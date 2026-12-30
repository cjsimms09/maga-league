# TERRITORY: A
# TERRITORY-GRANT: C register 80 norm_name nickname NICKNAMES adp rule 11 unmatched Joshua Palmer Chig Okonkwo Chigoziem Marquise Hollywood Brown sys path root import ADP get sub strip written by TERRITORY multisource_projections 2026-08-19
"""SCORE THE ffanalytics ROWS UNDER *OUR* RULES, JOIN THEM TO THE BOARD, AND
CHECK THEM BEFORE ANY OF IT REACHES A NUMBER CORY DRAFTS ON.

Cory, 2026-08-19: *"get this data, make sure it's right, switch to mean
projections, fix ceiling and floors"*.

── WHY THE SITE'S OWN POINTS ARE IGNORED ─────────────────────────────────────
Every row carries `site_pts`, and using it would be the easy path and the wrong
one. A provider's points encode THAT PROVIDER'S league rules — half-PPR vs PPR,
4pt vs 6pt passing TDs, their own kicker table. `build_bundle.py` states the
standing rule outright: *"always our engine, never a provider's"*. So every row
is re-priced from its RAW STAT LINE through `scoring.py` and this league's own
44-key table. That is the only thing that makes CBS, ESPN, FFToday and Sleeper
comparable to each other at all.

── THE JOIN, AND THE TRAP IN IT ──────────────────────────────────────────────
The rows carry an `id` column of 4-5 digit integers that LOOKS like a Sleeper
id. It is not: exactly 14 of 531 distinct ids collide with a board sleeper_id,
which is coincidence. The join is by normalised name + position, with team as a
disambiguator. Every unmatched row is COUNTED (`unmatched_total`) and the first
25 are NAMED (`unmatched`) rather than dropped silently — register 46 is exactly
the defect where a correct drop was invisible because nothing reported it.

⚠️ THAT SENTENCE USED TO SAY EVERY ROW WAS "COUNTED AND NAMED" AND IT WAS FALSE:
the list was capped at 25 with no count beside it, so its length was the only
number available and "25 unmatched" could not be told from "at least 25". It hid
that CBS had more. Fixed 2026-08-19 (register 84) the day register 80 showed
what an under-reporting diagnostic costs.

── WHAT THIS DOES NOT DO ─────────────────────────────────────────────────────
It does not write `proj_mean`, touch the board, or ship anything. It produces a
store plus a validation report, and the validation is the point: a source whose
scored output disagrees wildly with three others is a scraper defect wearing a
projection's clothes, and shipping a mean over it would launder that into
Cory's board.

Run: python3 draft/tools/multisource_projections.py
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT = HERE.parent
ROOT = DRAFT.parent
sys.path.insert(0, str(DRAFT))

import scoring as SC  # noqa: E402

RAW = DRAFT / "data" / "ffanalytics_raw_projections.csv"
BOARD = ROOT / "public" / "draft_data.json"
OUT = DRAFT / "data" / "multisource_projections.json"

# Sources whose row counts show a real projection set. FantasyPros and
# Walterfootball return EXACTLY TEN PER POSITION — a truncated leaderboard, not
# a projection set — and are excluded by name with the reason stated, not
# silently filtered by a row-count threshold that would also catch a real
# source having a thin year.
USABLE = {"CBS", "ESPN", "FFToday"}
EXCLUDED = {
    "FantasyPros": "exactly 10 rows per position — a top-10 leaderboard page, "
                   "not a projection set. We already hold 426 real FP players "
                   "on the board via a different path.",
    "Walterfootball": "exactly 10 per position and no DST at all — same "
                      "truncation.",
}

# ffanalytics stat column -> our scoring key. Anything not mapped is IGNORED
# rather than guessed: a wrong mapping is worse than a missing one, because it
# produces a plausible number instead of an obvious hole.
STAT_MAP = {
    "pass_yds": "pass_yd", "pass_tds": "pass_td", "pass_int": "pass_int",
    "rush_yds": "rush_yd", "rush_tds": "rush_td",
    "rec": "rec", "rec_yds": "rec_yd", "rec_tds": "rec_td",
    "fumbles_lost": "fum_lost",
    # KICKERS — DISTANCE-SPLIT, WHICH IS THE WHOLE POINT AND WHICH I MISSED ON
    # THE FIRST PASS. My first map had `"fg": None` with the comment "needs a
    # distance split we do not get", and kickers scored on extra points alone.
    # The rows carry the split: fg_0019 / fg_2029 / fg_3039 / fg_4049 / fg_50,
    # which lands EXACTLY on this league's fgm_* keys. nflverse never gave us
    # this — it is a real capability the component pipeline does not have.
    "fg_0019": "fgm_0_19", "fg_2029": "fgm_20_29", "fg_3039": "fgm_30_39",
    "fg_4049": "fgm_40_49", "fg_50": "fgm_50p", "xp": "xpm",
    # ⚠️ ESPN PUBLISHES A COMBINED 0-39 BUCKET, and omitting it undercounted
    # every ESPN kicker by roughly half his field goals (19 of 35 for Aubrey).
    # Mapping it to `fgm_30_39` is EXACT, not an approximation: this league pays
    # 3.0 for each of fgm_0_19, fgm_20_29 and fgm_30_39, so which sub-bucket a
    # 0-39 kick lands in cannot change the score. If those rates ever diverge,
    # this mapping becomes an approximation and must be revisited.
    "fg_0039": "fgm_30_39",
    # TEAM DEFENCES — the `dst_` prefix, also missed on the first pass, which is
    # why DEF joined ZERO players and 32-44 rows per source scored a flat 0.
    "dst_sacks": "sack", "dst_int": "int", "dst_fum_rec": "fum_rec",
    "dst_td": "def_td", "dst_safety": "safe",
}


def norm_name(s: str) -> str:
    s = (s or "").lower()
    s = re.sub(r"[.'`]", "", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    s = re.sub(r"[^a-z ]", " ", s).strip()
    # register 80's own "read the unmatched list" ask, followed: real starting
    # players were silently absent from the blend for a NAME reason, not a
    # data reason -- Josh Palmer (board: "Joshua Palmer"), Chig Okonkwo
    # (board: "Chigoziem Okonkwo"), Hollywood Brown (board: "Marquise Brown"),
    # each confirmed against the live board before concluding it was the
    # nickname table's job, not a genuine absence. `adp.NICKNAMES` already
    # solves exactly this for every other source that joins to the board
    # (rule 11 -- imported, not re-declared, so a future addition to that
    # table reaches this join too rather than drifting from it). Applied
    # AFTER normalisation since its keys are already lowercased/depunctuated,
    # and to every name on both sides (board index and source rows alike,
    # since both paths call this same function) -- a table entry can only
    # ever relabel a key, never break a pair that already matched.
    import sys as _sys
    from pathlib import Path as _Path
    _root = _Path(__file__).resolve().parent.parent
    if str(_root) not in _sys.path:
        _sys.path.insert(0, str(_root))
    import adp as _ADP
    return _ADP.NICKNAMES.get(s, s)


def num(v):
    try:
        f = float(v)
        return f
    except (TypeError, ValueError):
        return None


def league_scoring() -> dict:
    """The league's own table, taken from the committed weekly store's
    fingerprint rather than re-declared here — one source of truth."""
    p = DRAFT / "backtest" / "nflverse_weekly_points_2024.json"
    doc = json.loads(p.read_text())
    return doc["weeks"][0]["scoring"]


def _draft_date() -> str:
    """The league's draft day, from the same config the draft tooling reads."""
    try:
        cfg = json.loads((DRAFT / "config" / "league_config.json").read_text())
        return str((cfg.get("draft") or {}).get("start_date") or "")
    except Exception:                                   # noqa: BLE001
        return ""


def _today_arg(argv=None) -> str:
    """`--today=YYYY-MM-DD` on the command line, else the real clock (UTC)."""
    import datetime as _dt
    for a in (sys.argv[1:] if argv is None else argv):
        if a.startswith("--today="):
            return a.split("=", 1)[1]
    return _dt.datetime.utcnow().strftime("%Y-%m-%d")


# ── THE SCALE GATE (register: season_projections gap, 2026-12-30) ────────────
# A row count cannot tell a season total from a rest-of-season number: ESPN
# served 416 rows on 08-19 and 417 on 12-30, the second at about a ninth of the
# size. Measured per position against Sleeper (players Sleeper had at 100+):
# full-season captures (08-19, 08-31, 09-02) run 0.96-1.16; the 12-15 capture
# runs 0.21-0.27. The band sits between those two populations.
SCALE_BAND = (0.85, 1.25)
SCALE_MIN_N = 10
SCALE_MIN_REF = 100.0
SCALE_POSITIONS = ("QB", "RB", "WR", "TE")


def scale_problems(players: dict, reference: dict, sources) -> list:
    """Why each (source, position) is not on the primary's season scale; [] = fine.

    `players` is this tool's scored store, `reference` is player_id -> the
    primary's season points. Too few overlapping players to judge is a problem
    too (rule 3e: cannot-say does not pass).
    """
    out = []
    for src in sorted(sources):
        for pos in SCALE_POSITIONS:
            ratios = [p["by_source"][src] / reference[pid] for pid, p in players.items()
                      if p["position"] == pos and src in p["by_source"]
                      and (reference.get(pid) or 0) >= SCALE_MIN_REF]
            if len(ratios) < SCALE_MIN_N:
                out.append(f"{src} {pos}: only {len(ratios)} players overlap the primary "
                           f"(need {SCALE_MIN_N})")
                continue
            med = st.median(ratios)
            if not SCALE_BAND[0] <= med <= SCALE_BAND[1]:
                out.append(f"{src} {pos}: median {med:.2f}x the primary over {len(ratios)} "
                           f"players, outside {SCALE_BAND[0]}-{SCALE_BAND[1]}")
    return out


def zero_source_verdict(missing, today: str, draft_date: str) -> dict:
    """Refuse (pre-draft, or undated) or freeze (post-draft) on a USABLE source
    that contributed zero rows. Pure, so both arms are testable without a
    scrape: `frozen` is True only when the draft date is KNOWN and today is
    strictly after it — an unreadable config must not become a silent
    season-long freeze (rule 3e: cannot-say does not skip)."""
    frozen = bool(draft_date) and bool(today) and str(today) > str(draft_date)
    # The freeze ends with that draft's season. Without this a config still
    # carrying last year's date freezes the NEXT preseason, silently.
    if frozen and str(today) >= "%d-03-01" % (int(str(draft_date)[:4]) + 1):
        frozen = False
    if frozen:
        note = ("post-draft (draft %s, today %s): %s stopped serving season totals "
                "— measured 08-19 -> 08-20 on one ffanalytics commit — and the "
                "seasonal blend is frozen at its last full capture"
                % (draft_date, today, ", ".join(missing)))
    else:
        note = ("pre-draft or undated (draft %r, today %s): a source going dark "
                "before the draft is an alarm, not a freeze"
                % (draft_date or None, today))
    return {"frozen": frozen, "missing": list(missing), "today": today,
            "draft_date": draft_date, "note": note}


def main() -> int:
    if not RAW.exists():
        raise SystemExit(f"no {RAW} — dispatch ffanalytics-probe.yml first")
    scoring = league_scoring()
    rows = list(csv.DictReader(RAW.open()))
    board = json.loads(BOARD.read_text())
    by_name = defaultdict(list)
    by_team_def = defaultdict(list)
    # KEEPERS ARE NOT IN `players` AND THAT SILENTLY EXCLUDED CORY'S WHOLE
    # KEEPER SLATE (register 80, A 2026-08-19).
    #
    # `build.py` moves kept players OUT of `players` and into `kept_players`,
    # so a join over `board["players"]` alone can never match one. The result:
    # Derrick Henry, Ja'Marr Chase and Kenneth Walker — the only three keepers
    # on the board, all Cory's — were absent from the store, kept Sleeper-only
    # projections while the rest of the board was blended, and had their VORP
    # computed against a replacement level that HAD moved. The capture's own
    # `unmatched` diagnostic named "Derrick Henry (RB)" and "Kenneth Walker III
    # (RB)" the whole time and nobody read it.
    #
    # The join universe is now BOTH lists. Kept players are still excluded from
    # the draftable board by build.py; that is a separate and correct thing.
    for p in list(board["players"]) + list(board.get("kept_players") or []):
        if p.get("position"):
            by_name[(norm_name(p.get("name")), p["position"])].append(p)
        if p.get("position") == "DEF":
            # A board defence is named "Los Angeles Rams" and carries `team`;
            # the source rows carry only the abbreviation, so index BOTH.
            for k in filter(None, [norm_name(p.get("team")), norm_name(p.get("name"))]):
                by_team_def[k].append(p)

    scored = defaultdict(dict)          # (name,pos) -> {source: points}
    diag = {"rows": len(rows), "by_source": defaultdict(lambda: {
        "rows": 0, "scored": 0, "zero_points": 0, "joined": 0, "unmatched": []})}

    for r in rows:
        src = r.get("source")
        if src not in USABLE:
            continue
        d = diag["by_source"][src]
        d["rows"] += 1
        pos = (r.get("pos") or r.get("position_asked") or "").upper()
        if pos == "DST":
            pos = "DEF"
        # ⚠️ FFToday PUBLISHES NO FIELD-GOAL DISTANCE SPLIT — only a total `fg`
        # — and this league pays 3/3/3/3 by distance up to 49 and 5 beyond it.
        # Pricing a bare total would mean inventing a distance mix, so FFToday
        # KICKERS ARE EXCLUDED rather than approximated. Absent stays absent.
        # This is why FFToday's kicker median came out at 40 against CBS's 139:
        # its kickers were scoring on extra points alone, and a mean taken over
        # that would have quietly dragged every kicker down by a third.
        if pos == "K" and src == "FFToday":
            d["excluded_no_fg_split"] = d.get("excluded_no_fg_split", 0) + 1
            continue
        stats = {}
        for col, key in STAT_MAP.items():
            if key is None:
                continue
            v = num(r.get(col))
            if v is not None:
                stats[key] = v
        # DST POINTS-ALLOWED is a BUCKETED, NON-LINEAR payout and the rows give
        # a season average, so this is an APPROXIMATION and is labelled one:
        # bucket the per-game average, pay that bucket every game. It gets the
        # central value right and understates the variance a real week-by-week
        # distribution would show. Stated here rather than buried, because a
        # defence's whole fantasy value lives in this term.
        if pos == "DEF":
            ppg = num(r.get("dst_pts_allowed_g"))
            if ppg is None:
                tot = num(r.get("dst_pts_allowed"))
                ppg = (tot / 17.0) if tot else None
            if ppg is not None:
                key = ("pts_allow_0" if ppg < 0.5 else
                       "pts_allow_1_6" if ppg <= 6 else
                       "pts_allow_7_13" if ppg <= 13 else
                       "pts_allow_14_20" if ppg <= 20 else
                       "pts_allow_21_27" if ppg <= 27 else
                       "pts_allow_28_34" if ppg <= 34 else "pts_allow_35p")
                if key in scoring:
                    stats[key] = 17.0
        pts = SC.score_stat_line(stats, scoring)
        d["scored"] += 1
        if pts == 0:
            d["zero_points"] += 1
        # ⚠️ DEFENCES JOIN ON TEAM, NOT NAME. Every DST row's `player` field is
        # the literal string 'NA' — which is why the first pass joined ZERO
        # defences while happily reporting 32 rows per source as "captured".
        if pos == "DEF":
            key = (norm_name(r.get("team")), "DEF")
            cands = by_team_def.get(norm_name(r.get("team"))) or []
        else:
            key = (norm_name(r.get("player")), pos)
            cands = by_name.get(key) or []
        if not cands:
            # COUNT ALWAYS, NAME UP TO 25 (A, 2026-08-19, register 84).
            # The cap was here without a count beside it, so the LIST LENGTH
            # was the only number anyone could read — and "25 unmatched" was
            # indistinguishable from "at least 25". That is how this file's own
            # docstring came to claim every unmatched row is "COUNTED AND
            # NAMED" while silently dropping the 26th onward, and it is the
            # same shape as register 80: a diagnostic that under-reports is
            # worse than one that is absent, because its number gets believed.
            d["unmatched_total"] = d.get("unmatched_total", 0) + 1
            if len(d["unmatched"]) < 25:
                d["unmatched"].append(f"{r.get('player')} ({pos})")
            continue
        d["joined"] += 1
        scored[(cands[0]["player_id"], cands[0].get("name"), pos)][src] = pts

    # ---- the store -------------------------------------------------------
    players = {}
    for (pid, name, pos), per_src in scored.items():
        vals = [v for v in per_src.values() if v is not None]
        if not vals:
            continue
        players[str(pid)] = {
            "name": name, "position": pos,
            "by_source": {k: round(v, 2) for k, v in per_src.items()},
            "n_sources": len(vals),
            "mean": round(st.mean(vals), 2),
            "sd": round(st.pstdev(vals), 2) if len(vals) > 1 else None,
            "min": round(min(vals), 2), "max": round(max(vals), 2),
        }

    # ---- VALIDATION: is this data right? ---------------------------------
    # A source is only trustworthy if its SCORED output agrees with the others
    # in ORDER. Absolute level can differ legitimately (different games-played
    # assumptions); ordering cannot, and a scraper that grabbed the wrong column
    # shows up here as a rank correlation near zero.
    def spearman(pairs):
        if len(pairs) < 10:
            return None
        def ranks(v):
            order = sorted(range(len(v)), key=lambda i: v[i])
            out = [0.0] * len(v)
            for r, i in enumerate(order):
                out[i] = r + 1
            return out
        a, b = ranks([x for x, _ in pairs]), ranks([y for _, y in pairs])
        ma, mb = st.mean(a), st.mean(b)
        na = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        da = (sum((x - ma) ** 2 for x in a) ** 0.5) * (sum((y - mb) ** 2 for y in b) ** 0.5)
        return None if da == 0 else round(na / da, 4)

    srcs = sorted(USABLE)
    agree = {}
    for i, s1 in enumerate(srcs):
        for s2 in srcs[i + 1:]:
            pairs = [(p["by_source"][s1], p["by_source"][s2]) for p in players.values()
                     if s1 in p["by_source"] and s2 in p["by_source"]]
            agree[f"{s1} vs {s2}"] = {"n": len(pairs), "spearman": spearman(pairs)}
    # And against the board's incumbent Sleeper number — the champion.
    sleeper = {str(p["player_id"]): p.get("proj_mean")
               for p in list(board["players"]) + list(board.get("kept_players") or [])}
    for s in srcs:
        pairs = [(p["by_source"][s], sleeper[pid]) for pid, p in players.items()
                 if s in p["by_source"] and sleeper.get(pid) is not None]
        agree[f"{s} vs Sleeper"] = {"n": len(pairs), "spearman": spearman(pairs)}

    doc = {
        "_territory": "TERRITORY: A — written by draft/tools/multisource_projections.py",
        "_note": "Scored under THIS LEAGUE'S table from raw stat lines. The "
                 "providers' own site_pts is deliberately ignored — it encodes "
                 "their league's rules, not ours. Writes NO board field.",
        "sources_used": sorted(USABLE),
        "sources_excluded": EXCLUDED,
        "scoring_source": "draft/backtest/nflverse_weekly_points_2024.json fingerprint",
        "players": players,
        "coverage": {
            "players_with_at_least_one_source": len(players),
            "players_with_2plus": sum(1 for p in players.values() if p["n_sources"] >= 2),
            "players_with_all_3": sum(1 for p in players.values() if p["n_sources"] == 3),
            "by_position": {pos: sum(1 for p in players.values() if p["position"] == pos)
                            for pos in ("QB", "RB", "WR", "TE", "K", "DEF")},
        },
        "diagnostics": {k: dict(v) for k, v in diag["by_source"].items()},
        "agreement_spearman": agree,
    }
    # ── A DECLARED SOURCE THAT CONTRIBUTED NOTHING IS A REFUSAL, NOT A CRASH ──
    #
    # Register 442. This job has failed every night since 2026-08-27 with
    # `KeyError: 'CBS'` from the print loop below — an accident of a reporting
    # loop assuming every USABLE source appears in a defaultdict that is only
    # populated when a row arrives. THE CRASH WAS LOAD-BEARING BY ACCIDENT, and
    # that is the part worth keeping: `OUT.write_text` ran FIRST, so "fixing"
    # the KeyError alone would have started shipping an artifact whose
    # `sources_used` says ["CBS", "ESPN", "FFToday"] while carrying ONE.
    #
    # MEASURED on the 2026-08-31 capture: CBS 0 rows, ESPN 0 rows, FFToday 385
    # — plus FantasyPros 60 and Walterfootball 50, both EXCLUDED by name above
    # as truncated top-10 leaderboards. So the multi-source blend has quietly
    # become a single-source one upstream, and nobody saw it for five days
    # because the symptom was a Python traceback rather than a claim.
    #
    # The committed artifact is from 08-20 and carries CBS 442 / ESPN 416 /
    # FFToday 390. It is STALE and HONEST, which register 364 says is worth
    # more than a fresh one that silently changes what a citation means — so
    # the refusal below leaves it in place rather than overwriting it.
    missing = sorted(s for s in srcs if not diag["by_source"].get(s, {}).get("rows"))
    # ── POST-DRAFT THE SEASON'S BLEND IS FROZEN WHATEVER ARRIVES (A, 09-02,
    # register 480). CBS and ESPN season totals came BACK on 09-02 after
    # thirteen dark days, and a full fresh capture would have re-scored
    # `proj_mean` — the board's blend AND the live prior of the
    # `v1_blend_pull3` challenger (P359) — mid-stream, silently. A fresh
    # capture is archived by the probe and reported here; scoring it into
    # the season's blend after the draft is a Tier-2 change that takes
    # `--allow-post-draft` on a dispatch, never a nightly.
    if (not missing and "--allow-post-draft" not in sys.argv
            and zero_source_verdict([], today=_today_arg(), draft_date=_draft_date())["frozen"]):
        present = {s: v["rows"] for s, v in sorted(diag["by_source"].items())}
        print("MULTI-SOURCE PROJECTIONS — FROZEN FOR THE SEASON (exit clean)\n")
        print(f"  a FULL capture arrived: {present} — archived by the probe, NOT scored")
        print("  into the season's blend: post-draft the committed artifact is the")
        print("  preseason blend and the live prior of a preregistered challenger;")
        print("  re-scoring it is a Tier-2 change. Dispatch with --allow-post-draft")
        print("  to write it deliberately (register 480).")
        return 0
    if missing:
        present = {s: v["rows"] for s, v in sorted(diag["by_source"].items())}
        raw_by_source = {}
        for r in rows:
            raw_by_source[r.get("source")] = raw_by_source.get(r.get("source"), 0) + 1
        # ── POST-DRAFT THE SAME NULL IS A FREEZE, NOT A FAILURE (A, 09-02) ──
        #
        # Diagnosed from the probe logs rather than the CSV: CBS returned 442
        # season-total rows and ESPN 416 on 08-19 (run 7), and 0/0 on 08-20
        # (run 9) — SAME ffanalytics commit (1955daa) both days, no scraper
        # error, every day since identical. The sites stopped serving season
        # totals two days before our draft; the scraper did not break. The
        # blend's last honest input is therefore the 08-19 capture, and the
        # committed artifact built from it IS the season's preseason blend.
        #
        # Pre-draft a source going dark is an alarm — a pick is about to be
        # priced off a thinner blend than the artifact claims — and the exit 1
        # below stays. Post-draft no pick is priced off it until next August,
        # and a job that is red every night for a season is a job nobody
        # reads (register 440, same lesson). So after the league's draft date
        # this is reported as FROZEN and exits clean, still writing nothing.
        # `--today=YYYY-MM-DD` is injectable so both arms are provable today.
        verdict = zero_source_verdict(missing, today=_today_arg(), draft_date=_draft_date())
        if verdict["frozen"]:
            print("MULTI-SOURCE PROJECTIONS — FROZEN FOR THE SEASON (exit clean)\n")
            print(f"  declared USABLE sources with ZERO season-total rows: {', '.join(missing)}")
            print(f"  usable sources that did arrive: {present or '(none)'}")
            print(f"  every source in the raw capture:  {raw_by_source}")
            print(f"  {verdict['note']}")
            print("\n  NOT overwriting the committed artifact; it is the season's "
                  "preseason blend and stays honestly dated (register 364/442).")
            return 0
        print("MULTI-SOURCE PROJECTIONS — REFUSING TO WRITE\n", file=sys.stderr)
        print(f"  declared USABLE sources with ZERO rows: {', '.join(missing)}",
              file=sys.stderr)
        print(f"  usable sources that did arrive: {present or '(none)'}", file=sys.stderr)
        print(f"  every source in the raw capture:  {raw_by_source}", file=sys.stderr)
        raw_shown = RAW.relative_to(ROOT) if RAW.is_relative_to(ROOT) else RAW
        print(f"  raw file: {raw_shown}", file=sys.stderr)
        print("\n  NOT overwriting the committed artifact. It would still claim\n"
              f"  sources_used={sorted(USABLE)} while carrying "
              f"{len(present)} of {len(srcs)}, and a fresh artifact that\n"
              "  silently changes what a citation means is worse than a stale one\n"
              "  that is honestly dated (register 364).\n"
              "\n  This is an UPSTREAM capture problem, not a scoring one: fix\n"
              "  what fills the raw CSV, or rule the missing sources out of\n"
              "  USABLE by name with a reason, the way FantasyPros and\n"
              "  Walterfootball already are.", file=sys.stderr)
        return 1

    primary = {str(p["player_id"]): p.get("proj_mean")
               for p in list(board["players"]) + list(board.get("kept_players") or [])}
    wrong = scale_problems(players, primary, srcs)
    if wrong:
        print("MULTI-SOURCE PROJECTIONS — REFUSING TO WRITE (not on a season scale)\n",
              file=sys.stderr)
        for w in wrong:
            print(f"  {w}", file=sys.stderr)
        print("\n  The rows arrived but are not full-season totals comparable to the\n"
              "  primary (rest-of-season, weekly, or a lost stat column). The\n"
              "  committed artifact is left alone.", file=sys.stderr)
        return 1

    OUT.write_text(json.dumps(doc, indent=1))

    print("MULTI-SOURCE PROJECTIONS — scored under OUR table\n")
    for s in srcs:
        d = doc["diagnostics"][s]
        print(f"  {s:10} rows {d['rows']:4}  scored {d['scored']:4}  "
              f"joined {d['joined']:4}  zero-point rows {d['zero_points']:4}")
    c = doc["coverage"]
    print(f"\n  joined players: {c['players_with_at_least_one_source']}  "
          f"(2+ sources {c['players_with_2plus']}, all 3 {c['players_with_all_3']})")
    print(f"  by position: {c['by_position']}")
    print("\n  AGREEMENT (Spearman on scored points — order, not level):")
    for k, v in agree.items():
        print(f"    {k:24} n={v['n']:4}  rho={v['spearman']}")
    print(f"\n  wrote {OUT.relative_to(ROOT) if OUT.is_relative_to(ROOT) else OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
