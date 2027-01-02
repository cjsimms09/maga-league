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
import re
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
    watched = graph.WATCHED_STREAMS   # one definition, never hand-listed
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
    """⚠️ APPENDS DIRECTLY INSTEAD OF THROUGH add() (register 636 ③).

    add() now refuses imaginary evidence at the door, so routing this through it
    would test the new guard and stop testing validate() -- and validate()'s
    check still earns its place: add() can only see the evidence AS IT IS FILED,
    while a file can be deleted, renamed or moved long afterwards, and a graph
    can be hand-edited. These are two different checks on the same rule, and the
    second one is the only one that ever sees the later state.
    """
    gd = graph._blank()
    node, _ = _node(gd, title="ghost")
    node["evidence"] = ["draft/data/no_such_file_xyz.json"]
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


# ── outcomes and yield: the loop measuring its own work ──────────────────────

def test_A_NULL_IS_NOT_COUNTED_AS_WASTE():
    """The distinction the whole yield measure rests on.

    A graded null is knowledge — Rule 3e, GRADING-POLICY, and every "we tested
    it and it LOST" entry on WHAT-STUCK. A yield measure that punished nulls
    would teach every generator to emit work that looks productive, which is
    worse than a quiet stream. Only a WASTED premise counts against a signal.
    """
    gd = graph._blank()
    for i in range(4):
        _node(gd, title=f"n{i}", dedupe_key=f"n{i}", created_by="sig")
    ids = [n["id"] for n in gd["nodes"]]
    graph.close(gd, ids[0], "nothing", "no effect, CI [-0.1, 0.1]", note="honest null")
    graph.close(gd, ids[1], "nothing", "no effect", note="honest null")
    graph.close(gd, ids[2], "found", "DEFECT-REGISTER row (synthetic fixture)")
    graph.close(gd, ids[3], "shipped", "commit abc123")
    row = graph.yield_report(gd)["sig"]
    assert row["waste_rate"] == 0.0, (
        "honest nulls were counted as waste — a generator would learn to "
        "manufacture positives")
    assert row["useful"] == 2


def test_a_wasted_premise_IS_counted_against_the_signal():
    gd = graph._blank()
    for i in range(5):
        _node(gd, title=f"w{i}", dedupe_key=f"w{i}", created_by="badsig")
    for n in gd["nodes"]:
        graph.close(gd, n["id"], "wasted", "n/a", note="the file was not there")
    assert graph.yield_report(gd)["badsig"]["waste_rate"] == 1.0
    low = graph.low_yield_signals(gd)
    assert [r["signal"] for r in low] == ["badsig"]


def test_low_yield_needs_enough_closed_nodes_to_be_a_finding():
    """This repo's own rule: never read a rate off two observations."""
    gd = graph._blank()
    for i in range(2):
        _node(gd, title=f"t{i}", dedupe_key=f"t{i}", created_by="thin")
    for n in gd["nodes"]:
        graph.close(gd, n["id"], "wasted", "n/a", note="why")
    assert graph.low_yield_signals(gd) == [], (
        "a 100% waste rate off two nodes was reported as a finding")


def test_an_unexplained_null_is_refused():
    """An unexplained null is indistinguishable from a broken probe."""
    gd = graph._blank()
    n, _ = _node(gd, title="x", dedupe_key="x")
    with pytest.raises(ValueError):
        graph.close(gd, n["id"], "nothing", "n/a")          # no note
    with pytest.raises(ValueError):
        graph.close(gd, n["id"], "invented_outcome", "p", note="w")


def test_A_REFUSED_NODE_DOES_NOT_COME_BACK_FOREVER():
    """The Odds API returned three times. A node the agent correctly declined
    must not be re-emitted every morning."""
    gd = graph._blank()
    n, how = _node(gd, title="declined", dedupe_key="dk")
    assert how == "added"
    graph.close(gd, n["id"], "refused", "n/a", note="standing ruling")
    _n2, how2 = _node(gd, title="declined", dedupe_key="dk")
    assert how2 == "duplicate", "a refused node was re-emitted"
    #: and a wasted premise sticks too — the question did not exist yesterday
    gd2 = graph._blank()
    m, _ = _node(gd2, title="ghost", dedupe_key="gk")
    graph.close(gd2, m["id"], "wasted", "n/a", note="premise was false")
    assert _node(gd2, title="ghost", dedupe_key="gk")[1] == "duplicate"
    #: KNOWN NEGATIVE — an honest null MAY return, because its evidence moves
    gd3 = graph._blank()
    k, _ = _node(gd3, title="again", dedupe_key="ak")
    graph.close(gd3, k["id"], "nothing", "no effect", note="honest null")
    assert _node(gd3, title="again", dedupe_key="ak")[1] == "added", (
        "an honest null can never be re-asked, so the loop can never "
        "re-measure anything as the data grows")


# ── the football stream: the substance, minus what is already dead ───────────

def test_FOOTBALL_REFUSES_WHAT_IS_ALREADY_MEASURED_DEAD():
    """Cory named pace of play. Pace of play is WHAT-STUCK #8 — tested as a
    draft signal AND a weekly tilt, and lost. Queueing it would spend opus
    re-buying a negative this repo already paid for.
    """
    assert "pace" in generators.MEASURED_DEAD
    titles = " ".join(c["title"].lower() for c in generators.football_candidates())
    assert "pace" not in titles, (
        "a pace claim was queued; WHAT-STUCK #8 already measured it dead")


def _queue_of(tmp_path, monkeypatch, claim):
    (tmp_path / "FUTURE-PROOF-2027.md").write_text(
        f"| K99 | {claim} | nflverse pbp | medium |\n")
    monkeypatch.setattr(generators, "ROOT", tmp_path)
    return [c["dedupe_key"] for c in generators.football_candidates()]


@pytest.mark.parametrize("claim", [
    #: K1's own words, ungraded: the old exception let exactly this through
    "Pass-rate-over-expectation + pace (team context) improve weekly WR/TE start/sit",
    "Pass rate over expected lifts weekly receiver projections",
    "Team PROE breaks ties between two startable tight ends",
])
def test_a_REWORDED_pass_rate_claim_is_refused(tmp_path, monkeypatch, claim):
    """P384 graded it FALSE. K1 is skipped because its row says GRADED, which
    does nothing for a new row asking the same question in other words."""
    assert _queue_of(tmp_path, monkeypatch, claim) == []


@pytest.mark.parametrize("claim", [
    "Coaching/OC change resets a team's target distribution",
    "Handcuff value in THIS league: the wire supplies RB2s free",
])
def test_the_dead_list_does_not_refuse_a_LIVE_claim(tmp_path, monkeypatch, claim):
    """KNOWN NEGATIVE: a list that refuses everything passes the test above."""
    assert _queue_of(tmp_path, monkeypatch, claim) == ["claim:K99"]


def test_football_skips_a_claim_the_queue_records_as_graded():
    """K4 and K9 graded on 2026-12-24 and the queue did not know for six days.
    A generator that cannot see a grade re-runs finished science."""
    ids = {c["dedupe_key"] for c in generators.football_candidates()}
    assert "claim:K4" not in ids, "K4 is graded TRUE (P371) and was re-queued"
    assert "claim:K9" not in ids, "K9 is graded FALSE (P372) and was re-queued"


def test_a_football_node_tells_its_agent_to_read_what_already_lost():
    for c in generators.football_candidates():
        assert "DID NOT STICK" in c["prompt"]
        assert "blind_folds" in c["prompt"] or "BLIND FOLD" in c["prompt"]
        assert "CONSTRUCTED NULL" in c["prompt"].upper()
        #: and it must write the verdict BACK to the queue, or the next
        #: generation re-queues it
        assert "FUTURE-PROOF-2027.md" in c["consequence"]


def test_football_is_capped_and_priced_as_a_study():
    got = generators.football_candidates()
    assert len(got) <= 1, "twelve opus studies in one morning is a bill"
    for c in got:
        assert c["task_class"] == "study"
        assert policy.resolve(c["task_class"], c["escalations"])["model"] == "opus"


# ── the fix stream: the register, which nothing else reads ───────────────────

def test_THE_FIX_SIGNAL_CAN_ACTUALLY_FIRE():
    """A zero here means the signal cannot see the repo's own list of what is
    broken."""
    got = generators.fix_candidates(dt.date(2026, 12, 30))
    assert got, (
        "the fix stream emits nothing while DEFECT-REGISTER carries overdue "
        "rows whose evidence is on disk — check the recheck-date parse against "
        "register_recheck_check.js's own pattern before accepting this zero")


def _fix_emits(tmp_path, monkeypatch, status: str) -> bool:
    """Does an overdue row with this status cell get dispatched? The body says
    "open" in prose, which is what used to make every row look live."""
    (tmp_path / "draft" / "config").mkdir(parents=True, exist_ok=True)
    voc = "draft/config/register_status_vocabulary.json"
    (tmp_path / voc).write_text((ROOT / voc).read_text())
    (tmp_path / "evidence.json").write_text("{}")
    (tmp_path / "DEFECT-REGISTER.md").write_text(
        "| 7 | see `evidence.json`; it does not belong in an open defect row "
        f"| **A** | {status} | do it. recheck 08-19 |\n")
    monkeypatch.setattr(generators, "ROOT", tmp_path)
    return bool(generators.fix_candidates(dt.date(2026, 12, 30)))


@pytest.mark.parametrize("status", [
    "✅ CLOSED 08-18",                                          # row 28
    "✅ **CLOSED 08-19 (A) — the answer was already in this cell**",  # row 45
    "✅ RESOLVED — best-of-K gates; runner-up statistic open",   # row 544
])
def test_KNOWN_NEGATIVE_a_closed_row_is_never_dispatched(
        tmp_path, monkeypatch, status):
    """F12 and F13 were both dispatched on rows closed in August."""
    assert not _fix_emits(tmp_path, monkeypatch, status)


@pytest.mark.parametrize("status", [
    "🟠 OPEN",
    "🟡 OPEN — the PROSE half is closed, the MECHANISM half is not",  # row 88
    "🔴 ⏳ WAITING ON CORY (A14)",                               # row 76
    "✅ BUILT",            # row 50 — work claimed, row never closed
    "🔴 REOPENED 09-04 (E) — fix exists, unmerged",             # row 466
])
def test_KNOWN_POSITIVE_a_row_that_is_not_closed_still_is(
        tmp_path, monkeypatch, status):
    assert _fix_emits(tmp_path, monkeypatch, status)


def test_the_live_register_no_longer_offers_a_closed_row():
    """Row 45 is closed and was the generator's second pick on 2026-12-31."""
    keys = [c["dedupe_key"] for c in
            generators.fix_candidates(dt.date(2026, 12, 31))]
    assert "register:45" not in keys, keys


def test_a_fix_node_only_fires_on_a_row_whose_evidence_exists():
    for c in generators.fix_candidates(dt.date(2026, 12, 30)):
        missing = [p for p in c["evidence"] if not (ROOT / p).exists()]
        assert not missing, f"{c['title']}: cites {missing}"


def test_a_fix_node_is_told_to_verify_the_premise_first():
    """Five of six premises handed to one lane were wrong and none was a
    measurement error. A false premise IS the finding."""
    for c in generators.fix_candidates(dt.date(2026, 12, 30)):
        p = c["prompt"]
        assert "VERIFY THE ROW'S PREMISE" in p
        assert "If the premise is false" in p or "premise is false" in p
        assert "NO ROUTING" in p, "an agent could defer this to another lane"
        #: and it must know which words actually close a row
        assert "not terminal" in c["consequence"].lower()


def test_fix_prices_a_number_touching_row_higher_than_a_hygiene_row():
    """The register holds both; pricing them the same wastes opus on hygiene."""
    r_num = policy.resolve("fix", ["touches_a_number"])
    r_hyg = policy.resolve("probe", None)
    assert r_num["tier"] > r_hyg["tier"]
    assert r_num["model"] == "opus" and r_hyg["model"] == "sonnet"


def test_fix_is_capped_and_takes_the_oldest_first():
    got = generators.fix_candidates(dt.date(2026, 12, 30))
    assert len(got) <= 2
    days = [int(re.search(r"(\d+)d past", c["title"]).group(1)) for c in got]
    assert days == sorted(days, reverse=True), (
        "the fix stream is not taking the oldest row first — a row overdue by "
        "133 days has outlasted every mechanism built to chase it")


# ── agents that create agents, when a node says what it needed ───────────────

def test_META_BUILDS_A_CAPABILITY_ONLY_WHEN_A_NODE_ASKED_FOR_ONE():
    """Cory: "agents that create other agents when needed to solve problems."

    The gate is a node that ALREADY RAN, spent its budget and named the missing
    thing — not "this looks hard". Otherwise a football project becomes a
    framework project.
    """
    doc = graph._blank()
    doc["nodes"] = [{"id": f"X{i}", "stream": s, "created_by": "t"}
                    for i, s in enumerate(graph.WATCHED_STREAMS)]
    base = len(generators.meta_candidates(doc, dt.date(2026, 12, 30)))
    assert base == 0, "meta fired with every stream producing"

    #: KNOWN POSITIVE — a node that stopped and said what it needed
    doc["nodes"].append({
        "id": "D99", "stream": "data", "created_by": "t", "outcome": "refused",
        "history": [{"note": "needs a store: per-team weekly coaching changes"}]})
    fired = generators.meta_candidates(doc, dt.date(2026, 12, 30))
    assert len(fired) == 1, f"meta did not build the asked-for capability: {fired}"
    assert "coaching" in fired[0]["title"]
    assert "smallest thing" in fired[0]["prompt"].lower()

    #: KNOWN NEGATIVE — a refusal that names nothing must NOT spawn a builder
    doc["nodes"][-1]["history"] = [{"note": "out of scope for this node"}]
    assert generators.meta_candidates(doc, dt.date(2026, 12, 30)) == [], (
        "meta spawned a tool-builder off a refusal that named no capability — "
        "that is how a football project becomes a framework project")


def test_A_DISPATCHED_NODE_IS_TOLD_TO_CLOSE_ITSELF():
    """The loop cannot improve on work it never hears back about.

    The first dispatch (2026-12-30) ran four nodes that all produced real
    findings — register 573/574/575/576 — and every one stayed `running`,
    because nothing told the agent to close it. The yield measure had no input
    at all until a human closed them by hand, which is the thing this whole
    system exists not to need.
    """
    gd = _graph_with(cheap=1, dear=0)
    n = loop.pick(gd)[0][0]
    p = loop.session_call(n, graph.STANDING)["prompt"]
    assert "CLOSE YOUR OWN NODE" in p
    assert "graph.close" in p
    assert f"'{n['id']}'" in p, "the node's own id is not in its close command"
    #: every outcome word must be offered, or an agent picks the nearest one
    for word in graph.OUTCOMES:
        assert f"`{word}`" in p, f"outcome {word} not explained to the agent"
    #: and the honesty pressure on `wasted`, which is the measured one
    assert "BE HONEST ABOUT `wasted`" in p
    #: and the exact phrasing meta needs to build a capability
    assert "needs a store:" in p, (
        "the agent is not told the phrasing that triggers capability-building, "
        "so a node blocked on a missing store asks for nothing")


# ── the objective function ──────────────────────────────────────────────────

def test_THE_LOOP_HAS_AN_OBJECTIVE_FUNCTION_AT_ALL():
    """Measured 2026-12-30: ZERO of the six streams referenced the draft
    outcome. The loop was busy and not accountable — every stream answering to
    its own signal and none to whether Cory drafts better."""
    from agents import scoreboard
    s = scoreboard.read(dt.date(2026, 12, 30))
    assert s["available"], s.get("why")
    assert s["shipped_mean_rank"] is not None, (
        "no shipped mean rank — the loop cannot say whether the thing it exists "
        "to move has moved")
    ok, why = scoreboard.verdict(s)
    assert ok, why


def test_the_scoreboard_is_printed_on_every_turn():
    """A scoreboard nobody reads is a scoreboard nobody is accountable to."""
    src = (ROOT / "draft" / "agents" / "loop.py").read_text()
    assert "scoreboard.report" in src
    assert src.index("scoreboard.report") < src.index("GENERATED"), (
        "the objective function is printed below the work; it goes above it")


def test_REWEIGHTING_IS_REFUSED_BECAUSE_IT_IS_A_CLOSED_QUESTION():
    """Six configurations measured, every paired CI spanning zero. A node that
    queues another weight arm spends opus on a settled question."""
    assert "reweight" in generators.MEASURED_DEAD
    assert "register 317" in generators.MEASURED_DEAD["reweight"]
    #: and the scoreboard must say so rather than presenting the best arm as an
    #: improvement waiting to be taken
    from agents import scoreboard
    s = scoreboard.read(dt.date(2026, 12, 30))
    assert s["best_vs_shipped_is_distinguishable"] is False
    assert "spans zero" in s["best_vs_shipped_note"]


def test_the_scoreboard_reads_git_not_mtime():
    """A fresh checkout resets every mtime to today and would report every
    artifact as just-moved — this container is rebuilt constantly.

    ⚠️ THE FIRST VERSION OF THIS GREPPED THE SOURCE for the string "git log" and
    failed: the code uses a subprocess ARG LIST, `["git", "log", ...]`, so the
    literal never appears. The test was wrong about the implementation, not the
    other way round — and grepping source text for a behaviour was the weak form
    regardless. This touches the file and checks the answer does not move, which
    is the property that actually matters.
    """
    from agents import scoreboard
    today = dt.date(2026, 12, 30)
    before = scoreboard.read(today)["days_since_scoreboard_moved"]
    if before is None:
        pytest.skip("no git history for the scoreboard artifact here")
    scoreboard.LAB.touch()            # mtime is now; git history is not
    after = scoreboard.read(today)["days_since_scoreboard_moved"]
    assert after == before, (
        f"the last-moved age changed from {before} to {after} when only the "
        "mtime moved — it is reading the filesystem, and a fresh container "
        "would report every artifact as brand new")
    assert before > 0 or before == 0


# ── review: the thing that was checking nobody's work ───────────────────────

def _closed(gd, cls="sweep", outcome="found", **kw):
    n, _ = _node(gd, task_class=cls, **kw)
    graph.close(gd, n["id"], outcome, "a product", note="n", today="2026-12-30")
    return n


def test_REVIEW_FIRES_ON_A_FINDING_NOBODY_CHECKED():
    """Four agents self-reported and self-closed on the first dispatch with
    nothing verifying a single claim. This repo has NINE confident wrong probes
    from one evening on record."""
    gd = graph._blank()
    _closed(gd, dedupe_key="a")
    got = generators.review_candidates(gd)
    assert len(got) == 1
    assert got[0]["stream"] == "review"


def test_review_does_not_review_a_null_or_a_waste():
    """A `nothing` has no positive claim to overturn; a `wasted` already reports
    that it produced nothing. Reviewing either burns budget on a settled row."""
    gd = graph._blank()
    _closed(gd, outcome="nothing", dedupe_key="n1")
    _closed(gd, outcome="wasted", dedupe_key="w1")
    _closed(gd, outcome="refused", dedupe_key="r1")
    assert generators.review_candidates(gd) == []


def test_THE_REVIEW_QUEUE_DOES_NOT_HEAD_OF_LINE_BLOCK():
    """The first version left a node in `unreviewed` after its reviewer existed.
    The dedupe key then stopped a second review of it — so NOTHING ELSE got
    reviewed until that one closed. One review a turn, blocked forever."""
    gd = graph._blank()
    a = _closed(gd, dedupe_key="a")
    _closed(gd, dedupe_key="b")
    first = generators.review_candidates(gd)[0]
    #: queue the review the way the loop does
    graph.add(gd, stream="review", task_class="probe", title=first["title"],
              prompt=first["prompt"], evidence=first["evidence"],
              consequence=first["consequence"], created_by="review_candidates",
              dedupe_key=first["dedupe_key"])
    assert a["id"] not in {n["id"] for n in graph.unreviewed(gd)}, (
        "a node with a review already in flight is still listed unreviewed")
    nxt = generators.review_candidates(gd)
    assert nxt and nxt[0]["dedupe_key"] != first["dedupe_key"], (
        "the review queue is head-of-line blocked — the second finding can "
        "never be checked")


def test_a_review_is_never_cheaper_than_the_work_it_reviews():
    """A reviewer too cheap to understand the design will agree with it — a
    rubber stamp with a budget line."""
    gd = graph._blank()
    heavy = _closed(gd, cls="study", dedupe_key="h")
    r = generators.review_candidates(gd)[0]
    orig = policy.resolve(heavy["task_class"])
    rev = policy.resolve(r["task_class"], r["escalations"])
    assert rev["tier"] >= orig["tier"], (
        f"reviewing a tier-{orig['tier']} study at tier {rev['tier']}")


def test_A_REVIEW_CAN_OVERTURN_THE_RECORD_AND_THE_YIELD_FOLLOWS():
    """Without this, review is commentary: the generator that produced a wrong
    finding keeps looking productive and the loop keeps buying from it."""
    gd = graph._blank()
    n = _closed(gd, dedupe_key="x", created_by="sig")
    assert graph.yield_report(gd)["sig"]["waste_rate"] == 0.0
    graph.correct(gd, n["id"], "wasted", "review",
                  "the central number does not reproduce", today="2026-12-30")
    assert graph.yield_report(gd)["sig"]["waste_rate"] == 1.0, (
        "overturning a finding did not reach the yield measure")
    #: the original verdict is KEPT — a correction that erases what it corrected
    #: makes the second mistake unauditable
    hist = " ".join(str(h) for h in n["history"])
    assert "found" in hist and "corrected" in hist
    assert n["corrected_by"] == "review"


def test_a_correction_needs_a_reason_and_a_real_verdict_to_correct():
    gd = graph._blank()
    n, _ = _node(gd, dedupe_key="y")
    with pytest.raises(ValueError):
        graph.correct(gd, n["id"], "wasted", "review", "")        # no reason
    with pytest.raises(ValueError):
        graph.correct(gd, n["id"], "wasted", "review", "why")     # never closed


def test_the_reviewer_is_told_to_attack_and_to_say_what_it_checked():
    gd = graph._blank()
    _closed(gd, dedupe_key="z")
    p = generators.review_candidates(gd)[0]["prompt"]
    assert "YOU ARE NOT HERE TO AGREE" in p
    assert "graph.correct" in p, "the reviewer cannot change the record"
    assert "what would have changed your mind" in p.lower()
    assert "SAY WHAT YOU CHECKED" in p
    assert "reviewed" in p, "the reviewer is not told to unblock the queue"


# ── what the repo already knows ─────────────────────────────────────────────

def test_THE_CONTEXT_LOOKUP_FINDS_WHAT_A_HUMAN_HAD_TO_PATCH_IN():
    """The gap that made a person necessary.

    Two of the first four prompts ever dispatched needed hand-patching with
    facts the register already held: 478 (CBS/ESPN switched from season totals
    to weekly rows) and the props-arm baseline. A person did that lookup by
    hand. That person is what this loop exists to remove.
    """
    from agents import context
    for passed, why in context.controls():
        assert passed, why


def test_context_keeps_short_uppercase_identifiers():
    """The first version required 4+ characters and silently dropped `CBS` --
    the single most load-bearing term in the example that motivated the module,
    which is exactly why its known-positive failed."""
    from agents import context
    got = context.terms("CBS and ESPN stopped serving season totals")
    assert "cbs" in got and "espn" in got


def test_context_scores_by_rarity_not_by_match_count():
    """Counting matches let a row matching one common word tie with a row
    matching the subject's own identifier, and the tie broke ALPHABETICALLY --
    which is how the known-positive came back with registers 100/197/203
    instead of the 478 a person had to patch in."""
    from agents import context
    hits = context.lookup("season_projections ffanalytics CBS ESPN FFToday",
                          limit=6)
    assert hits, "no hits at all"
    assert hits == sorted(hits, key=lambda h: -h["score"])
    #: the top hit must have matched a real identifier, not a stray word
    assert any("_" in m or len(m) <= 4 for m in hits[0]["matched"])


def test_context_returns_rows_not_conclusions():
    """Several hundred register rows are wrong, superseded or retracted. A node
    that trusts a matched row has swapped one unchecked premise for another."""
    from agents import context
    b = context.block("season_projections fallback ffanalytics CBS")
    assert b
    assert "ROWS TO CHECK, NOT FACTS TO BELIEVE" in b
    assert "contradicts" in b, (
        "the node is not told that a contradicting row IS its finding")


def test_every_stream_gets_the_context_block_not_just_data():
    """It is wired in session_call, where every stream's prompt is assembled --
    so a football or fix node gets the same lookup a data node does."""
    gd = graph._blank()
    for stream in ("football", "fix", "site"):
        n, _ = _node(gd, stream=stream, dedupe_key=f"k{stream}",
                     title="season_projections ffanalytics CBS ESPN",
                     prompt="x" * 200)
        p = loop.session_call(n, graph.STANDING)["prompt"]
        assert "WHAT THIS REPO ALREADY KNOWS" in p, f"{stream} got no context"
        assert p.index("WHAT THIS REPO") < p.index("STANDING RULINGS")


def test_a_subject_nobody_wrote_about_adds_no_heading():
    """A heading over zero rows reads as 'the repo knows nothing', which is a
    stronger claim than a grep can make."""
    from agents import context
    assert context.block("zzzqqxx frobnicate wibblethorp") == ""


# ── spend, and whether it bought anything ───────────────────────────────────

def test_THE_BUDGET_ALARMS_CAN_ACTUALLY_FIRE():
    """Rule 3e: a budget alarm that has never fired has not been tested, only
    written. Six controls, both directions."""
    from agents import budget
    for passed, why in budget.controls(dt.date(2026, 12, 30)):
        assert passed, why


def test_ZERO_USEFUL_IS_THE_WORST_CASE_NOT_AN_UNKNOWN():
    """The first version returned None for a zero denominator and the alarm
    guarded on `is not None` -- so spend that bought NOTHING was the one case
    the 'buying nothing' alarm could not fire in. Caught by its own
    known-positive."""
    from agents import budget
    today = dt.date(2026, 12, 30)
    waste = {"nodes": [
        {"id": f"W{i}", "policy": {"tier": 2}, "outcome": "wasted",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "sonnet"}]}
        for i in range(8)]}
    s = budget.spend(waste, today, budget.MONTH_DAYS)
    assert s["cost_per_useful"] == float("inf")
    assert any("BUYING NOTHING" in a for a in budget.alarms(waste, today))


def test_an_honest_null_is_not_charged_as_waste():
    """A budget that punished nulls would teach every generator to manufacture
    positives, which is worse than a quiet stream."""
    from agents import budget
    today = dt.date(2026, 12, 30)
    nulls = {"nodes": [
        {"id": f"N{i}", "policy": {"tier": 2}, "outcome": "nothing",
         "history": [{"event": "dispatched", "date": today.isoformat(),
                      "model": "sonnet"}]}
        for i in range(8)]}
    assert not any("BUYING NOTHING" in a for a in budget.alarms(nulls, today))


def test_the_week_ceiling_cannot_be_hit_by_the_caps_working_correctly():
    """4 nodes a turn with one dear slot is at most 7x(3x6 + 30) = 336 units a
    week. A ceiling under that would fire on correct behaviour; one far above
    it would never fire at all."""
    from agents import budget
    #: ⚠️ DERIVED FROM THE CAPS, NOT HARDCODED. This read
    #: `7 * (3 * TIER_COST[2] + TIER_COST[5])` -- one dear and three cheap a turn
    #: -- and broke the moment MAX_DEAR_PER_TURN went 1 -> 2 (register 623). It
    #: was right to break: that is exactly the guard working. But a formula that
    #: restates the caps instead of reading them has to be re-derived by hand
    #: every time they move, and the hand is what gets it wrong.
    from agents import loop as _loop
    worst_week = 7 * (_loop.MAX_DEAR_PER_TURN * budget.TIER_COST[5]
                      + (_loop.MAX_PER_TURN - _loop.MAX_DEAR_PER_TURN)
                      * budget.TIER_COST[2])
    assert worst_week < budget.WEEK_CEILING, (
        f"the caps working correctly produce {worst_week} units, over the "
        f"{budget.WEEK_CEILING} ceiling — it would fire on healthy turns")
    assert budget.WEEK_CEILING < worst_week * 2, (
        "the ceiling is so far above the caps that nothing could ever trip it")


def test_a_ceiling_breach_holds_the_turn_rather_than_warning():
    src = (ROOT / "draft" / "agents" / "loop.py").read_text()
    assert "DISPATCH HELD" in src
    assert "budget.alarms" in src
    i = src.index("DISPATCH HELD")
    assert "return 2" in src[i:i + 400], (
        "a ceiling breach prints and then keeps spending")


def test_the_budget_states_that_it_counts_nodes_not_tokens():
    """A proxy presented as a measurement is how a number gets quoted as fact."""
    src = (ROOT / "draft" / "agents" / "budget.py").read_text()
    assert "not tokens" in src or "NODES AND THEIR TIER, not tokens" in src


# ── the site stream, pointed at what he actually complained about ───────────

def test_THE_SITE_STREAM_EMITS_INTERFACE_WORK_NOT_TEST_COVERAGE():
    """Its first signal was "this route has no suite naming it", which
    generates a TEST, not a better page. Cory's site asks were never about test
    coverage: "improve iphone design (too much overflow currently)", then after
    one attempt "You didn't really fix the cut off margins.." -- raised twice.
    """
    got = generators.site_candidates()
    phone = [c for c in got if c["dedupe_key"].startswith("phone:")]
    assert phone, "the site stream emits no phone-width work at all"
    assert "overflow" in phone[0]["prompt"].lower()
    assert "cut off margins" in phone[0]["prompt"], (
        "the node is not told he has raised this twice")


def test_the_phone_signal_reads_registered_urls_not_route_filenames():
    """memberweek.js serves /matchup, /scoreboard and /races. A generator that
    mapped file stems to URLs would emit work for paths that do not exist."""
    routes = generators._page_routes()
    assert "/matchup" in routes
    assert "memberweek" not in " ".join(routes)
    assert all(r.startswith("/") for r in routes)
    assert not any("/api/" in r or ":" in r for r in routes), (
        "data endpoints and parameterised routes are not pages to screenshot")


def test_THE_PHONE_COVERAGE_PROBE_HAS_A_KNOWN_POSITIVE():
    """⚠️ IT RETURNED ZERO THE FIRST TIME IT RAN. The harnesses call
    `goto(base + url)` with the path in a VARIABLE, so matching a literal inside
    `goto(` found nothing -- which reads exactly like "the harnesses visit
    nothing" and would have had the generator emit work for every page on the
    site, including the eleven already covered. Rule 3e: that null was a bug
    report, not a finding.
    """
    checked = generators._phone_checked()
    assert "/matchup" in checked, (
        "/matchup is visibly listed in shots-member.js — a probe that misses it "
        "is reading the harnesses wrong")
    assert "/lineup" in checked and "/waivers" in checked
    #: and it must not claim everything is covered either
    assert len(checked & set(generators._page_routes())) < len(generators._page_routes())


def test_the_phone_probe_sees_the_root_and_query_string_paths(tmp_path, monkeypatch):
    """Register 603: it could match neither, so a node was emitted to go and
    check `/`, which shots-member.js had been capturing all along."""
    checked = generators._phone_checked()
    assert "/" in checked and "/watch" in checked

    tests = tmp_path / "draft" / "tests"
    tests.mkdir(parents=True)
    harness = tests / "shots-x.js"
    monkeypatch.setattr(generators, "ROOT", tmp_path)

    harness.write_text("const a = url.split('/'); path.join(a, '/');")
    assert "/" not in generators._phone_checked(), "a separator is not a visit"
    harness.write_text("const P = [['home', '/'], ['w', '/watch?preview=1']];")
    assert generators._phone_checked() == {"/", "/watch"}


def test_the_site_stream_puts_his_stated_priorities_first():
    """"/" because it is the first thing he sees; the money pages because of
    "very obvious to everyone that all money was paid out to right people"."""
    got = [c for c in generators.site_candidates()
           if c["dedupe_key"].startswith("phone:")]
    paths = [c["dedupe_key"].split(":", 1)[1] for c in got]
    if "/" in generators._page_routes() and "/" not in generators._phone_checked():
        assert paths[0] == "/", f"home page is not first: {paths}"


def test_a_site_node_is_told_not_to_write_a_second_harness():
    """A second harness that seeds differently would disagree with the first and
    neither would be trustworthy."""
    got = [c for c in generators.site_candidates()
           if c["dedupe_key"].startswith("phone:")]
    p = got[0]["prompt"]
    assert "DO NOT WRITE A NEW HARNESS" in p
    assert "rehearsal-browser" in p, (
        "not told to launch chromium through the portability wrapper, which "
        "rehearsal_browser_portability.test.js enforces")
    assert "leaves it there has moved nothing" in p, (
        "not told to FIX what it finds — he has already been shown a capture "
        "that recorded overflow and left it")


# ── the design charter ──────────────────────────────────────────────────────

def test_EVERY_SITE_NODE_CARRIES_CORYS_DESIGN_CHARTER():
    """Cory, 2026-12-30, defining the job: "ensure a fun, clean, professional
    website for league members at all times. should not be too busy, easy to use
    and understand and fun for the league. it has ability to change everything
    from theme, to design overhauls"."""
    got = generators.site_candidates(dt.date(2026, 12, 30))
    design = [c for c in got if c["task_class"] in ("surface", "study")]
    assert design
    for c in design:
        p = c["prompt"]
        for word in ("fun", "clean", "professional", "NOT TOO BUSY",
                     "easy to use and understand"):
            assert word in p, f"{c['title'][:40]}: charter missing {word!r}"
        assert "change the theme" in p or "change everything" in p, (
            "the agent is not told it has authority to change the theme")


def test_THE_CHARTER_CARRIES_ITS_TWO_LIMITS_AND_NEITHER_IS_A_STYLE_OPINION():
    """His charter says "for league members". The war room is governed by
    LEARNING-CONSTITUTION, and A24 says members get results, never tools."""
    c = [x for x in generators.site_candidates(dt.date(2026, 12, 30))
         if x["dedupe_key"].startswith("phone:")][0]
    p = c["prompt"]
    assert "WAR ROOM IS NOT THE MEMBER SITE" in p
    assert "SALIENCE" in p and "Tier" in p, (
        "an agent could restyle a decision surface's salience without a Tier "
        "decision")
    assert "RESULTS, NEVER TOOLS" in p and "ACCESS-RULE" in p
    assert "FILE THE TIER DECISION instead of shipping it" in p


def test_not_too_busy_constrains_the_other_four():
    """Adding a badge, a sparkline and a tooltip makes a page look designed and
    harder to read. The one criterion that cuts against the rest has to bite."""
    c = [x for x in generators.site_candidates(dt.date(2026, 12, 30))
         if x["dedupe_key"].startswith("phone:")][0]
    assert "say what you REMOVED" in c["prompt"]


def test_THE_PERIODIC_OVERHAUL_FIRES_AND_IS_PRICED_TO_JUDGE_A_PAGE(monkeypatch):
    """"At all times" is a cadence. Overflow and console errors are the
    MEASURABLE part of his charter and they are not the charter -- nothing here
    measures whether the site is fun or too busy.

    ⚠️ Priced at the top of the ladder on purpose: a cheap model asked "is this
    page too busy" will say yes and add a card.
    """
    # The generator reads the live draft/audit/ folder, so the first real review
    # would silence it here. This case is "none has ever been done"; say so.
    monkeypatch.setattr(generators, "_last_design_review", lambda: None)
    got = generators.site_candidates(dt.date(2026, 12, 30))
    rev = [c for c in got if c["dedupe_key"].startswith("design-review:")]
    assert rev, "no periodic design review while none has ever been done"
    r = policy.resolve(rev[0]["task_class"], rev[0].get("escalations"))
    assert r["model"] == "opus", f"design judgment priced at {r['model']}"
    assert "RE-CAPTURE" in rev[0]["prompt"]
    assert "found the site perfect" in rev[0]["prompt"].lower(), (
        "a review that changes nothing is not given an honest way to say so")


def test_the_design_review_does_not_fire_again_the_same_month(monkeypatch):
    """It is a cadence, not a daily charge."""
    gd = graph._blank()
    # The generator reads the live draft/audit/ folder, so the first real review
    # would silence it here. This case is "none has ever been done"; say so.
    monkeypatch.setattr(generators, "_last_design_review", lambda: None)
    got = generators.site_candidates(dt.date(2026, 12, 30))
    rev = [c for c in got if c["dedupe_key"].startswith("design-review:")][0]
    graph.add(gd, stream="site", task_class="study", title=rev["title"],
              prompt=rev["prompt"], evidence=rev["evidence"],
              consequence=rev["consequence"], created_by="site_candidates",
              dedupe_key=rev["dedupe_key"])
    n, how = graph.add(gd, stream="site", task_class="study", title=rev["title"],
                       prompt=rev["prompt"], evidence=rev["evidence"],
                       consequence=rev["consequence"],
                       created_by="site_candidates", dedupe_key=rev["dedupe_key"])
    assert how == "duplicate"


# ── the double-pay bug ──────────────────────────────────────────────────────

def test_A_FINDING_DOES_NOT_COME_BACK_AND_GET_PAID_FOR_TWICE():
    """⛔ A REAL BUG, CAUGHT IN THE DISPATCH LIST. The first version let `found`
    and `shipped` return "because the evidence underneath them moves", and it
    re-emitted D8's season_projections work under the IDENTICAL dedupe key three
    hours after D8 closed with register 575 answering it.

    A finding whose signal still fires is a CONSEQUENCE-NOT-EXECUTED problem --
    the promote stream's whole subject -- not a reason to re-run the work.
    """
    for outcome in ("found", "shipped", "wasted", "refused"):
        gd = graph._blank()
        n = _node(gd, dedupe_key="k")[0]
        graph.close(gd, n["id"], outcome, "p", note="n", today="2026-12-30")
        _, how = graph.add(
            gd, stream="data", task_class="probe", title="same work",
            prompt="x" * 200, evidence=["CLAUDE.md"], consequence="c",
            created_by="g", dedupe_key="k")
        assert how == "duplicate", (
            f"a node closed `{outcome}` came back and would be paid for twice")


def test_an_honest_null_is_the_one_verdict_that_may_return():
    """A null is the one verdict that genuinely expires when new evidence
    lands."""
    gd = graph._blank()
    n = _node(gd, dedupe_key="k")[0]
    graph.close(gd, n["id"], "nothing", "p", note="no effect", today="2026-12-30")
    _, how = graph.add(gd, stream="data", task_class="probe", title="again",
                       prompt="x" * 200, evidence=["CLAUDE.md"], consequence="c",
                       created_by="g", dedupe_key="k")
    assert how == "added"


# ── reading the verdict off the artifact ────────────────────────────────────

def test_RECONCILE_READS_VERDICTS_THE_AGENT_DID_NOT_REPORT():
    """⛔ THE FAILURE THIS EXISTS FOR. Review node R19 re-checked S7, found a
    real misclassification, wrote OVERTURNED into register 580 -- and did not
    run graph.correct. S7 kept reading `found`, the generator that produced it
    kept a clean yield, and the one mechanism that makes this loop improve never
    saw the correction.

    Not an agent failure: any step depending on an agent voluntarily running a
    bookkeeping command at the end of its turn gets skipped some of the time.
    """
    from agents import reconcile
    for passed, why in reconcile.controls():
        assert passed, why


def test_reconcile_folds_case_because_the_register_shouts():
    """Register 578 opens "**REVIEW OF D8 ...**" in full capitals, and TWO
    separate patterns missed it for that reason within five minutes -- `of`
    written `OF`, then `review` written `REVIEW`."""
    from agents import reconcile
    vs = {v["register"]: v for v in reconcile.verdicts()}
    assert "578" in vs and vs["578"]["node"] == "D8"
    assert "580" in vs and vs["580"]["node"] == "S7"


def test_reconcile_will_not_guess_a_verdict():
    """OVERTURNED and CONFIRMED are words the prompt tells the reviewer to use,
    so finding one is evidence a verdict was reached. Guessing from prose is how
    a correction lands on a node whose reviewer never reached one, and an unjust
    `wasted` poisons the yield measure in the other direction."""
    from agents import reconcile
    for v in reconcile.verdicts():
        assert v["verdict"] in ("overturned", "confirmed")
    #: a row carrying BOTH words is ambiguous, not a double verdict
    src = (ROOT / "draft" / "agents" / "reconcile.py").read_text()
    assert "if over == conf:" in src and "continue" in src


def test_AN_OVERTURN_REACHES_THE_YIELD_MEASURE():
    """This is the whole point: a review that cannot change the record is
    commentary, and the record is what the generator is judged on."""
    gd = graph._blank()
    n, _ = _node(gd, dedupe_key="k", created_by="sig")
    graph.close(gd, n["id"], "found", "p", note="n", today="2026-12-30")
    assert graph.yield_report(gd)["sig"]["waste_rate"] == 0.0
    graph.correct(gd, n["id"], "wasted", "review", "did not reproduce",
                  today="2026-12-30")
    assert graph.yield_report(gd)["sig"]["waste_rate"] == 1.0


def test_reconcile_runs_before_the_turn_spends_anything():
    src = (ROOT / "draft" / "agents" / "loop.py").read_text()
    assert "reconcile.apply" in src
    assert src.index("reconcile.apply") < src.index("── GENERATED"), (
        "the turn generates work before reconciling what already happened")


# ── the triage signal a review node found could not fire ────────────────────

def test_THE_ASK_SIGNAL_CAN_ACTUALLY_FIRE():
    """⛔ RULE 3e POINTED AT CODE WRITTEN THE SAME DAY. Review R19 (register
    580) found the rule -- a table cell reading exactly CORY -- "returns 0 on
    the file both before and after S7, so as written it cannot fire". The rule
    it replaced returns 11 and is ALSO wrong: most of those are already ruled,
    which is how a haiku node came to ask Cory to create an API key for a
    service he had CLOSED four months earlier with "Fantasy nerds cost money".
    """
    for passed, why in generators._ask_controls():
        assert passed, why


def test_a_closed_ask_does_not_read_as_waiting():
    """A24 and A23 are themselves standing rulings. A triage node that reads
    them as open re-asks a settled question, which is the Odds API coming back
    three times."""
    waiting = generators._asks_waiting_on_cory()
    for closed in ("A24", "A23", "A22", "A20", "A19", "A16"):
        assert closed not in waiting, f"{closed} is ruled and reads as waiting"
    assert "A26" in waiting, "A26 is genuinely unanswered and reads as closed"


def test_the_ask_marker_is_read_from_the_cell_head_not_the_whole_row():
    """The first version searched the WHOLE row and A26 -- genuinely open --
    read as closed because its thousand-character body DISCUSSES a prior ruling.
    Matching a keyword anywhere in an essay is the same mistake as quoting a
    number without its distribution."""
    src = (ROOT / "draft" / "agents" / "generators.py").read_text()
    assert "cells[1] if len(cells) > 1 else" in src
    assert "_ASK_TERMINAL.search(head)" in src


# ── a renamed dedupe key voids the verdict attached to it ────────────────────

def test_A_RENAMED_KEY_RESURRECTS_DECLINED_WORK_AND_IS_REPORTED():
    """⛔ FOUND IN THE FIRST FULL CI RUN. A `wasted` or `refused` verdict is
    supposed to stick forever -- that is what stops a declined question coming
    back every morning. But it sticks to a KEY, and a generator rewrite changes
    keys.

    S7 was overturned by review (register 580) and closed `wasted` under
    `asks:waiting-sweep`. Rewriting site_candidates renamed the signal to
    `cory-asks-triage`, so the identical work came straight back as S27 and
    dedupe could not see it. That re-emission happened to be legitimate -- the
    signal was broken and had just been fixed -- but it was legitimate BY
    ACCIDENT, and the next rename will not be.
    """
    gd = graph._blank()
    n, _ = _node(gd, dedupe_key="old:key")
    graph.close(gd, n["id"], "wasted", "p", note="premise false",
                today="2026-12-30")
    #: the generator now offers a DIFFERENT key for the same work
    orphans = graph.orphaned_keys(gd, {"new:key"})
    assert len(orphans) == 1 and orphans[0]["key"] == "old:key"
    #: and it is silent when the key is still offered
    assert graph.orphaned_keys(gd, {"old:key"}) == []


def test_the_orphan_report_does_not_cry_about_finished_work():
    """⚠️ The first version reported EVERY closed node whose key had vanished
    and two of three hits were correct retirements: `claim:K1` went because K1
    graded FALSE and its subject joined MEASURED_DEAD, and
    `design-review:2026-12` rolls over by month by design. Reporting those
    teaches the reader to skip the list -- register 319, committed by the very
    tool meant to prevent it."""
    gd = graph._blank()
    for outcome in ("shipped", "found", "nothing"):
        n, _ = _node(gd, dedupe_key=f"k:{outcome}")
        graph.close(gd, n["id"], outcome, "p", note="n", today="2026-12-30")
    assert graph.orphaned_keys(gd, set()) == [], (
        "a finished question's key disappearing is the normal end of it")


def test_a_periodic_key_rolls_over_without_complaint():
    gd = graph._blank()
    n, _ = _node(gd, dedupe_key="design-review:2026-12")
    graph.close(gd, n["id"], "refused", "p", note="out of scope",
                today="2026-12-30")
    assert graph.orphaned_keys(gd, set()) == []
    #: but a non-periodic refusal still reports
    m, _ = _node(gd, dedupe_key="probe:some-subject")
    graph.close(gd, m["id"], "refused", "p", note="standing ruling",
                today="2026-12-30")
    assert len(graph.orphaned_keys(gd, set())) == 1


def test_the_turn_reports_orphans_without_blocking_them():
    """Retiring a signal is a real thing to do. Make the rename VISIBLE so the
    choice is deliberate, do not refuse it."""
    src = (ROOT / "draft" / "agents" / "loop.py").read_text()
    assert "orphaned_keys" in src
    assert "NO GENERATOR OFFERS" in src
    i = src.index("orphaned_keys")
    assert "return" not in src[i:i + 300].split("print")[0], (
        "the turn aborts on an orphaned key instead of reporting it")


# ── a node whose session died, and the three things that are NOT that ────────

def _dispatched(gd, node, when, attempts=1):
    node["status"] = "running"
    node["attempts"] = attempts
    node.setdefault("history", []).append(
        {"date": when[:10], "at": when, "event": "dispatched"})
    return node


def test_A_STALE_RUNNING_NODE_IS_REQUEUED_NOT_GUESSED_AT():
    """⛔ D9, R19 and R20 each did their work and left their node reading
    `running`. A node nothing can retry is worse than one never dispatched: it
    holds its dedupe key so the work cannot be re-offered, and it counts as
    neither useful nor wasted, so the yield measure cannot see it.

    It REQUEUES rather than inferring an outcome. Reading a verdict out of a
    register row works for a review, which is told to write one of two words;
    there is no such word for ordinary work, and inferring `found` from the mere
    existence of a row would manufacture a finding for a node that may have
    filed a row saying it found nothing.
    """
    from agents import reconcile
    gd = graph._blank()
    #: ⚠️ distinct titles: _node dedupes on the title, so two bare calls return
    #: THE SAME node and the test silently checks one object twice.
    old = _node(gd, title="the stale one")[0]
    fresh = _node(gd, title="the fresh one")[0]
    _dispatched(gd, old, "2026-12-30T12:00:00+00:00")
    _dispatched(gd, fresh, "2026-12-30T19:58:30+00:00")
    stale = [s["id"] for s in reconcile.stale_running(gd, "2026-12-30T20:00:00+00:00")]
    assert stale == [old["id"]], "a node dispatched 90 seconds ago is not stale"
    reconcile.retry_stale(gd, "2026-12-30T20:00:00+00:00")
    assert old["status"] == "ready" and not old.get("outcome"), (
        "an outcome was invented for a node nobody graded")


def test_a_node_closed_on_an_unmerged_branch_needs_a_merge_not_a_retry():
    """⛔ THE GRAPH IS A FILE IN THE REPO. D9 DID close its node -- commit
    a26f023a, "D9: close node (shipped, register 579)" -- on claude/agent-d9,
    so main read it as `running` until that branch merged. The first version of
    retry_stale would have sent finished work out again."""
    from agents import reconcile
    #: known positive and known negative against real git history
    assert reconcile._closed_on_a_branch("D9") is True, (
        "D9 was demonstrably closed on a branch; if this fails the grep is wrong")
    assert reconcile._closed_on_a_branch("ZZ99") is False


def test_a_review_whose_verdict_is_already_recorded_is_not_re_run():
    """⛔ R19 and R20 reached verdicts and wrote them down (registers 580, 578)
    and neither closed its node. Requeuing buys two sessions to re-derive
    reviews that are already written -- the double-pay dedupe exists to stop,
    arriving by the retry path.

    Matched on the dedupe key (`review:S7`), not on text: register 578 names the
    SUBJECT and not the reviewer, so matching rows to reviewers by prose would
    have failed on half the real cases."""
    from agents import reconcile
    gd = graph._blank()
    r = _node(gd, stream="review", dedupe_key="review:S7")[0]
    _dispatched(gd, r, "2026-12-30T12:00:00+00:00")
    real = {v["node"] for v in reconcile.verdicts()}
    assert "S7" in real, "S7's verdict should be in the committed register"
    reconcile.retry_stale(gd, "2026-12-30T20:00:00+00:00")
    assert r["status"] == "closed" and r["outcome"] == "found"


def test_three_sessions_that_could_not_finish_it_make_it_the_nodes_problem():
    """Retrying for ever is how a loop becomes a treadmill: it would keep
    spending on one node, keep its dedupe key held, and keep reporting
    progress."""
    from agents import reconcile
    gd = graph._blank()
    n = _node(gd)[0]
    _dispatched(gd, n, "2026-12-30T01:00:00+00:00", attempts=reconcile.MAX_ATTEMPTS)
    reconcile.retry_stale(gd, "2026-12-30T20:00:00+00:00")
    assert n["outcome"] == "refused" and "none closed it" in n["history"][-1]["note"]


def test_dispatch_stamps_a_time_because_a_date_cannot_measure_stuck():
    gd = graph._blank()
    n = _node(gd)[0]
    graph.dispatch(gd, n["id"], "session_x", now="2026-12-30T19:00:00+00:00")
    assert n["status"] == "running" and n["attempts"] == 1
    assert n["history"][-1]["at"] == "2026-12-30T19:00:00+00:00"


# ── review must not eat the turn, and spend must know what it bought ─────────

def test_REVIEW_CANNOT_TAKE_MORE_THAN_HALF_THE_CHEAP_SLOTS():
    """⛔ `review_candidates` emits at most ONE node per run, so GENERATION was
    capped and EXECUTION was not. Three findings closed on 2026-12-30 and the
    next turn's table came back R21 / R30 / R31 / F12 -- three of four slots
    re-checking old work, one doing new work.

    Review earns its place: R19 overturned S7 on the first run, which is the
    only reason that generator's waste rate is honest. But a loop that spends
    three quarters of its day auditing itself has stopped looking for edge, and
    reviews beget reviews, so the ratio does not self-correct.
    """
    #: ⚠️ THE FIRST VERSION OF THIS TEST ASSERTED A MESSAGE THAT CORRECTLY DID
    #: NOT APPEAR. It mixed reviews with data nodes, and graph.ready() returned
    #: the data first, so only one review was taken anyway and the cap never
    #: bound -- the held reviews were genuine turn-cap holds. The cap has to be
    #: tested where it actually binds, which means reviews must be the only
    #: thing competing.
    gd = graph._blank()
    for i in range(5):
        _node(gd, stream="review", task_class="probe", title=f"review {i}",
              dedupe_key=f"review:X{i}")
    chosen, held = loop.pick(gd)
    cap = max(1, loop.MAX_PER_TURN // 2)
    assert len(chosen) == cap, (
        f"{len(chosen)} reviews ran with nothing else ready; the cap is {cap}")
    assert any("review cap" in h for h in held), (
        "a held review must say WHY it was held, not look like a turn-cap hold")

    #: and with other work ready, the non-review work is what fills the rest
    gd2 = graph._blank()
    for i in range(5):
        _node(gd2, stream="review", task_class="probe", title=f"review {i}",
              dedupe_key=f"review:Z{i}")
    for i in range(3):
        _node(gd2, stream="data", task_class="probe", title=f"data {i}",
              dedupe_key=f"data:{i}")
    chosen2, _ = loop.pick(gd2)
    reviews2 = [n for n in chosen2 if n["stream"] == "review"]
    assert len(chosen2) == loop.MAX_PER_TURN
    assert len(reviews2) <= cap, (
        f"review took {len(reviews2)} of {len(chosen2)} slots")
    assert len(chosen2) - len(reviews2) >= 2, (
        "real work was crowded out of its own turn")


def test_at_least_one_review_still_runs_when_only_reviews_are_ready():
    """The cap is `max(1, ...)` on purpose: a backlog of reviews and nothing
    else must still make progress rather than deadlock."""
    gd = graph._blank()
    for i in range(4):
        _node(gd, stream="review", task_class="probe", title=f"review {i}",
              dedupe_key=f"review:Y{i}")
    chosen, _ = loop.pick(gd)
    assert len(chosen) >= 1 and all(n["stream"] == "review" for n in chosen)


def test_dispatch_records_the_model_because_spend_reads_it_off_the_history():
    """⚠️ budget.spend() reads the model off the HISTORY ENTRY, not off the
    node. Omitting it made the two nodes dispatched through Actions report
    `None: 2` in the spend breakdown -- the loop could not say what it had spent
    its money on, which is the one question that report exists to answer."""
    gd = graph._blank()
    n = _node(gd, task_class="study")[0]
    assert n.get("model"), "policy should have resolved a model at add() time"
    graph.dispatch(gd, n["id"], "session_x", now="2026-12-30T19:00:00+00:00")
    h = n["history"][-1]
    assert h["model"] == n["model"] and h["effort"] == n["effort"]


# ── THE DISPATCH PATH MUST EMIT PARSEABLE JSON (register 605) ────────────────
# ⛔ `--dispatch --json` is the ONLY path the daily dispatch routine uses, and it
# crashed on its first real turn: `tally["_offered_keys"]` is a SET and
# json.dumps cannot serialise one. The text report had always skipped
# `_`-prefixed keys, so the human path worked and the machine path — the one
# nothing watches — had never emitted a list. 105 tests passed throughout.
def test_the_dispatch_json_path_actually_serialises(
        tmp_path, monkeypatch, capsys):
    """A loop whose dispatcher cannot speak dispatches nothing, silently.

    ⚠️ THIS COMMAND SAVES THE GRAPH, so it runs on a TEMPORARY graph. Aimed at the
    live file it added a node to agent_graph.json whenever the generators had new
    work, which CI refuses (register 489). Not `--dry-run`: that skips the save,
    and this is the only test that covers it.
    """
    live = graph.STORE
    before = live.read_bytes()
    temp = tmp_path / "agent_graph.json"
    #: an EMPTY graph, so there is always new work to write and the check below
    #: cannot pass merely because the live queue happened to be full
    temp.write_text(json.dumps(graph._blank()))
    monkeypatch.setattr(graph, "STORE", temp)
    assert loop.main(["--dispatch", "--json"]) == 0
    doc = json.loads(capsys.readouterr().out)    # the assertion: it must PARSE
    assert json.loads(temp.read_text())["nodes"], "the turn saved no nodes"
    assert live.read_bytes() == before, "the test wrote to the LIVE graph"
    assert doc["dispatch"], "an empty graph should always have work to dispatch"
    for key in ("today", "controls_passed", "generated", "ready", "dispatch",
                "held"):
        assert key in doc, f"--json output is missing {key!r}"
    assert isinstance(doc["dispatch"], list)
    #: and every entry must carry exactly what create_session is handed, or the
    #: dispatch routine fills a field in by guessing — which is the one thing
    #: the policy table exists to stop.
    for entry in doc["dispatch"]:
        for field in ("title", "model", "effort", "tags", "prompt"):
            assert field in entry, f"a dispatch entry is missing {field!r}"
        assert entry["prompt"].strip(), "a dispatch entry carries an empty prompt"


def test_no_internal_bookkeeping_key_reaches_the_dispatch_report():
    """`_offered_keys` is reconcile's input, not part of the report."""
    import datetime as _dt
    tally = loop.generate(graph.load(), _dt.date.today())
    assert "_offered_keys" in tally, (
        "the orphan check reads tally['_offered_keys'] — if this key moved, "
        "graph.orphaned_keys() is being fed an empty set and silently reports "
        "no orphans")
    assert isinstance(tally["_offered_keys"], set)


# ── A DISPATCHED NODE MUST CARRY THE STAMP reconcile READS (register 609) ─────
# ⛔ THE DAY THE LOOP FIRST DISPATCHED LIVE SESSIONS, ALL FOUR WERE RECORDED IN A
# SHAPE NOTHING DOWNSTREAM COULD READ. The dispatch routine's own instructions
# said to "append {date, session_id} to its history", so that is what was
# written -- by hand, instead of calling graph.dispatch(), which exists to stamp
# `at`, `event: dispatched`, `attempt` and the model. Three consequences, each
# measured on the real modules, none of which raised anything:
#   · reconcile.stale_running() finds `at` by looking for event == "dispatched".
#     With no such entry a node is "stale by definition", so a node dispatched
#     ONE MINUTE ago reads as abandoned and the next loop re-dispatches it. That
#     is the double-pay this bookkeeping exists to prevent.
#   · `attempts` never increments, so MAX_ATTEMPTS cannot cap the retrying.
#   · budget.spend() reads the model off the history entry: the turn's four
#     sessions reported nodes 0, units 0, by_model {} -- the loop could not say
#     what it had spent, which is the one question Cory asked it to answer.
# The branch guard missed it too: _closed_on_a_branch() greps for the commit
# subject "<id>: close node", and S23's real commit was titled for its fix.
def test_a_dispatched_node_is_legible_to_reconcile_and_the_budget():
    """Every dispatch in the graph must be readable by the tools that act on it."""
    import datetime as dt
    from agents import graph, reconcile

    #: the three nodes this session hand-marked on 2026-12-31 before the
    #: instruction was fixed. FROZEN, not forgiven: all three are closed, so
    #: retro-stamping them would invent timestamps for finished work and buy
    #: nothing. The point of the list is that a FOURTH one reds.
    KNOWN_HANDWRITTEN = {"F12", "S22", "S23"}

    d = graph.load()
    bad = []
    for n in d.get("nodes", []):
        touched = n.get("session_id") or any(
            h.get("session_id") for h in (n.get("history") or []))
        if not touched or n["id"] in KNOWN_HANDWRITTEN:
            continue
        if not any(h.get("event") == "dispatched"
                   for h in (n.get("history") or [])):
            bad.append(n["id"])
    assert not bad, (
        "these nodes record a session but no {event: dispatched} entry at all, "
        "so they are invisible to BOTH reconcile.stale_running and "
        "budget.spend: %s\n"
        "Dispatch through graph.dispatch(), never by hand -- it stamps `at`, "
        "`event`, `attempt` and the model, and each of those four has a "
        "consumer." % bad)

    #: and the frozen three must stay frozen: if one is re-dispatched it has to
    #: come back through graph.dispatch(), so the list may shrink, never grow.
    assert KNOWN_HANDWRITTEN <= {n["id"] for n in d.get("nodes", [])}, (
        "a frozen node id vanished from the graph; re-check the list")

    #: KNOWN NEGATIVE -- the check must actually fire on the shape that caused
    #: this. A guard that has only ever seen a clean graph has not been tested.
    now = dt.datetime.now(dt.timezone.utc)
    handwritten = {"nodes": [{"id": "ZZ", "status": "running",
                              "history": [{"date": now.date().isoformat(),
                                           "session_id": "session_zz"}]}]}
    assert [x["id"] for x in reconcile.stale_running(
        handwritten, now.isoformat(timespec="seconds"))] == ["ZZ"], (
        "a hand-written dispatch entry should read as stale immediately; if it "
        "no longer does, stale_running changed and this guard is moot")


# ── THE BRANCH-CLOSURE NET MUST READ THE GRAPH, NOT A COMMIT SUBJECT (609) ────
# ⛔ _closed_on_a_branch() is the LAST guard before retry_stale requeues a node
# and pays for it a second time. It used to grep commit subjects for
# "<id>: close node" -- a format D9 happened to write and nothing instructs any
# agent to use -- so it returned False for S23, which had done the work, closed
# its node and pushed to claude/agent-s23 under a commit titled for its fix.
def test_the_branch_closure_net_reads_the_branch_graph():
    from agents import reconcile

    #: KNOWN POSITIVE — S23 was closed on its own branch under a commit subject
    #: the old grep could never match. If this reds, the net is back to
    #: trusting a message format.
    assert reconcile._closed_on_a_branch("S23") is True, (
        "S23 was closed on claude/agent-s23; the net must see it from the "
        "branch's own agent_graph.json, not from a commit subject")

    #: KNOWN NEGATIVE — it must not simply answer True. A guard that always
    #: says 'already done' never requeues anything and silently drains the loop.
    assert reconcile._closed_on_a_branch("ZZ_NO_SUCH_NODE") is False

    #: and it must read the STATUS, not merely the presence of the id
    import json
    import pathlib
    d = json.loads(pathlib.Path("draft/data/agent_graph.json").read_text())
    ready = [n["id"] for n in d["nodes"] if n.get("status") == "ready"]
    assert ready, "no ready node to test against; the graph is drained"
    assert reconcile._closed_on_a_branch(ready[0]) is False, (
        f"{ready[0]} is ready everywhere, so no branch closes it")


# ── THE DEAR SLOT GOES TO EDGE WORK, NOT TO THE ALPHABET (Cory, 2026-12-31) ───
# ⛔ Within a tier, ready() used to sort by node ID. The dear slot moves ONE node
# a turn, so the dear queue ran F · P · R · S alphabetically and the four `study`
# nodes sat at positions 8-11 of eleven BECAUSE THEIR IDS BEGIN WITH "S".
# Measured when Cory asked whether the loop was testing projections at all: the
# `study` stream had 4 ready and 0 EVER CLOSED, while `site` had closed 5.
# Grading P347 (115 days overdue) was eight turns away, behind three
# overdue-register-row chases and two reviews of other agents' claims.
def test_the_dear_slot_prefers_edge_work_over_bookkeeping():
    from agents import graph, loop

    d = graph.load()
    dear = [n for n in graph.ready(d) if n["policy"]["tier"] >= loop.DEAR_TIER]
    if not dear:
        import pytest
        pytest.skip("no dear work queued")

    #: the node that actually gets the slot must be edge work, not bookkeeping
    first = dear[0]
    assert graph.stream_rank(first.get("stream")) <= 1, (
        f"the dear slot would go to [{first['id']}] ({first.get('stream')}): "
        "the one expensive slot a turn belongs to work that makes the model "
        "better, not to chasing a register row")

    #: and the queue must be ordered by what the work IS, never by id
    ranks = [graph.stream_rank(n.get("stream")) for n in dear]
    assert ranks == sorted(ranks), (
        "dear queue is out of stream-priority order: %s" %
        [(n["id"], n.get("stream")) for n in dear])

    #: KNOWN NEGATIVE — sorting by id alone must put a study node AFTER the
    #: bookkeeping, or the defect this guards is no longer reachable and the
    #: test proves nothing.
    by_id = sorted(dear, key=lambda n: n["id"])
    streams_by_id = [n.get("stream") for n in by_id]
    if "study" in streams_by_id and {"fix", "review"} & set(streams_by_id):
        assert streams_by_id.index("study") > 0, (
            "id-order no longer starves study; re-check that this guard still "
            "describes a real failure mode")


# ── add() REFUSES EVIDENCE THAT IS NOT A REAL PATH (register 636 ③) ─────────
#
# validate() has always required evidence paths to exist, but add() did not
# check, so a caller could append a node that makes the WHOLE graph invalid and
# find out only when somebody ran this file. Filing S44 did exactly that.

def test_add_REFUSES_a_path_with_prose_after_it():
    """The exact string that slipped through: a real path plus an explanation."""
    import pytest
    from draft.agents import graph as G
    d = G.load()
    with pytest.raises(ValueError, match="paths that exist"):
        G.add(d, stream="study", task_class="study", title="ctl",
              prompt="x" * 200,
              evidence=["draft/data/proj_series.json — 16 in-season weeks banked"],
              consequence="c", created_by="ctl", dedupe_key="ctl_636_prose")


def test_add_REFUSES_a_path_with_a_line_number():
    import pytest
    from draft.agents import graph as G
    d = G.load()
    with pytest.raises(ValueError, match="paths that exist"):
        G.add(d, stream="study", task_class="study", title="ctl",
              prompt="x" * 200,
              evidence=["draft/backtest/standing_check.py:450"],
              consequence="c", created_by="ctl", dedupe_key="ctl_636_lineno")


def test_add_ACCEPTS_a_bare_existing_path():
    """Known negative, so the guard is not simply refusing everything."""
    from draft.agents import graph as G
    d = G.load()
    node, how = G.add(d, stream="study", task_class="study", title="ctl",
                      prompt="x" * 200,
                      evidence=["draft/data/proj_series.json"],
                      consequence="c", created_by="ctl", dedupe_key="ctl_636_ok")
    assert how == "added" and node["id"]          # not saved: `d` is a fresh load


def test_session_call_tags_are_UNIQUE_because_the_API_refuses_duplicates():
    """Register 640. The session API rejects a duplicate tag outright, so a node
    whose stream equals its task class could not be spawned by a session at all.
    That was all 8 ready study/study and fix/fix nodes -- the two streams Cory
    asked for by name. KNOWN POSITIVE: the pre-fix expression really did repeat."""
    from agents import loop as L
    n = {"id": "S99", "stream": "study", "task_class": "study", "title": "t",
         "model": "opus", "effort": "high", "prompt": "p", "evidence": [],
         "consequence": "c", "writes": []}
    call = L.session_call(n, [])
    assert len(call["tags"]) == len(set(call["tags"])), call["tags"]
    assert "study" in call["tags"]
    #: the shape the bug had, so this control fails if someone restores it
    naive = ["agent-loop", n["stream"], n["task_class"]]
    assert len(naive) != len(set(naive)), "known positive no longer reproduces the bug"


def test_session_call_tags_KEEP_BOTH_when_stream_and_class_DIFFER():
    """KNOWN NEGATIVE: de-duplicating must not collapse a node that legitimately
    carries two different labels -- R30 (review/probe) spawned fine and must keep
    doing so."""
    from agents import loop as L
    n = {"id": "R99", "stream": "review", "task_class": "probe", "title": "t",
         "model": "sonnet", "effort": "medium", "prompt": "p", "evidence": [],
         "consequence": "c", "writes": []}
    call = L.session_call(n, [])
    assert call["tags"] == ["agent-loop", "review", "probe"], call["tags"]


def test_EVERY_ready_node_in_the_LIVE_graph_would_spawn():
    """The defect was found by a refusal in production, not by a test, because
    nothing checked the live graph's own nodes against the API's rule."""
    from agents import loop as L, graph
    d = graph.load()
    bad = []
    for n in d["nodes"]:
        if n.get("status") != "ready":
            continue
        tags = L.session_call(n, [])["tags"]
        if len(tags) != len(set(tags)):
            bad.append((n["id"], tags))
    assert not bad, f"these ready nodes cannot be spawned by a session: {bad}"


#: ── closing a node a SESSION ran (register 646) ──────────────────────────────
def _running(node_id):
    return {"id": node_id, "stream": "study", "task_class": "study", "title": "t",
            "status": "running", "attempts": 1, "history": [], "evidence": [],
            "consequence": "c", "writes": [], "model": "opus", "effort": "high"}


def _reg(tmp_path, rows):
    p = tmp_path / "REG.md"
    p.write_text("".join(f"| {rid} | {body} | **A** | OPEN | do |\n" for rid, body in rows))
    return p


def test_a_session_run_node_CLOSES_against_the_row_its_own_commit_names(tmp_path):
    """KNOWN POSITIVE. close_from_runner reads /tmp/node-outcome.txt inside the
    Actions runner, which says nothing about a node a spawned session ran."""
    from agents import reconcile as R
    d = {"nodes": [_running("S42")]}
    reg = _reg(tmp_path, [("642", "S42: READ a published model")])
    got = R.closable_from_register(d, register_path=reg, claims={"S42": "642"})
    assert got == [{"id": "S42", "register": "642"}], got


def test_the_row_that_merely_MENTIONS_a_node_does_not_close_it(tmp_path):
    """KNOWN NEGATIVE, and the exact regression the first version shipped: a
    90-character window closed S43 against row 644, whose body reads
    'renumbered 642 -> 644 by node S43'. S43's real row is 643. One clean-looking
    signal is how a heuristic records the wrong work against the wrong
    generator -- which is the measurement the whole loop runs on."""
    from agents import reconcile as R
    d = {"nodes": [_running("S43")]}
    reg = _reg(tmp_path, [("643", "S43: READ jjti/ff"),
                          ("644", "renumbered 642 to 644 on 2027-01-02 by node S43, not Cory")])
    got = R.closable_from_register(d, register_path=reg, claims={"S43": "643"})
    assert got == [{"id": "S43", "register": "643"}], got


def test_a_commit_claiming_a_row_that_is_NOT_in_the_register_closes_nothing(tmp_path):
    """Both signals must name the SAME row or the node stays running and a human
    looks at it. A commit subject alone is not evidence the work was filed."""
    from agents import reconcile as R
    d = {"nodes": [_running("S99")]}
    reg = _reg(tmp_path, [("642", "someone else's row")])
    assert R.closable_from_register(d, register_path=reg, claims={"S99": "999"}) == []


def test_only_RUNNING_nodes_are_considered(tmp_path):
    from agents import reconcile as R
    d = {"nodes": [dict(_running("S42"), status="ready")]}
    reg = _reg(tmp_path, [("642", "S42: READ a published model")])
    assert R.closable_from_register(d, register_path=reg, claims={"S42": "642"}) == []


def test_closing_runs_BEFORE_stale_requeue_so_finished_work_is_not_RE_PAID():
    """The harm this prevents, stated as the thing that was actually queued up:
    retry_stale puts a `running` node back in the queue after six hours, so all
    four session-dispatched nodes -- each of which had already filed its row on
    main -- were due to be re-spawned and paid for twice."""
    import inspect
    from agents import reconcile as R
    src = inspect.getsource(R.apply)
    assert src.index("close_from_register") < src.index("retry_stale(d"), \
        "close_from_register must run before retry_stale, or finished nodes get requeued"


def test_a_BUG_in_the_claim_reader_CRASHES_instead_of_reporting_no_claims(monkeypatch):
    """Register 390's shape. This function's except was `Exception` for one run
    and swallowed a NameError -- subprocess was never imported -- returning {},
    which reads as 'git answered, nothing matched'. It closed nothing and looked
    like it worked."""
    import subprocess
    from agents import reconcile as R

    def boom(*a, **k):
        raise NameError("subprocess is not defined")
    monkeypatch.setattr(R.subprocess, "run", boom)
    with pytest.raises(NameError):
        R._commit_claims()


#: ── a node with no write scope cannot run unattended (register 647) ──────────
def test_validate_REFUSES_a_ready_node_with_no_write_scope():
    """KNOWN POSITIVE. agent-execute.yml refuses an assembled prompt that carries
    no write scope and the RUN FAILS. S44 was filed with writes=[] -- the only
    ready node of 22 without one -- and it broke the 2027-01-01 15:49Z run, which
    was the known-positive the tier-4 unattended change had been waiting for.
    The runner's guard was right; nothing said so when the node was authored."""
    gd = graph._blank()
    node, _ = graph.add(gd, stream="study", task_class="study", title="t",
                        prompt="p " * 80, evidence=["DEFECT-REGISTER.md"],
                        consequence="c", created_by="ctl", writes=["draft/data/"])
    node["writes"] = []
    node["status"] = "ready"
    assert any("write scope" in x for x in graph.validate(gd)), graph.validate(gd)


def test_validate_ACCEPTS_a_ready_node_that_declares_one():
    """KNOWN NEGATIVE: the guard must not refuse well-formed work."""
    gd = graph._blank()
    node, how = graph.add(gd, stream="study", task_class="study", title="t",
                          prompt="p " * 80, evidence=["DEFECT-REGISTER.md"],
                          consequence="c", created_by="ctl", writes=["draft/data/"])
    node["status"] = "ready"
    assert how == "added" and node["writes"] == ["draft/data/"]
    assert not [x for x in graph.validate(gd) if "write scope" in x]


def test_EVERY_generator_supplies_a_write_scope():
    """The guard is only safe if no generator relies on omitting it. Measured at
    the time it shipped: 12 candidates across 8 generators, 0 without a scope."""
    import inspect
    from agents import generators as G
    d = graph.load()
    scopeless = []
    for nm in ("study_candidates", "fix_candidates", "data_candidates",
               "sanity_candidates", "scout_candidates", "hypothesis_candidates",
               "scoreboard_candidates", "site_candidates"):
        fn = getattr(G, nm)
        args = [d] if "graph_doc" in inspect.signature(fn).parameters else []
        for c in fn(*args):
            if not (c.get("writes") or []):
                scopeless.append((nm, c.get("title", "?")[:40]))
    assert not scopeless, f"these would now be refused by graph.add: {scopeless}"


def test_EVERY_ready_node_in_the_LIVE_graph_can_assemble_a_prompt():
    """S44 sat ready-and-unrunnable for a day and only a failed workflow said so."""
    d = graph.load()
    bad = [n["id"] for n in d["nodes"]
           if n.get("status") == "ready" and not (n.get("writes") or [])]
    assert not bad, f"these ready nodes have no write scope and will fail the runner: {bad}"
