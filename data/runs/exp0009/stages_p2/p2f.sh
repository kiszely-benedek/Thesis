# P2F: readiness and the E11 freeze, $0. Sourced by run_p2.sh.
#
# Every check that a paid step relies on is made here, once, before the first paid call; then E11 (the code), P2.sha256
# (the registered inputs) are written, each once and never overwritten. Later stages re-check them (`require_frozen_p2`).
# A step that fails stops the launcher; a rerun redoes only the steps without a marker in state/steps/.

P2_BALANCE_NEEDED_USD=8.00   # the P2 ledger cap: the balance must cover all of it before the freeze

p2f_readiness() {  # PREREG_P2 filled and committed, P1 closed, the smoke passed at this commit, disk free
  if smoke; then event NOTE "SMOKE: readiness reads PREREG_P2 and git, which a smoke has not: skipped"; return 0; fi
  $L2 readiness --root "$ROOT" > "$LOGS/p2_readiness.txt" 2>&1 \
    || { cat "$LOGS/p2_readiness.txt"; stop_run user "P2 is not ready, see $LOGS/p2_readiness.txt"; }
  gate_pass "readiness: $(cat "$LOGS/p2_readiness.txt")"
}

p2f_g0f() {  # G0f: no system-side file changed since E9, so V2T-A2 is the frozen system; prints []
  p2f_list=$($L g0f) || stop_run user "G0f failed: system-side files changed since E9: $p2f_list"
  gate_pass "G0f diff: $p2f_list"
}

p2f_tests() {  # the P2 tests are green at this commit
  if smoke; then event NOTE "SMOKE: the P2 tests are pytest, not part of the chain"; return 0; fi
  try $P -m pytest tests/qa/exp0009 -q -k p2 > "$LOGS/p2_tests.txt" 2>&1
  gate_pass "P2 tests: $(tail -n 1 "$LOGS/p2_tests.txt")"
}

p2f_inputs() {  # the tau copy equals EXP-0008's, and E10 still verifies: no P1 input, pin or script moved
  p2f_source=data/runs/exp0008/tune/dev/D100g21d100Vf/taus.json
  p2f_have=$(sha256sum "$ROOT/inputs_p2/taus.json" | cut -d' ' -f1); p2f_want=$(sha256sum "$p2f_source" | cut -d' ' -f1)
  [ "$p2f_have" = "$p2f_want" ] \
    || stop_run user "expected inputs_p2/taus.json to equal $p2f_source (sha256 $p2f_want), found $p2f_have"
  sha256sum -c --quiet "$PREREG/E10.sha256" > "$LOGS/frozen_check_e10.txt" 2>&1 \
    || stop_run user "a file hashed in E10 changed, see $LOGS/frozen_check_e10.txt"
  gate_pass "tau copy and E10 verify"
}

p2f_plan() {  # plan_p2.json equals the plan recomputed from seeds.json, plan.json and the A2 question files
  if smoke; then   # a smoke has a stub seeds.json and small question files: p2_smoke writes the plan, nothing to check
    try $P2_SMOKE plan --root "$ROOT" > "$LOGS/p2_plan.txt"
    return 0
  fi
  try $L2 p2-plan --root "$ROOT" --check
}

p2f_balance() {  # the OpenRouter balance covers the whole P2 ledger cap
  event NOTE "$($L2 estimate --root "$ROOT")"
  # shellcheck disable=SC2046
  $L balance --needed "$P2_BALANCE_NEEDED_USD" $(p2_balance_args) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$P2_BALANCE_NEEDED_USD"
}

p2f_refuse_refreeze() {  # a finished freeze is part of the record: deleting and rewriting its files would falsify it
  if [ -e "$PREREG/E11.sha256" ] && [ -e "$STATE/P2F.done" ]; then
    stop_run user "P2F refuses to run again: $PREREG/E11.sha256 is written and P2F is done; the E11 files stay as they are"
  fi
}

stage_P2F() {
  p2f_refuse_refreeze
  once readiness p2f_readiness
  once g0f p2f_g0f
  once tests p2f_tests
  once inputs p2f_inputs
  once plan p2f_plan
  once balance p2f_balance
  once freeze try $L2 freeze --root "$ROOT"
  outputs "$PREREG/E11.sha256" "$PREREG/P2.sha256"
}
