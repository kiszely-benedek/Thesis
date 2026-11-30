# Arms, capped paid runs and replays of the stage-P2L launcher: sourced by run_p2l.sh after lib.sh and lib_p2l.sh.
#
# Each function is a copy of one in lib_p2_runs.sh (named in its comment), which is NOT sourced: it is frozen by E11 and
# P2-specific (its caps come from the P2E ceiling and the $8.00 P2 ledger, it has no ContextRAG arm, and it gives every
# arm 120 s per question where ContextRAG needs 300 s). Here the caps come from `$L3 run-cap`: a run's own cap cut to the
# $4.03 P2L ledger and to what the registered runs ledger has left (design section 8, ADR-0072 decision 7).
#
# A stage sets, before it calls anything here:
#   SD     the ladder root: its runs, replays, corpora, questions and cache live there   CACHE       the response cache
#   QROOT  where the question files are                                                 EXPERIMENT  the name written into run_config.json
# Money rule (ADR-0068 decision 1): NO dry run. A run's cap is its question count x the arm's cost key x 1.5, cut to the
# ledgers left; the balance must cover it. A resume adds what the run already spent.

P2L_DEADLINE_S=120       # setting A of the cascade: 30 s Cypher timeout, 120 s per question (as lib_runs.sh DEADLINE_S)
P2L_CTX_DEADLINE_S=300   # ContextRAG answers from one very long prompt, so it gets longer (EXP-0008 arm_deadline)

p2l_arm_spec() {  # p2l_arm_spec <CYP-A|AG|CTX>: sets AR_* for the arm. Copy of p2_arm_spec, with the ContextRAG arm added
  AR_SYSTEM=A2
  case $1 in
    CYP-A)   # the Cypher tier reads the kept copy of its Neo4j load
      AR_STRATEGY=cypher_rag_lines; AR_PARAMS=$INPUTS/params_cypher_v2t_a.json; AR_PIN=$INPUTS/pin_cypher_luna_low.json
      AR_TIER=cyp; AR_CORPORA=$SD/cypcorp/plant_lines; AR_DEADLINE=$P2L_DEADLINE_S; AR_HEALTH=tier ;;
    AG)
      AR_STRATEGY=graph_agent_lines; AR_PARAMS=$INPUTS/params_agent_v2t.json; AR_PIN=$INPUTS/pin_agent_luna_final_high.json
      AR_TIER=ag; AR_CORPORA=$SD/corpora; AR_DEADLINE=$P2L_DEADLINE_S; AR_HEALTH=tier ;;
    CTX)   # ContextRAG high pastes the whole plant into one prompt; it takes no strategy parameters
      AR_STRATEGY=context_rag; AR_PARAMS=; AR_PIN=$INPUTS/pin_agent_luna_final_high.json
      AR_TIER=ctx; AR_CORPORA=$SD/corpora; AR_DEADLINE=$P2L_CTX_DEADLINE_S; AR_HEALTH=ctx ;;
    *) stop_run infra "unknown arm $1" ;;
  esac
  if smoke && [ "$AR_TIER" = cyp ]; then   # no Neo4j in the smoke: the agent strategy stands in for the Cypher tier
    AR_STRATEGY=graph_agent_lines; AR_PARAMS=$INPUTS/params_agent_v2t.json; AR_CORPORA=$SD/corpora
  fi
}

p2l_harness_cmd() {  # the command that runs the harness (copy of p2_harness_cmd): the smoke's has a fake transport
  if smoke; then echo "$P -m plantgraph.qa.exp0009.smoke_harness a2"; else echo "$P -m plantgraph.qa.harness"; fi
}

p2l_strip_cr() { printf '%s' "$1" | tr -d '\r'; }   # Python on Windows prints CR LF; command substitution drops only the LF

p2l_params_args() { if [ -n "$AR_PARAMS" ]; then echo "--strategy-params-json $AR_PARAMS"; fi; }   # ContextRAG has none

p2l_balance_args() { if smoke; then echo "--fake-balance ${E10_FAKE_BALANCE:-100}"; fi; }   # copy of p2_balance_args

p2l_needs_database() {  # p2l_needs_database <run-id> <yes|no: is the run replayed?>: copy of p2_needs_database
  if [ ! -f "$SD/runs/$1.complete" ]; then return 0; fi
  if [ "$2" = yes ] && [ ! -e "$SD/replays/INF-$1.replayed" ]; then return 0; fi
  return 1
}

p2l_run_checks() {  # p2l_run_checks <run-id>: copy of p2_run_checks: the records check, the F7 hashes, the health check
  rc_dir=$SD/runs/$1
  $L records-check --run-dir "$rc_dir" || stop_run infra "$1: the measurement record is incomplete (calls, tokens, cost, latency, provider)"
  $L check-run-config --run-dir "$rc_dir" --corpora-root "$AR_CORPORA" \
    || stop_run infra "$1: its run_config.json lacks the code or corpus hashes"
  if smoke; then return 0; fi
  $P -m plantgraph.qa.exp0007 health --run-dir "$rc_dir" --kind "$AR_HEALTH" || stop_run infra "$1: technical fault, read $LOGS/$1.log"
}

p2l_paid_run() {  # p2l_paid_run <arm> <run-id> <rung>: one capped run, then its record checks. Copy of p2_paid_run
  pr_arm=$1; pr_id=$2; pr_rung=$3
  p2l_arm_spec "$pr_arm"
  if [ -f "$SD/runs/$pr_id.complete" ]; then event NOTE "skip $pr_id (complete)"; return 0; fi
  pr_cap=$($L3 run-cap --root "$ROOT" --rung "$pr_rung" --arm "$AR_TIER" --run-dir "$SD/runs/$pr_id") \
    || stop_run topup "no money left for $pr_id under the \$$P2L_LEDGER_CAP_USD P2L ledger or the \$26.87 runs ledger"
  pr_cap=$(p2l_strip_cr "$pr_cap")
  # shellcheck disable=SC2046
  $L balance --needed "$pr_cap" $(p2l_balance_args) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$pr_cap for $pr_id"
  pr_cost=$($L3 cost-key --root "$ROOT" --rung "$pr_rung" --arm "$AR_TIER") || stop_run infra "no cost per question for $pr_id"
  pr_cost=$(p2l_strip_cr "$pr_cost")
  event START "$pr_id arm $pr_arm on $pr_rung, cap \$$pr_cap"
  pr_rc=0
  # shellcheck disable=SC2046
  $(p2l_harness_cmd) --run-id "$pr_id" --experiment "$EXPERIMENT" --corpus "$pr_rung:test" \
    --strategy "$AR_STRATEGY" $(p2l_params_args) --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/runs" --cache-path "$CACHE" \
    --allow-paid-calls --cost-per-question-usd "$pr_cost" --max-spend-usd "$pr_cap" --concurrency 4 \
    --question-deadline-s "$AR_DEADLINE" >> "$LOGS/$pr_id.log" 2>&1 || pr_rc=$?
  case $pr_rc in
    0) ;;
    3) event CAP "$pr_id reached its cap \$$pr_cap"; stop_run topup "$pr_id reached its spend cap of \$$pr_cap" ;;
    *) stop_run infra "$pr_id: harness exit $pr_rc, see $LOGS/$pr_id.log" ;;
  esac
  p2l_run_checks "$pr_id"
  : > "$SD/runs/$pr_id.complete"
  event DONE "$pr_id"
}

p2l_replay_run() {  # p2l_replay_run <arm> <run-id> <rung>: cache-only replay, concurrency 1, compared with its run. Copy of p2_replay_run
  rp_arm=$1; rp_id=$2; rp_rung=$3; rp_new=INF-$2; rp_rc=0
  p2l_arm_spec "$rp_arm"
  rp_marker=$SD/replays/$rp_new.replayed
  if [ -e "$rp_marker" ]; then event NOTE "skip replay $rp_new (done)"; return 0; fi
  rm -rf "$SD/replays/$rp_new"
  # shellcheck disable=SC2046
  $(p2l_harness_cmd) --run-id "$rp_new" --experiment "$EXPERIMENT-REPLAY" --corpus "$rp_rung:test" \
    --strategy "$AR_STRATEGY" $(p2l_params_args) --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/replays" --cache-path "$CACHE" \
    --concurrency 1 --question-deadline-s "$AR_DEADLINE" > "$LOGS/$rp_new.log" 2>&1 || rp_rc=$?
  # exit 2 is a cache miss: a Cypher replay may stop early near the 30 s limit (ADR-0062), a legitimate prefix
  [ $rp_rc -eq 0 ] || [ $rp_rc -eq 2 ] || stop_run infra "replay $rp_new failed (exit $rp_rc), see $LOGS/$rp_new.log"
  rp_prefix=no; case $rp_arm in CYP-*) rp_prefix=yes ;; esac
  rp_verdict=$($L replay-compare --replay-dir "$SD/replays/$rp_new" --run-dir "$SD/runs/$rp_id" --allow-prefix "$rp_prefix") \
    || stop_run infra "replay $rp_new differs from $rp_id"
  event NOTE "replay $rp_new: $rp_verdict"
  echo "$rp_id $rp_verdict" >> "$SD/replay_verdicts.txt"
  : > "$rp_marker"
}
