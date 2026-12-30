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

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
STORE = ROOT / "draft" / "data" / "agent_graph.json"

STREAMS = ("study", "site", "data", "promote", "meta")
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
        if n.get("dedupe_key") == key and n["status"] not in ("closed", "refused"):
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
    return node, "added"


def ready(d: dict) -> list[dict]:
    """Nodes whose dependencies are all finished, cheapest first.

    ⚠️ CHEAPEST FIRST IS DELIBERATE. A dear node that depends on nothing will
    always look more interesting than a cheap one, and running it first is how
    a budget disappears before the sweeps that would have told you the dear
    node was pointless.
    """
    done = {n["id"] for n in d["nodes"] if n["status"] in ("graded", "closed")}
    out = [n for n in d["nodes"]
           if n["status"] == "ready"
           or (n["status"] == "blocked" and all(x in done for x in n["needs"]))]
    return sorted(out, key=lambda n: (n["policy"]["tier"], n["id"]))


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
