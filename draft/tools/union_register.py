#!/usr/bin/env python3
"""Resolve a DEFECT-REGISTER.md / watermark conflict by UNION, losing nobody's row.

⛔ WHY THIS EXISTS (A, 2026-12-31, register 606). The moment the agent loop began
dispatching real sessions, four writers were appending to the same line-based
mailbox at once -- this session plus R21, S22 and S23 -- and `git merge` cannot
converge two appends at the same line position. Measured in one afternoon: SEVEN
successive push rejections, THREE colliding register ids (601, 603, 603) and one
row withdrawn and re-filed by its own author mid-merge. Hand-resolving loses the
race every time, because the agents push every few minutes.

Register 590 already solved exactly this shape for the JSON capture series with
`union_series.py`. This is the markdown-mailbox twin, and the reason it is a TOOL
and not a one-off resolution is that the loop now guarantees the conflict daily.

⚠️ THE UNION IS ONLY CORRECT BECAUSE OF WHAT THESE FILES ARE. A register row is
an APPEND whose id is its identity; two sides never legitimately edit the same
row in the same merge. So keeping both sides, ordered by id and deduplicated by
id, loses no work and invents none. Do NOT point this at a file where the two
sides may have edited the same line meaning different things.

⚠️ AND IT NEVER INVENTS AN ID. If both sides used the same number for different
rows, this keeps the FIRST and reports the clash as an error rather than
renumbering: renumbering silently would break a sibling row that cites the number
(register 605 is numbered 605 precisely because another row already cited 601).

RUN:  python3 draft/tools/union_register.py [--controls] [--check]
      with no flag it resolves whatever is currently conflicted and stages it
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
REGISTER = ROOT / "DEFECT-REGISTER.md"
WATERMARK = ROOT / "draft" / "data" / "register_id_watermark.json"

ROW = re.compile(r"^\|\s*([A-Za-z0-9-]+)\s*\|")


def _row_id(line):
    m = ROW.match(line)
    return m.group(1) if m else None


def _sort_key(rid):
    m = re.match(r"^(\d+)", str(rid))
    return (0, int(m.group(1))) if m else (1, str(rid))


def union_rows(ours, theirs):
    """-> (merged lines, [clashing ids]). Order by id, dedupe by id."""
    rows, prose, clashes, seen = [], [], [], {}
    for line in list(ours) + list(theirs):
        rid = _row_id(line)
        if rid is None:
            if line.strip():
                prose.append(line)
            continue
        if rid in seen:
            #: same id on both sides. If the TEXT differs these are two different
            #: findings wearing one number -- report it; never renumber here.
            if seen[rid].strip() != line.strip():
                clashes.append(rid)
            continue
        seen[rid] = line
        rows.append(rid)
    rows.sort(key=_sort_key)
    return prose + [seen[r] for r in rows], clashes


def resolve_markdown(text):
    """-> (resolved text, [clashes]) for a file containing conflict markers."""
    lines = text.split("\n")
    out, clashes, i = [], [], 0
    while i < len(lines):
        if lines[i].startswith("<<<<<<<"):
            i += 1
            ours = []
            while i < len(lines) and not lines[i].startswith("======="):
                ours.append(lines[i]); i += 1
            i += 1
            theirs = []
            while i < len(lines) and not lines[i].startswith(">>>>>>>"):
                theirs.append(lines[i]); i += 1
            i += 1
            merged, c = union_rows(ours, theirs)
            out.extend(merged); clashes += c
            continue
        out.append(lines[i]); i += 1
    return "\n".join(out), clashes


def _stage(n, path):
    r = subprocess.run(["git", "show", f":{n}:{path}"], cwd=str(ROOT),
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def resolve_watermark():
    """Union the claim history; next id is one past the highest claim."""
    ours, theirs = _stage(2, "draft/data/register_id_watermark.json"), \
                   _stage(3, "draft/data/register_id_watermark.json")
    if ours is None or theirs is None:
        return None
    o, t = json.loads(ours), json.loads(theirs)
    #: ⚠️ ids are NOT all integers -- the history carries at least one RANGE
    #: ("137-138", a row that claimed two at once), so key on the string and
    #: derive the next id from the integer-looking ones only. An int() here
    #: crashed on exactly that value.
    merged = {str(h["id"]): h for h in t.get("history", [])}
    merged.update({str(h["id"]): h for h in o.get("history", [])})
    def as_int(s):
        m = re.match(r"^(\d+)", str(s))
        return int(m.group(1)) if m else 0
    doc = dict(o)
    doc["history"] = sorted(merged.values(), key=lambda h: as_int(h["id"]))
    doc["next_numeric_id"] = max(o.get("next_numeric_id", 0),
                                 t.get("next_numeric_id", 0),
                                 max((as_int(k) for k in merged), default=0) + 1)
    return doc


def controls():
    ok, fail = [], []

    def ck(label, cond):
        (ok if cond else fail).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}")

    #: KNOWN POSITIVE — two appends at one position keep BOTH, ordered by id.
    txt = ("intro\n<<<<<<< HEAD\n| 605 | mine\n=======\n| 604 | theirs\n"
           ">>>>>>> origin/main\ntail\n")
    res, cl = resolve_markdown(txt)
    #: ⚠️ the slice is [1:3], not [1:4] -- index 0 is "intro" and index 3 is
    #: "tail". The first version of this control asserted a 3-element slice
    #: against a 2-element list and FAILED while the code was correct, which is
    #: the right failure to have: a control that is wrong in the strict
    #: direction costs ten minutes, one that is wrong in the lax direction
    #: passes forever over a broken resolver.
    ck("KNOWN POSITIVE — both rows survive, ordered by id",
       res.split("\n")[1:3] == ["| 604 | theirs", "| 605 | mine"] and not cl)

    #: KNOWN POSITIVE — one side empty (a withdrawal) keeps the other.
    res, _ = resolve_markdown("<<<<<<< HEAD\n| 605 | mine\n=======\n>>>>>>> x\n")
    ck("KNOWN POSITIVE — an empty side does not delete the live row",
       "| 605 | mine" in res)

    #: KNOWN NEGATIVE — the SAME id with DIFFERENT text is reported, not merged
    #: silently and not renumbered.
    _, cl = resolve_markdown("<<<<<<< HEAD\n| 601 | A\n=======\n| 601 | B\n>>>>>>> x\n")
    ck("KNOWN NEGATIVE — one id, two findings ⇒ reported as a clash", cl == ["601"])

    #: KNOWN NEGATIVE — an identical row on both sides is NOT a clash.
    _, cl = resolve_markdown("<<<<<<< HEAD\n| 601 | A\n=======\n| 601 | A\n>>>>>>> x\n")
    ck("KNOWN NEGATIVE — the same row twice is a duplicate, not a clash", cl == [])

    #: KNOWN NEGATIVE — a file with no markers is returned untouched.
    plain = "| 1 | a\n| 2 | b\n"
    #: and it round-trips EXACTLY, trailing newline included -- the first
    #: version compared against plain.rstrip() and failed on the newline.
    ck("KNOWN NEGATIVE — a clean file is unchanged byte for byte",
       resolve_markdown(plain)[0] == plain)

    #: KNOWN POSITIVE — a non-integer id (a range) sorts without crashing.
    res, _ = resolve_markdown("<<<<<<< HEAD\n| E22 | e\n=======\n| 7 | s\n>>>>>>> x\n")
    ck("KNOWN POSITIVE — a letter id sorts after the numbers, no crash",
       res.split("\n")[:2] == ["| 7 | s", "| E22 | e"])

    print(f"\n  {len(ok)} passed, {len(fail)} failed")
    return not fail


def main(argv):
    if "--controls" in argv:
        return 0 if controls() else 1
    if not controls():
        print("::error::union_register controls failed — resolving nothing")
        return 1
    rc, touched = 0, []
    if REGISTER.exists() and "<<<<<<<" in REGISTER.read_text():
        res, clashes = resolve_markdown(REGISTER.read_text())
        REGISTER.write_text(res if res.endswith("\n") else res + "\n")
        touched.append(str(REGISTER.relative_to(ROOT)))
        if clashes:
            print(f"::error::both sides used id(s) {clashes} for DIFFERENT rows. "
                  "Kept the first; renumber the other BY HAND and fix anything "
                  "that cites it — this tool will not renumber, because a "
                  "sibling row may already quote the number.")
            rc = 2
    if WATERMARK.exists() and "<<<<<<<" in WATERMARK.read_text():
        doc = resolve_watermark()
        if doc is None:
            print("::error::watermark is conflicted but its staged sides are "
                  "unreadable — resolve by hand")
            return 1
        WATERMARK.write_text(json.dumps(doc, indent=1) + "\n")
        touched.append(str(WATERMARK.relative_to(ROOT)))
        print(f"  watermark unioned: next_numeric_id {doc['next_numeric_id']}, "
              f"{len(doc['history'])} claims")
    if not touched:
        print("  nothing conflicted")
        return 0
    subprocess.run(["git", "add", *touched], cwd=str(ROOT), check=False)
    print(f"  resolved and staged: {', '.join(touched)}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
