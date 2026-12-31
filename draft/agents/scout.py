#!/usr/bin/env python3
"""Find open-source fantasy models worth copying from, and keep finding them.

⛔ WHY (register 617). Cory, 2026-12-31: *"we need to be constantly looking for
new models on github.. see what things these other models are doing that we
should copy or use.. there are tons of open source fantasy models out there"*

**THE PRECEDENT IS THE BEST THING THIS REPO HAS EVER DONE.** On 2026-08-19 we
read `ffanalytics/R/calc_projections.R` and wrote
`DUPLICATE-A-REAL-MODEL-2026-08-19.md` -- weighted Wilcox robust location,
weighted Harrell-Davis percentiles for floor/ceiling, replacement at
QB13/RB35/WR36/TE13/K8/DST3, and the finding that it emits rank, floor_rank and
ceiling_rank as THREE SEPARATE rankings and never folds ceiling into value.
Cory's *"why are we adding ceiling to everyone"* turned out to be the reference
implementation's own position. That one read changed a shipped weight. It
happened ONCE, by hand, sixteen months before this file.

**FREE AND KEYLESS, which is the standing constraint.** GitHub's search API
answers unauthenticated (measured 2026-12-31: HTTP 200). No token, no purchase
ask -- `NO PAID PROPS, NO ODDS API, EVER AGAIN` is about buying data, and this
buys nothing. Rate limit for anonymous search is ~10 requests/minute, so this
asks a handful of questions and stops.

⚠️ IT PROPOSES A READ, NEVER A CHANGE. The output is "go read this repo and
report what it does differently", with the licence recorded, because copying a
TECHNIQUE from a paper-like source and copying CODE are different acts with
different obligations. Nothing here edits the model.

⚠️ RULE 3e — A NULL IS A BUG REPORT UNTIL THE PROBE RETURNS A POSITIVE. The
network is not reachable from every runner. An empty result is reported as
`unreachable`, never as "there is nothing out there".

RUN:  python3 draft/agents/scout.py [--json] [--controls] [--offline]
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
SEEN = ROOT / "draft" / "data" / "model_scout_seen.json"

API = "https://api.github.com/search/repositories"
QUERIES = (
    "fantasy football projections",
    "fantasy football draft optimizer",
    "nfl player projections model",
)
MIN_STARS = 15
MAX_PROPOSALS = 2
TIMEOUT = 25

#: our own repo and the ones already read, so the scout proposes something NEW
ALWAYS_SKIP = {"cjsimms09/maga-league", "FantasyFootballAnalytics/ffanalytics"}


def _get(url: str) -> dict:
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      #: a generic client name on purpose: never the user's
                      #: name, project or email in an outbound header.
                      "User-Agent": "fantasy-model-scout"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode())


def load_seen() -> dict:
    if SEEN.exists():
        try:
            return json.loads(SEEN.read_text())
        except Exception:
            pass
    return {"_what": ("Repos the scout has already proposed, so it offers "
                      "something NEW each time rather than the same top hit "
                      "forever. Written by draft/agents/scout.py."),
            "seen": {}}


def search(offline: bool = False) -> dict:
    """Ask GitHub a few questions. Honest about failure."""
    if offline:
        return {"reachable": False, "reason": "offline requested", "repos": []}
    repos, errors = {}, []
    for q in QUERIES:
        url = (f"{API}?q={urllib.parse.quote(q)}+in:name,description"
               f"&sort=stars&order=desc&per_page=20")
        try:
            data = _get(url)
        except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
            errors.append(f"{q}: {type(e).__name__} {str(e)[:60]}")
            continue
        for item in data.get("items", []):
            full = item.get("full_name")
            if not full:
                continue
            repos[full] = {
                "full_name": full,
                "stars": item.get("stargazers_count", 0),
                "language": item.get("language"),
                "pushed_at": (item.get("pushed_at") or "")[:10],
                "description": (item.get("description") or "")[:200],
                "license": ((item.get("license") or {}).get("spdx_id")
                            or "NONE RECORDED"),
                "url": item.get("html_url"),
                "matched_query": q,
            }
    #: ⚠️ rule 3e: no repos AND no errors means the probe asked wrong, which is
    #: indistinguishable from "nothing exists" unless it is said out loud.
    reachable = bool(repos)
    return {"reachable": reachable, "repos": list(repos.values()),
            "errors": errors,
            "reason": (None if reachable else
                       ("every query failed: " + "; ".join(errors[:3]))
                       if errors else "queries returned zero items")}


def rank(repos: list[dict], seen: dict) -> list[dict]:
    """Newest-and-liveliest first, never one we have already proposed."""
    cut = (dt.date.today() - dt.timedelta(days=365 * 3)).isoformat()
    out = []
    for r in repos:
        if r["full_name"] in ALWAYS_SKIP or r["full_name"] in seen:
            continue
        if r["stars"] < MIN_STARS:
            continue
        #: a model abandoned before the modern scoring era is a history lesson,
        #: not a technique to copy.
        if r["pushed_at"] and r["pushed_at"] < cut:
            continue
        out.append(r)
    out.sort(key=lambda r: (r["pushed_at"], r["stars"]), reverse=True)
    return out


def propose(offline: bool = False, write: bool = True) -> dict:
    found = search(offline=offline)
    store = load_seen()
    ranked = rank(found["repos"], store.get("seen", {}))
    picks = ranked[:MAX_PROPOSALS]
    if write and picks:
        for p in picks:
            store.setdefault("seen", {})[p["full_name"]] = {
                "proposed_on": dt.date.today().isoformat(),
                "stars": p["stars"], "license": p["license"]}
        SEEN.write_text(json.dumps(store, indent=1) + "\n")
    return {"reachable": found["reachable"], "reason": found["reason"],
            "errors": found.get("errors", []),
            "n_found": len(found["repos"]), "n_eligible": len(ranked),
            "proposals": picks,
            "already_seen": len(store.get("seen", {}))}


def controls(out=None) -> tuple[bool, dict]:
    o = out or sys.stdout
    ok, bad, vals = [], [], {}

    def ck(label, cond):
        (ok if cond else bad).append(label)
        print(f"  {'PASS' if cond else 'FAIL'}  {label}", file=o)

    #: KNOWN NEGATIVE — the offline path must say unreachable, not "none out
    #: there". This is rule 3e made executable.
    off = search(offline=True)
    ck("KNOWN NEGATIVE — offline reports unreachable, not an empty finding",
       off["reachable"] is False and off["reason"])

    #: KNOWN POSITIVE / NEGATIVE for the ranking, with no network at all.
    fake = [
        {"full_name": "a/live", "stars": 300, "pushed_at": "2026-11-01",
         "language": "Python", "description": "", "license": "MIT", "url": ""},
        {"full_name": "b/tiny", "stars": 2, "pushed_at": "2026-11-01",
         "language": "R", "description": "", "license": "MIT", "url": ""},
        {"full_name": "c/abandoned", "stars": 900, "pushed_at": "2019-01-01",
         "language": "Python", "description": "", "license": "MIT", "url": ""},
        {"full_name": "cjsimms09/maga-league", "stars": 999,
         "pushed_at": "2026-12-01", "language": "JavaScript",
         "description": "", "license": "", "url": ""},
    ]
    got = [r["full_name"] for r in rank(fake, {"d/already": {}})]
    ck(f"KNOWN POSITIVE — a live, popular repo ranks ({got})", "a/live" in got)
    ck("KNOWN NEGATIVE — a 2-star repo is dropped", "b/tiny" not in got)
    ck("KNOWN NEGATIVE — a repo abandoned in 2019 is dropped",
       "c/abandoned" not in got)
    ck("KNOWN NEGATIVE — our OWN repo is never proposed",
       "cjsimms09/maga-league" not in got)
    ck("KNOWN NEGATIVE — an already-seen repo is not re-proposed",
       "d/already" not in [r["full_name"] for r in rank(
           fake + [{"full_name": "d/already", "stars": 300,
                    "pushed_at": "2026-11-01", "language": "Python",
                    "description": "", "license": "MIT", "url": ""}],
           {"d/already": {}})])
    vals["ranked_fake"] = got

    print(f"\n  {len(ok)} passed, {len(bad)} failed", file=o)
    return (not bad), vals


def main(argv) -> int:
    if "--controls" in argv:
        passed, _ = controls()
        return 0 if passed else 1
    passed, _ = controls(out=sys.stderr)
    doc = propose(offline="--offline" in argv, write="--no-write" not in argv)
    doc["controls_all_passed"] = passed
    if "--json" in argv:
        print(json.dumps(doc, indent=1))
        return 0
    print(f"\n  OPEN-SOURCE MODEL SCOUT")
    if not doc["reachable"]:
        print(f"   ⛔ UNREACHABLE — {doc['reason']}")
        print("   (rule 3e: this is a bug report, NOT 'nothing is out there')")
        return 0
    print(f"   found {doc['n_found']} · eligible {doc['n_eligible']} · "
          f"already read {doc['already_seen']}")
    for p in doc["proposals"]:
        print(f"\n   {p['full_name']}  ({p['stars']}* · {p['language']} · "
              f"pushed {p['pushed_at']} · licence {p['license']})")
        print(f"     {p['description'][:150]}")
        print(f"     {p['url']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
