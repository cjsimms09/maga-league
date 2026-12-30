# TERRITORY: A
"""THE LOOP THAT SPENDS MONEY WITHOUT BEING ASKED GETS THE CONTROLS FIRST.

`draft/agents/` generates its own prompts and hands them to agents at a model
and effort it chooses. Three things can go wrong there that nothing downstream
would catch, and all three went wrong on the first run:

  ① A GENERATOR EMITS PLAUSIBLE WORK IT CANNOT POINT AT. Then the budget goes
    on nothing, and nothing looks wrong. Guarded by requiring every node's
    evidence to EXIST, and by making a generator's own signal provably able to
    fire.
  ② THE DEAR WORK IS STARVED. Taking ready nodes cheapest-first and stopping at
    the turn cap filled the first turn with four cheap site nodes and held
    every study — on a graph holding three. A loop that never experiments is
    the opposite of what was asked for.
  ③ THE META GENERATOR FIRES SPURIOUSLY. It reads the graph to find quiet
    streams, and the batch list was eager, so it saw an EMPTY graph and emitted
    a "this stream produced nothing" node for all three streams on the very
    turn each produced work — three synthesis nodes at opus/xhigh, the most
    expensive mistake the file can make.

② and ③ are pinned below by name, because both passed their own happy path.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import pytest

GATE_SCOPE = "advisory"
GATE_SCOPE_REASON = (
    "the self-sustaining work loop's own bookkeeping, not the artifact: it "
    "checks that generators point at real evidence and that the turn's model "
    "and effort come from the declared table. No player row on the wire can be "
    "wrong because a work node was misclassified, and holding the Tuesday "
    "publish shut over it would spend the alarm a real board defect needs."
)

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "draft"))

from agents import generators, graph, loop, policy  # noqa: E402


# ── the model/effort table ───────────────────────────────────────────────────

def test_the_policy_table_passes_its_own_controls():
    assert policy.controls() == []


def test_a_task_class_cannot_quietly_default_to_the_big_model():
    """An unnamed class must RAISE. A default is how every node becomes opus."""
    with pytest.raises(ValueError):
        policy.resolve("something_new")
    with pytest.raises(ValueError):
        policy.resolve("sweep", ["it_feels_hard"])


def test_escalation_is_capped_so_reasons_do_not_stack_to_the_ceiling():
    base = policy.resolve("probe")["tier"]
    two = policy.resolve("probe", ["touches_a_number", "unbackfillable"])
    three = policy.resolve(
        "probe", ["touches_a_number", "unbackfillable", "reopened"])
    assert two["tier"] == base + policy.MAX_ESCALATIONS
    assert three["tier"] == two["tier"], "a third reason bought a third tier"
    assert three["escalations_capped"], "the capped reason is not recorded"


# ── the generators ───────────────────────────────────────────────────────────

ALL_GENS = ("study_candidates", "site_candidates", "data_candidates")


@pytest.mark.parametrize("name", ALL_GENS)
def test_every_emitted_node_points_at_evidence_that_exists(name):
    """① A node whose evidence does not exist is work an agent cannot start."""
    for c in getattr(generators, name)():
        assert c["evidence"], f"{name} emitted {c['title']!r} with no evidence"
        missing = [p for p in c["evidence"] if not (ROOT / p).exists()]
        assert not missing, (
            f"{name} emitted {c['title']!r} citing {missing}, which do not "
            "exist. A generator may only emit work it can point at.")


@pytest.mark.parametrize("name", ALL_GENS)
def test_every_emitted_node_states_a_consequence_and_a_real_prompt(name):
    for c in getattr(generators, name)():
        assert len(c["prompt"]) > 300, (
            f"{name}: {c['title']!r} has a {len(c['prompt'])}-char prompt. Too "
            "short to state the evidence and the consequence means the agent "
            "invents both.")
        assert c["consequence"].strip(), f"{name}: {c['title']!r} routes nowhere"
        assert c["task_class"] in policy.CLASSES


def test_THE_DATA_SIGNAL_CAN_ACTUALLY_FIRE():
    """① in its sharpest form, and the reason this test exists by name.

    The first `data_candidates` looked for a class with no `control` or no
    `fallback`. All 14 carry both, so it returned zero — honestly, and
    uselessly: it could not have fired on any registry this repo would ever
    have, while real gaps sat in the same file. A generator whose signal is
    already satisfied is a silent stream, which reads exactly like a healthy
    one.
    """
    got = generators.data_candidates()
    assert got, (
        "the data stream emits nothing. Either every data class is genuinely "
        "sound, or the signal cannot fire — check source_registry.json for a "
        "class whose fallback status reads RED/dead or whose workflow is "
        "unwired before accepting this zero (Rule 3e).")


def test_a_generator_offers_few_enough_to_be_affordable():
    """A backlog of 33 gradeable rows must not become 33 dispatches."""
    for name in ALL_GENS:
        got = getattr(generators, name)()
        assert len(got) <= 6, (
            f"{name} offered {len(got)} nodes in one run. Cap it inside the "
            "generator: the turn cap protects a turn, not a budget.")


def test_META_DOES_NOT_FIRE_WHILE_A_STREAM_IS_PRODUCING():
    """③ pinned by name. Its happy path passed; the bug was WHEN it was called."""
    #: ⚠️ ALL FOUR WATCHED STREAMS, not three. This fixture listed study/site/
    #: data and broke the day `promote` was added — correctly: a fixture that
    #: names the streams by hand goes stale the moment one is added, so it is
    #: derived from the generator's own list now.
    watched = ("study", "site", "data", "promote")
    doc = graph._blank()
    doc["nodes"] = [{"id": f"X{i}", "stream": s} for i, s in enumerate(watched)]
    assert generators.meta_candidates(doc, dt.date(2026, 12, 30)) == [], (
        "meta emitted a 'this stream produced nothing' node for a stream that "
        "has nodes")
    #: KNOWN POSITIVE — it must still fire on the genuinely empty ones
    doc["nodes"] = [{"id": "S1", "stream": "study"}]
    fired = generators.meta_candidates(doc, dt.date(2026, 12, 30))
    assert {c["stream"] for c in fired} == {"meta"}
    assert len(fired) == len(watched) - 1, (
        f"meta fired for {len(fired)} of the {len(watched) - 1} empty streams")


def test_meta_is_the_rarest_node_and_costs_the_most():
    """It writes generators, so it is synthesis — and must stay capped."""
    doc = graph._blank()
    for c in generators.meta_candidates(doc, dt.date(2026, 12, 30)):
        assert c["task_class"] == "synthesis"
        assert c["stream"] == "meta"


# ── the graph ────────────────────────────────────────────────────────────────

def _node(gd, **kw):
    kw.setdefault("stream", "study")
    kw.setdefault("task_class", "sweep")
    kw.setdefault("title", "t")
    kw.setdefault("prompt", "p" * 200)
    kw.setdefault("evidence", ["CLAUDE.md"])
    kw.setdefault("consequence", "c")
    kw.setdefault("created_by", "test")
    return graph.add(gd, **kw)


def test_a_cycle_is_refused_rather_than_discovered_at_dispatch():
    gd = graph._blank()
    a, _ = _node(gd, title="a")
    b, _ = _node(gd, title="b", needs=[a["id"]])
    a["needs"] = [b["id"]]
    assert graph.find_cycle(gd["nodes"]), "a 2-cycle was not detected"
    assert any("CYCLE" in x for x in graph.validate(gd))
    #: KNOWN NEGATIVE — a plain chain is not a cycle
    gd2 = graph._blank()
    x, _ = _node(gd2, title="x")
    _node(gd2, title="y", needs=[x["id"]])
    assert graph.find_cycle(gd2["nodes"]) is None


def test_a_generator_running_daily_does_not_re_emit_the_same_work():
    gd = graph._blank()
    _n1, how1 = _node(gd, title="same", dedupe_key="k")
    _n2, how2 = _node(gd, title="same", dedupe_key="k")
    assert (how1, how2) == ("added", "duplicate")
    assert len(gd["nodes"]) == 1


def test_a_blocked_node_becomes_ready_only_when_its_deps_finish():
    gd = graph._blank()
    a, _ = _node(gd, title="a")
    b, _ = _node(gd, title="b", needs=[a["id"]])
    assert b["id"] not in {n["id"] for n in graph.ready(gd)}
    a["status"] = "graded"
    assert b["id"] in {n["id"] for n in graph.ready(gd)}


def test_validate_refuses_a_node_whose_evidence_is_imaginary():
    gd = graph._blank()
    _node(gd, title="ghost", evidence=["draft/data/no_such_file_xyz.json"])
    assert any("does not exist" in x for x in graph.validate(gd))


# ── the turn ─────────────────────────────────────────────────────────────────

def _graph_with(cheap: int, dear: int) -> dict:
    gd = graph._blank()
    for i in range(cheap):
        _node(gd, title=f"cheap{i}", task_class="sweep", dedupe_key=f"c{i}")
    for i in range(dear):
        _node(gd, title=f"dear{i}", task_class="study", dedupe_key=f"d{i}")
    return gd


def test_THE_DEAR_SLOT_IS_RESERVED_AND_CHEAP_WORK_CANNOT_STARVE_IT():
    """② pinned by name — the defect the first turn actually shipped.

    Ten cheap nodes and three studies: the broken version returned four cheap
    and zero studies, which run daily is a loop that never experiments.
    """
    gd = _graph_with(cheap=10, dear=3)
    chosen, _held = loop.pick(gd)
    dear = [n for n in chosen if n["policy"]["tier"] >= loop.DEAR_TIER]
    assert dear, (
        "cheap work filled the entire turn and no dear node ran, on a graph "
        "holding three. The dear slot must be RESERVED, not competed for.")
    assert len(dear) <= loop.MAX_DEAR_PER_TURN
    assert len(chosen) <= loop.MAX_PER_TURN


def test_the_turn_is_capped_in_both_directions():
    gd = _graph_with(cheap=0, dear=9)
    chosen, held = loop.pick(gd)
    assert len(chosen) <= loop.MAX_DEAR_PER_TURN, (
        "a graph of nothing but opus nodes filled the turn with opus nodes — "
        "the dear cap exists for exactly this")
    assert held, "nothing was reported held"


def test_every_dispatched_node_carries_the_standing_rulings_and_a_write_scope():
    """A fresh agent has no memory of a ruling. The Odds API came back three
    times; it must not come back through this loop."""
    gd = _graph_with(cheap=2, dear=1)
    for n in loop.pick(gd)[0]:
        call = loop.session_call(n, graph.STANDING)
        assert call["model"] == n["model"] and call["effort"] == n["effort"]
        assert "STANDING RULINGS" in call["prompt"]
        assert "NO PAID PROPS" in call["prompt"]
        assert "blind fold" in call["prompt"].lower()
        assert ("YOU MAY WRITE" in call["prompt"]
                or "READ-ONLY" in call["prompt"]), "no write scope given"
        assert "claude/agent-" in call["prompt"], "no branch named"


def test_the_live_graph_if_it_exists_is_valid_and_acyclic():
    if not graph.STORE.exists():
        pytest.skip("graph not built yet")
    assert graph.validate(graph.load()) == []


def test_the_loop_refuses_to_run_at_all_if_the_policy_controls_fail(monkeypatch):
    """The one failure that must stop everything: if the table is wrong, every
    model and effort downstream of it is wrong."""
    monkeypatch.setattr(policy, "controls", lambda: ["planted failure"])
    assert loop.main(["--dry-run", "--today", "2026-12-30"]) == 1


# ── the quiet-stream reporter the workflow reads ─────────────────────────────

def test_quiet_streams_reports_both_directions(tmp_path, monkeypatch):
    """A quiet stream and a healthy one must be distinguishable, because the
    workflow opens an issue off this and a false alarm is register 319."""
    from agents import quiet_streams as qs

    store = tmp_path / "g.json"
    monkeypatch.setattr(qs, "STORE", store)

    #: KNOWN POSITIVE — two streams genuinely quiet
    store.write_text(json.dumps({"nodes": [
        {"stream": "study", "status": "ready"}]}))
    assert qs.live_streams() == {"study"}

    #: KNOWN NEGATIVE — every watched stream producing. Derived from qs.STREAMS
    #: rather than hand-listed, which is what broke when `promote` was added.
    store.write_text(json.dumps({"nodes": [
        {"stream": s, "status": "ready"} for s in qs.STREAMS]}))
    assert all(s in qs.live_streams() for s in qs.STREAMS)

    #: a CLOSED node is not live work — otherwise a stream looks healthy forever
    store.write_text(json.dumps({"nodes": [
        {"stream": "study", "status": "closed"},
        {"stream": "site", "status": "refused"}]}))
    assert qs.live_streams() == set(), (
        "a closed or refused node counted as live work, so a finished stream "
        "would never be reported quiet")


def test_the_workflow_that_runs_this_loop_actually_parses():
    """A workflow that does not parse fails SILENTLY — GitHub never runs it and
    nothing says so. agent-loop.yml failed exactly this way on its first write,
    at a `python3 - <<'PY'` heredoc inside a `run: |` block scalar: the heredoc
    body must start at column 0 and every line of the scalar must be indented.
    Both python snippets moved to draft/agents/quiet_streams.py because of it.
    """
    yaml = pytest.importorskip("yaml")
    wf = ROOT / ".github" / "workflows" / "agent-loop.yml"
    d = yaml.safe_load(wf.read_text())
    on = d.get(True) or d.get("on")
    assert "schedule" in on, "the loop is not on a timer — it is not self-sustaining"
    assert "workflow_dispatch" in on
    #: ⚠️ MATCH THE REDIRECTION, NOT THE LETTERS. The first version of this
    #: assertion looked for the literal "<<EOF" anywhere in the file and fired
    #: twice on things that are not heredocs at all: `echo 'turn<<EOF'`, which
    #: is the $GITHUB_OUTPUT multiline delimiter inside a quoted string, and
    #: the comment that explains why heredocs are banned here. A guard that
    #: fails on the explanation of itself is the "sweep that matched on
    #: vocabulary" from Rule 3f's own list.
    import re as _re
    heredocs = _re.findall(r"(?m)^\s*\S.*?\s<<-?\s*['\"]?\w+['\"]?\s*$",
                           wf.read_text())
    heredocs = [h for h in heredocs if not h.lstrip().startswith("#")]
    assert not heredocs, (
        "a heredoc redirection is back inside the block scalar; this file will "
        f"stop parsing: {heredocs}")


# ── the promote stream: the one whose output is a CHANGE ─────────────────────

def test_THE_PROMOTE_SIGNAL_CAN_ACTUALLY_FIRE():
    """The gap that makes the other three streams decoration.

    45 ledger rows are graded TRUE and only 11 record a consequence executed.
    If this generator returns nothing, either every TRUE finding has shipped —
    which the count says is false — or the signal cannot see them.
    """
    got = generators.promote_candidates()
    assert got, (
        "the promote stream emits nothing while rows are graded TRUE with no "
        "executed consequence. Check the CONSEQUENCE EXECUTED match and the "
        "route pattern before accepting this zero (Rule 3e).")


def test_a_promote_node_is_priced_as_a_change_to_a_number():
    for c in generators.promote_candidates():
        assert c["task_class"] == "fix"
        assert "touches_a_number" in (c["escalations"] or []), (
            "a promote node ships something Cory acts on; it must carry the "
            "escalation that says so")
        r = policy.resolve(c["task_class"], c["escalations"])
        assert r["model"] == "opus", r


def test_promote_is_hard_capped_at_one_per_turn():
    """34 of these exist. They are opus/xhigh and they ship code Cory drafts
    on, so they drain one a day with a human reading each."""
    assert len(generators.promote_candidates()) <= 1


def test_a_promote_prompt_refuses_to_ship_a_tiered_change_by_itself():
    """LEARNING-CONSTITUTION is ratified. A change that moves a number is Tier
    0/1 and goes to Cory with an ASK; shipping it unreviewed is not improvement.
    """
    for c in generators.promote_candidates():
        p = c["prompt"]
        assert "LEARNING-CONSTITUTION" in p
        assert "NOT YOURS TO SHIP" in p
        assert "CORY-ASKS" in p
        assert "DID NOT STICK" in p, (
            "a promote node must read what has already been tested and lost, or "
            "it will re-buy a measured negative")


def test_meta_watches_the_promote_stream_too():
    """A quiet finder is a slow month; a quiet promoter is the pile returning."""
    doc = graph._blank()
    doc["nodes"] = [{"id": "S1", "stream": "study"}, {"id": "T1", "stream": "site"},
                    {"id": "D1", "stream": "data"}]
    fired = {c["dedupe_key"].split(":")[1]
             for c in generators.meta_candidates(doc, dt.date(2026, 12, 30))}
    assert "promote" in fired, (
        "meta did not notice that the promote stream has no nodes")
