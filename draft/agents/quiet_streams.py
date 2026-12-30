#!/usr/bin/env python3
# TERRITORY: A
"""Which work streams have gone quiet — printed for agent-loop.yml.

⚠️ THIS IS A FILE AND NOT A HEREDOC BECAUSE THE WORKFLOW WOULD NOT PARSE. A
`python3 - <<'PY'` block inside a `run: |` needs its body at column 0 while the
block scalar needs every line indented, and the two cannot both hold — the
first version of agent-loop.yml failed `yaml.safe_load` at the heredoc, which
is the same lesson `odds-capture.yml` already records in this repo ("two -m
flags, not a block scalar"). A workflow that does not parse fails SILENTLY:
GitHub simply never runs it, and nothing reports that.

`--all-live` instead prints ALL when every stream is producing, which is what
the close-the-issue step reads.
"""
from __future__ import annotations

import json
import pathlib
import sys

#: One definition, from the graph module — this file carried its own copy and
#: it went stale twice (see graph.WATCHED_STREAMS).
try:
    from agents.graph import WATCHED_STREAMS as STREAMS
except ImportError:  # run as a bare script from the repo root
    import sys as _sys, pathlib as _pl
    _sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))
    from agents.graph import WATCHED_STREAMS as STREAMS
STORE = pathlib.Path(__file__).resolve().parents[2] / "draft" / "data" / "agent_graph.json"


def live_streams() -> set[str]:
    if not STORE.exists():
        return set()
    d = json.loads(STORE.read_text())
    return {n["stream"] for n in d.get("nodes", [])
            if n.get("status") not in ("closed", "refused")}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = live_streams()
    if "--all-live" in argv:
        print("ALL" if all(s in live for s in STREAMS) else "")
        return 0
    if not STORE.exists():
        #: no graph at all is its own answer, and not the same as three quiet
        #: streams — the loop has never run here.
        print("graph")
        return 0
    print(",".join(s for s in STREAMS if s not in live))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
