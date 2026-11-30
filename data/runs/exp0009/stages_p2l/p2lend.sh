# P2LEND: the reports, the figure, the summary and the ledger, $0. Sourced by run_p2l.sh.
#
# The record check over every ladder run, the ladder report (X1-X6, figure CSVs), the figure, the summary and the ledger
# line; LAST, the demo database is restored if a ladder plant is still in Neo4j. As in P2's END, a failed report is named,
# the restore still runs, and only then does the stage stop. To restore the demo plant alone: sh data/runs/exp0009/demo_load.sh

P2LEND_FAILED=

p2lend_try() {  # p2lend_try <name> <command...>: a failed report is noted and the next one still runs (copy of p2end_try)
  et_name=$1; shift
  if "$@" > "$LOGS/p2lend_$et_name.txt" 2>&1; then event NOTE "report $et_name ok"
  else event NOTE "report $et_name FAILED, see $LOGS/p2lend_$et_name.txt"; P2LEND_FAILED="$P2LEND_FAILED $et_name"; fi
}

p2lend_records() {  # the record check of every finished ladder run; all are checked, any failure fails the report
  pr_failed=0
  for pr_run in "$SD"/runs/L9-*; do
    [ -d "$pr_run" ] || continue
    $L records-check --run-dir "$pr_run" || pr_failed=1
  done
  return $pr_failed
}

p2lend_report() {
  rm -rf "$ROOT/reports/p2l/ladder"
  $L3 ladder-report --root "$ROOT" --out reports/p2l/ladder
}

p2lend_figure() {  # the project's Python has no matplotlib: P2L_PLOT_PY names one that has it (README_P2L.md)
  "${P2L_PLOT_PY:-python}" "$SCRIPTS/p2l_figure.py" --report-dir "$ROOT/reports/p2l/ladder" --v21-dir data/runs/exp0008/reports/ladder
}

p2lend_restore_if_loaded() {  # a ladder plant is still in Neo4j (P2LC resumed after its restore, or a hand load): put the demo back
  if [ ! -e "$STATE/p2l_db_ladder" ]; then return 0; fi
  demo_database
  rm -f "$STATE/p2l_db_ladder"
}

stage_P2LEND() {
  SD=$P2L_LADDER
  mkdir -p "$ROOT/reports/p2l"
  require_frozen_p2l
  p2lend_try records p2lend_records
  if smoke; then   # canned answers: the report joins the Cypher tier by strategy, and the smoke's Cypher tier is the agent
    event NOTE "SMOKE: the ladder report, the figure and the summary are not run on the smoke's canned data"
  else
    p2lend_try report p2lend_report
    p2lend_try figure p2lend_figure
    p2lend_try summary $L3 p2l-summary --root "$ROOT"
  fi
  p2lend_try ledger $L3 spent --root "$ROOT"
  event NOTE "ledger: $($L3 spent --root "$ROOT" | tr '\n' ' ')"
  p2lend_restore_if_loaded   # LAST: the user's database ends on the demo plant, whatever failed above
  [ -z "$P2LEND_FAILED" ] || stop_run infra "these reports failed:$P2LEND_FAILED (the demo database restore ran first)"
  outputs "$LOGS/p2lend_ledger.txt"
}
