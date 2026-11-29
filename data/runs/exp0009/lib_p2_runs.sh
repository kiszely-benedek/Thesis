# Arms, capped paid runs and replays of the stage-P2 launcher: sourced by run_p2.sh after lib.sh and lib_p2.sh.
#
# Each function is a copy of one in lib_runs.sh (named in its comment), because lib_runs.sh is not sourced: its caps
# and ledger are P1's ($26.87, the P1 step ceilings). Here the caps come from `$L2 run-cap` (the P2E ceiling and the
# $8.00 P2 ledger). The functions take no ledger folder of their own, so a later stage (the ladder) can source this
# file unchanged and pass its own steps. Nothing here knows about V corpora or plants.
#
# A stage sets, before it calls anything here:
#   SD     the arm's folder (its runs, replays, corpora and cache live there)    CACHE       the response cache
#   QROOT  where the question files are                                          EXPERIMENT  the name written into run_config.json
# Money rule (ADR-0071 decision 4): NO dry run. A run's cap is its question count x the tier's cost per question x 1.5,
# cut to the step ceiling and the P2 ledger left; the balance must cover it. A resume adds what the run already spent.

P2_DEADLINE_S=120    # setting A of the cascade: 30 s Cypher timeout, 120 s per question (as lib_runs.sh DEADLINE_S)

p2_arm_spec() {  # p2_arm_spec <CYP-A|AG>: sets AR_* for the arm. Copy of arm_spec, A2 only; both tiers read $SD/corpora
  case $1 in
    CYP-A) AR_STRATEGY=cypher_rag_lines; AR_PARAMS=$INPUTS/params_cypher_v2t_a.json; AR_PIN=$INPUTS/pin_cypher_luna_low.json; AR_TIER=cyp ;;
    AG) AR_STRATEGY=graph_agent_lines; AR_PARAMS=$INPUTS/params_agent_v2t.json; AR_PIN=$INPUTS/pin_agent_luna_final_high.json; AR_TIER=ag ;;
    *) stop_run infra "unknown arm $1" ;;
  esac
  AR_SYSTEM=A2
  AR_CORPORA=$SD/corpora
  if smoke && [ "$AR_TIER" = cyp ]; then   # no Neo4j in the smoke: the agent stands in for the Cypher tier
    AR_STRATEGY=graph_agent_lines; AR_PARAMS=$INPUTS/params_agent_v2t.json; AR_PIN=$INPUTS/pin_agent_luna_final_high.json
  fi
}

p2_harness_cmd() {  # the command that runs the harness (copy of harness_cmd, A2 only): the smoke's has a fake transport
  if smoke; then echo "$P -m plantgraph.qa.exp0009.smoke_harness a2"; else echo "$P -m plantgraph.qa.harness"; fi
}

p2_balance_args() { if smoke; then echo "--fake-balance ${E10_FAKE_BALANCE:-100}"; fi; }   # copy of balance_args

p2_cost_per_question() {  # the identity arm's measured dollars per scope-R question for <cyp|ag> (p2_caps, design section 7)
  $P -c "from plantgraph.qa.exp0009.p2_caps import cost_per_question_usd; print(cost_per_question_usd('$1'))"
}

p2_needs_database() {  # p2_needs_database <run-id> <yes|no: is the run replayed?>: copy of needs_database
  if [ ! -f "$SD/runs/$1.complete" ]; then return 0; fi
  if [ "$2" = yes ] && [ ! -e "$SD/replays/INF-$1.replayed" ]; then return 0; fi
  return 1
}

p2_run_checks() {  # p2_run_checks <run-id>: copy of run_checks, A2 only: the records check, the F7 hashes, the health check
  rc_dir=$SD/runs/$1
  $L records-check --run-dir "$rc_dir" || stop_run infra "$1: the measurement record is incomplete (calls, tokens, cost, latency, provider)"
  $L check-run-config --run-dir "$rc_dir" --corpora-root "$AR_CORPORA" \
    || stop_run infra "$1: its run_config.json lacks the code or corpus hashes"
  if smoke; then return 0; fi
  $P -m plantgraph.qa.exp0007 health --run-dir "$rc_dir" --kind tier || stop_run infra "$1: technical fault, read $LOGS/$1.log"
}

p2_paid_run() {  # p2_paid_run <arm> <run-id> <corpus>: one capped run, then its record checks. Copy of paid_run
  pr_arm=$1; pr_id=$2; pr_corpus=$3
  p2_arm_spec "$pr_arm"
  if [ -f "$SD/runs/$pr_id.complete" ]; then event NOTE "skip $pr_id (complete)"; return 0; fi
  pr_cap=$($L2 run-cap --root "$ROOT" --tier "$AR_TIER" --questions "$QROOT/$pr_corpus/questions.jsonl" \
    --run-dir "$SD/runs/$pr_id") \
    || stop_run topup "no money left for $pr_id under the P2E ceiling or the \$8.00 P2 ledger"
  # shellcheck disable=SC2046
  $L balance --needed "$pr_cap" $(p2_balance_args) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$pr_cap for $pr_id"
  pr_cost=$(p2_cost_per_question "$AR_TIER") || stop_run infra "no cost per question for $pr_id"
  event START "$pr_id arm $pr_arm on $pr_corpus, cap \$$pr_cap"
  pr_rc=0
  # shellcheck disable=SC2046
  $(p2_harness_cmd) --run-id "$pr_id" --experiment "$EXPERIMENT" --corpus "$pr_corpus:test" \
    --strategy "$AR_STRATEGY" --strategy-params-json "$AR_PARAMS" --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/runs" --cache-path "$CACHE" \
    --allow-paid-calls --cost-per-question-usd "$pr_cost" --max-spend-usd "$pr_cap" --concurrency 4 \
    --question-deadline-s "$P2_DEADLINE_S" >> "$LOGS/$pr_id.log" 2>&1 || pr_rc=$?
  case $pr_rc in
    0) ;;
    3) event CAP "$pr_id reached its cap \$$pr_cap"; stop_run topup "$pr_id reached its spend cap of \$$pr_cap" ;;
    *) stop_run infra "$pr_id: harness exit $pr_rc, see $LOGS/$pr_id.log" ;;
  esac
  p2_run_checks "$pr_id"
  : > "$SD/runs/$pr_id.complete"
  event DONE "$pr_id"
}

p2_replay_run() {  # p2_replay_run <arm> <run-id> <corpus>: cache-only replay, concurrency 1, compared with its run. Copy of replay_run
  rp_arm=$1; rp_id=$2; rp_corpus=$3; rp_new=INF-$2; rp_rc=0
  p2_arm_spec "$rp_arm"
  rp_marker=$SD/replays/$rp_new.replayed
  if [ -e "$rp_marker" ]; then event NOTE "skip replay $rp_new (done)"; return 0; fi
  rm -rf "$SD/replays/$rp_new"
  # shellcheck disable=SC2046
  $(p2_harness_cmd) --run-id "$rp_new" --experiment "$EXPERIMENT-REPLAY" --corpus "$rp_corpus:test" \
    --strategy "$AR_STRATEGY" --strategy-params-json "$AR_PARAMS" --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/replays" --cache-path "$CACHE" \
    --concurrency 1 --question-deadline-s "$P2_DEADLINE_S" > "$LOGS/$rp_new.log" 2>&1 || rp_rc=$?
  # exit 2 is a cache miss: a Cypher replay may stop early near the 30 s limit (ADR-0062), a legitimate prefix
  [ $rp_rc -eq 0 ] || [ $rp_rc -eq 2 ] || stop_run infra "replay $rp_new failed (exit $rp_rc), see $LOGS/$rp_new.log"
  rp_prefix=no; case $rp_arm in CYP-*) rp_prefix=yes ;; esac
  rp_verdict=$($L replay-compare --replay-dir "$SD/replays/$rp_new" --run-dir "$SD/runs/$rp_id" --allow-prefix "$rp_prefix") \
    || stop_run infra "replay $rp_new differs from $rp_id"
  event NOTE "replay $rp_new: $rp_verdict"
  echo "$rp_id $rp_verdict" >> "$SD/replay_verdicts.txt"
  : > "$rp_marker"
}
