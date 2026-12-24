#!/usr/bin/env python3
# TERRITORY: A
"""WHICH OVERDUE PREDICTIONS CAN BE GRADED TODAY — a workable agenda, not a wall.

⛔ THE FAILURE THIS CLOSES, and it is the one P375 graded FALSE on 2026-12-24.

`prediction_ledger_check.js` is the right guard and it works: it fails the build
on any row past its own grade-by date. On 2026-12-24 it printed **96 overdue
rows**, the oldest 125 days. A list of 96 is not an agenda — nobody can work it,
so nobody opens it, and the loop stalled for 44 days with the check red the
entire time. That is register 319's defect exactly ("a notification that cannot
distinguish two faults trains its reader to stop opening it") and P375 measured
the interval: an alarm that cannot clear by its own terms goes to wallpaper in
FIVE DAYS.

The ledger check must stay red — a stalled loop should fail the build. What was
missing is the second half: **which of those rows can somebody actually finish
right now.** Of the 96, this tool finds that roughly a third name evidence that
is entirely on disk, four name an artifact that does not exist, and about half
name no file at all. Those are three different jobs and the wall said nothing
about which was which.

── THE THREE CATEGORIES, and why the middle one is not an excuse ──────────────

  GRADEABLE   every repo path the row names resolves. Somebody can sit down and
              grade it today; the evidence is not the obstacle.
  UNRESOLVED  a path the row names does not resolve. ⚠️ THIS IS NOT THE SAME
              CLAIM AS "the artifact does not exist", and conflating the two
              cost a correction on this tool's first day. P145 was reported
              BLOCKED ON A BUILD because it writes its sources as the shorthand
              `fp_expert_ranks_2023/24/25.json` — one string with slashes in it,
              which the path pattern matched and nothing could resolve. All
              three files exist, 1.2MB each, in draft/backtest/, and the row is
              gradeable today. Meanwhile P298/P314/P316 cite
              `draft/tools/lineup_vs_random.js`, which is genuinely absent and
              appears to have been superseded by
              `draft/backtest/start_sit_vs_random.py`. Same bucket, opposite
              jobs: one needs its citation fixed, the others need a build or a
              re-point. The tool says which pattern it saw and leaves the
              judgement to a person.
  NO EVIDENCE the row names no file at all. ⚠️ This is the biggest category and
              it is a finding about the LEDGER, not about the rows: a prediction
              whose grade-by date arrives and whose text does not say where to
              look is a prediction that will be graded by memory or not at all.
              From P283 every row must carry a LEARNING TARGET, SKILL DESIGN and
              CONSEQUENCE ROUTE; naming the ARTIFACT is the missing fourth.

── WHAT ELSE AN OVERDUE ROW COSTS ───────────────────────────────────────────

A blind fold is held OPEN by its ledger row (`draft/data/blind_folds.json`), so
an overdue row can freeze a season of evidence that nobody can spend. The tool
reports that link explicitly, because it is invisible in the wall: on
2026-12-24, P347 was 109 days overdue and holding 2023's `props_weekly` fold —
three and a half months of a fold nothing may read.

Run: python3 draft/tools/ledger_triage.py [--today YYYY-MM-DD] [--json]
Exit is always 0: this is a WORK-ROUTER, not a gate. `prediction_ledger_check.js`
is the gate and it stays as it is.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LEDGER = ROOT / "PREDICTION-LEDGER.md"
BLIND = ROOT / "draft" / "data" / "blind_folds.json"

#: a repo path inside backticks. Deliberately narrow: a bare word in prose is
#: not a path, and matching loosely would let a row claim evidence it does not
#: have, which is the one error that would make this agenda lie.
PATH_RE = re.compile(r"`([A-Za-z0-9_./-]+\.(?:py|js|json|jsonl|md|yml|yaml|sh))`")
#: ⚠️ ANCHORED AT THE START ONLY, NEVER AT THE END. The ledger's date cells
#: carry prose after the date — `**09-15** (first grade, then rolling)`,
#: `09-15 *(moved again 09-08 by ...)*`, `2026-11-03 (8 waiver weeks)`. A `$`
#: anchor drops every one of them, and when I first wrote this file it did:
#: the triage reported 85 overdue rows against the gate's 96 and the eleven it
#: lost were all dates with a comment attached. That is the SAME defect
#: `prediction_ledger_check.js` documents in its own header (`recheck **08-19**`
#: — bold breaks the pattern), re-committed in a new file three months later.
#: Anything that cannot be parsed is REPORTED, never skipped — see UNREADABLE.
#: `name_2023/24/25.json` — a human shorthand for three files, not a path. It is
#: the single commonest reason a citation fails to resolve, so it is named
#: rather than silently lumped in with a missing build.
SHORTHAND = re.compile(r"^[A-Za-z0-9_.-]+_\d{4}(?:/\d{2,4})+\.[a-z]+$")

DATE_FULL = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\b")
DATE_MD = re.compile(r"^(\d{2})-(\d{2})\b")


def parse_rows(text: str) -> list[dict]:
    out = []
    for line in text.split("\n"):
        s = line.strip()
        if not s.startswith("| P"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 6:
            continue
        out.append({"pid": cells[0], "body": cells[1], "made": cells[2],
                    "owner": re.sub(r"[*_`]", "", cells[3]),
                    "gradeby": cells[4], "status": cells[5]})
    return out


def parse_date(raw: str, default_year: int) -> dt.date | None:
    """A bare MM-DD is read in `default_year`.

    ⚠️ The ledger uses both forms, and the bare one is a trap the register has
    already paid for: on 2026-12-24 a row filed with `recheck 01-07`, meaning
    next January, was read as 2026-01-07 and reverted on the spot. Callers pass
    the year explicitly so this file never guesses it from the clock.
    """
    d = re.sub(r"[*_`~]", "", raw).strip()
    m = DATE_FULL.match(d)
    if m:
        return dt.date(*map(int, m.groups()))
    m = DATE_MD.match(d)
    if m:
        return dt.date(default_year, int(m.group(1)), int(m.group(2)))
    return None


def _basename_hits(name: str) -> bool:
    for q in ROOT.rglob(name):
        parts = set(q.parts)
        if ".git" not in parts and "node_modules" not in parts:
            return True
    return False


def resolve(paths: list[str]) -> tuple[list[str], list[str]]:
    """(found, missing). A path resolves exactly, or anywhere by basename —
    the ledger cites artifacts by the name their author used, which is often
    `grades_2026.json` rather than the three-directory path it lives at."""
    found, missing = [], []
    for p in paths:
        if (ROOT / p).exists() or _basename_hits(pathlib.Path(p).name):
            found.append(p)
        else:
            missing.append(p)
    return found, missing


def classify(row: dict, today: dt.date) -> dict | None:
    """None when the row is not an overdue OPEN row."""
    if "OPEN" not in row["status"].upper():
        return None
    made = parse_date(row["made"], 2026)
    g = parse_date(row["gradeby"], made.year if made else today.year)
    if g is None:
        #: NEVER SILENTLY DROPPED. An unreadable date is the failure mode that
        #: made this tool undercount by eleven rows on its first run, and a row
        #: the triage cannot see is a row nobody works.
        return {"pid": row["pid"], "owner": row["owner"],
                "grade_by": row["gradeby"][:40], "days_overdue": None,
                "category": "UNREADABLE DATE", "found": [], "missing": []}
    if g >= today:
        return None
    paths = sorted(set(PATH_RE.findall(row["body"])))
    found, missing = resolve(paths)
    if not paths:
        cat = "NO EVIDENCE NAMED"
    elif missing:
        cat = "CITATION DOES NOT RESOLVE"
    else:
        cat = "GRADEABLE NOW"
    return {"pid": row["pid"], "owner": row["owner"], "grade_by": str(g),
            "days_overdue": (today - g).days, "category": cat,
            "found": found, "missing": missing,
            "shorthand": [m for m in missing if SHORTHAND.match(m)]}


def blind_fold_holders() -> dict:
    if not BLIND.exists():
        return {}
    out = {}
    for f in json.loads(BLIND.read_text()).get("folds", []):
        out.setdefault(f.get("ledger_row"), []).append(
            f"{f.get('arm')} {f.get('seasons')}")
    return out


def controls() -> list[str]:
    """Rule 3f: run the classifier against cases whose answer I already know.

    Three of them, because each covers a different way this agenda could lie:
    a row with real evidence called blocked would hide work that is ready; a row
    with a dead path called gradeable would send somebody to grade nothing; and
    a row naming NO file called gradeable is the one that would quietly convert
    'nobody wrote down where to look' into 'ready to grade'.
    """
    today = dt.date(2026, 12, 24)
    real = "draft/data/blind_folds.json"
    assert (ROOT / real).exists(), "control anchor vanished — pick another file"
    cases = [
        ("known-positive: a real path classifies GRADEABLE NOW",
         f"a claim about `{real}`", "GRADEABLE NOW"),
        ("known-negative: a dead path classifies CITATION DOES NOT RESOLVE",
         "a claim about `draft/data/no_such_artifact_xyz.json`",
         "CITATION DOES NOT RESOLVE"),
        ("known-negative: a shorthand citation is NOT called a missing build",
         "a claim about `fp_expert_ranks_2023/24/25.json`",
         "CITATION DOES NOT RESOLVE"),
        ("known-negative: no path at all is NOT gradeable",
         "a claim with no artifact named anywhere in it", "NO EVIDENCE NAMED"),
    ]
    fails = []
    for label, body, want in cases:
        got = classify({"pid": "Pcontrol", "body": body, "made": "2026-01-01",
                        "owner": "control", "gradeby": "2026-01-02",
                        "status": "OPEN"}, today)
        if got is None or got["category"] != want:
            fails.append(f"{label} -> {got and got['category']!r}, wanted {want!r}")
    #: and the shorthand must be LABELLED, not merely categorised
    sh = classify({"pid": "Pshort", "body": "`fp_expert_ranks_2023/24/25.json`",
                   "made": "2026-01-01", "owner": "control",
                   "gradeby": "2026-01-02", "status": "OPEN"}, today)
    if not (sh and sh.get("shorthand")):
        fails.append("a `name_2023/24/25.json` shorthand was not flagged as one, "
                     "so it would be reported as a missing build (it was, on "
                     "this tool's first day, for P145)")
    # ⚠️ THE REGRESSION CONTROL: a date with prose after it must still parse.
    # This is the bug the first version of this file shipped with.
    for cell in ("**09-15** (first grade, then rolling)",
                 "09-15 *(moved again 09-08 by the relay)*",
                 "2026-11-03 (8 waiver weeks)"):
        got = classify({"pid": "Pprose", "body": f"`{real}`", "made": "2026-08-18",
                        "owner": "control", "gradeby": cell, "status": "OPEN"}, today)
        if got is None or got["category"] == "UNREADABLE DATE":
            fails.append(f"a grade-by of {cell!r} was dropped or unreadable "
                         "— the $-anchor bug is back")
    # an unreadable date must be REPORTED, not skipped
    got = classify({"pid": "Pjunk", "body": f"`{real}`", "made": "2026-08-18",
                    "owner": "control", "gradeby": "when it is ready",
                    "status": "OPEN"}, today)
    if got is None or got["category"] != "UNREADABLE DATE":
        fails.append("an unparseable grade-by vanished instead of being reported")

    # a row that is NOT overdue must be skipped entirely
    if classify({"pid": "Pfuture", "body": f"`{real}`", "made": "2026-01-01",
                 "owner": "control", "gradeby": "2027-06-01",
                 "status": "OPEN"}, today) is not None:
        fails.append("a row graded in the future was reported as overdue")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    today = (dt.date.fromisoformat(a.today) if a.today else dt.date.today())

    fails = controls()
    if fails:
        print("⛔ CONTROLS FAILED — the agenda below cannot be trusted:")
        for f in fails:
            print("   ·", f)
        return 1

    rows = parse_rows(LEDGER.read_text())
    items = [c for c in (classify(r, today) for r in rows) if c]
    items.sort(key=lambda r: -(r["days_overdue"] or 0))
    holders = blind_fold_holders()

    if a.json:
        print(json.dumps({"today": str(today), "controls_passed": True,
                          "items": items, "blind_fold_holders": holders}, indent=1))
        return 0

    CATS = ("GRADEABLE NOW", "CITATION DOES NOT RESOLVE", "NO EVIDENCE NAMED",
            "UNREADABLE DATE")
    buckets = {k: [r for r in items if r["category"] == k] for k in CATS}
    print("=" * 74)
    print(f"LEDGER TRIAGE — {today}   (controls: 8/8 green)")
    dated = [r for r in items if r["days_overdue"] is not None]
    print(f"{len(items)} overdue OPEN rows, oldest "
          f"{max((r['days_overdue'] for r in dated), default=0)} days")
    print("=" * 74)
    print("\nThis is a WORK-ROUTER. `prediction_ledger_check.js` is the gate and")
    print("stays red while any row is overdue — that red is correct. This says")
    print("which of those rows somebody can actually finish today.\n")

    for cat, note in (
        ("GRADEABLE NOW",
         "every artifact the row names is on disk. Pick from the top."),
        ("CITATION DOES NOT RESOLVE",
         "a cited path points nowhere. That is EITHER a missing build OR a "
         "citation written as a shorthand / a name since superseded — check "
         "which before treating it as work."),
        ("NO EVIDENCE NAMED",
         "the row names no file. Grading it means reading it by hand first — "
         "and a row that reaches its date without naming where to look is a "
         "defect in the ROW, not in whoever has to grade it."),
        ("UNREADABLE DATE",
         "the grade-by cell does not start with a date this tool can read. "
         "These are listed because a row the triage cannot see is a row "
         "nobody works — fix the cell, do not let it hide here.")):
        rs = buckets[cat]
        print(f"── {cat}  ({len(rs)}) ──")
        print(f"   {note}")
        if cat == "NO EVIDENCE NAMED":
            print("   " + " ".join(r["pid"] for r in rs))
        elif cat == "UNREADABLE DATE":
            for r in rs:
                print(f"   {r['pid']:<6}      {r['owner'][:24]:<24} "
                      f"grade-by cell: {r['grade_by']!r}")
        else:
            for r in rs:
                if cat == "GRADEABLE NOW":
                    tail = ", ".join(r["found"][:3])
                else:
                    tail = "UNRESOLVED: " + ", ".join(r["missing"][:3])
                    if r.get("shorthand"):
                        tail += "  ← SHORTHAND, not a path: look for the "\
                                "individual files before calling this blocked"
                flag = ""
                if r["pid"] in holders:
                    flag = f"   ⛔ HOLDS A BLIND FOLD: {'; '.join(holders[r['pid']])}"
                print(f"   {r['pid']:<6}{r['days_overdue']:>4}d  "
                      f"{r['owner'][:24]:<24} {tail}{flag}")
        print()

    frozen = [r for r in items if r["pid"] in holders]
    if frozen:
        print("⛔ AN OVERDUE ROW IS FREEZING EVIDENCE NOBODY MAY SPEND:")
        for r in frozen:
            print(f"   {r['pid']} is {r['days_overdue']} days overdue and holds "
                  f"{'; '.join(holders[r['pid']])}. Until it grades, that fold "
                  f"is refused at every harness door (register 472).")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
