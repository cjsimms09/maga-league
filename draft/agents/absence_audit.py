#!/usr/bin/env python3
"""An OPEN row that says something does not exist, when it does.

⛔ WHY (register 621, from register 615's follow-up ①). On 2026-12-31 I read
register 289 — *"THE KEEPER CHOICE IS GRADED NOWHERE"* — believed it, and built
a keeper grader. **`draft/backtest/keeper_vs_random.py` already existed, built
2026-08-24, and my write overwrote 412 lines with 324.** The row's prose was
frozen at filing; `LEARNING-COVERAGE.md` had carried *"✅ NEW 08-24
keeper_vs_random.py"* for four months. One grep would have stopped the build.

⚠️⚠️ AND 615's DIAGNOSIS WAS WRONG — CORRECTED IN REGISTER 621. The row was NOT
stale. **289's status cell reads `✅ CLOSED — BUILT 08-24` and its action cell
names `draft/backtest/keeper_vs_random.py` outright.** I read one bolded headline
and skipped the three cells that answered the question. The register did its job;
the reader did not. **This tool's own first `status_of()` had the same bug** --
it scanned every cell for a vocabulary word, so a CLOSED row containing the word
"open" read as live, and it reported 289 as OPEN, agreeing with my false premise.
That is register 469 exactly. Reading the STATUS CELL instead cut live rows
asserting an absence from 153 to 87.

**THE MECHANISM IS GENERAL AND THIS REPO HAS NAMED IT REPEATEDLY.** Rule 3i:
*"an absence is a claim, and grep before asserting one."* Register 5h: a thing
ships and the prose quoting the old state never follows. CLAUDE.md carries at
least three worked instances — *"`draft_plan.js` has never been graded"* (it has
two grades), *"`nflverse_weekly_points_2022.json` does not exist"* (it does, in
three files), *"ADAPTATION-POLICY.md DOES NOT EXIST"* (13KB, one directory
down). **Every one cost somebody a build or a routed item.** Nothing re-checks a
row after it is filed, because a register row is prose and prose does not run.

**WHAT THIS DOES.** For every row whose status is LIVE (OPEN / IN HAND /
WAITING), find absence language, pull out the concrete things it names — paths,
backticked identifiers — and check whether they are on disk. A row asserting
that something does not exist, which does, is raised for a human.

⚠️ IT CANNOT READ ENGLISH AND DOES NOT PRETEND TO. *"keeper choice is graded
nowhere"* names no file; what rescues 289 is the backticked
`draft_pick_vs_random.py` in the same cell plus the phrase `keeper_vs_random`.
So it reports SUSPICION with the evidence, never a verdict, and a row it cannot
resolve is reported as unresolvable rather than clean.

RUN:  python3 draft/agents/absence_audit.py [--json] [--controls]
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
REG = ROOT / "DEFECT-REGISTER.md"
VOCAB = ROOT / "draft" / "config" / "register_status_vocabulary.json"

#: phrasing that asserts a thing is missing. Deliberately narrow: "no" and
#: "not" alone match half the register.
ABSENCE = re.compile(
    r"(graded nowhere|graded never|is graded no|never been graded|"
    r"has never been|have never been|never once|does not exist|do not exist|"
    r"doesn't exist|is not built|is unbuilt|was never built|never written|"
    r"nothing reads|nobody reads|no instrument|not wired|is missing|"
    r"no such (file|tool|store|test)|there is no )", re.I)

#: how close a name must sit to the absence phrase to count as its subject.
#: Measured: the whole-row version raised 134 of 153 live rows; at 120
#: characters it raises a handful, and the known positive still fires.
PROXIMITY = 120

#: ⛔ never resolve a name into somebody else's installed packages. The first
#: run "found" row 262's bare `status` at
#: .venv/lib/python3.11/site-packages/pip/_vendor/rich/status.py.
SKIP_DIRS = (".venv", "node_modules", ".git", "site-packages", "__pycache__")

#: a path, or a backticked identifier that looks like a file
PATHY = re.compile(r"`([A-Za-z0-9_\-/\.]+\.(?:py|js|json|md|yml|yaml))`"
                   r"|([a-z0-9_\-]+/[A-Za-z0-9_\-/\.]+\.(?:py|js|json|md|yml|yaml))")
#: a bare module-ish token inside backticks (keeper_vs_random, go_status)
TOKEN = re.compile(r"`([a-z][a-z0-9_]{4,})`")


def live_statuses() -> set[str]:
    try:
        v = json.loads(VOCAB.read_text())
    except Exception:
        return {"OPEN", "IN HAND", "WAITING"}
    live = v.get("live") or v.get("LIVE") or []
    return {str(x).upper() for x in live} or {"OPEN", "IN HAND", "WAITING"}


def rows(text: str | None = None) -> list[dict]:
    text = text if text is not None else REG.read_text()
    out = []
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("| ---"):
            continue
        cells = line.split(" | ")
        m = re.match(r"\|\s*(\d+)\s*$", cells[0]) if cells else None
        if not m:
            m = re.match(r"\|\s*(\d+)", cells[0])
        if not m:
            continue
        out.append({"id": m.group(1), "cells": cells, "line": line})
    return out


#: the register's columns: id | body | owner | status | action
STATUS_COL = 3


def status_of(r: dict, live: set[str]) -> str | None:
    """Read the STATUS CELL, not the row's prose.

    ⛔ THIS WAS THE BUG, AND IT IS REGISTER 469'S BUG EXACTLY (the stale-row
    sweep read prose instead of the status cell and restated the whole
    baseline). The first version scanned EVERY cell for a vocabulary word, so a
    CLOSED row whose body happens to contain the word "open" read as live. It
    reported register 289 as OPEN when 289's status cell says
    `✅ **CLOSED — BUILT 08-24**` -- which is precisely the row whose headline I
    acted on without reading its status. **The register was never stale; I read
    one bolded sentence and skipped the three cells that answered the question.**
    """
    cells = r["cells"]
    if len(cells) <= STATUS_COL:
        return None
    up = cells[STATUS_COL].upper()
    #: a terminal word anywhere in the status cell wins: "CLOSED — was OPEN" is
    #: closed, and a status cell is short enough that this is unambiguous.
    for w in ("CLOSED", "RESOLVED", "RULED", "WITHDRAWN", "SUPERSEDED",
              "RETRACTED"):
        if w in up:
            return None
    for w in live:
        if w in up:
            return w
    return None


def audit(text: str | None = None, root: pathlib.Path | None = None) -> dict:
    root = root or ROOT
    live = live_statuses()
    suspicious, unresolvable, checked = [], [], 0
    for r in rows(text):
        st = status_of(r, live)
        if st is None:
            continue                      #: terminal row: its prose is history
        body = r["line"]
        if not ABSENCE.search(body):
            continue
        checked += 1
        #: ⚠️ PROXIMITY IS THE WHOLE CHECK. The first version flagged any live
        #: row that used absence language ANYWHERE and also mentioned any file
        #: that exists -- 134 of 153 rows, which is useless, because a register
        #: row naturally cites the files it is ABOUT. Row 130 says
        #: `public/js/draft/app.js` and of course that exists; the row is about
        #: it. Only a name sitting NEXT TO the absence phrase is a candidate
        #: for "this says X does not exist".
        named = set()
        for m in ABSENCE.finditer(body):
            lo = max(0, m.start() - PROXIMITY)
            hi = min(len(body), m.end() + PROXIMITY)
            win = body[lo:hi]
            for a, b in PATHY.findall(win):
                named.add(a or b)
            for tok in TOKEN.findall(win):
                named.add(tok)
        if not named:
            unresolvable.append({"id": r["id"], "status": st,
                                 "why": "asserts an absence but names no file "
                                        "or identifier a grep can check"})
            continue
        exists = []
        for n in sorted(named):
            hits = []
            if "/" in n or n.endswith((".py", ".js", ".json", ".md", ".yml")):
                if (root / n).exists():
                    hits.append(n)
            else:
                #: a bare token: look for a file whose stem matches
                for d in ("draft", "src", "public", "."):
                    base = root / d
                    if not base.exists():
                        continue
                    for f in base.rglob(f"{n}.*"):
                        s = str(f)
                        if not any(d in s for d in SKIP_DIRS):
                            hits.append(str(f.relative_to(root)))
                            break
                    if hits:
                        break
            if hits:
                exists.append({"named": n, "found": hits[0]})
        if exists:
            suspicious.append({"id": r["id"], "status": st, "exists": exists})
    return {"live_rows_asserting_absence": checked,
            "suspicious": suspicious, "unresolvable": unresolvable,
            "n_suspicious": len(suspicious)}


def controls(out=None) -> tuple[bool, dict]:
    o = out or sys.stdout
    ok, bad, vals = [], [], {}

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    #: KNOWN POSITIVE — a synthetic row asserting a file that DOES exist.
    #: ⚠️ COLUMN ORDER MATTERS: id | body | owner | status | action. The first
    #: fixtures put the status third and the known positive then failed against
    #: correct code -- a malformed fixture, caught by its own control.
    pos = ("| 999 | **THE THING IS GRADED NOWHERE** and "
           "`draft/agents/absence_audit.py` has never been built "
           "| **A** | OPEN — x | do the thing |")
    got = audit(text=pos)
    ck(f"KNOWN POSITIVE — a row naming an existing file is raised "
       f"({got['n_suspicious']})", got["n_suspicious"] == 1)

    #: KNOWN NEGATIVE — the same claim about a file that genuinely is absent.
    neg = ("| 998 | **THE THING IS GRADED NOWHERE** and "
           "`draft/agents/no_such_tool_xyz.py` does not exist "
           "| **A** | OPEN — x | do the thing |")
    gotn = audit(text=neg)
    ck("KNOWN NEGATIVE — a TRUE absence is not raised",
       gotn["n_suspicious"] == 0)

    #: KNOWN NEGATIVE — a CLOSED row's prose is history and must be left alone.
    closed = ("| 997 | **THE THING IS GRADED NOWHERE** and "
              "`draft/agents/absence_audit.py` has never been built "
              "| **A** | ✅ CLOSED — fixed | done |")
    ck("KNOWN NEGATIVE — a terminal row is not audited",
       audit(text=closed)["n_suspicious"] == 0)

    #: KNOWN NEGATIVE — a live row with no absence language is ignored.
    plain = ("| 996 | **We measured the thing and it is 0.42** "
             "`draft/agents/absence_audit.py` | **A** | OPEN — x | next |")
    ck("KNOWN NEGATIVE — a row making no absence claim is ignored",
       audit(text=plain)["live_rows_asserting_absence"] == 0)

    #: KNOWN POSITIVE — it actually reads the real register.
    real = audit()
    vals["real"] = {k: v for k, v in real.items() if k != "suspicious"}
    ck(f"KNOWN POSITIVE — the real register is read "
       f"({real['live_rows_asserting_absence']} live rows assert an absence)",
       real["live_rows_asserting_absence"] >= 3)

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return (not bad), vals


def main(argv) -> int:
    if "--controls" in argv:
        passed, _ = controls()
        return 0 if passed else 1
    passed, _ = controls(out=sys.stderr)
    doc = audit()
    doc["controls_all_passed"] = passed
    if "--json" in argv:
        print(json.dumps(doc, indent=1))
        return 0
    print(f"\n  ABSENCE AUDIT — {doc['live_rows_asserting_absence']} live rows "
          f"assert that something does not exist")
    if doc["suspicious"]:
        print(f"\n   🔴 {len(doc['suspicious'])} name something that IS on disk:")
        for s in doc["suspicious"]:
            for e in s["exists"]:
                print(f"     row {s['id']} ({s['status']}): says `{e['named']}` "
                      f"— found at {e['found']}")
    else:
        print("   none of them names a file that exists.")
    if doc["unresolvable"]:
        print(f"\n   {len(doc['unresolvable'])} assert an absence a grep cannot "
              f"check (no file or identifier named):")
        for u in doc["unresolvable"][:8]:
            print(f"     row {u['id']} ({u['status']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
