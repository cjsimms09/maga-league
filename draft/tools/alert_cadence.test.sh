#!/usr/bin/env bash
# The notification policy, asserted in BOTH directions.
#
# Getting this backwards fails silently either way: never notifying (an outage
# runs for months unseen — which is what just happened, 86 days) or always
# notifying (116 emails, which is what caused it). Neither surfaces as an error,
# so the contract gets a test. Same reasoning as netlify-ignore.test.sh.
#
# Run: bash draft/tools/alert_cadence.test.sh
set -uo pipefail
cd "$(dirname "$0")"
SUT="$PWD/alert_cadence.sh"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
pass=0; fail=0

body() {  # <fp> <told> <seen> <first> -> file
  local f="$TMP/body.$RANDOM"
  printf 'some notice text\n\n<!-- alert-state fp=%s told=%s seen=%s first=%s -->\n' \
    "$1" "$2" "$3" "$4" > "$f"
  echo "$f"
}

check() {  # <name> <expected-decision> <fp> <today> <heartbeat> [body]
  local name="$1" want="$2"; shift 2
  local out got
  out="$(bash "$SUT" "$@" 2>&1)"
  got="$(printf '%s' "$out" | sed -n 's/^DECISION=//p')"
  if [ "$got" = "$want" ]; then
    pass=$((pass+1)); echo "PASS  $name"
  else
    fail=$((fail+1)); echo "FAIL  $name -> $got, expected $want"
    printf '        %s\n' "$out"
  fi
}

field() { printf '%s' "$1" | sed -n "s/^$2=//p"; }

echo "── the three rules ──"
# 1. A changed failure set is always news.
check "a CHANGED failure set comments" COMMENT \
  aaaaaaaaaaaa 2026-12-06 7 "$(body bbbbbbbbbbbb 2026-12-05 4 2026-12-01)"
# 2. An identical set inside the heartbeat says nothing.
check "an IDENTICAL set inside the heartbeat is suppressed" SUPPRESS \
  aaaaaaaaaaaa 2026-12-06 7 "$(body aaaaaaaaaaaa 2026-12-05 4 2026-12-01)"
# 3. An identical set still speaks on the heartbeat day.
check "an IDENTICAL set comments on the heartbeat day" COMMENT \
  aaaaaaaaaaaa 2026-12-12 7 "$(body aaaaaaaaaaaa 2026-12-05 9 2026-12-01)"
check "one day BEFORE the heartbeat is still suppressed" SUPPRESS \
  aaaaaaaaaaaa 2026-12-11 7 "$(body aaaaaaaaaaaa 2026-12-05 9 2026-12-01)"

echo
echo "── it must never go quiet on a real outage ──"
check "a FIRST notice on a fresh issue comments" COMMENT \
  aaaaaaaaaaaa 2026-12-06 7
check "no state marker at all comments" COMMENT \
  aaaaaaaaaaaa 2026-12-06 7 "$(printf 'plain body\n' > "$TMP/plain"; echo "$TMP/plain")"
check "an UNREADABLE last-told date comments rather than guessing" COMMENT \
  aaaaaaaaaaaa 2026-12-06 7 "$(body aaaaaaaaaaaa not-a-date 3 2026-12-01)"
check "heartbeat 0 means every night comments (an escape hatch that works)" COMMENT \
  aaaaaaaaaaaa 2026-12-06 0 "$(body aaaaaaaaaaaa 2026-12-06 4 2026-12-01)"

echo
echo "── THE ONE WAY THIS COULD SILENCE AN OUTAGE ──"
# If SUPPRESS advanced the told-date, every night would read "0 days since last
# told" and the heartbeat would never arrive. Walk seven suppressed nights and
# assert the seventh speaks.
st="$(body aaaaaaaaaaaa 2026-12-05 1 2026-12-05)"
spoke=""
for d in 06 07 08 09 10 11 12; do
  out="$(bash "$SUT" aaaaaaaaaaaa "2026-12-$d" 7 "$st")"
  dec="$(field "$out" DECISION)"
  marker="$(field "$out" STATE)"
  printf 'some notice\n\n%s\n' "$marker" > "$TMP/walk"
  st="$TMP/walk"
  [ "$dec" = "COMMENT" ] && spoke="2026-12-$d"
done
if [ "$spoke" = "2026-12-12" ]; then
  pass=$((pass+1)); echo "PASS  seven suppressed nights then the heartbeat SPEAKS on day 7"
else
  fail=$((fail+1)); echo "FAIL  heartbeat never arrived across 7 suppressed nights (spoke: ${spoke:-never})"
fi

echo
echo "── the state it hands back ──"
out="$(bash "$SUT" aaaaaaaaaaaa 2026-12-06 7 "$(body aaaaaaaaaaaa 2026-12-05 4 2026-12-01)")"
if [ "$(field "$out" SEEN)" = "5" ] && [ "$(field "$out" FIRST)" = "2026-12-01" ]; then
  pass=$((pass+1)); echo "PASS  a suppressed night increments seen and keeps first-seen"
else
  fail=$((fail+1)); echo "FAIL  seen/first wrong: $out"
fi
out="$(bash "$SUT" zzzzzzzzzzzz 2026-12-06 7 "$(body aaaaaaaaaaaa 2026-12-05 4 2026-12-01)")"
if [ "$(field "$out" SEEN)" = "1" ] && [ "$(field "$out" FIRST)" = "2026-12-06" ]; then
  pass=$((pass+1)); echo "PASS  a changed set resets seen and first-seen"
else
  fail=$((fail+1)); echo "FAIL  reset wrong: $out"
fi

echo
echo "$pass/$((pass+fail)) alert-cadence checks passed"
[ "$fail" -eq 0 ] || exit 1
