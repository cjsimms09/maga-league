#!/usr/bin/env python3
"""Find workflows that VALIDATE one artifact and PUBLISH a different one.

⛔ THE SHAPE (registers 593, 594, 595, 596):

    step i   a gate runs tests against an artifact
    step j   a later step REWRITES that artifact        (j > i)
    step k   the rewritten artifact is committed/deployed (k > j)

The gate's verdict is about a file that no longer exists by step k. `draft-data.yml`
carried this for months — its gate is literally named "nothing untested is
published" and fourteen tools ran after it — and `fp-expert-ranks-capture.yml`
carried it on `public/expert_spread_2026.json`, which the war room fetches for its
expert-disagreement badge and `draft_day_consistency.js` marks `draft_critical`.

⚠️ REPORT-ONLY, DELIBERATELY, AND THAT IS NOT TIMIDITY. Detecting "this step
rewrites a published artifact" requires knowing what every tool writes, and the
first sweep that looked for this pattern got the KNOWN case wrong twice before it
got it right: once by matching validation vocabulary inside `#` comments, once
because the mutating step ends with a partial pytest that masked it. A heuristic
with that failure rate must not hold Cory's board hostage — this repo has already
measured what a permanently-red gate costs (CI sat red for three months and the
five real failures inside it went unread, register 588). So this prints and the
GO sweep reads it; it does not fail a build.

RUN:  python3 draft/tools/publish_gate_sweep.py [--controls] [--json]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows"

#: A step is a GATE if it runs tests. `exit 1` alone is too broad — nearly every
#: step has one — so a gate must actually invoke a test runner.
GATE = re.compile(r"\b(pytest|npm (run )?test|node --test|jest|vitest)\b")

#: A step COMMITS or DEPLOYS. `git add` on its own is not enough (a step can
#: stage and let a later step commit), so either verb counts and the sweep takes
#: the EARLIEST, which is the conservative direction: a wider window to look in.
COMMIT = re.compile(r"\bgit\s+(add|commit)\b|netlify\s+deploy|actions/deploy")

#: A step MUTATES a published artifact. Deliberately narrow: a redirect into a
#: published path, or an invocation of a tool this repo knows writes one. A
#: broad "runs any python" rule produced 66 hits, most of them noise, and a
#: finding nobody can triage is not a finding (rule 3i).
MUTATES = re.compile(
    r">\s*(public|draft/data)/\S+\.json"
    r"|\b(rederive_\w+|attach_\w+|rerank_\w+|alt_source_rankings|blended_projection"
    r"|source_boards|keeper_vorp_parity|conditional_value|playoff_sos"
    r"|variance_portfolio|prune_post_chain|emit_\w+|apply_\w+)\b")

#: Pairs already understood, with the reason. An entry here is a claim that the
#: shape is safe, not that it is absent — so each carries why.
KNOWN_OK = {
    "draft-data.yml": (
        "FIXED 2026-12-31 (register 595): a second gate, 'Acceptance gate on "
        "the SHIPPED board', now runs the full suite on the committed artifact. "
        "The first gate still grades the builder's board on the builder's terms, "
        "which is why BOTH exist and why this still matches the shape."),
    "fp-expert-ranks-capture.yml": (
        "FIXED 2026-12-31 (register 596): 'The RE-DERIVED artifact must pass the "
        "tests that read it' runs test_expert_spread_crosswalk.py, whose own "
        "subject is public/expert_spread_2026.json, between the re-derive and "
        "the commit."),
}


def _steps(job):
    return [s for s in (job.get("steps") or []) if isinstance(s, dict)]


def _body(step):
    """The step's shell body with comment lines removed.

    ⚠️ STRIPPING COMMENTS IS LOAD-BEARING. This repo's workflows carry long
    explanatory comments inside `run:` blocks, and a sweep that reads them
    matched the word 'gate' in the MUTATING step's comment and declared
    draft-data.yml clean. The known-positive control below exists because of it.
    """
    run = str(step.get("run") or "")
    return "\n".join(ln for ln in run.splitlines()
                     if not ln.strip().startswith("#"))


def scan_text(text, *, name="<memory>"):
    """-> list of findings for one workflow document."""
    try:
        doc = yaml.safe_load(text)
    except Exception as exc:  # noqa: BLE001 — an unparseable workflow is its own bug
        return [{"workflow": name, "error": f"unparseable: {exc}"}]
    if not isinstance(doc, dict):
        return []
    out = []
    for job_name, job in (doc.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        steps = _steps(job)
        kinds = []
        for i, st in enumerate(steps):
            b = _body(st)
            kinds.append((i, st.get("name") or f"step {i}",
                          bool(GATE.search(b)), bool(MUTATES.search(b)),
                          bool(COMMIT.search(b))))
        gates = [k for k in kinds if k[2]]
        if not gates:
            continue
        for g in gates:
            muts = [k for k in kinds if k[3] and k[0] > g[0]]
            if not muts:
                continue
            commits = [k for k in kinds if k[4] and k[0] > muts[0][0]]
            if not commits:
                continue
            out.append({"workflow": name, "job": job_name,
                        "gate": g[1], "mutation": muts[0][1],
                        "commit": commits[0][1],
                        "known_ok": KNOWN_OK.get(name)})
            break
    return out


def sweep():
    found = []
    for p in sorted(WF.glob("*.y*ml")):
        found += scan_text(p.read_text(), name=p.name)
    return found


# ── CONTROLS (rule 3e: a sweep that has never returned a positive has not been
#    tested, only run; and 3f, for the probe that was thrown away) ────────────
def controls(out=None):
    """`out` lets the caller send control chatter to stderr.

    ⚠️ THIS PARAMETER EXISTS BECAUSE THE FIRST WIRING WAS BROKEN AND THE
    KNOWN-NEGATIVE CAUGHT IT. `go_status.py` calls this tool with `--json` and
    parses stdout; controls printed their PASS lines to stdout first, so the
    parse failed and the GO sweep printed "did not report" — the alarm was
    installed and inert on its first run. Found by deleting a KNOWN_OK entry and
    checking the red actually reached the agenda, which it did not.
    """
    out = out or sys.stdout
    ok, fail = [], []

    def ck(label, cond):
        (ok if cond else fail).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=out)

    #: KNOWN POSITIVE ① — a synthetic workflow with the exact shape.
    pos = """
jobs:
  build:
    steps:
      - name: Gate
        run: pytest draft/tests -q
      - name: Rewrite
        run: python3 draft/tools/rederive_expert_spread.py
      - name: Commit
        run: git add public/x.json && git commit -m x
"""
    ck("KNOWN POSITIVE — the gate/mutate/commit shape is found",
       len(scan_text(pos, name="synthetic.yml")) == 1)

    #: KNOWN POSITIVE ② — the SAME shape with the mutation's intent written in a
    #: comment. This is the exact false negative the first sweep produced.
    commented = pos.replace("      - name: Rewrite\n        run: ",
                            "      - name: Rewrite\n        run: |\n"
                            "          # this is the acceptance gate, honestly\n          ")
    ck("KNOWN POSITIVE — comments inside run: do not hide the mutation",
       len(scan_text(commented, name="synthetic2.yml")) == 1)

    #: KNOWN NEGATIVE ① — the correct order: mutate, then gate, then commit.
    neg = """
jobs:
  build:
    steps:
      - name: Rewrite
        run: python3 draft/tools/rederive_expert_spread.py
      - name: Gate
        run: pytest draft/tests -q
      - name: Commit
        run: git add public/x.json
"""
    ck("KNOWN NEGATIVE — gate AFTER the mutation is not reported",
       scan_text(neg, name="good.yml") == [])

    #: KNOWN NEGATIVE ② — a gate with no mutation after it at all.
    ck("KNOWN NEGATIVE — a gate with nothing rewritten after it is not reported",
       scan_text("""
jobs:
  build:
    steps:
      - name: Gate
        run: pytest draft/tests -q
      - name: Commit
        run: git add public/x.json
""", name="plain.yml") == [])

    #: AND THE REAL ONE — the sweep must still find the two live instances, so a
    #: future refactor that silently stops matching them is caught.
    live = {f["workflow"] for f in sweep()}
    ck("KNOWN POSITIVE — the two real instances are still matched "
       f"(found {len(live)} workflow(s) with the shape)",
       {"draft-data.yml", "fp-expert-ranks-capture.yml"} <= live)

    print(f"\n  {len(ok)} passed, {len(fail)} failed", file=out)
    return not fail


def main(argv):
    if "--controls" in argv:
        return 0 if controls() else 1
    as_json = "--json" in argv
    #: with --json, stdout belongs to the JSON and nothing else
    if not controls(out=sys.stderr if as_json else sys.stdout):
        print("::warning::publish_gate_sweep controls failed — findings untrustworthy",
              file=sys.stderr if as_json else sys.stdout)
    found = sweep()
    if as_json:
        print(json.dumps(found, indent=1))
        return 0
    unexplained = [f for f in found if not f.get("known_ok") and not f.get("error")]
    print(f"\n== publish-gate sweep: {len(found)} workflow(s) match the shape, "
          f"{len(unexplained)} WITHOUT a recorded reason")
    for f in found:
        tag = "ok  " if f.get("known_ok") else "⚠️  "
        print(f"  {tag}{f['workflow']} [{f.get('job')}]")
        if f.get("error"):
            print(f"        {f['error']}")
            continue
        print(f"        gate:     {f['gate']}")
        print(f"        rewrites: {f['mutation']}")
        print(f"        commits:  {f['commit']}")
        if f.get("known_ok"):
            print(f"        reason:   {f['known_ok']}")
    if unexplained:
        print("\n  A workflow here validates one artifact and publishes another. "
              "Either add a gate after the last rewrite, or record why the shape "
              "is safe in KNOWN_OK with the reason.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
