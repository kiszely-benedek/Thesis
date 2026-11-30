# P2LB: the four ladder plants, their question files, prompt sizes and the re-estimate, $0. Sourced by run_p2l.sh.
#
# For each rung (2, 4, 10 and 30 sheets): build the plant and run its gates, then draw its questions with EXP-0008's
# recipe and drop the five families the system cannot answer. The ladder gates can stop the stage, all [needs the user]:
#   G0k-ladder  the built plant is the plan's plant (sheet counts, untagged documents)
#   questions   every rung keeps questions, only families that were available
#   common      the rungs share at least one question family (X1's scope)
#   window      each ContextRAG prompt fits the model's window and stays under its price step
#   estimate    the re-estimate from the real question counts and prompt sizes fits the $4.03 ledger
# D12.sha256 then hashes everything built here, so the paid stages can prove it did not change.
#
# Each rung is its own `once` step, so a stop at rung 3 resumes at rung 3. A step that stopped on its gate left files but
# no marker; the resume removes them and writes them again (they come from frozen inputs and no run has read them yet),
# because the commands never overwrite a file.

# EXP-0008's ladder recipe (m4_test_plants.sh ladder_questions): full pool, then 4 per family; the smoke's is tiny
P2LB_SPLITS=dev-old,dev-new,held-out; P2LB_BIN=500; P2LB_UNANSWERABLE=100; P2LB_PER_FAMILY=20; P2LB_PICK=4
P2LB_SMOKE_SPLITS=dev-old,dev-new   # a tiny smoke plant has no held-out family to draw

p2lb_build_one() {  # the plant RUNG: corpus files and gates.json
  pb_log=$LOGS/p2l_build_$RUNG.txt
  rm -rf "$SD/corpora/$RUNG"
  $L3 ladder-build --root "$ROOT" --rung "$RUNG" > "$pb_log" 2>&1 \
    || { cat "$pb_log"; p2lb_build_failed "$pb_log"; }
  if smoke && forced g0k; then gate_fail "G0k-ladder" "forced: the built $RUNG differs from the plan"; fi
  gate_pass "build gates of $RUNG: $(tail -n 1 "$pb_log")"
}

p2lb_build_failed() {  # the command names a failed gate; anything else is a fault
  if grep -q "every build gate to pass" "$1"; then gate_fail "G0k-ladder" "$RUNG: $(tail -n 1 "$1")"; fi
  stop_run infra "the build of $RUNG failed, see $1"
}

p2lb_questions_one() {  # the question file of RUNG: sealed_set (pool and sample), per_family, then the drop
  pq_bin=$P2LB_BIN; pq_unans=$P2LB_UNANSWERABLE; pq_fam=$P2LB_PER_FAMILY; pq_pick=$P2LB_PICK; pq_splits=$P2LB_SPLITS
  if smoke; then pq_bin=2; pq_unans=2; pq_fam=1; pq_pick=1; pq_splits=$P2LB_SMOKE_SPLITS; fi
  pq_log=$LOGS/p2l_questions_$RUNG.txt
  rm -rf "$SD/qfull/$RUNG" "$SD/qpool/$RUNG" "$SD/qsel/$RUNG" "$SD/questions/$RUNG"
  # p2l_sealed_set is the frozen sealed_set with one changed line: it accepts the ladder ids (ADR-0072, amendment)
  $P -m plantgraph.qa.exp0009.p2l_sealed_set --corpus-id "$RUNG" --plan "$PREREG/plan_p2l.json" \
    --ingest-json "$SD/corpora/$RUNG/ingest.json" --seed 41 --n-per-bin "$pq_bin" --n-unanswerable "$pq_unans" \
    --n-per-family "$pq_fam" --n-per-wording 1 --sample-seed 20261101 --out "$SD/qfull/$RUNG" \
    --pool-out "$SD/qpool/$RUNG" > "$pq_log" 2>&1 || { cat "$pq_log"; stop_run infra "the question pool of $RUNG failed, see $pq_log"; }
  $P -m plantgraph.qa.questions.per_family --in "$SD/qfull/$RUNG/questions.jsonl" \
    --splits "$SD/qfull/$RUNG/splits.json" --only-splits "$pq_splits" --n "$pq_pick" \
    --seed 20261101 --out "$SD/qsel/$RUNG" >> "$pq_log" 2>&1 || { cat "$pq_log"; stop_run infra "per_family failed on $RUNG, see $pq_log"; }
  $L3 ladder-drop --root "$ROOT" --rung "$RUNG" >> "$pq_log" 2>&1 \
    || { cat "$pq_log"; gate_fail "questions" "$RUNG keeps no question, or a kept line is not a drawn line: $(tail -n 1 "$pq_log")"; }
  if smoke && forced questions; then gate_fail "questions" "forced: $RUNG keeps no question"; fi
  gate_pass "questions of $RUNG: $(tail -n 2 "$pq_log" | head -n 1)"
}

p2lb_common() {  # the families every ContextRAG rung has: X1's scope must not be empty
  pc_log=$LOGS/p2l_common.txt
  $L3 ladder-common --root "$ROOT" > "$pc_log" 2>&1 \
    || { cat "$pc_log"; gate_fail "common" "$(tail -n 1 "$pc_log")"; }
  if smoke && forced common; then gate_fail "common" "forced: the rungs share no question family"; fi
  event NOTE "common scope: $(tr '\n' ' ' < "$pc_log")"
}

p2lb_prompt_arg() { P2LB_ARGS="$P2LB_ARGS $RUNG=$SD/corpora/$RUNG/ingest.json"; }

p2lb_prompt_sizes() {  # ContextRAG's prompt size on the four rungs (free); the window gate covers the three it runs on
  P2LB_ARGS=; p2l_for_each_rung p2lb_prompt_arg
  rm -f "$SD/prompt_size.json"
  # shellcheck disable=SC2086
  try $P -m plantgraph.qa.exp0001 prompt-size $P2LB_ARGS --json "$SD/prompt_size.json" > "$LOGS/p2l_prompt_size.txt"
  pw_log=$LOGS/p2l_prompt_gate.txt
  $L3 prompt-gate --root "$ROOT" > "$pw_log" 2>&1 || { cat "$pw_log"; gate_fail "window" "$(tail -n 1 "$pw_log")"; }
  if smoke && forced window; then gate_fail "window" "forced: a ContextRAG prompt does not fit the window"; fi
  gate_pass "$(cat "$pw_log")"
}

p2lb_walls() {  # R11: the prompt size of the first sealed plant of each scale, which X5 compares with the window
  if smoke; then try $P2L_SMOKE walls --root "$ROOT" > "$LOGS/p2l_walls_corpora.txt"; fi
  $L3 wall-plants --root "$ROOT" > "$LOGS/p2l_wall_plants.txt" || stop_run infra "cannot read the wall plants of the plan"
  pw_args=; pw_ids=$(tr -d '\r' < "$LOGS/p2l_wall_plants.txt")
  for pw_id in $pw_ids; do pw_args="$pw_args $pw_id=$ROOT/corpora/$pw_id/ingest.json"; done
  mkdir -p "$ROOT/p2l/walls"; rm -f "$ROOT/p2l/walls/prompt_size.json"
  PL_SCALE=1000   # the 1,000-sheet plant is read under the 10 GiB memory probe (lib_plants.sh `probed`)
  # shellcheck disable=SC2086
  probed "$LOGS/mem_walls.json" $P -m plantgraph.qa.exp0001 prompt-size $pw_args --json "$ROOT/p2l/walls/prompt_size.json" \
    > "$LOGS/p2l_walls.txt" 2>&1 || { cat "$LOGS/p2l_walls.txt"; stop_run infra "the wall prompt sizes failed (or passed the 10 GiB memory probe), see $LOGS/p2l_walls.txt"; }
  memory_note "wall prompt sizes" "$LOGS/mem_walls.json"
}

p2lb_estimate() {  # the re-estimate from the real counts and prompt sizes; it must fit the ledger (nothing is paid yet)
  pe_log=$LOGS/p2l_estimate.txt
  rm -f "$ROOT/p2l/estimate.json"
  $L3 estimate --root "$ROOT" > "$pe_log" 2>&1 \
    || { cat "$pe_log"; p2lb_estimate_failed "$pe_log"; }
  if smoke && forced estimate; then gate_fail "estimate" "forced: the re-estimate is above the P2L ledger"; fi
  event NOTE "$(head -n 1 "$pe_log")"
}

p2lb_estimate_failed() {  # a re-estimate above the ledger is a gate (more money is beyond the approval); anything else is a fault
  if grep -q "expected an estimate of at most" "$1"; then gate_fail "estimate" "$(tail -n 1 "$1")"; fi
  stop_run infra "the re-estimate failed, see $1"
}

p2lb_build_each() { once "build_$RUNG" p2lb_build_one; }
p2lb_questions_each() { once "questions_$RUNG" p2lb_questions_one; }

stage_P2LB() {
  SD=$P2L_LADDER
  ensure_dirs; mkdir -p "$SD"
  require_frozen_p2l
  p2l_for_each_rung p2lb_build_each
  p2l_for_each_rung p2lb_questions_each
  once common p2lb_common
  once prompt_sizes p2lb_prompt_sizes
  once walls p2lb_walls
  once estimate p2lb_estimate
  once d12 try $L3 d12 --root "$ROOT"
  outputs "$PREREG/D12.sha256"
}
