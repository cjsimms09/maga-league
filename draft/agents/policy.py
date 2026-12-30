#!/usr/bin/env python3
# TERRITORY: A
"""WHICH MODEL AND HOW HARD IT THINKS — decided by the TASK, not by the asker.

Cory, 2026-12-30: *"It should be smart and token conscious. Using highest
available model and effort when needed and lowest when not, agents have ability
to change based on task."*

⛔ WHY THIS IS A TABLE AND NOT A JUDGEMENT CALL. A generator that picks its own
model picks the big one, every time, because the big one is never *wrong* — it
is only expensive, and the cost lands somewhere nobody is looking. The same
asymmetry is why this repo's gates block by default and why an advisory has to
be argued for. So the model and effort are a FUNCTION of the task's declared
class, the table is here, and a node that wants more than its class allows must
say which escalation rule it is invoking.

── THE CLASSES, cheapest first ──────────────────────────────────────────────

  sweep      count, grep, read a committed store, answer is a number or a list.
             No new code. If it needs a control, it is not a sweep.
  triage     classify or route rows that already exist, against a stated rule.
  probe      write a small instrument with a known-positive and a known-negative
             and measure ONE thing. The repo's Rule 3e/3f floor.
  surface    a change to the site or the war room that does not move a number.
  study      design and run a graded comparison against a constructed null,
             paired, with the CI stated. GRADING-POLICY's standard.
  fix        change code that produces a number Cory drafts, starts or is paid
             on. The expensive half is not writing it, it is proving it.
  synthesis  read many artifacts and write the conclusion somebody acts on.

── THE ESCALATION RULES, and a node must name the one it uses ───────────────

  touches_a_number   the work can change a value on the board, the weekly
                     projection, or the money ledger. This repo's own bar for
                     when a full control set is required, so it buys a tier.
  unbackfillable     getting it wrong loses evidence that cannot be recreated
                     (exp33). One tier.
  reopened           a node of this class has already been run and graded FALSE
                     or returned a broken null. One tier — but only ONCE, which
                     `max_escalations` enforces, because a task that keeps
                     failing at opus is not a task that needs more opus.

⚠️ THERE IS NO DE-ESCALATION RULE, ON PURPOSE. "This looks easy" is exactly the
judgement the table exists to replace.
"""
from __future__ import annotations

#: Cheapest to dearest. The index IS the tier, so escalation is `+1`.
LADDER = [
    ("haiku", "low"),
    ("haiku", "medium"),
    ("sonnet", "medium"),
    ("sonnet", "high"),
    ("opus", "high"),
    ("opus", "xhigh"),
]

#: class -> the tier it starts at, and why that floor and not one lower.
CLASSES: dict[str, dict] = {
    "sweep": {
        "tier": 0,
        "why": "a count over a committed store. The answer is checkable by "
               "re-running it, so a wrong one is cheap to catch.",
    },
    "triage": {
        "tier": 1,
        "why": "classification against a stated rule. Cheap, but a misfiled row "
               "is invisible rather than wrong — medium effort, not low.",
    },
    "probe": {
        "tier": 2,
        "why": "it must ship a known-positive AND a known-negative or its null "
               "is a bug report (Rule 3e). Writing the controls is the work.",
    },
    "surface": {
        "tier": 2,
        "why": "site work that moves no number. Wrong is visible immediately, "
               "which is the cheapest kind of wrong.",
    },
    "study": {
        "tier": 4,
        "why": "a graded comparison against a constructed null, paired, with a "
               "CI. Every cheap version of this in the repo's history produced "
               "a null it had not earned.",
    },
    "fix": {
        "tier": 4,
        "why": "it changes a number Cory acts on. The proving is the expensive "
               "half and it is not optional.",
    },
    "synthesis": {
        "tier": 5,
        "why": "reading many artifacts and writing what somebody acts on. The "
               "failure mode is a confident wrong summary, which nothing "
               "downstream catches.",
    },
}

ESCALATIONS: dict[str, str] = {
    "touches_a_number": "can change a value on the board, the weekly projection "
                        "or the money ledger",
    "unbackfillable": "getting it wrong loses evidence that cannot be recreated "
                      "(exp33)",
    "reopened": "a node of this class already graded FALSE or returned a broken "
                "null",
}

#: One task may not climb the whole ladder on stacked reasons.
MAX_ESCALATIONS = 2


def resolve(task_class: str, escalations: list[str] | None = None) -> dict:
    """(model, effort) for a task, plus the reasoning, as data.

    Raises on an unknown class or escalation rather than guessing: an unnamed
    class defaulting to something is how every node ends up at opus.
    """
    if task_class not in CLASSES:
        raise ValueError(
            f"unknown task class {task_class!r}. Known: {sorted(CLASSES)}. "
            "Add a class to the table with its floor and the reason, rather "
            "than passing one through.")
    esc = list(escalations or [])
    bad = [e for e in esc if e not in ESCALATIONS]
    if bad:
        raise ValueError(
            f"unknown escalation rule(s) {bad}. Known: {sorted(ESCALATIONS)}. "
            "An escalation has to name a rule; 'this feels hard' is the "
            "judgement the table replaces.")
    #: dedupe, because naming the same reason twice is not two reasons
    esc = sorted(set(esc))
    applied = esc[:MAX_ESCALATIONS]
    capped = esc[MAX_ESCALATIONS:]

    base = CLASSES[task_class]["tier"]
    tier = min(base + len(applied), len(LADDER) - 1)
    model, effort = LADDER[tier]
    return {
        "task_class": task_class,
        "model": model,
        "effort": effort,
        "tier": tier,
        "base_tier": base,
        "escalations_applied": applied,
        "escalations_capped": capped,
        "why": CLASSES[task_class]["why"],
        "at_ceiling": tier == len(LADDER) - 1,
    }


def controls() -> list[str]:
    """Rule 3f: the table is checked against cases whose answer is already known
    before anything is dispatched on it."""
    fails = []

    def want(cls, esc, model, effort, label):
        got = resolve(cls, esc)
        if (got["model"], got["effort"]) != (model, effort):
            fails.append(f"{label}: {cls} + {esc} -> "
                         f"{got['model']}/{got['effort']}, wanted {model}/{effort}")

    #: known-positive — the cheap end really is cheap
    want("sweep", None, "haiku", "low", "a count stays on haiku")
    #: known-positive — the dear end really is dear
    want("study", None, "opus", "high", "a graded study starts at opus")
    want("synthesis", None, "opus", "xhigh", "synthesis starts at the ceiling")
    #: escalation moves exactly one tier
    want("probe", ["touches_a_number"], "sonnet", "high",
         "one rule buys one tier")
    want("probe", ["touches_a_number", "unbackfillable"], "opus", "high",
         "two rules buy two tiers")
    #: and no further — three reasons do not buy three tiers
    want("probe", ["touches_a_number", "unbackfillable", "reopened"],
         "opus", "high", "the third rule is capped")
    #: a duplicate reason is one reason
    want("sweep", ["reopened", "reopened"], "haiku", "medium",
         "a repeated rule counts once")
    #: known-negative — an unknown class must RAISE, not default
    for bad_cls, bad_esc in (("whatever", None), ("sweep", ["because_hard"])):
        try:
            resolve(bad_cls, bad_esc)
        except ValueError:
            pass
        else:
            fails.append(f"resolve({bad_cls!r}, {bad_esc!r}) did not raise — an "
                         "unnamed class or reason is silently accepted")
    #: the ceiling is reachable and cannot be exceeded
    top = resolve("synthesis", ["touches_a_number", "unbackfillable"])
    if not top["at_ceiling"] or top["tier"] != len(LADDER) - 1:
        fails.append("the ladder's top is not a ceiling")
    return fails


def main() -> int:
    fails = controls()
    if fails:
        print("⛔ POLICY CONTROLS FAILED — nothing may be dispatched on this table:")
        for f in fails:
            print("   ·", f)
        return 1
    print(f"model/effort policy — controls {9 - len(fails)}/9 green\n")
    print(f"{'class':<11}{'model':<9}{'effort':<9}  floor reason")
    for cls in sorted(CLASSES, key=lambda c: CLASSES[c]["tier"]):
        r = resolve(cls)
        print(f"{cls:<11}{r['model']:<9}{r['effort']:<9}  {r['why'][:64]}")
    print("\nescalation rules (a node must NAME the one it uses, max "
          f"{MAX_ESCALATIONS}):")
    for k, v in ESCALATIONS.items():
        print(f"  {k:<18} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
