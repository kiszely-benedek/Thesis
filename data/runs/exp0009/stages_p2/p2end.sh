# P2END: the reports, the ledger and the demo database. $0. Sourced by run_p2.sh.
#
# The record check over every identity run, the E1-E4 report (plain = P1c's runs, V = the three resolver arms), the
# summary, the ledger line, and LAST the demo database restore (wipe, then H1000g21p1 with plant_lines: ADR-0064).
# As in P1's END, a failed report is named, the restore still runs, and only then does the stage stop. To restore the
# demo plant alone: sh data/runs/exp0009/demo_load.sh

P2END_FAILED=

p2end_try() {  # p2end_try <name> <command...>: a failed report is noted and the next one still runs (copy of end_try)
  et_name=$1; shift
  if "$@" > "$LOGS/p2end_$et_name.txt" 2>&1; then event NOTE "report $et_name ok"
  else event NOTE "report $et_name FAILED, see $LOGS/p2end_$et_name.txt"; P2END_FAILED="$P2END_FAILED $et_name"; fi
}

p2end_records() {  # the record check of every finished identity run; all are checked, any failure fails the report
  pr_failed=0
  for pr_run in "$ROOT"/p2/identity/e2e/*/live/runs/E2E-*; do
    [ -d "$pr_run" ] || continue
    $L records-check --run-dir "$pr_run" || pr_failed=1
  done
  return $pr_failed
}

p2end_headline_n() {  # the scored questions per plant, as registered in plan_p2.json
  $P -c "import sys
from pathlib import Path
from plantgraph.qa.exp0009.p2_plan import read_p2_plan
print(read_p2_plan(Path(sys.argv[1]) / 'prereg' / 'plan_p2.json').headline_n)" "$ROOT"
}

stage_P2END() {
  mkdir -p "$ROOT/reports/p2"
  require_frozen_p2
  p2end_try records p2end_records
  if smoke; then   # canned answers: the report refuses to join a run whose pin is not the tier's (the smoke's Cypher tier is the agent)
    event NOTE "SMOKE: the E1-E4 report and the summary are not run on the smoke's canned data"
  else
    p2end_try e2e $L2 identity-report --root "$ROOT" --headline-n "$(p2end_headline_n)"
    p2end_try summary $L2 p2-summary --root "$ROOT"
  fi
  p2end_try ledger $L2 spent --root "$ROOT"
  event NOTE "ledger: $($L2 spent --root "$ROOT")"
  demo_database   # LAST: the user's database ends on the demo plant, whatever failed above
  [ -z "$P2END_FAILED" ] || stop_run infra "these reports failed:$P2END_FAILED (the demo database restore ran first)"
  outputs "$LOGS/p2end_ledger.txt"
}
