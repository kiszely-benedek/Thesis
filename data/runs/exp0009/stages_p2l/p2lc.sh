# P2LC: the cascade on all four rungs. PAID, about $0.42. Sourced by run_p2l.sh.
#
# The cascade is V2T-A2's two tiers (Cypher, agent) joined by the report. Per rung, smallest first: load the plant into
# Neo4j (the Cypher tier queries it), run the Cypher tier and replay it, run the agent tier and replay it. After the four
# rungs the demo database is restored (nothing later needs Neo4j) and a free partial report shows the cascade curve.
# The recipe is EXP-0008's m5_ladder.sh; only the ids, the ledger and the load root differ.

P2L_DB_MARK=$STATE/p2l_db_ladder   # present while Neo4j holds a ladder plant: P2LEND and every stop message read it

p2lc_load() {  # RUNG loaded into Neo4j with plant_lines (smoke: files only); the first load's ingest.json is kept
  pl_args=
  if smoke; then pl_args=--smoke; else event NOTE "load $RUNG into Neo4j (plant_lines), wiping the database first"; fi
  : > "$P2L_DB_MARK"   # written before the load: a load that dies half way has still replaced the demo plant
  # shellcheck disable=SC2086
  try $L load-a --root "$SD" --plant "$RUNG" $pl_args > "$LOGS/p2l_load_$RUNG.log" 2>&1
}

p2lc_rung() {  # both tiers of RUNG, each run followed by its replay
  pc_cyp=L9-CYP-$RUNG; pc_ag=L9-AG-$RUNG
  # The plant is reloaded on every resume that still has Cypher work for it (as P2E), not marked done once: the database
  # holds one plant at a time, and a stop may have been followed by anything, so a marker could not say what is loaded.
  if p2l_needs_database "$pc_cyp" yes; then p2lc_load; fi
  p2l_paid_run CYP-A "$pc_cyp" "$RUNG"
  p2l_replay_run CYP-A "$pc_cyp" "$RUNG"
  p2l_paid_run AG "$pc_ag" "$RUNG"
  p2l_replay_run AG "$pc_ag" "$RUNG"
}

p2lc_demo_restore() {  # the last Cypher replay is done: put the demo plant back, then clear the mark
  demo_database
  rm -f "$P2L_DB_MARK"
}

p2lc_partial_report() {  # the cascade, agent and Cypher cells per rung; ContextRAG is absent, so X1-X5 read NOT_RUN
  if smoke; then   # the report joins the Cypher tier's rows by strategy, and the smoke's Cypher tier is the agent
    event NOTE "SMOKE: the partial report is not run on the smoke's canned data (the Cypher stand-in cannot join)"; return 0
  fi
  rm -rf "$ROOT/reports/p2l/partial"
  $L3 ladder-report --root "$ROOT" --out reports/p2l/partial > "$LOGS/p2l_partial_report.txt" 2>&1 \
    || { cat "$LOGS/p2l_partial_report.txt"; stop_run infra "the partial report failed, see $LOGS/p2l_partial_report.txt"; }
}

stage_P2LC() {
  SD=$P2L_LADDER; QROOT=$SD/questions; CACHE=$SD/cache.sqlite; EXPERIMENT=EXP-0009-P2L-LADDER
  mkdir -p "$SD/runs" "$SD/replays"
  require_frozen_p2l
  event NOTE "ledger before the cascade: $($L3 spent --root "$ROOT" | head -n 1)"
  p2l_for_each_rung p2lc_rung
  once demo_restore p2lc_demo_restore
  once partial_report p2lc_partial_report
  find "$SD/runs" -name 'L9-CYP-*.complete' -o -name 'L9-AG-*.complete' | sort > "$SD/p2lc_completed_runs.txt"
  outputs "$SD/p2lc_completed_runs.txt"
}
