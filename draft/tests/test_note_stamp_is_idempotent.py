# TERRITORY: A
"""A WRITER THAT STAMPS A NOTE MUST NOT RE-STAMP IT.

⛔ THE DEFECT, measured 2026-12-24. `draft/weekly_proj_snapshot.py` appends a
sentence to `proj_series.json`'s `_note` the first time it writes, guarded by

    if "in-season weekly" not in doc["_note"]:          # lowercase
        doc["_note"] += " IN-SEASON WEEKLY snapshots ..."   # UPPERCASE

A case-sensitive `in` against text the writer itself produces in a different
case can never match, so EVERY write re-appended the sentence. Replaying the
expression three times: 271 -> 485 -> 699 characters, the sentence present once,
twice, three times. Unbounded.

⛔ AND IT IS WHY CI WAS RED. The register-489 guard — "A TEST MUST NOT REWRITE A
COMMITTED DATA STORE" — reported `draft/data/proj_series.json` dirty on every
run for weeks and said nothing else. Four separate local reproductions came back
clean (every JS suite, every Python test file individually, the whole suite,
both deselected markers, the robot, the ratchet) because by then the committed
note already carried the sentence once, so the re-append produced no diff. The
write was still happening on every run; it was simply invisible. The cause only
became readable after that guard was made to print its own diff.

THE GENERAL RULE THIS PINS: a stamp is idempotent or it is churn. Any writer
that decides "have I already added this?" must compare the way it writes.
"""
from __future__ import annotations

import json
import pathlib
import re

GATE_SCOPE = "board"

ROOT = pathlib.Path(__file__).resolve().parents[2]
WRITER = ROOT / "draft" / "weekly_proj_snapshot.py"
SERIES = ROOT / "draft" / "data" / "proj_series.json"

#: the sentence the writer stamps, as it appears in the source
SENTENCE = "IN-SEASON WEEKLY snapshots"


def _stamp_block() -> str:
    src = WRITER.read_text()
    i = src.index('doc.setdefault("_note", "")')
    return src[i:i + 1600]


def test_THE_GUARD_COMPARES_THE_WAY_IT_WRITES():
    """The fix, pinned at the source rather than at an outcome.

    The appended text is upper-case; the membership test must therefore be
    case-insensitive (or compare the same case). A bare `in` against a
    lower-case needle is the bug.
    """
    block = _stamp_block()
    assert 'not in doc["_note"].lower()' in block or \
           'not in doc["_note"].casefold()' in block, (
        "the `_note` stamp's guard is case-sensitive again. The text it appends "
        "is upper-case, so a lower-case needle never matches its own output and "
        "the note grows by 214 characters per write. Compare with .lower()."
    )


def test_KNOWN_POSITIVE_the_broken_guard_really_does_grow_without_bound():
    """Rule 3f: reproduce the defect, so this file is not three statements that
    have only ever been shown to agree with each other."""
    add = (" IN-SEASON WEEKLY snapshots (source sleeper_weekly, keyed by week) "
           "are the ONLY input a January shadow-strategy replay cannot recover.")

    broken = "Preseason projection snapshots."
    for _ in range(3):
        if "in-season weekly" not in broken:          # the shipped bug
            broken = (broken + add).strip()
    assert broken.count(SENTENCE) == 3, (
        "the known-positive no longer reproduces the unbounded append — the "
        "fixture has drifted from the defect it is modelling"
    )

    fixed = "Preseason projection snapshots."
    for _ in range(3):
        if "in-season weekly" not in fixed.lower():   # the fix
            fixed = (fixed + add).strip()
    assert fixed.count(SENTENCE) == 1, "the fix does not stop at one stamp"


def test_the_live_note_carries_the_sentence_exactly_once():
    """The artifact itself. More than one is churn already committed."""
    if not SERIES.exists():
        return
    note = json.loads(SERIES.read_text()).get("_note") or ""
    n = note.count(SENTENCE)
    assert n <= 1, (
        f"proj_series.json's _note carries the stamp {n} times, so the "
        f"unbounded append has already been committed. Note is {len(note)} "
        "characters; collapse it to one sentence."
    )


def test_NO_OTHER_WRITER_STAMPS_A_NOTE_CASE_BLINDLY():
    """The ratchet, because this is a shape rather than one line.

    Any `if "<lower-case text>" not in <something>_note` that then appends
    upper-case text has the same defect. Scans the writers, not the whole tree.
    """
    offenders = []
    pat = re.compile(r'if\s+"([^"]+)"\s+not\s+in\s+([A-Za-z_\[\]"\.]*note[A-Za-z_\[\]"\.]*)\s*:',
                     re.I)
    for f in sorted((ROOT / "draft").rglob("*.py")):
        if "__pycache__" in f.parts or f.parts[-2] == "tests":
            continue
        src = f.read_text(errors="replace")
        for m in pat.finditer(src):
            needle, target = m.group(1), m.group(2)
            if ".lower()" in target or ".casefold()" in target:
                continue
            #: only an issue when the needle and the appended text can differ in
            #: case — i.e. the needle is not already what gets written
            tail = src[m.end():m.end() + 500]
            if needle.lower() in tail.lower() and needle not in tail:
                offenders.append(f"{f.relative_to(ROOT)}: "
                                 f'needle "{needle}" vs the text it appends')
    assert not offenders, (
        "a note stamp compares in a different case from the text it writes:\n  "
        + "\n  ".join(offenders)
        + "\nCompare with .lower(), or make the needle exactly what is written."
    )
