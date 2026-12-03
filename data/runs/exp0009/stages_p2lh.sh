# The three stages of P2LH: P2LHF (checks, $0), P2LHX (the paid run and its replay), P2LHEND (report and figure, $0).
# Sourced by run_p2lh.sh after lib_p2lh.sh. Needs no Neo4j: ContextRAG reads the corpus files.

# ---- P2LHF -------------------------------------------------------------------------------------------------------------

p2lhf_p2l_closed() {  # P2L's last stage is done: P2LH reads its finished ladder
  if smoke; then event NOTE "SMOKE: P2L's state is not part of the smoke's temporary folder: skipped"; return 0; fi
  [ -e "$ROOT/state/P2LEND.done" ] || stop_run user "expected P2L to be closed ($ROOT/state/P2LEND.done), found none"
}

p2lhf_inputs() {  # the ContextRAG policy copy equals EXP-0007's, the pin is the registered high pin
  p2lhf_have=$(sha256sum "$ROOT/inputs_p2l/always_ctx_high.json" | cut -d' ' -f1)
  p2lhf_want=$(sha256sum "data/runs/exp0007/inputs/always_ctx_high.json" | cut -d' ' -f1)
  [ "$p2lhf_have" = "$p2lhf_want" ] \
    || stop_run user "expected inputs_p2l/always_ctx_high.json to equal EXP-0007's (sha256 $p2lhf_want), found $p2lhf_have"
  p2lhf_pin=$(sha256sum "$INPUTS/pin_agent_luna_final_high.json" | cut -d' ' -f1)
  case $p2lhf_pin in 3591e4d8*) ;; *) stop_run user "expected the ContextRAG pin to start 3591e4d8, found $p2lhf_pin" ;; esac
  gate_pass "ContextRAG policy copy and the high pin"
}

p2lhf_estimate() {  # the window and wall guard, the price above the step, the estimate against the ledger; writes estimate.json
  p2lhf_text=$($L4 estimate --root "$ROOT" --write 2>&1) \
    || { echo "$p2lhf_text"; stop_run user "the estimate gate failed (window, wall W = 71 sheets, price or ledger): $p2lhf_text"; }
  event NOTE "$p2lhf_text"
}

p2lhf_balance() {  # the OpenRouter balance covers the run's cap
  p2lhf_cap=$(p2l_strip_cr "$($L4 run-cap --root "$ROOT")") || stop_run topup "no money left under the P2LH ledger"
  # shellcheck disable=SC2046
  p2lhf_text=$($L balance --needed "$p2lhf_cap" $(p2l_balance_args)) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$p2lhf_cap"
  event NOTE "$p2lhf_text"
}

stage_P2LHF() {
  mkdir -p "$P2LH_DIR"
  once p2l_closed p2lhf_p2l_closed
  once inputs p2lhf_inputs
  once estimate p2lhf_estimate
  require_frozen_p2lh
  gate_pass "E10, E11, P2, E12, P2L, D12 verify and no frozen path changed since E12"
  p2lhf_balance   # not a once-step: the balance is read again each time P2LHF runs
  outputs "$P2LH_DIR/estimate.json"
}

# ---- P2LHX -------------------------------------------------------------------------------------------------------------

stage_P2LHX() {
  SD=$P2LH_DIR; QROOT=$P2L_LADDER/questions; CACHE=$SD/cache.sqlite; EXPERIMENT=EXP-0009-P2LH
  mkdir -p "$SD/runs" "$SD/replays"
  require_frozen_p2lh
  p2lh_paid_run
  p2lh_replay_run
  outputs "$SD/runs/$P2LH_RUN_ID/answers.jsonl"
}

# ---- P2LHEND -----------------------------------------------------------------------------------------------------------

P2LHEND_FAILED=

p2lhend_try() {  # p2lhend_try <name> <command...>: a failed report is noted and the next one still runs
  et_name=$1; shift
  if "$@" > "$LOGS/p2lhend_$et_name.txt" 2>&1; then event NOTE "report $et_name ok"
  else event NOTE "report $et_name FAILED, see $LOGS/p2lhend_$et_name.txt"; P2LHEND_FAILED="$P2LHEND_FAILED $et_name"; fi
}

p2lhend_records() {  # the record check of every P2LH run
  pr_failed=0
  for pr_run in "$P2LH_DIR"/runs/L9-*; do
    [ -d "$pr_run" ] || continue
    $L records-check --run-dir "$pr_run" || pr_failed=1
  done
  return $pr_failed
}

p2lhend_report() {  # the four rungs on real data; the smoke has only H30g22, so its report names that rung alone
  rm -rf "${ROOT:?}/${P2LH_REPORT:?}"
  if smoke; then $L4 report --root "$ROOT" --out "$P2LH_REPORT" --rungs "$P2LH_RUNG"
  else $L4 report --root "$ROOT" --out "$P2LH_REPORT"; fi
}

p2lhend_figure() {  # the project's Python has no matplotlib: P2L_PLOT_PY names one that has it (README_P2LH.md)
  "${P2L_PLOT_PY:-python}" "$SCRIPTS/p2lh_figure.py" --report-dir "$ROOT/$P2LH_REPORT" --v21-dir data/runs/exp0008/reports/ladder
}

stage_P2LHEND() {
  mkdir -p "$ROOT/$P2LH_REPORT"
  require_frozen_p2lh
  p2lhend_try records p2lhend_records
  p2lhend_try report p2lhend_report
  if smoke; then event NOTE "SMOKE: the figure is not drawn from the smoke's canned data"
  else p2lhend_try figure p2lhend_figure; fi
  p2lhend_try ledger $L4 spent --root "$ROOT"
  event NOTE "ledger: $($L4 spent --root "$ROOT" | tr '\n' ' ')"
  [ -z "$P2LHEND_FAILED" ] || stop_run infra "these reports failed:$P2LHEND_FAILED"
  outputs "$LOGS/p2lhend_ledger.txt"
}
