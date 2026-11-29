# P2E: the identity arm end to end. PAID, long (about 30-42 hours). Sourced by run_p2.sh.
#
# Plant by plant, and for each plant the arms d0, d2 and d4 (a **resolver arm** is the identity decider whose links are
# merged when the plant is loaded): load the V corpus with the arm's links, copy the sealed questions onto it (with a
# proof that only the corpus id changed), then run V2T-A2 on those questions with both tiers (Cypher, agent), each run
# followed by a cache-only replay. The cache starts as a copy of P1c's, so a question whose prompt did not change costs
# nothing. After plant 1 a guard projects the other four plants' spend. The recipe is EXP-0008's m8_identity.sh (M8b).
# In --smoke there is no Neo4j and no d4 arm, and a plant without candidate pairs has no links and is left out.

p2e_load() {  # PL_V loaded with this arm's links (smoke: files only); the first load's ingest.json is kept
  el_args=
  if smoke; then el_args=--no-neo4j; else event NOTE "load $PL_V ($P2_ARM links) into Neo4j (plant_lines), wiping the database first"; fi
  # shellcheck disable=SC2086
  try $L2 load-v --root "$ROOT" --v "$PL_V" --arm "$P2_ARM" $el_args \
    > "$LOGS/load_${PL_V}_$P2_ARM.json" 2> "$LOGS/load_${PL_V}_$P2_ARM.err"
}

p2e_rehome_proof_ok() {  # the proof's three booleans are all true (design section 6, P2E step 3)
  $P -c "import json,sys
p=json.load(open(sys.argv[1],encoding='utf-8'))
sys.exit(0 if all(p[k] for k in ('other_fields_equal','source_graph_hash_equal','manifest_equal_modulo_reference_tags')) else 1)" "$1"
}

p2e_rehome() {  # the sealed questions of PL_ID (scope R), copied onto PL_V, with a proof
  er_proof=$ARM_DIR/rehome_proof_$PL_V.json
  rm -f "$QROOT/$PL_V/questions.jsonl" "$er_proof"   # a died run left some: the tool never overwrites
  try $P -m plantgraph.exp0004.rehome --source "$ROOT/p2/identity/source/$PL_ID/questions.jsonl" \
    --variant-corpus-id "$PL_V" --sealed-corpus-id "$PL_ID" \
    --out "$QROOT/$PL_V/questions.jsonl" --proof "$er_proof" \
    --sealed-ingest "$ROOT/corpora/$PL_ID/ingest.json" --variant-ingest "$SD/corpora/$PL_V/ingest.json" > /dev/null
  p2e_rehome_proof_ok "$er_proof" || gate_fail "rehome" "$er_proof does not prove that only the corpus id changed"
  if smoke && forced rehome; then gate_fail "rehome" "forced: the rehome proof of $PL_V ($P2_ARM) is not all true"; fi
}

p2e_arm() {  # one arm P2_ARM of the plant PL_V
  if smoke && [ ! -f "$ROOT/p2/identity/deciders/$PL_V/links/$P2_ARM.json" ]; then
    event NOTE "SMOKE: no links for $PL_V ($P2_ARM), plant too small"; return 0
  fi
  ARM_DIR=$ROOT/p2/identity/e2e/$P2_ARM
  SD=$ARM_DIR/live; QROOT=$ARM_DIR/questions; CACHE=$SD/cache.sqlite
  mkdir -p "$SD/runs" "$SD/replays" "$SD/corpora" "$QROOT/$PL_V"
  if [ ! -f "$CACHE" ]; then cp "$ROOT/p1c/cache.sqlite" "$CACHE"; fi   # P1c's answers replay free where the prompt is unchanged
  pe_cyp=E2E-CYP-$PL_V-$P2_ARM; pe_ag=E2E-AG-$PL_V-$P2_ARM
  # The plant is reloaded on every resume that still has Cypher work for it (as P1c), not marked done once: the database
  # holds one plant at a time, and a stop may have been followed by anything, so a marker could not say what is loaded.
  if p2_needs_database "$pe_cyp" yes; then p2e_load; fi
  once "rehome_${PL_V}_$P2_ARM" p2e_rehome
  p2_paid_run CYP-A "$pe_cyp" "$PL_V"
  p2_replay_run CYP-A "$pe_cyp" "$PL_V"
  p2_paid_run AG "$pe_ag" "$PL_V"
  p2_replay_run AG "$pe_ag" "$PL_V"
}

p2e_guard() {  # after plant 1: the other plants, at its spend, must fit the P2E ceiling left
  if smoke && forced e2e-guard; then stop_run topup "forced: the projection for the other plants exceeds the P2E ceiling left"; fi
  pe_text=$($L2 project-e2e --root "$ROOT" --v "$PL_V") \
    || stop_run topup "the other plants are projected over the P2E ceiling: raise it (README_P2.md) or stop here"
  event NOTE "e2e guard after $PL_V: $pe_text"
}

p2e_plant() {  # all arms of PL_V, then (after the first plant) the guard
  for P2_ARM in $P2_ARMS; do p2e_arm; done
  P2E_PLANTS_DONE=$((P2E_PLANTS_DONE + 1))
  if [ "$P2E_PLANTS_DONE" -eq 1 ]; then once e2e_guard p2e_guard; fi
}

stage_P2E() {
  EXPERIMENT=EXP-0009-P2-IDENTITY; P2E_PLANTS_DONE=0
  mkdir -p "$ROOT/p2/identity/e2e"
  require_frozen_p2
  event NOTE "$($L2 estimate --root "$ROOT")"
  p2_for_each_plant p2e_plant
  find "$ROOT/p2/identity/e2e" -name '*.complete' | sort > "$ROOT/p2/identity/e2e/completed_runs.txt"
  outputs "$ROOT/p2/identity/e2e/completed_runs.txt"
}
