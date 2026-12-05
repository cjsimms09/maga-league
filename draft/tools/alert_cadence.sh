#!/usr/bin/env bash
# DOES TONIGHT'S BOARD FAILURE DESERVE A NOTIFICATION, OR JUST A STATE UPDATE?
#
# Cory, 2026-12-05: "will I stop getting email about failed board now?" Issue
# #29 had 116 comments when he asked — one per night since 2026-09-11, each one
# an email, nearly all of them identical.
#
# THAT IS WHY THE OUTAGE LASTED THREE MONTHS. An alarm that fires nightly with
# the same contents trains its reader to stop opening it, and this repo already
# knew: register 319's note reads "A notification that cannot distinguish two
# different faults trains its reader to stop opening it" — and then the same
# step sent 116 indistinguishable ones.
#
# ── THE RULE ────────────────────────────────────────────────────────────────
#   the failure SET changed            -> COMMENT   (a new fault is news)
#   unchanged, heartbeat day reached   -> COMMENT   (nothing goes quiet forever)
#   unchanged, inside the heartbeat    -> SUPPRESS  (nothing new to say)
#
# SUPPRESS IS NOT SILENCE. The caller still edits the issue body in place with
# the repeat count and first-seen date — `gh issue edit` does not notify — and
# the issue stays OPEN, so the state is readable on a night that sends nothing.
# Total silence on a live defect is the opposite failure and the worse one,
# which is what the heartbeat is for.
#
# ⚠️ WHY THIS IS A FILE AND NOT TWENTY LINES OF YAML. `netlify-ignore.sh` is the
# precedent in this repo and the reason is the same: a notification policy that
# can only be exercised by waiting for a real failure at 08:00 UTC is a policy
# nobody can test. Getting it backwards fails silently in BOTH directions —
# never notifying (the outage goes unseen) or always notifying (nothing
# changes). `alert_cadence.test.sh` asserts both.
#
# Usage: alert_cadence.sh <fingerprint> <today YYYY-MM-DD> <heartbeat_days> [old_body_file]
# Prints: DECISION=COMMENT|SUPPRESS / WHY=<text> / STATE=<marker> / SEEN / FIRST
set -uo pipefail

FP="${1:?fingerprint required}"
TODAY="${2:?today (YYYY-MM-DD) required}"
HEARTBEAT="${3:?heartbeat days required}"
OLD_FILE="${4:-}"

OLD_BODY=""
if [ -n "$OLD_FILE" ] && [ -f "$OLD_FILE" ]; then
  OLD_BODY="$(cat "$OLD_FILE")"
fi

field() {  # <name> <pattern-class>
  printf '%s' "$OLD_BODY" \
    | sed -n "s/.*<!-- *alert-state[^>]*$1=\\($2\\)[^>]*-->.*/\\1/p" | head -1
}

PREV_FP="$(field fp '[0-9a-f]\{6,\}')"
PREV_DAY="$(field told '[0-9-]\{10\}')"
SEEN="$(field seen '[0-9]\{1,\}')"
FIRST="$(field first '[0-9-]\{10\}')"
[ -n "$SEEN" ] || SEEN=0
[ -n "$FIRST" ] || FIRST="$TODAY"

days_between() {  # <from> <to> -> whole days, or empty when undatable
  local a b
  a="$(date -u -d "$1" +%s 2>/dev/null)" || return 1
  b="$(date -u -d "$2" +%s 2>/dev/null)" || return 1
  echo $(( (b - a) / 86400 ))
}

AGE=""
if [ -n "$PREV_DAY" ]; then
  AGE="$(days_between "$PREV_DAY" "$TODAY" || true)"
fi

DECISION="COMMENT"
if [ -z "$PREV_FP" ]; then
  WHY="no previous notice recorded on this issue"
elif [ "$FP" != "$PREV_FP" ]; then
  WHY="the failure set CHANGED (was ${PREV_FP}, now ${FP})"
  SEEN=0
  FIRST="$TODAY"
elif [ -z "$AGE" ]; then
  # ⚠️ FAIL LOUD, NOT QUIET. An unparseable or missing last-told date must
  # NOTIFY. Suppressing on a date we cannot read is how a mechanism built to
  # reduce noise becomes one that hides an outage.
  WHY="unchanged failure set but the last-notified date is unreadable — notifying rather than guessing"
elif [ "$AGE" -ge "$HEARTBEAT" ]; then
  WHY="${HEARTBEAT}-day heartbeat on an unchanged failure set (last told ${PREV_DAY}, ${AGE} days ago)"
else
  DECISION="SUPPRESS"
  WHY="identical failure set, last notified ${PREV_DAY} (${AGE}d ago, heartbeat ${HEARTBEAT}d)"
fi

SEEN=$((SEEN + 1))
# On SUPPRESS the told-date must NOT advance, or the heartbeat never arrives:
# every night would be "0 days since last told" and the notice would be
# suppressed forever. That is the single way this mechanism could silence a real
# outage, and it is the case the test suite pins first.
TOLD="$TODAY"
[ "$DECISION" = "SUPPRESS" ] && TOLD="$PREV_DAY"

echo "DECISION=$DECISION"
echo "WHY=$WHY"
echo "SEEN=$SEEN"
echo "FIRST=$FIRST"
echo "STATE=<!-- alert-state fp=$FP told=$TOLD seen=$SEEN first=$FIRST -->"
