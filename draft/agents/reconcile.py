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
import subprocess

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
    #: a node whose session died holds its dedupe key and counts as neither
    #: useful nor wasted — requeue it before anything else looks at the graph
    import datetime as _d
    #: BEFORE retry_stale, or a node that finished its work gets requeued and
    #: re-paid six hours later -- which is exactly what was queued up on
    #: 2027-01-02 for all four session-dispatched nodes (register 646).
    done += close_from_register(d, today, dry_run=dry_run)
    done += retry_stale(d, _d.datetime.now(_d.timezone.utc)
                        .isoformat(timespec="seconds"), dry_run=dry_run)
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


def _closed_on_a_branch(node_id: str) -> bool:
    """Did some branch already close this node? Read the GRAPH on the branch.

    ⚠️ THIS USED TO GREP COMMIT SUBJECTS FOR `"<id>: close node"` AND RETURNED
    FALSE FOR WORK THAT WAS GENUINELY DONE (register 609). D9 happened to write
    that subject, which is why the format was trusted; **nothing instructs an
    agent to use it**, and S23 -- which did its work, closed its node and pushed
    to `claude/agent-s23` -- titled its commit for the fix instead. So the one
    net standing between a branch-completed node and a second paid dispatch
    missed the first real case it saw.

    The branch's own `agent_graph.json` is authoritative and needs no format
    agreement: if any unmerged branch reads the node as finished, it is finished.
    The subject grep stays as a cheap first pass, because it costs one call and
    still catches the nodes that did use it.
    """
    import json as _json
    import subprocess

    def _git(*args, timeout=60):
        try:
            out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                                 text=True, timeout=timeout)
        except Exception:
            return None
        return out.stdout if out.returncode == 0 else None

    #: cheap pass first — the format D9 used, when an agent happens to use it
    hit = _git("log", "--all", "--oneline", "--grep",
               rf"{node_id}: close node", "-i", "--max-count=1")
    if hit and hit.strip():
        return True

    #: authoritative pass — what does the node say on each agent branch?
    refs = _git("for-each-ref", "--format=%(refname)",
                "refs/remotes/origin/claude/", "refs/heads/claude/")
    for ref in (refs or "").split():
        blob = _git("show", f"{ref}:draft/data/agent_graph.json", timeout=30)
        if not blob:
            continue
        try:
            nodes = _json.loads(blob).get("nodes", [])
        except Exception:
            continue
        for n in nodes:
            if n.get("id") == node_id and n.get("status") in ("closed", "refused"):
                return True
    return False


STALE_HOURS = 6
MAX_ATTEMPTS = 3


def stale_running(d: dict, now: str, hours: int = STALE_HOURS) -> list[dict]:
    """Nodes still reading `running` long after their session should have ended.

    ⛔ THE SECOND HALF OF THE SAME DESIGN FAILURE. `reconcile` was built because
    a reviewer reached the right verdict and skipped the command that records
    it. The identical thing happens one step earlier: **D9, R19 and R20 each did
    their work and filed a register row (579, 580, 578) and all three nodes
    still read `running`**, because closing a node is a bookkeeping command at
    the end of a turn and those get skipped.

    A node that nothing can retry is worse than one that was never dispatched:
    it holds its dedupe key, so the work cannot be re-offered, and it counts as
    neither useful nor wasted, so it is invisible to the yield measure.

    ⚠️ IT RETRIES RATHER THAN GUESSES AN OUTCOME. Reading a verdict out of a
    register row works for a review, which is told to write one of two words.
    There is no such word for ordinary work, and inferring `found` from the
    existence of a row would manufacture a finding for a node that may have
    filed a row saying it found nothing. Retrying costs a cheap turn and
    invents nothing; guessing an outcome poisons the only measure of whether
    this loop is worth running.
    """
    import datetime as dt

    cut = dt.datetime.fromisoformat(now) - dt.timedelta(hours=hours)
    out = []
    for n in d.get("nodes", []):
        if n.get("status") != "running":
            continue
        at = next((h.get("at") for h in reversed(n.get("history") or [])
                   if h.get("event") == "dispatched" and h.get("at")), None)
        #: a node dispatched before timestamps existed is stale by definition —
        #: it is at least as old as the commit that added them.
        if at and dt.datetime.fromisoformat(at) > cut:
            continue
        out.append({"id": n["id"], "stream": n.get("stream"), "at": at,
                    "attempts": int(n.get("attempts") or 0),
                    "title": (n.get("title") or "")[:60]})
    return out


#: ── CLOSING A NODE A *SESSION* RAN (register 646) ─────────────────────────
#:
#: close_from_runner.py closes a node from /tmp/node-outcome.txt plus whether
#: the tree changed. Both live inside the Actions runner, so they say nothing
#: about a node a SPAWNED SESSION ran: that session writes its outcome file in
#: its own container, which nobody ever reads. Measured on 2027-01-02: all FOUR
#: session-dispatched nodes did their work, filed a register row on main, and
#: left `running` -- and because retry_stale requeues a `running` node after
#: six hours, the next dispatch turn would have re-spawned all four and paid
#: twice for work already on main. Register 585 saw this at 4 of 7; the session
#: path is 4 of 4, because on that path there is no closer at all.
#:
#: The evidence a session DOES leave is its register row, which Rule 1b pushes
#: straight to main. So: a `running` node whose id is named at the START of a
#: row body is closed `found` -- the same conservative word close_from_runner
#: uses for a diff it cannot grade, which the dispatch prompt itself warns "may
#: undersell it". Deliberately NOT `shipped`: overstating an outcome corrupts
#: the one measurement that makes the loop improve.
#:
#: The 90-character window is the guard against a false positive: every one of
#: these rows names its node in the first clause ("R30 -- D9 CONFIRMED",
#: "/bank (S24, first phone check)", "S42: READ"), while a row that merely
#: mentions another node in passing does so in prose further in.
#: ⚠️ ONE SIGNAL WAS NOT ENOUGH, AND THE FIRST VERSION PROVED IT IN ONE RUN.
#: Matching the node id in the first 90 characters of a row body closed S43
#: against row 644 -- MY row -- because its body carries the note "renumbered
#: 642 -> 644 on 2027-01-02 by node S43". S43's actual row is 643. A window is
#: a heuristic; a heuristic that closes the wrong node records the wrong work
#: against the wrong generator, which is the measurement the whole loop runs on.
#:
#: So: TWO INDEPENDENT PATHS THAT CHECK EACH OTHER, which is what rule 3e asks
#: for in place of a single clean-looking read. (1) a commit subject on main of
#: the form `row <N> (<NODE>` -- the shape `file_register_row.js` prints and
#: every agent's commit follows -- and (2) row <N> actually present in the
#: register. Both must name the same row, or the node stays `running` and a
#: human looks at it.
COMMIT_ROW = re.compile(r"\brow (\d+) \(([A-Za-z]+\d+)\b")


def _commit_claims(limit: int = 60) -> dict:
    """{node_id: row_id} from commit subjects on main. Empty if git cannot answer."""
    try:
        out = subprocess.run(["git", "log", "--format=%s", f"-{limit}", "origin/main"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, OSError):
        #: ⚠️ NARROW ON PURPOSE. This was `except Exception` for one run, and it
        #: swallowed a NameError -- `subprocess` was not imported -- and returned
        #: an empty dict, which reads as "git answered, nothing matched". The
        #: function looked like it worked and closed nothing. That is register
        #: 390's shape exactly: a failure quietly converted into a benign empty
        #: result. A bug in this function must crash, not report "no claims".
        return {}
    claims = {}
    for row_id, node_id in COMMIT_ROW.findall(out):
        claims.setdefault(node_id, row_id)
    return claims


def closable_from_register(d: dict, register_path=None, claims=None) -> list[dict]:
    """`running` nodes whose row is on main AND whose own commit names that row."""
    path = pathlib.Path(register_path) if register_path else REGISTER
    try:
        text = pathlib.Path(path).read_text()
    except OSError:
        return []
    present = set(re.findall(r"^\|\s*(\d+)\s*\|", text, re.M))
    claims = _commit_claims() if claims is None else claims
    out = []
    for n in d.get("nodes", []):
        if n.get("status") != "running":
            continue
        row = claims.get(n["id"])
        if row and row in present:
            out.append({"id": n["id"], "register": row})
    return out


def close_from_register(d: dict, today: str, *, dry_run: bool = False) -> list[str]:
    """Close session-run nodes against the rows they filed. Runs BEFORE retry_stale."""
    from . import graph
    done = []
    by = {n["id"]: n for n in d.get("nodes", [])}
    for hit in closable_from_register(d):
        n = by[hit["id"]]
        if not dry_run:
            graph.close(d, n["id"], "found",
                        f"register row {hit['register']}",
                        note=("closed from its register row: the session did the work and "
                              "skipped the closing command, which is the session path's "
                              "standing failure mode (register 646). `found` is the "
                              "conservative reading and may undersell it."),
                        today=today)
        done.append(f"{n['id']}: running -> closed found (register row {hit['register']})")
    return done


def retry_stale(d: dict, now: str, *, dry_run: bool = False) -> list[str]:
    """Put a stale `running` node back in the queue, or give up on it honestly."""
    done: list[str] = []
    by = {n["id"]: n for n in d.get("nodes", [])}
    for s in stale_running(d, now):
        n = by[s["id"]]
        #: ⚠️ A NODE THAT THREE SESSIONS COULD NOT FINISH IS NOT A QUEUE
        #: PROBLEM, IT IS A NODE PROBLEM. Retrying for ever is how a loop
        #: becomes a treadmill: it would keep spending on the same node, keep
        #: its dedupe key held, and keep reporting progress.
        if s["attempts"] >= MAX_ATTEMPTS:
            if not dry_run:
                n["status"] = "closed"
                n["outcome"] = "refused"
                n.setdefault("history", []).append({
                    "date": now[:10], "at": now, "event": "closed",
                    "by": "reconcile",
                    "note": f"{s['attempts']} sessions were dispatched on this "
                            "and none closed it — the node is the problem, not "
                            "the queue",
                })
            done.append(f"{s['id']}: refused after {s['attempts']} attempts")
            continue
        #: ⛔ A NODE CLOSED ON AN UNMERGED BRANCH IS NOT A DEAD SESSION, AND
        #: REQUEUING IT WOULD PAY TWICE FOR FINISHED WORK. The graph is a file
        #: IN the repo, so a node its agent closed on `claude/agent-d9` still
        #: reads `running` on main until that branch merges. D9 did close its
        #: node -- commit a26f023a, "D9: close node (shipped, register 579)" --
        #: and the first version of this function would have sent the work out
        #: again. The fix is a merge, which is lane A's, not a retry.
        #: ⛔ A REVIEW WHOSE VERDICT IS ALREADY IN THE REGISTER HAS DONE ITS
        #: JOB. R19 and R20 each reached a verdict and wrote it down (registers
        #: 580 and 578) and neither closed its node, so both read `running`.
        #: Requeuing them would buy two sessions to re-derive reviews that are
        #: already written -- the exact double-pay this loop's dedupe exists to
        #: stop, arriving through the retry path instead.
        #:
        #: No heuristics are needed: a review node carries its subject in its
        #: dedupe key (`review:S7`), and `verdicts()` already reads which
        #: subjects have a recorded verdict. 578 names the SUBJECT and not the
        #: reviewer, so matching the row to the reviewer by text would have
        #: failed on exactly half of the real cases.
        subject = (n.get("dedupe_key") or "").split("review:")[-1] \
            if str(n.get("dedupe_key") or "").startswith("review:") else None
        if subject and subject in {v["node"] for v in verdicts()}:
            if not dry_run:
                n["status"] = "closed"
                n["outcome"] = "found"
                n.setdefault("history", []).append({
                    "date": now[:10], "at": now, "event": "closed",
                    "by": "reconcile",
                    "note": f"its verdict on {subject} is recorded in the "
                            "register; closed here because the reviewer did "
                            "not close its own node",
                })
            done.append(f"{s['id']}: closed `found` — its verdict on {subject} "
                        "is already in the register")
            continue
        if _closed_on_a_branch(s["id"]):
            done.append(f"{s['id']}: closed on an UNMERGED BRANCH — needs a "
                        "merge, not a retry")
            continue
        if not dry_run:
            n["status"] = "ready"
            n.pop("session_id", None)
            n.setdefault("history", []).append({
                "date": now[:10], "at": now, "event": "requeued",
                "by": "reconcile",
                "note": f"dispatched {s['at'] or 'before timestamps existed'} "
                        "and never closed; back in the queue",
            })
        done.append(f"{s['id']}: running -> ready (attempt {s['attempts']} "
                    "never closed)")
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
