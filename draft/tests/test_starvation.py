"""The loop must notice when it stops experimenting.

⛔ WHAT THIS GUARDS (register 611). Cory asked on 2026-12-31 whether the loop was
testing projections and looking for edge; the answer was no, and the failure had
been named on the loop's FIRST DAY in register 571 — *"cheap work starved the
experiments to zero ... run daily that is a loop that never experiments, which
is the first thing Cory asked for"*. A fix was applied to the cap half, nothing
was built to verify it, and the same starvation returned through the sort key.

So the thing under test is not the arithmetic. It is that **the alarm fires on
the real failure and stays quiet on a healthy loop** — an alarm that is always
on becomes wallpaper (register 319) and an alarm that never fires is decoration.
"""

from __future__ import annotations

#: a red here means the LOOP is mis-prioritised, never that a player row is
#: wrong — the board does not read the agent graph at all.
GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "the agent loop's own work queue, not artifact contents: it reads "
    "draft/data/agent_graph.json and reports which streams have produced. It "
    "touches no board artifact and nothing it can say makes a player row wrong."
)

import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agents import starvation  # noqa: E402


def test_the_starvation_controls_pass():
    assert starvation.controls(), "starvation's own controls failed"


def test_it_fires_on_the_state_cory_had_to_point_out():
    """4 study nodes queued, none ever closed, while site ships."""
    g = {"nodes": [{"id": f"S{i}", "stream": "study", "status": "ready"}
                   for i in range(4)]
         + [{"id": "T1", "stream": "site", "status": "closed",
             "outcome": "shipped",
             "history": [{"event": "closed", "date": "2026-12-30"}]}]}
    m = starvation.measure(g, "2026-12-31")
    assert [x["stream"] for x in m["starved"]] == ["study"]
    assert "never once produced" in m["starved"][0]["why"]


def test_it_stays_quiet_on_a_healthy_loop():
    """The failure that matters most: an alarm that is always on is ignored."""
    g = {"nodes": [
        {"id": "S1", "stream": "study", "status": "ready"},
        {"id": "S2", "stream": "study", "status": "closed", "outcome": "found",
         "history": [{"event": "closed", "date": "2026-12-29"}]},
        {"id": "F1", "stream": "football", "status": "closed",
         "outcome": "shipped",
         "history": [{"event": "closed", "date": "2026-12-28"}]},
    ]}
    assert starvation.measure(g, "2026-12-31")["starved"] == []


def test_bookkeeping_streams_are_context_not_an_alarm():
    """Cory's priority is the point; `site` going quiet is a preference."""
    g = {"nodes": [{"id": f"T{i}", "stream": "site", "status": "ready"}
                   for i in range(4)]}
    m = starvation.measure(g, "2026-12-31")
    assert m["starved"] == []
    assert [x["stream"] for x in m["noted"]] == ["site"]


def test_a_stream_that_only_wastes_is_still_starved_of_results():
    g = {"nodes": [
        {"id": "S1", "stream": "study", "status": "ready"},
        {"id": "S2", "stream": "study", "status": "closed", "outcome": "wasted",
         "history": [{"event": "closed", "date": "2026-12-30"}]},
    ]}
    assert [x["stream"] for x in
            starvation.measure(g, "2026-12-31")["starved"]] == ["study"]


def test_the_json_path_keeps_its_controls_off_stdout():
    """register 596: a tool that prints controls into its own JSON ships inert.

    publish_gate_sweep did exactly this — go_status read 'did not report' and
    the alarm reached nobody — so this path is checked rather than assumed.
    """
    root = pathlib.Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, "draft/agents/starvation.py", "--json"],
                       cwd=root, capture_output=True, text=True, timeout=180)
    import json
    m = json.loads(r.stdout)          # must PARSE, not merely contain JSON
    assert "streams" in m and "starved" in m
    assert "PASS" in r.stderr, "controls should go to stderr under --json"


def test_go_status_actually_raises_the_red_and_does_not_just_print_it():
    """A finding that prints but never reaches the agenda is not a finding."""
    src = (pathlib.Path(__file__).resolve().parents[1]
           / ".." / "draft" / "tools" / "go_status.py").resolve()
    text = src.read_text()
    assert "starvation.py" in text, "go_status does not run the experiment check"
    i = text.index("starvation.py")
    window = text[i:i + 2000]
    assert "red.append" in window, (
        "go_status prints the starvation result but never appends it to `red`, "
        "so it would never appear on the agenda — which is how "
        "publish_gate_sweep shipped inert")
