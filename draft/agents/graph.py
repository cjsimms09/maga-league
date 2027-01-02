#!/usr/bin/env python3
# TERRITORY: A
"""THE WORK GRAPH — nodes an agent can run, and what each one waits on.

Cory, 2026-12-30: *"agents -- loops -- graphs -- agents that build agents. I
want a loop where I don't have to do my own prompts ... this system needs to be
self sustaining and improving."*

── WHAT A NODE IS, AND WHY THE PROMPT LIVES IN IT ───────────────────────────

A node is one unit of work with the prompt already written. That is the whole
point: a generator reads the repo's own state and emits the prompt, so the loop
turns without anybody typing one. `draft/tools/projection_breadth.js --emit`
has been doing exactly this for one stream since September — it reads which
projection axes have no live arm and prints ledger-ready rows. It proved the
pattern and it covers ONE stream. This graph is that pattern for all three.

── THE THREE STREAMS, which are Cory's own words ────────────────────────────

  study    "experimenting new ways for advantages" — graded against a null.
  site     "improving league site interface".
  data     "looking for more data that's useful".

A fourth exists and is not a stream: `meta`. A meta node's job is to write a
new GENERATOR when a stream stops producing. That is the "agents that build
agents" half, and it is deliberately the rarest node in the graph — a system
that spends its time building tools to build tools is not improving.

── THE EDGES ────────────────────────────────────────────────────────────────

`needs` holds node ids. A node is READY when every id in `needs` is `graded` or
`closed`. Cycles are refused at write time, not discovered at dispatch: a cycle
is a loop that never turns, which is the one failure that looks exactly like a
quiet system.

── WHAT A NODE MAY NOT DO ───────────────────────────────────────────────────

Every node carries `writes`, the paths it is allowed to touch, and the
dispatcher puts that in the agent's prompt. A node with an empty `writes` is
read-only and says so. Nothing in this graph may write `main` directly for the
code streams — the repo's own rule — and `forbidden` names the standing rulings
every agent inherits, so a fresh session cannot rediscover a settled question.
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
STORE = ROOT / "draft" / "data" / "agent_graph.json"

STREAMS = ("study", "site", "data", "football", "fix", "promote",
           "review", "meta")

#: ⚠️ ONE DEFINITION OF "WHICH STREAMS ARE WATCHED", AND IT TOOK THREE BREAKS TO
#: LEARN THAT. `meta_candidates`, `quiet_streams` and the suite each carried
#: their own hand-written tuple, so adding `promote` broke two of them and
#: adding `football` broke a third — every time correctly, and every time
#: costing a fix. A list of streams written by hand in N places goes stale the
#: moment stream N+1 exists. `meta` is excluded because a meta node watching
#: itself is the nesting this system is explicitly built not to do.
WATCHED_STREAMS = tuple(s for s in STREAMS if s != "meta")
STATUSES = ("ready", "blocked", "running", "graded", "closed", "refused")

#: Every node inherits these. A fresh agent has no memory of a ruling, and the
#: repo has paid for that repeatedly — the Odds API alone came back three times.
STANDING = [
    "NO PAID PROPS, NO ODDS API, EVER. Cory 2026-09-01. Free sources only "
    "(Underdog, Bovada). Never propose a purchase.",
    "EVERY TOOL IS COMMISSIONER-ONLY. Cory 2026-09-02: owners get results, "
    "never tools. Do not re-ask.",
    "A NULL FROM A PROBE IS A BUG REPORT until the probe has returned a known "
    "positive (Rule 3e). Ship a known-positive AND a known-negative.",
    "A NUMBER IS NOT A FINDING until you have seen the distribution behind it "
    "(Rule 3i). Grep before asserting an absence.",
    "READ THE CONSTANT, NEVER THE PROSE. engine.js:826 is the only authority "
    "on a weight (register 5h, five instances).",
    "2023 is a BLIND FOLD for the props_weekly arm (draft/data/blind_folds.json). "
    "Do not read it.",
    "DO NOT BACKFILL a pre-kickoff artifact after the games are played (exp33). "
    "An absent week is lost, not recoverable.",
]

REQUIRED = ("id", "stream", "task_class", "title", "prompt", "evidence",
            "consequence", "needs", "writes", "created_by", "status")


def _blank() -> dict:
    return {
        "_territory": "TERRITORY: A — draft/agents/graph.py",
        "_what": "The work graph. Generators write nodes; the dispatcher runs "
                 "the ready ones at the model and effort draft/agents/policy.py "
                 "resolves from the node's task_class.",
        "_streams": {
            "study": "experimenting new ways for advantages, graded vs a null",
            "site": "improving league site interface",
            "data": "looking for more data that's useful",
            "fix": "DEFECT-REGISTER rows past their own recheck date whose "
                   "evidence is on disk. The repo's own list of what is broken "
                   "— 412 live rows, 343 overdue, 171 with the artifact still "
                   "there — which no other stream reads.",
            "football": "the substance Cory asked for on 2026-12-30 — teams, "
                        "coaches, usage, schedule — dispatched from "
                        "FUTURE-PROOF-2027's twelve-claim queue, skipping what "
                        "is graded and REFUSING what WHAT-STUCK records as "
                        "already measured dead.",
            "review": "adversarially re-check a closed node's central number. "
                      "Four agents self-reported and self-closed on the first "
                      "dispatch with nothing verifying a single claim, and this "
                      "repo has nine confident wrong probes from one evening on "
                      "record — an unverified loop that scales manufactures "
                      "plausible findings faster than anyone can disbelieve them.",
            "promote": "turn a finding that graded TRUE into a SHIPPED change. "
                       "The only stream whose output is a change rather than a "
                       "finding — 45 rows are TRUE and 11 record a consequence "
                       "executed, so without this the other three just grow "
                       "the pile.",
            "meta": "write a NEW generator when a stream stops producing — the "
                    "rarest node on purpose",
        },
        "_standing": STANDING,
        "next_id": 1,
        "nodes": [],
    }


def load() -> dict:
    if not STORE.exists():
        return _blank()
    d = json.loads(STORE.read_text())
    d.setdefault("nodes", [])
    d.setdefault("next_id", 1)
    return d


def save(d: dict) -> None:
    #: the standing rulings are refreshed from this module on every write, so a
    #: new ruling reaches every future agent without touching the store by hand
    d["_standing"] = STANDING
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(d, indent=1) + "\n")


def _ids(d: dict) -> set[str]:
    return {n["id"] for n in d["nodes"]}


def find_cycle(nodes: list[dict]) -> list[str] | None:
    """A cycle is a loop that never turns — refused at write time."""
    edges = {n["id"]: list(n.get("needs") or []) for n in nodes}
    state: dict[str, int] = {}
    stack: list[str] = []

    def walk(nid: str) -> list[str] | None:
        if state.get(nid) == 2:
            return None
        if state.get(nid) == 1:
            return stack[stack.index(nid):] + [nid]
        state[nid] = 1
        stack.append(nid)
        for dep in edges.get(nid, []):
            if dep in edges:
                hit = walk(dep)
                if hit:
                    return hit
        stack.pop()
        state[nid] = 2
        return None

    for nid in edges:
        hit = walk(nid)
        if hit:
            return hit
    return None


def validate(d: dict) -> list[str]:
    """Every reason a graph is not safe to dispatch from."""
    bad = []
    seen = set()
    for n in d["nodes"]:
        nid = n.get("id", "<no id>")
        missing = [k for k in REQUIRED if k not in n]
        if missing:
            bad.append(f"{nid}: missing {missing}")
            continue
        if nid in seen:
            bad.append(f"{nid}: duplicate id")
        seen.add(nid)
        if n["stream"] not in STREAMS:
            bad.append(f"{nid}: stream {n['stream']!r} not in {STREAMS}")
        if n["status"] not in STATUSES:
            bad.append(f"{nid}: status {n['status']!r} not in {STATUSES}")
        if not str(n["prompt"]).strip():
            bad.append(f"{nid}: empty prompt — the whole point is that the "
                       "prompt is already written")
        if len(str(n["prompt"])) < 120:
            bad.append(f"{nid}: prompt is {len(str(n['prompt']))} chars. A "
                       "prompt too short to state the evidence and the "
                       "consequence makes the agent invent both.")
        #: ⚠️ NO WRITE SCOPE => THE UNATTENDED RUN FAILS, not degrades.
        #: agent-execute.yml refuses the assembled prompt outright ("the prompt
        #: reached the agent without its write-scope"). S44 was filed with
        #: writes=[] on 2027-01-01 -- the only ready node of 22 without one --
        #: and it broke the 15:49Z run, which was the known-positive the tier-4
        #: unattended change had been waiting for. The runner was right; the
        #: node was malformed and nothing said so for a day. Checked HERE and
        #: not in add(), because 38 tests build partial nodes through add() on
        #: purpose, and validate() is what the live graph is asserted against.
        #: Register 647.
        if n.get("status") in ("ready", "running") and not (n.get("writes") or []):
            bad.append(f"{nid}: names no write scope — agent-execute.yml "
                       "refuses a prompt without one and the run fails. "
                       "Name the paths this work may change.")
        if not n.get("evidence"):
            bad.append(f"{nid}: names no evidence — a node whose agent has to "
                       "guess where to look is how the ledger's 59 "
                       "artifact-less rows happened")
        for p in n.get("evidence") or []:
            if not (ROOT / p).exists():
                bad.append(f"{nid}: evidence {p} does not exist")
        for dep in n.get("needs") or []:
            if dep not in seen and dep not in _ids(d):
                bad.append(f"{nid}: needs {dep}, which is not a node")
        if not str(n.get("consequence") or "").strip():
            bad.append(f"{nid}: no consequence route — a finding that routes "
                       "nowhere is the 'grade that moved nothing' Cory named")
    cyc = find_cycle(d["nodes"])
    if cyc:
        bad.append(f"CYCLE: {' -> '.join(cyc)}")
    return bad


def add(d: dict, *, stream: str, task_class: str, title: str, prompt: str,
        evidence: list[str], consequence: str, created_by: str,
        needs: list[str] | None = None, writes: list[str] | None = None,
        escalations: list[str] | None = None, dedupe_key: str | None = None):
    """Append a node. Returns (node, 'added'|'duplicate').

    `dedupe_key` is how a generator that runs daily does not re-emit the same
    work every day — the single most obvious way this loop would spend money on
    nothing.
    """
    from . import policy  # local: policy must not import graph

    key = dedupe_key or title
    for n in d["nodes"]:
        if n.get("dedupe_key") != key:
            continue
        #: still open — obviously do not emit it twice
        if n["status"] not in ("closed", "refused"):
            return n, "duplicate"
        #: ⚠️ AND A REFUSAL STICKS. A node the agent correctly declined — out of
        #: scope, a standing ruling, a Tier decision it may not take — would
        #: otherwise be re-emitted every single morning forever, which is the
        #: Odds API coming back three times, mechanised. A `wasted` premise
        #: sticks too: the question did not exist yesterday and will not exist
        #: today.
        #:
        #: ⛔ AND SO DOES A FINDING — THIS WAS A REAL DOUBLE-PAY BUG. The first
        #: version let `found` and `shipped` return "because the evidence
        #: underneath them moves", and it immediately re-emitted D8's
        #: season_projections work as D16 under the IDENTICAL dedupe key, three
        #: hours after D8 closed with register 575 answering it. The signal
        #: re-fires because the agent's finding did not update the registry it
        #: read — so the loop was about to buy the same sonnet investigation
        #: twice and get the same answer.
        #:
        #: A finding that keeps its signal alive is a CONSEQUENCE-NOT-EXECUTED
        #: problem (the `promote` stream's whole subject), not a reason to
        #: re-run the work. Only an honest `nothing` returns, because a null is
        #: the one verdict that genuinely expires when new evidence lands.
        if (n["status"] == "refused"
                or n.get("outcome") in ("refused", "wasted", "found", "shipped")):
            return n, "duplicate"

    res = policy.resolve(task_class, escalations)
    nid = f"{stream[0].upper()}{d['next_id']}"
    d["next_id"] += 1
    node = {
        "id": nid,
        "stream": stream,
        "task_class": task_class,
        "title": title,
        "prompt": prompt,
        "evidence": evidence,
        "consequence": consequence,
        "needs": list(needs or []),
        "writes": list(writes or []),
        "created_by": created_by,
        "dedupe_key": key,
        "status": "blocked" if needs else "ready",
        "model": res["model"],
        "effort": res["effort"],
        "policy": {k: res[k] for k in
                   ("tier", "base_tier", "escalations_applied", "why")},
        "history": [],
    }
    d["nodes"].append(node)
    #: ⛔ REFUSE AT THE DOOR, NOT AT THE NEXT TEST RUN (register 636 ③).
    #: `evidence` must be paths that EXIST -- `validate()` has always said so --
    #: but `add()` did not check, so a caller could append a node that makes the
    #: WHOLE graph invalid and learn about it only when somebody ran
    #: test_agent_loop. That is what happened filing S44: the entries read
    #: "draft/data/proj_series.json — 16 in-season weeks banked", a real path
    #: with prose after it, and "draft/backtest/standing_check.py:450", a path
    #: with a line number. Both are perfectly natural to write and neither is a
    #: file. An unattended generator doing this breaks the graph for every
    #: stream until a human notices, so the failure belongs here, named, loudly.
    missing = [e for e in (node.get("evidence") or []) if not (ROOT / e).exists()]
    if missing:
        raise ValueError(
            f"{node['id']}: evidence must be paths that exist, and these are not: "
            f"{missing}. A line number or a note after the path makes it a "
            "different string — put the explanation in `prompt`, the bare path here."
        )

    return node, "added"


#: ── HOW A NODE ENDS, AND WHY THE VOCABULARY IS THIS ─────────────────────────
#:
#: Cory, 2026-12-30: *"We need to make sure it's built to continually improve
#: and get better by any means."*
#:
#: A loop that cannot measure its own yield cannot improve — it can only run.
#: Until a node records what it PRODUCED, no generator is ever known to be
#: emitting waste, and the project's own oldest defect (45 rows graded TRUE, 11
#: with a consequence executed) is reproduced one level up.
#:
#: ⚠️ THE CRITICAL DISTINCTION, AND GETTING IT WRONG WOULD BREAK THE SCIENCE:
#: `nothing` IS A GOOD OUTCOME. A graded null is knowledge — this repo's whole
#: standard rests on it (Rule 3e, GRADING-POLICY, and every "we tested it and it
#: LOST" entry on WHAT-STUCK). A yield measure that punishes nulls would push
#: every generator toward work that looks productive, which is the one failure
#: mode worse than a quiet stream.
#:
#: What is NOT acceptable is `wasted`: the node's premise was wrong, so the
#: agent spent the budget discovering that the question did not exist. That is
#: the generator's fault and it is what yield has to measure.
OUTCOMES = {
    "shipped": "a change landed, or a Tier decision was filed for Cory with its "
               "proof. The only outcome that moves the model.",
    "found":   "a real finding recorded (a register row, a ledger grade) that "
               "something else can now act on.",
    "nothing": "ran honestly and the answer was no. A GOOD outcome — a graded "
               "null is knowledge, and a loop that treats it as failure will "
               "learn to manufacture positives.",
    "wasted":  "the premise was wrong: the file was not there, the claim had "
               "already shipped, the question did not exist. THE GENERATOR'S "
               "FAULT, and the only outcome yield counts against a signal.",
    "refused": "the agent correctly declined — out of scope, a standing ruling, "
               "or it needed a Tier decision it may not take.",
}


def close(d: dict, node_id: str, outcome: str, produced: str,
          note: str = "", today: str = "") -> dict:
    """End a node with a verdict and WHAT IT PRODUCED.

    `produced` must name something checkable — a register row, a ledger id, a
    commit, a path. "did some analysis" is not a product, and a loop that
    accepts it cannot tell work from motion.
    """
    if outcome not in OUTCOMES:
        raise ValueError(f"unknown outcome {outcome!r}. Known: {sorted(OUTCOMES)}")
    node = next((n for n in d["nodes"] if n["id"] == node_id), None)
    if node is None:
        raise KeyError(f"no node {node_id}")
    if outcome in ("nothing", "wasted", "refused") and not note:
        raise ValueError(
            f"{outcome!r} needs a note saying why — an unexplained null is "
            "indistinguishable from a broken probe (Rule 3e)")
    node["status"] = "refused" if outcome == "refused" else "closed"
    node["outcome"] = outcome
    node["produced"] = produced
    node.setdefault("history", []).append(
        {"date": today, "outcome": outcome, "produced": produced, "note": note})
    return node


def correct(d: dict, node_id: str, new_outcome: str, by: str, why: str,
            today: str = "") -> dict:
    """A REVIEW OVERTURNS A CLOSED NODE'S VERDICT, and the yield follows.

    ⛔ WITHOUT THIS, REVIEW IS COMMENTARY. A reviewer that disproves a finding
    and cannot change the record leaves the generator that produced it looking
    productive, so the loop keeps buying from a signal that is wrong — which is
    the precise shape of every "a grade that moved nothing" entry in this repo.

    The original verdict is NOT erased. It is kept in `history` with who
    overturned it and why, because a correction that destroys what it corrected
    makes the second mistake unauditable — and this project has already paid
    for a merge resolver that silently deleted 9,400 characters.
    """
    if new_outcome not in OUTCOMES:
        raise ValueError(f"unknown outcome {new_outcome!r}")
    if not why:
        raise ValueError("a correction needs its reason — an unexplained "
                         "overturn is indistinguishable from a second guess")
    node = next((n for n in d["nodes"] if n["id"] == node_id), None)
    if node is None:
        raise KeyError(f"no node {node_id}")
    if not node.get("outcome"):
        raise ValueError(f"{node_id} has no verdict to correct — it never closed")
    was = node["outcome"]
    node["outcome"] = new_outcome
    node["corrected_by"] = by
    node.setdefault("history", []).append(
        {"date": today, "event": "corrected", "was": was, "now": new_outcome,
         "by": by, "why": why})
    return node


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def by_id(d: dict) -> dict:
    return {n["id"]: n for n in d.get("nodes", [])}


def dispatch(d: dict, node_id: str, session_id: str, *, now: str | None = None) -> dict:
    """Mark a node running, STAMPED WITH A TIME.

    ⚠️ The first three dispatches recorded a DATE and no time, which made
    "stuck" unmeasurable: D9, R19 and R20 each did their work, filed a register
    row, and left their node reading `running` forever because the agent skipped
    the closing command. Nothing could tell those from a node dispatched ninety
    seconds ago, so nothing could retry them. A timestamp is what makes the
    difference legible, and `reconcile.retry_stale` is what acts on it.
    """
    node = by_id(d)[node_id]
    node["status"] = "running"
    node["session_id"] = session_id
    node["attempts"] = int(node.get("attempts") or 0) + 1
    node.setdefault("history", []).append({
        "date": (now or _now())[:10], "at": now or _now(),
        "event": "dispatched", "session_id": session_id,
        "attempt": node["attempts"],
        #: ⚠️ budget.spend() reads the model off the HISTORY ENTRY, not off the
        #: node, so omitting it here made the two nodes dispatched through
        #: Actions report `None: 2` in the spend breakdown — the loop could not
        #: say what it had spent its money on, which is the one question that
        #: report exists to answer.
        "model": node.get("model"), "effort": node.get("effort"),
    })
    return node


def orphaned_keys(d: dict, offered: set[str]) -> list[dict]:
    """Closed nodes whose dedupe key NO GENERATOR OFFERS ANY MORE.

    ⛔ THE HOLE THIS CLOSES, FOUND IN THE FIRST FULL CI RUN. A `wasted` or
    `refused` verdict is supposed to stick forever — that is the whole mechanism
    stopping a declined question from returning every morning. **But it sticks
    only to a KEY, and a generator rewrite silently changes keys.**

    S7 was overturned by review (register 580) and closed `wasted` under
    `asks:waiting-sweep`. Rewriting `site_candidates` renamed that signal's key
    to `cory-asks-triage`, so the identical work came straight back as S27 and
    dedupe could not see it. In this instance the re-emission was LEGITIMATE —
    the signal itself was broken and had just been fixed, so the work was
    genuinely different — but it was legitimate BY ACCIDENT, and the next rename
    will not be.

    This does not block anything: retiring a signal is a real thing to do. It
    makes the rename VISIBLE, so the choice is deliberate rather than silent.
    """
    #: ⚠️ ONLY DECLINED WORK. The first version reported every closed node whose
    #: key had vanished and two of its three hits were CORRECT retirements:
    #: `claim:K1` went because K1 was graded FALSE and its subject added to
    #: MEASURED_DEAD, and `design-review:2026-12` rolls over by month BY DESIGN.
    #: Reporting those teaches the reader to skip the list, which is register 319
    #: committed by the very tool meant to prevent it.
    #:
    #: The mechanism exists so DECLINED work does not return. A `shipped` or
    #: `found` key disappearing is the normal end of a finished question; only
    #: `wasted` and `refused` carry a verdict a rename would void.
    out = []
    for n in d.get("nodes", []):
        key = n.get("dedupe_key")
        if not key or key in offered:
            continue
        if n.get("outcome") not in ("wasted", "refused"):
            continue
        #: a key that carries its own period rolls over on purpose
        if re.search(r":\d{4}-\d{2}(-\d{2})?$", key):
            continue
        out.append({
            "id": n["id"], "stream": n.get("stream"), "key": key,
            "outcome": n.get("outcome"), "title": (n.get("title") or "")[:60],
        })
    return out


def unreviewed(d: dict) -> list[dict]:
    """Closed nodes whose central claim nobody has independently re-checked.

    Only `found` and `shipped` are reviewable: a `nothing` has no positive
    claim to overturn, and a `wasted` or `refused` node already reports that it
    produced nothing.
    """
    #: ⚠️ A NODE WITH A REVIEW ALREADY QUEUED IS NOT UNREVIEWED, and leaving it
    #: in blocked the whole queue: the dedupe key stopped a second review of the
    #: same node, so nothing ELSE got reviewed until the first one closed. One
    #: review a turn, head-of-line blocked forever — found by reading the list
    #: and noticing S7 was still in it after its reviewer existed.
    in_flight = {n["dedupe_key"].split(":", 1)[1]
                 for n in d["nodes"]
                 if n.get("stream") == "review"
                 and n.get("dedupe_key", "").startswith("review:")
                 and n["status"] not in ("closed", "refused")}
    return [n for n in d["nodes"]
            if n.get("outcome") in ("found", "shipped")
            and not n.get("reviewed")
            and n["stream"] != "review"
            and n["id"] not in in_flight]


def yield_report(d: dict) -> dict:
    """Per SIGNAL, what its nodes actually produced.

    Keyed by `created_by` — the generator function — because that is the thing
    that can be changed. A signal whose nodes keep coming back `wasted` is
    reading something that is not there.
    """
    per: dict[str, dict] = {}
    for n in d["nodes"]:
        if not n.get("outcome"):
            continue
        row = per.setdefault(n["created_by"], {k: 0 for k in OUTCOMES})
        row[n["outcome"]] += 1
    for sig, row in per.items():
        closed = sum(row.values())
        row["closed"] = closed
        #: value = it shipped or it found something actionable. A null is NOT
        #: counted against the signal; a wasted premise is.
        row["useful"] = row["shipped"] + row["found"]
        row["waste_rate"] = round(row["wasted"] / closed, 3) if closed else None
        row["useful_rate"] = round(row["useful"] / closed, 3) if closed else None
    return per


#: A signal is reviewed once it has this many closed nodes AND more than this
#: share of them were wasted premises. Both bars matter: a rate off two nodes is
#: noise, and this repo has a rule about exactly that (never read adjacent
#: numbers inside one SE as a finding).
YIELD_MIN_CLOSED = 5
YIELD_MAX_WASTE = 0.4


def low_yield_signals(d: dict) -> list[dict]:
    """Signals producing wasted premises often enough to be worth re-reading."""
    out = []
    for sig, row in yield_report(d).items():
        if row["closed"] >= YIELD_MIN_CLOSED and row["waste_rate"] > YIELD_MAX_WASTE:
            out.append({"signal": sig, **row})
    return sorted(out, key=lambda r: -r["waste_rate"])


#: ⭐ WHAT THE LOOP IS FOR, IN ORDER (Cory, 2026-12-31, verbatim: *"is loop also
#: working on testing projections and looking for edge? that is almost more
#: important"*). Tier 1 change: this reorders a decision surface.
#:
#: ⛔ WHY IT EXISTS. Within a tier this used to sort by node ID, so the dear
#: queue ran F · P · R · S — alphabetical. The dear slot moves ONE node a turn,
#: and the four `study` nodes sat at positions 8, 9, 10 and 11 of eleven BECAUSE
#: THEIR IDS BEGIN WITH "S". Grading P347 (115 days overdue) was eight turns
#: away and the scoreboard lever eleven, behind three overdue-register-row
#: chases and two reviews of other agents' claims. Measured, not inferred: the
#: `study` stream had 4 nodes ready and 0 ever closed, while `site` had closed 5.
#: The caps were never the bottleneck — the alphabet was.
STREAM_PRIORITY = {
    #: does the model get better? This is the whole point of the loop.
    "study": 0, "football": 0,
    #: a result already graded TRUE that never shipped — edge we have paid for
    #: and not collected, which is cheaper than edge we have not found yet.
    "promote": 1,
    #: what the model learns from
    "data": 2,
    #: verifying another agent's claim: protects the findings, finds none
    "review": 3,
    #: bookkeeping and surfaces. Real work, and it has already waited months —
    #: another week costs less than another week without a graded projection.
    "fix": 4, "site": 4,
}


def stream_rank(stream: str | None) -> int:
    """Lower runs first. An unknown stream sorts with the bookkeeping."""
    return STREAM_PRIORITY.get(stream or "", 4)


def ready(d: dict) -> list[dict]:
    """Nodes whose dependencies are all finished, cheapest first.

    ⚠️ CHEAPEST FIRST IS DELIBERATE. A dear node that depends on nothing will
    always look more interesting than a cheap one, and running it first is how
    a budget disappears before the sweeps that would have told you the dear
    node was pointless.

    ⚠️ AND WITHIN A TIER, BY WHAT THE WORK IS — never by id. See STREAM_PRIORITY.
    """
    done = {n["id"] for n in d["nodes"] if n["status"] in ("graded", "closed")}
    out = [n for n in d["nodes"]
           if n["status"] == "ready"
           or (n["status"] == "blocked" and all(x in done for x in n["needs"]))]
    return sorted(out, key=lambda n: (n["policy"]["tier"],
                                      stream_rank(n.get("stream")),
                                      n["id"]))


def main() -> int:
    d = load()
    bad = validate(d)
    if bad:
        print(f"⛔ {len(bad)} problem(s) — this graph is not safe to dispatch from:")
        for b in bad:
            print("   ·", b)
        return 1
    rdy = ready(d)
    by_stream: dict[str, int] = {}
    for n in d["nodes"]:
        by_stream[n["stream"]] = by_stream.get(n["stream"], 0) + 1
    print(f"work graph — {len(d['nodes'])} node(s), {len(rdy)} ready, no cycles")
    print("  by stream:", by_stream or "(empty)")
    for n in rdy[:12]:
        print(f"  → {n['id']:<5} {n['model']:<7}{n['effort']:<7} "
              f"{n['stream']:<6} {n['title'][:58]}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "draft"))
    raise SystemExit(main())
