# P2LF: readiness and the E12 freeze, $0. Sourced by run_p2l.sh.
#
# Every check that a paid step relies on is made here, once, before the first paid call; then E12 (the code) and
# P2L.sha256 (the registered inputs) are written, each once and never overwritten. Later stages re-check them
# (`require_frozen_p2l`). A step that fails stops the launcher; a rerun redoes only the steps without a marker in
# state/steps/. `$ROOT/p2l/ladder` is the ladder's folder (design exp0009-p2l-ladder.md, section 6).

p2lf_readiness() {  # PREREG_P2L filled and committed, P2 closed, the smoke passed at this commit, disk and money free
  if smoke; then event NOTE "SMOKE: readiness reads PREREG_P2L and git, which a smoke has not: skipped"; return 0; fi
  $L3 readiness --root "$ROOT" > "$LOGS/p2l_readiness.txt" 2>&1 \
    || { cat "$LOGS/p2l_readiness.txt"; stop_run user "P2L is not ready, see $LOGS/p2l_readiness.txt"; }
  gate_pass "readiness: $(cat "$LOGS/p2l_readiness.txt")"
}

p2lf_g0f() {  # G0f: no system-side file changed since E9, so V2T-A2 is the frozen system; prints []
  p2lf_list=$($L g0f) || stop_run user "G0f failed: system-side files changed since E9: $p2lf_list"
  gate_pass "G0f diff: $p2lf_list"
}

p2lf_tests() {  # the P2L tests are green at this commit
  if smoke; then event NOTE "SMOKE: the P2L tests are pytest, not part of the chain"; return 0; fi
  try $P -m pytest tests/qa/exp0009 -q -k p2l > "$LOGS/p2l_tests.txt" 2>&1
  gate_pass "P2L tests: $(tail -n 1 "$LOGS/p2l_tests.txt")"
}

p2lf_inputs() {  # the ContextRAG policy copies equal EXP-0007's, the high pin is the registered one, E10/E11/P2 verify
  for p2lf_name in always_ctx_high.json always_ctx_low.json; do
    p2lf_have=$(sha256sum "$ROOT/inputs_p2l/$p2lf_name" | cut -d' ' -f1)
    p2lf_want=$(sha256sum "data/runs/exp0007/inputs/$p2lf_name" | cut -d' ' -f1)
    [ "$p2lf_have" = "$p2lf_want" ] \
      || stop_run user "expected inputs_p2l/$p2lf_name to equal data/runs/exp0007/inputs/$p2lf_name (sha256 $p2lf_want), found $p2lf_have"
  done
  p2lf_pin=$(sha256sum "$INPUTS/pin_agent_luna_final_high.json" | cut -d' ' -f1)
  case $p2lf_pin in 3591e4d8*) ;; *) stop_run user "expected the ContextRAG pin to start 3591e4d8, found $p2lf_pin" ;; esac
  for p2lf_name in E10 E11 P2; do
    sha256sum -c --quiet "$PREREG/$p2lf_name.sha256" > "$LOGS/frozen_check_${p2lf_name}_p2lf.txt" 2>&1 \
      || stop_run user "a file hashed in $p2lf_name.sha256 changed, see $LOGS/frozen_check_${p2lf_name}_p2lf.txt"
  done
  gate_pass "ContextRAG policy copies, the pin and E10, E11, P2 verify"
}

p2lf_plan() {  # plan_p2l.json equals the plan recomputed from seeds.json and plan.json
  if smoke; then   # a smoke plans tiny plants on dev seeds: p2l_smoke writes the plan, nothing to check
    try $P2L_SMOKE plan --root "$ROOT" > "$LOGS/p2l_plan.txt"
    return 0
  fi
  try $L3 p2l-plan --root "$ROOT" --check
}

p2lf_balance() {  # the OpenRouter balance covers the whole P2L ledger cap
  # shellcheck disable=SC2046
  p2lf_text=$($L balance --needed "$P2L_LEDGER_CAP_USD" $(p2l_balance_args)) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$P2L_LEDGER_CAP_USD"
  event NOTE "$p2lf_text"
}

p2lf_refuse_refreeze() {  # a finished freeze is part of the record: deleting and rewriting its files would falsify it
  if [ -e "$PREREG/E12.sha256" ] && [ -e "$STATE/P2LF.done" ]; then
    stop_run user "P2LF refuses to run again: $PREREG/E12.sha256 is written and P2LF is done; the E12 files stay as they are"
  fi
}

stage_P2LF() {
  p2lf_refuse_refreeze
  once readiness p2lf_readiness
  once g0f p2lf_g0f
  once tests p2lf_tests
  once inputs p2lf_inputs
  once plan p2lf_plan
  once balance p2lf_balance
  once freeze try $L3 freeze --root "$ROOT"
  outputs "$PREREG/E12.sha256" "$PREREG/P2L.sha256"
}
