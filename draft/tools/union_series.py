#!/usr/bin/env python3
# TERRITORY: A
"""UNION TWO APPEND-ONLY CAPTURE SERIES — the rescue step's missing resolver.

⛔ WHY THIS EXISTS, MEASURED RATHER THAN ARGUED.

`draft-data.yml`'s rescue step commits the day's capture when the board is
refused, then:

    for attempt in 1 2 3; do
      git push && exit 0
      git pull --rebase --autostash origin main || break
    done

A rebase CANNOT resolve two independent appends to the same JSON array. Run
49210613238 (2026-12-14) is the whole mechanism in one log:

    ! [rejected]  main -> main (non-fast-forward)
    Auto-merging draft/data/proj_series.json
    CONFLICT (content): Merge conflict in draft/data/proj_series.json
    error: could not apply d27bb518... Rescue the daily capture
    ::error::SERIES RESCUE FAILED TO PUSH — today's capture is lost

So the fix for register 343 was itself defeated by a merge conflict, and the
gaps it was built to prevent went on accruing: 2026-09-21 and 2026-12-14 are
both "rescue ran, rescue could not push". The ratchet that register 343
describes — a refused board manufactures the reason for the next refusal — kept
turning with the guard in place.

⚠️ AND THE STEP REPORTED **SUCCESS** WHILE DOING THIS. It ends `exit 0` on
purpose ("the job is already failing on the gate, and a lost rescue must be
visible rather than swallowed"), so the jobs API shows a green tick beside
"RESCUE the unbackfillable daily series". That green tick fooled me for twenty
minutes while I looked for a cause elsewhere: I read "rescue: success" on both
failed days and concluded the rescue was fine and something downstream ate the
row. The `::error::` annotation was there the whole time. Register 319's lesson
with the polarity reversed — a notice nobody can distinguish from success.

THE RESOLUTION IS A UNION, AND IT IS NOT A JUDGEMENT CALL. These are
append-only captures keyed by identity, not an edited document: two sides that
each appended a row are both right, and the merge that loses neither is the
only correct one. Where both sides carry the SAME key, the payloads should be
identical; where they are not, OURS is kept and the disagreement is REPORTED,
never silently picked, because a changed payload under a fixed key is exp33's
retroactive-fetch defect and is worth a human.

Usage:
    union_series.py --ours A.json --theirs B.json --out C.json [--json]

Exit 0 on a clean union, 3 if a key's payload disagreed (the union is still
written; the caller decides), 2 on a structural problem.
"""
from __future__ import annotations

import argparse
import json
import sys

#: The identity of a captured row, in priority order. `date` alone is NOT the
#: key: `weekly_proj_snapshot.py` appends `sleeper_weekly` rows keyed by WEEK,
#: and `test_data_assumptions` already lost a day to deduping on (date, source)
#: when the writer keys on (date, source, week) — register 553 ①, a key fixed in
#: one place and left wrong in its twin. Any field here that a row does not
#: carry is simply absent from its key, so one function serves all three series.
KEY_FIELDS = ("date", "source", "week")


def row_key(row: dict) -> tuple:
    return tuple(row.get(f) for f in KEY_FIELDS)


def _series_of(doc):
    """Both shapes: a bare list, or {"_note": ..., "series": [...]}."""
    if isinstance(doc, list):
        return doc, None
    if isinstance(doc, dict) and isinstance(doc.get("series"), list):
        return doc["series"], doc
    raise ValueError("not a series document (no list, no .series)")


def union(ours: dict | list, theirs: dict | list) -> tuple:
    """Return (merged_doc, report). THEIRS is the already-pushed side."""
    o_rows, o_doc = _series_of(ours)
    t_rows, _ = _series_of(theirs)

    merged, conflicts = {}, []
    #: theirs first, so a disagreement is detected while ours is being applied
    #: and OURS is the value that survives -- the capture this run would
    #: otherwise lose is the whole point of the rescue.
    for r in t_rows:
        if isinstance(r, dict):
            merged[row_key(r)] = r
    kept_from_ours = 0
    for r in o_rows:
        if not isinstance(r, dict):
            continue
        k = row_key(r)
        if k in merged:
            if json.dumps(merged[k], sort_keys=True) != json.dumps(r, sort_keys=True):
                conflicts.append(k)
                merged[k] = r
        else:
            kept_from_ours += 1
            merged[k] = r

    #: sorted by the key so the file is stable and a diff is readable; `None`
    #: sorts with a sentinel because a row without `week` must not crash the
    #: sort beside one that has it.
    out_rows = [merged[k] for k in sorted(
        merged, key=lambda t: tuple((v is not None, str(v)) for v in t))]

    if isinstance(o_doc, dict):
        out: dict | list = dict(o_doc)
        out["series"] = out_rows
    else:
        out = out_rows

    return out, {
        "ours": len(o_rows), "theirs": len(t_rows), "merged": len(out_rows),
        "added_from_ours": kept_from_ours,
        "conflicting_keys": [list(k) for k in conflicts],
    }


def controls() -> list[str]:
    """Rule 3e: a resolver never seen to resolve is not known to work.

    Every one of these is a case where I already know the answer, including two
    known-NEGATIVES: a resolver that returned its inputs unchanged, or that
    dropped one side, would pass a naive "it ran" check and fail these.
    """
    fails = []

    #: ① the case this tool exists for: both sides appended a different day
    a = {"series": [{"date": "2026-12-13", "source": "x"},
                    {"date": "2026-12-14", "source": "x"}]}
    b = {"series": [{"date": "2026-12-13", "source": "x"},
                    {"date": "2026-12-15", "source": "x"}]}
    m, rep = union(a, b)
    got = [r["date"] for r in m["series"]]
    if got != ["2026-12-13", "2026-12-14", "2026-12-15"]:
        fails.append(f"independent appends did not both survive: {got}")
    if rep["added_from_ours"] != 1:
        fails.append(f"added_from_ours {rep['added_from_ours']} != 1")

    #: ② KNOWN NEGATIVE — a resolver that just returned `theirs` passes ① only
    #: if it also drops our row, so assert OUR unique row explicitly.
    if "2026-12-14" not in got:
        fails.append("the rescued row (ours) was dropped — the whole point")

    #: ③ KNOWN NEGATIVE — a resolver that concatenated would duplicate 12-13
    if len(got) != len(set(got)):
        fails.append(f"duplicate rows survived: {got}")

    #: ④ the weekly dimension: same date, different week, BOTH are real rows
    a2 = {"series": [{"date": "2026-10-07", "source": "sleeper_weekly", "week": 1}]}
    b2 = {"series": [{"date": "2026-10-07", "source": "sleeper_weekly", "week": 2}]}
    m2, _ = union(a2, b2)
    if len(m2["series"]) != 2:
        fails.append("(date, source, week) collapsed to (date, source) — "
                     "register 553's key defect, reintroduced")

    #: ⑤ a payload disagreement under one key is REPORTED, and ours wins
    a3 = {"series": [{"date": "2026-12-14", "source": "x", "n_offered": 700}]}
    b3 = {"series": [{"date": "2026-12-14", "source": "x", "n_offered": 1}]}
    m3, rep3 = union(a3, b3)
    if not rep3["conflicting_keys"]:
        fails.append("a changed payload under a fixed key was not reported")
    if m3["series"][0]["n_offered"] != 700:
        fails.append("on disagreement, ours (the rescued capture) must win")

    #: ⑥ a bare list keeps its shape, and the wrapper's other keys survive
    m4, _ = union([{"date": "2026-01-01"}], [{"date": "2026-01-02"}])
    if not isinstance(m4, list) or len(m4) != 2:
        fails.append("a bare-list series did not round-trip")
    m5, _ = union({"_note": "keep me", "series": []}, {"series": [{"date": "d"}]})
    if m5.get("_note") != "keep me":
        fails.append("the wrapper's _note was lost")

    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ours"); ap.add_argument("--theirs"); ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--controls", action="store_true")
    a = ap.parse_args(argv)

    if a.controls:
        f = controls()
        for m in f:
            print(f"  ❌ {m}")
        print(f"  {'✅ all' if not f else '❌'} union controls "
              f"({6 - len(f)}/6 green)" if not f else "")
        return 1 if f else 0

    if not (a.ours and a.theirs and a.out):
        print("need --ours, --theirs and --out", file=sys.stderr)
        return 2
    #: controls run on every real invocation too: this resolves an
    #: unbackfillable capture, and a broken resolver must not touch it.
    f = controls()
    if f:
        print("union_series controls FAILED — refusing to merge: " + "; ".join(f),
              file=sys.stderr)
        return 2
    try:
        with open(a.ours) as fh:
            ours = json.load(fh)
        with open(a.theirs) as fh:
            theirs = json.load(fh)
        merged, rep = union(ours, theirs)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"union_series: {e}", file=sys.stderr)
        return 2
    with open(a.out, "w") as fh:
        json.dump(merged, fh, indent=2, sort_keys=False)
        fh.write("\n")
    print(json.dumps(rep, indent=2) if a.json else
          f"  union: ours {rep['ours']} + theirs {rep['theirs']} "
          f"-> {rep['merged']} rows ({rep['added_from_ours']} rescued)"
          + (f"  ⚠️ {len(rep['conflicting_keys'])} conflicting key(s)"
             if rep["conflicting_keys"] else ""))
    return 3 if rep["conflicting_keys"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
