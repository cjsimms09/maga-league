"""A workflow that runs the SUITE needs the repository's history.

Register 637. `actions/checkout@v4` defaults to `fetch-depth: 1`, so the runner
gets one commit and no parents. Several suite arms read git — `HEAD~1` for the
independent reviewer, the branch graph and the git-not-mtime scoreboard in
test_agent_loop — and none of them can resolve in that checkout.

⚠️ THE DIAGNOSIS IS FROM 2026-08-17 AND LIVES IN ci.yml:88. It was applied to
ci.yml and NOT to self-audit.yml, which then ran the suite at depth 1 every day
for months: five failures, none reproducible on any developer's clone, because
a clone has every commit. This file is the guard that fix never got.

It checks SHAPE, not behaviour, which is why it is cheap enough to keep.
"""
from __future__ import annotations

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "CI checkout configuration, not artifact contents: a thin checkout makes the "
    "SUITE unrunnable, it cannot make a player row wrong."
)

import re
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"

#: pytest pointed at the tests DIRECTORY, not at one named file. A workflow that
#: runs `pytest draft/tests/test_one_thing.py` needs no history and must not be
#: dragged into a full fetch — which is why the count here is 5 and not the 40
#: a looser pattern reports.
SUITE_RUNNER = re.compile(r"pytest[^\n]*\bdraft/tests(?!/test_)\b")


def _suite_runners():
    return [f for f in sorted(WORKFLOWS.glob("*.yml"))
            if SUITE_RUNNER.search(f.read_text())]


def _fetches_full_history(path: Path) -> bool:
    """Read the actual `with.fetch-depth` off the checkout step.

    ⛔ THE FIRST VERSION OF THIS GUARD GREPPED FOR THE STRING "fetch-depth: 0"
    AND SO PASSED ON ITS OWN COMMENT. Every workflow fixed in register 637
    carries a comment EXPLAINING fetch-depth: 0, which contains that literal, so
    a workflow could mention the setting without setting it and the guard would
    wave it through. Caught by disabling the fix and watching the test pass --
    rule 3f, on the guard itself. It parses the YAML now.
    """
    import yaml
    doc = yaml.safe_load(path.read_text()) or {}
    for job in (doc.get("jobs") or {}).values():
        for step in (job or {}).get("steps") or []:
            uses = str((step or {}).get("uses") or "")
            if uses.startswith("actions/checkout"):
                depth = ((step.get("with") or {}).get("fetch-depth"))
                if str(depth) == "0":
                    return True
    return False


def test_every_workflow_that_runs_the_suite_fetches_full_history():
    thin = [f.name for f in _suite_runners() if not _fetches_full_history(f)]
    assert not thin, (
        f"these workflows run the suite at the default depth of 1: {thin}. "
        "Arms that read git history cannot resolve HEAD~1 there, so they fail in "
        "Actions and pass on every clone. See ci.yml:88. Add:\n"
        "    - uses: actions/checkout@v4\n      with:\n        fetch-depth: 0"
    )


def test_KNOWN_POSITIVE_the_pattern_actually_matches_the_known_runners():
    """Rule 3e: a guard that matches nothing passes forever and guards nothing."""
    names = {f.name for f in _suite_runners()}
    assert "ci.yml" in names and "self-audit.yml" in names, (
        f"the suite-runner pattern found {sorted(names)} — it no longer matches "
        "the two workflows that certainly do run the suite, so a thin one could "
        "be added without this test noticing"
    )


def test_KNOWN_NEGATIVE_a_single_file_runner_is_not_swept_in():
    """The other direction, so the fix is not simply 'fetch everything'."""
    assert not SUITE_RUNNER.search("run: python3 -m pytest draft/tests/test_x.py -q")
    assert SUITE_RUNNER.search("run: python3 -m pytest draft/tests tools -q")


@pytest.mark.parametrize("wf", [f.name for f in _suite_runners()])
def test_each_suite_runner_names_its_depth_explicitly(wf):
    """Named per workflow so a failure says WHICH one, not just how many."""
    assert _fetches_full_history(WORKFLOWS / wf)


def test_KNOWN_NEGATIVE_a_COMMENT_mentioning_the_setting_does_not_satisfy_it(tmp_path):
    """The defect this guard had on its first run, pinned so it cannot return."""
    f = tmp_path / "w.yml"
    f.write_text(
        "name: x\non: [push]\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - uses: actions/checkout@v4\n"
        "        # we should really set fetch-depth: 0 here one day\n"
        "      - run: python3 -m pytest draft/tests -q\n")
    assert SUITE_RUNNER.search(f.read_text()), "fixture is not even a suite runner"
    assert not _fetches_full_history(f), \
        "a comment mentioning fetch-depth: 0 satisfied the guard"


def test_KNOWN_POSITIVE_a_real_setting_does_satisfy_it(tmp_path):
    f = tmp_path / "w.yml"
    f.write_text(
        "name: x\non: [push]\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - uses: actions/checkout@v4\n"
        "        with:\n          fetch-depth: 0\n"
        "      - run: python3 -m pytest draft/tests -q\n")
    assert _fetches_full_history(f)
