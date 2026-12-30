#!/usr/bin/env python3
# TERRITORY: A
"""READ THE VERDICT OUT OF THE ARTIFACT INSTEAD OF ASKING THE AGENT TO REPORT IT.

⛔ THE FAILURE THIS EXISTS FOR, MEASURED THE DAY REVIEW SHIPPED. Review node R19
re-checked S7, found a real misclassification, and wrote **"OVERTURNED"** into
register 580. It did not run `graph.correct`. So S7 still read `found`, the
generator that produced it kept its clean yield, and **the one mechanism that
makes this loop improve never saw the correction** — which is precisely what
the prompt's own words warned about: *"a review that cannot change the record
changes nothing."*

The agent read that, did the work, reached the right verdict, and skipped the
command. **That is not an agent failure, it is a design failure.** Any step that
depends on an agent voluntarily running a bookkeeping command at the end of its
turn will be skipped some fraction of the time, and the fraction is not small.

── THE RULE THIS REPO ALREADY LEARNED ───────────────────────────────────────

`ledger_triage.py` does not ask the lane that made a prediction whether it came
true — it reads the grade off the artifact. Same here: a review node's verdict
is in its register row, in words, and the loop can read it back. The voluntary
command stays in the prompt as the fast path; this is what catches the rest.

⚠️ IT ONLY ACTS ON AN EXPLICIT VERDICT. `OVERTURNED` and `CONFIRMED` are words
the prompt tells the reviewer to use, so finding one is evidence the reviewer
reached a verdict. A row with neither is left alone — guessing a verdict from
prose is how a correction gets applied to a node whose reviewer never reached
one, and an unjust `wasted` poisons the yield measure in the opposite
direction.
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
REGISTER = ROOT / "DEFECT-REGISTER.md"

#: A review row names the node it checked and its verdict. Both must be present.
#: ⚠️ THIS FILE'S ROWS SHOUT. Register 578 opens "**REVIEW OF D8 ...**" in full
#: capitals, and TWO separate patterns here missed it for that reason within
#: five minutes of each other — `of` written `OF`, then `review` written
#: `REVIEW`. The register's house style is a bold capitalised headline, so every
#: keyword match over it is case-folded, deliberately and in one place.
#:
#: The node ID is the exception: it is always `[A-Z]\d+`, and folding that would
#: let a token like `a1` in ordinary prose read as a node.
_KEY = re.I
_NODE = re.compile(r"\b(?:node|of)\s+([A-Z]\d{1,3})\b")
_NODE_KEY = re.compile(r"\b(?:node|of)\s+", _KEY)
_IS_REVIEW = re.compile(r"\breview(?:ed)?\b", _KEY)
_OVERTURNED = re.compile(r"\bOVERTURNED\b")
_CONFIRMED = re.compile(r"\bCONFIRMED\b")


def verdicts() -> list[dict]:
    """Review verdicts recorded in the register, as (register id, node, verdict)."""
    if not REGISTER.exists():
        return []
    out = []
    for line in REGISTER.read_text(errors="replace").splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|", line)
        if not m:
            continue
        #: only rows that are plainly a review of a loop node
        if not _IS_REVIEW.search(line[:400]):
            continue
        #: fold the keyword, keep the id case-sensitive
        head = line[:400]
        node = None
        #: ⚠️ NOT `m` — the outer `m` holds the register id and shadowing it
        #: here made `m.group(1)` raise on the inner match, which has no group.
        for kw in _NODE_KEY.finditer(head):
            tail = re.match(r"([A-Z]\d{1,3})\b", head[kw.end():])
            if tail:
                node = tail
                break
        if not node:
            continue
        over, conf = bool(_OVERTURNED.search(line)), bool(_CONFIRMED.search(line))
        #: ⚠️ A ROW CARRYING BOTH WORDS IS AMBIGUOUS, NOT A DOUBLE VERDICT. A
        #: review that confirms one claim and overturns another is a real thing
        #: to write and an impossible thing to apply automatically — leave it.
        if over == conf:
            continue
        out.append({"register": m.group(1), "node": node.group(1),
                    "verdict": "overturned" if over else "confirmed",
                    "quote": re.sub(r"\s+", " ", line)[:200]})
    return out


def apply(d: dict, today: str, *, dry_run: bool = False) -> list[str]:
    """Bring the graph into line with the verdicts the register already holds."""
    from . import graph

    done: list[str] = []
    by_id = {n["id"]: n for n in d.get("nodes", [])}
    for v in verdicts():
        node = by_id.get(v["node"])
        if node is None or not node.get("outcome"):
            continue
        #: mark it reviewed either way — that is what unblocks the review queue
        if not node.get("reviewed"):
            if not dry_run:
                node["reviewed"] = True
            done.append(f"{v['node']}: marked reviewed (register {v['register']})")
        if v["verdict"] == "overturned" and node["outcome"] != "wasted":
            if not dry_run:
                graph.correct(
                    d, v["node"], "wasted", "review",
                    f"overturned by the review in register {v['register']}; "
                    "applied by reconcile because the reviewer did not run "
                    "graph.correct itself", today=today)
            done.append(f"{v['node']}: {node['outcome'] if dry_run else 'found'}"
                        f" -> wasted (register {v['register']})")
    return done


def controls() -> list[tuple[bool, str]]:
    """Rule 3e. The known-positive is the real row this module was built for."""
    from . import graph

    out = []
    vs = verdicts()
    #: ① the row that motivated the module
    r580 = [v for v in vs if v["register"] == "580"]
    out.append((bool(r580) and r580[0]["node"] == "S7"
                and r580[0]["verdict"] == "overturned",
                "KNOWN POSITIVE — register 580 reads as S7 OVERTURNED (the row "
                "whose verdict never reached the graph)"))
    #: ② and the confirm, so it is not just matching the word OVERTURNED
    r578 = [v for v in vs if v["register"] == "578"]
    out.append((bool(r578) and r578[0]["verdict"] == "confirmed",
                "KNOWN POSITIVE — register 578 reads as CONFIRMED, so this is "
                "not simply matching one word"))

    #: ③ KNOWN NEGATIVE — a graph with no matching node must not be touched
    blank = graph._blank()
    out.append((apply(blank, "2026-12-30", dry_run=True) == [],
                "KNOWN NEGATIVE — verdicts about nodes this graph does not hold "
                "change nothing"))

    #: ④ KNOWN NEGATIVE — a confirm must NOT mark a node wasted
    g = graph._blank()
    g["nodes"].append({"id": "D8", "stream": "data", "created_by": "t",
                       "status": "closed", "outcome": "found", "history": []})
    apply(g, "2026-12-30")
    out.append((g["nodes"][0]["outcome"] == "found",
                "KNOWN NEGATIVE — a CONFIRMED verdict leaves the outcome alone "
                "and only marks it reviewed"))
    out.append((g["nodes"][0].get("reviewed") is True,
                "a confirmed node is marked reviewed, which is what unblocks "
                "the review queue"))
    return out


def main() -> int:
    import datetime as dt
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from agents import graph

    ok = True
    for passed, why in controls():
        print(("  ✅ " if passed else "  ❌ ") + why)
        ok &= passed
    d = graph.load()
    print("\nWOULD APPLY:")
    for line in apply(d, dt.date.today().isoformat(), dry_run=True) or ["  (nothing)"]:
        print("  " + line)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
