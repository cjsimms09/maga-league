#!/usr/bin/env python3
"""Does this number make sense from a macro, common-sense point of view?

⛔ WHY (register 616). Cory, 2026-12-31: *"we also need agents constantly
checking our data and calculations, we cant afford mistakes. always need to ask
if we are applying or calculating data correctly, does it make sense from a
macro, common sense point of view."*

⚠️⚠️ THIS IS NOT A SCHEMA VALIDATOR AND MUST NOT BECOME ONE. Every defect it
looks for was found in THIS repo by a human glancing at output and thinking
*"that cannot be right"* — not by a type error. On 2026-12-31 alone, four:

  · a price table credited 2023 with 14/30 keepers in a season with ZERO
    keepers (two drafts crossed) -- an impossible count, arithmetic valid
  · the same table printed `0/0` for two seasons and that read as a result
  · a correlation scan proposed `waiver_position -> season_rank` at r = -0.94,
    which is this league's own settings (waiver order IS inverse standings)
  · and claimed n = 540 for it, when both sides are season constants repeated
    18x -- 40 owner-seasons wearing a 540 costume

None would trip a schema check. All four are the same question: **does the
number make sense against what we know about the league?** So the checks here
are MACRO: impossible ranges, zero denominators reported as findings, effects
smaller than their own stated band, counts that contradict the source of truth,
and artifacts older than the data they claim to describe.

⚠️ IT RAISES QUESTIONS, NOT VERDICTS. A hit is "a human should look at this",
never "this is wrong" -- `go_status` and the agent loop route it, nothing is
auto-corrected. Rule 3e applies to this tool itself: a clean sweep means
nothing until the controls show it can catch a planted defect.

RUN:  python3 draft/agents/sanity.py [--json] [--controls]
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCAN_DIRS = ("draft/data", "draft/backtest", "public")

#: keys whose value is a probability, share or percentile BY CONSTRUCTION.
#: A value outside [0,1] here is not a tuning question, it is impossible.
#: ⚠️⚠️ EXACT NAMES, NOT PATTERNS, AND IT TOOK TWO ROUNDS TO LEARN WHY.
#: Round 1 matched bare `pct`/`rate` and raised **4,687 questions on 936
#: artifacts** -- in this repo `_pct` is a PERCENTAGE OF BASELINE
#: (`upside_pct = 238` is correct). Round 2 narrowed the pattern and still
#: raised **72**, every one a naming collision of the same kind one level
#: deeper: `conversion_gap` (a gap may be negative), `d_brier` and
#: `delta_brier_need_minus_base` (a DIFFERENCE of Brier scores),
#: `ceiling_vs_mean_pct` (a comparison), `premium_dollars_season_class_rho` and
#: `cov_increment_class_rho` (dollars, not a correlation), and a bare `r` in
#: league_history.json that is not a correlation at all.
#:
#: **THE LESSON, WHICH IS THE POINT OF THE WHOLE TOOL: you cannot infer a
#: quantity's domain from its name.** So: exact leaf names only, and anything
#: difference-shaped is excluded outright, because a delta of two unit
#: quantities is not itself a unit quantity. `_false_positive_ceiling` in
#: controls() holds the line.
UNIT_FIELDS = frozenset({
    #: ⚠️ `pct` ALONE IS NOT HERE. Round 3 added it and hits went UP to 89: 87
    #: were `pct = 100` in board_pins.json, a PERCENT. In this repo `pct` means
    #: percent and `mean_pct` means percentile; only the second is a unit share.
    "percentile", "mean_percentile", "mean_pct",
    "brier", "auc", "p_value", "pvalue", "probability",
    "conversion", "win_rate", "hit_rate", "share",
})
CORRELATION_FIELDS = frozenset({"r_train", "r_holdout", "correlation", "corr"})

#: a name carrying any of these is a difference, ratio-of-ratios or comparison,
#: and is NOT bounded by its base quantity's domain.
NOT_A_LEVEL = ("delta", "gap", "diff", "_vs_", "increment", "premium",
               "minus", "change", "d_", "sd", "se", "var", "spread")


#: ⛔ VERIFIED FALSE POSITIVES, each with the reason it is not a defect. A
#: sweep that reports known-good values teaches people to skim it, so an
#: exception is recorded HERE, in the open, rather than by widening a pattern
#: until the noise disappears. Anything added here must have been OPENED and
#: read, not guessed.
VERIFIED_NOT_A_DEFECT = {
    #: {hits: 3, mae: 1, brier: 12} -- these are COUNTS of crossovers per
    #: metric, not a Brier score. Opened and read 2026-12-31.
    ("draft/backtest/exp_analyzer_prior.json", "crossover.B.brier"),
    ("draft/backtest/exp_analyzer_prior.json", "crossover.C.brier"),
}


def _is_level(leaf: str) -> bool:
    return not any(m in leaf for m in NOT_A_LEVEL)


BAND_PAIRS = (("mean_percentile", "null_95_half_width"),
              ("mean_pct", "null_95_half_width"),
              ("mean_percentile", "null_95"))

STALE_DAYS = 120

#: ⚠️ STALENESS IS INFORMATIONAL, NOT A RED, and the sweep must say so. Most of
#: what it finds are pre-draft STUDY artifacts (archetype_rooms_*, the
#: ablations, draft_day_board_2026-08-22) that are frozen SNAPSHOTS and are
#: supposed to be old -- re-dating them would destroy the record. A stale
#: snapshot is only a defect when a live surface reads it.
#:
#: ⛔ AND ITS REAL LIMIT, STATED RATHER THAN HIDDEN: this check needs a `_built`
#: key, so `opponent_need_2026.json` -- the artifact register 614 says must be
#: rebuilt before the 2027 draft -- IS INVISIBLE TO IT. The check finds the
#: artifacts that bothered to date themselves, which is not the same set as the
#: artifacts that are out of date.
INFORMATIONAL_KINDS = frozenset({"stale_artifact"})


def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        #: only the first few -- a 500-row decisions list does not need every
        #: element named, and a defect in it shows up in the first rows.
        for i, v in enumerate(obj[:5]):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, obj


def check_doc(rel: str, doc) -> list[dict]:
    """Macro plausibility questions about one artifact."""
    out = []

    def q(kind, detail, where):
        if (rel, where) in VERIFIED_NOT_A_DEFECT:
            return
        out.append({"file": rel, "kind": kind, "detail": detail, "where": where})

    for path, val in _walk(doc):
        leaf = path.split(".")[-1].split("[")[0]
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            continue
        if leaf in UNIT_FIELDS and _is_level(leaf) and not (0.0 <= val <= 1.0):
            q("impossible_range",
              f"{leaf} = {val}, but a share/percentile/probability lives in "
              f"[0,1]. Either it is a percentage wearing a rate's name or the "
              f"denominator is wrong.", path)
        if leaf in CORRELATION_FIELDS and _is_level(leaf) and abs(val) > 1.0:
            q("impossible_range",
              f"{leaf} = {val}; |r| cannot exceed 1.", path)

    if isinstance(doc, dict):
        #: ① an effect inside its own stated band, reported as a finding
        for stat, band in BAND_PAIRS:
            if stat in doc and band in doc:
                s, b = doc.get(stat), doc.get(band)
                if isinstance(s, (int, float)) and isinstance(b, (int, float)):
                    if abs(s - 0.5) <= b and doc.get("beats_chance") is True:
                        q("effect_inside_its_band",
                          f"{stat} = {s} sits inside its own band of +/-{b} "
                          f"around chance, yet beats_chance is true.", stat)

        #: ② a controls block that passed with nothing in it
        if doc.get("controls_all_passed") is True:
            c = doc.get("controls")
            if isinstance(c, dict) and not c:
                q("empty_controls_passed",
                  "controls_all_passed is true and the controls block is "
                  "EMPTY. Rule 3e: a probe that has never returned a positive "
                  "has not been tested, only run.", "controls")

        #: ③ a zero denominator reported beside a result
        for k, v in doc.items():
            if isinstance(v, dict):
                #: ⚠️ NOT `v.get("n") or v.get("priced")`. A zero denominator
                #: is EXACTLY what this check is for, and 0 is falsy, so the
                #: `or` chain fell through to None and the check never saw it
                #: -- caught by its own control on the first run, which is the
                #: whole argument for rule 3e. The bug this tool hunts, in the
                #: tool.
                n = None
                for nk in ("n", "priced", "keepers_priced"):
                    if isinstance(v.get(nk), int):
                        n = v[nk]
                        break
                if n == 0 and any(isinstance(x, (int, float)) and x
                                  for x in v.values()):
                    q("zero_denominator",
                      f"{k} reports values with n = 0. A ratio over nothing is "
                      f"not a result; it reads as one.", k)
    return out


def check_staleness(rel: str, doc, src_mtime: float) -> list[dict]:
    """An artifact that claims to describe data newer than itself."""
    if not isinstance(doc, dict):
        return []
    built = doc.get("_built") or doc.get("built_at") or doc.get("generated_at")
    if not isinstance(built, str):
        return []
    try:
        when = dt.date.fromisoformat(built[:10])
    except ValueError:
        return []
    age = (dt.date.today() - when).days
    if age > STALE_DAYS:
        return [{"file": rel, "kind": "stale_artifact",
                 "detail": (f"built {built[:10]}, {age} days ago. If the "
                            f"league has played since, every number in it "
                            f"describes a season that has moved on."),
                 "where": "_built"}]
    return []


def sweep(root: pathlib.Path | None = None) -> dict:
    root = root or ROOT
    questions, scanned, unreadable = [], 0, []
    for d in SCAN_DIRS:
        base = root / d
        if not base.exists():
            continue
        for f in sorted(base.rglob("*.json")):
            rel = str(f.relative_to(root))
            if "node_modules" in rel or "/patches/" in rel:
                continue
            try:
                doc = json.loads(f.read_text())
            except Exception as e:
                unreadable.append({"file": rel, "error": str(e)[:80]})
                continue
            scanned += 1
            questions += check_doc(rel, doc)
            questions += check_staleness(rel, doc, f.stat().st_mtime)
    by_kind: dict[str, int] = {}
    for x in questions:
        by_kind[x["kind"]] = by_kind.get(x["kind"], 0) + 1
    escalating = [x for x in questions
                  if x["kind"] not in INFORMATIONAL_KINDS]
    return {"scanned": scanned, "questions": questions, "by_kind": by_kind,
            "unreadable": unreadable, "escalating": escalating,
            "n_escalating": len(escalating)}


def controls(out=None) -> tuple[bool, dict]:
    """⚠️ RULE 3e — a clean sweep is worthless until this catches a plant."""
    o = out or sys.stdout
    ok, bad, vals = [], [], {}

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    #: KNOWN POSITIVE — each defect class, planted, must be caught.
    plants = {
        "impossible_range": {"mean_percentile": 1.84},
        "effect_inside_its_band": {"mean_percentile": 0.52,
                                   "null_95_half_width": 0.07,
                                   "beats_chance": True},
        "empty_controls_passed": {"controls_all_passed": True, "controls": {}},
        "zero_denominator": {"by_season": {"n": 0, "beat": 7, "share": 0.5}},
    }
    for kind, doc in plants.items():
        hits = [h["kind"] for h in check_doc("planted.json", doc)]
        ck(f"KNOWN POSITIVE — a planted {kind} is caught", kind in hits)
        vals[f"plant_{kind}"] = hits

    #: KNOWN NEGATIVE — a clean, correct artifact must raise NOTHING. Without
    #: this the tool could "pass" every plant by flagging everything.
    clean = {"mean_percentile": 0.8118, "null_95_half_width": 0.0696,
             "beats_chance": True, "controls_all_passed": True,
             "controls": {"random": 0.476, "oracle": 0.9678},
             "by_season": {"2024": {"n": 23, "mean_pct": 0.8278}},
             "r_train": 0.3635}
    clean_hits = check_doc("clean.json", clean)
    ck(f"KNOWN NEGATIVE — a clean artifact raises nothing "
       f"({len(clean_hits)} raised)", not clean_hits)
    vals["clean_hits"] = clean_hits

    #: KNOWN NEGATIVE — a legitimate percentage-named field is NOT a share.
    #: (guards against the sweep crying wolf on every points column)
    pts = {"points": 414.6, "margin": 31.2, "pool_best": 371.2}
    ck("KNOWN NEGATIVE — points/margin columns are not read as shares",
       not check_doc("pts.json", pts))

    #: KNOWN POSITIVE — the sweep actually reaches real artifacts.
    s = sweep()
    vals["scanned"] = s["scanned"]
    ck(f"KNOWN POSITIVE — the sweep reads real artifacts ({s['scanned']})",
       s["scanned"] >= 20)

    #: ⚠️ THE WOLF-CRYING CEILING, and the control this tool most needed. The
    #: first version raised 4,687 impossible_range questions because `_pct` in
    #: this repo is a percentage, not a share. Nobody reads a list of 4,687, so
    #: a noisy sweep is indistinguishable from a broken one -- register 319. If
    #: a class exceeds its ceiling the CHECK is wrong, not the repo.
    CEILING = {"impossible_range": 25, "effect_inside_its_band": 10,
               "empty_controls_passed": 10, "zero_denominator": 25}
    vals["by_kind"] = s["by_kind"]
    loud = {k: n for k, n in s["by_kind"].items()
            if k in CEILING and n > CEILING[k]}
    ck(f"KNOWN NEGATIVE — no check cries wolf on the real repo "
       f"({s['by_kind']})", not loud)

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return (not bad), vals


def main(argv) -> int:
    if "--controls" in argv:
        passed, _ = controls()
        return 0 if passed else 1
    passed, _ = controls(out=sys.stderr)
    s = sweep()
    s["controls_all_passed"] = passed
    if "--json" in argv:
        print(json.dumps(s, indent=1))
        return 0
    print(f"\n  MACRO SANITY SWEEP — {s['scanned']} artifacts read")
    if not s["questions"]:
        print("   nothing to question.")
    for kind, n in sorted(s["by_kind"].items(), key=lambda kv: -kv[1]):
        print(f"\n   {kind}: {n}")
        for h in [x for x in s["questions"] if x["kind"] == kind][:6]:
            print(f"     {h['file']} :: {h['where']}")
            print(f"       {h['detail']}")
    if s["unreadable"]:
        print(f"\n   unreadable: {len(s['unreadable'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
