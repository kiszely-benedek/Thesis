# P2B: the identity corpora and question files, $0. Sourced by run_p2.sh.
#
# For each of the five sealed 1,000-sheet plants: build its V corpus (the plant with some cross-sheet tags re-written,
# and its candidate pairs), then write its scope-R question file. Two gates can stop the stage, both [needs the user]:
#   I0        the blocking step must keep at least 99 % of the true duplicate pairs (EXP-0008 m4_test_plants.sh)
#   headline  the question file is the frozen A2 file minus X, and 180 questions are scored on every plant (R5)
# D11.sha256 then hashes everything built here, so the paid stages can prove it did not change.
#
# Each plant is its own `once` step, so a stop at plant 3 resumes at plant 3. A step that stopped on its gate left files
# but no marker; the resume removes them and writes them again (they are derived from frozen inputs, and no run has
# read them yet), because the commands never overwrite a file.

p2b_build_failed() {  # p2b_build_failed <log>: the command names a failed I0 gate; anything else is a fault
  if smoke && grep -q " 0 candidates, I0 None" "$1"; then   # no pair, no completeness: only a tiny smoke plant has none
    event NOTE "SMOKE: $PL_V has no candidate pair (too small), gate I0 does not apply"; return 0
  fi
  if grep -q "gate I0" "$1"; then gate_fail "I0" "$PL_V: $(tail -n 1 "$1")"; fi
  stop_run infra "the build of $PL_V failed (or passed the 10 GiB memory probe), see $1"
}

p2b_build_one() {  # the V corpus PL_V: corpus.json and pairs.json; gate I0
  pb_log=$LOGS/identity_build_$PL_V.txt
  rm -rf "$ROOT/p2/identity/deciders/$PL_V"
  probed "$LOGS/mem_identity_$PL_V.json" $L2 identity-build --root "$ROOT" --v "$PL_V" > "$pb_log" 2>&1 \
    || { cat "$pb_log"; p2b_build_failed "$pb_log"; }
  memory_note "identity build $PL_V" "$LOGS/mem_identity_$PL_V.json"
  if smoke && forced i0; then gate_fail "I0" "forced: blocking completeness below 0.99 on $PL_V"; fi
  gate_pass "I0 on $PL_V: $(tail -n 1 "$pb_log")"
}

p2b_source_cmd() {  # the smoke's questions are fewer than the registered 235, so it uses p2_smoke's stand-in
  if smoke; then echo "$P2_SMOKE source"; else echo "$L2 identity-source"; fi
}

p2b_source_one() {  # the R-only question file of PL_ID; gates: frozen A2 file, 235 questions, headline count
  ps_log=$LOGS/identity_source_$PL_ID.txt
  rm -rf "$ROOT/p2/identity/source/$PL_ID"
  $(p2b_source_cmd) --root "$ROOT" --plant "$PL_ID" > "$ps_log" 2>&1 \
    || { cat "$ps_log"; gate_fail "headline" "the question source of $PL_ID is not as registered: $(tail -n 1 "$ps_log")"; }
  if smoke && forced headline; then gate_fail "headline" "forced: the headline count of $PL_ID differs from the plan"; fi
  gate_pass "question source of $PL_ID: $(tail -n 1 "$ps_log")"
}

p2b_build_each() { once "build_$PL_V" p2b_build_one; }
p2b_source_each() { once "source_$PL_ID" p2b_source_one; }

stage_P2B() {
  ensure_dirs
  require_frozen_p2
  p2_for_each_plant p2b_build_each
  p2_for_each_plant p2b_source_each
  once d11 try $L2 d11 --root "$ROOT"
  outputs "$PREREG/D11.sha256"
}
