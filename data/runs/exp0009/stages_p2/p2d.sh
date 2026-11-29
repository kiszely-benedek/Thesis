# P2D: the identity decisions. PAID, small (D4 only). Sourced by run_p2.sh.
#
# A **decider** is a rule or model that looks at two tags and says "same equipment" or "different": d0 never merges,
# d1 and d2 are rules (free), d4 asks a language model about every candidate pair (the paid part, about $0.28 in all).
# Per V corpus: d0/d1/d2 on one rebuild, D4 under a cap, the parse-failure gate, the scores and the link files the
# end-to-end stage loads. The recipe is EXP-0008's m8_identity.sh (M8a); only the corpora and the ledger differ.
# In --smoke D4 is left out (no model), so the arms are d0 and d2, as EXP-0008's smoke.

p2d_dir() { echo "$ROOT/p2/identity/deciders/$PL_V"; }

p2d_candidates() {  # how many candidate pairs blocking left in PL_V (0 means a plant too small to have a pair)
  $P -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['description']['blocking']['n_candidates'])" \
    "$(p2d_dir)/corpus.json" || stop_run infra "cannot read the candidate count of $PL_V"
}

p2d_free() {  # d0, d1 and d2 on one rebuild of PL_V
  pd_dir=$(p2d_dir)
  rm -f "$pd_dir/decisions/d0.json" "$pd_dir/decisions/d1.json" "$pd_dir/decisions/d2.json"   # a died run left some: the command never overwrites
  probed "$LOGS/mem_decide_$PL_V.json" $L2 identity-decide-free --root "$ROOT" --v "$PL_V" --taus "$ROOT/inputs_p2/taus.json" \
    > "$LOGS/decide_free_$PL_V.txt" 2>&1 || stop_run infra "the free deciders on $PL_V failed, see $LOGS/decide_free_$PL_V.txt"
  memory_note "free deciders $PL_V" "$LOGS/mem_decide_$PL_V.json"
}

p2d_d4() {  # D4 on PL_V under a cap cut to the P2D ceiling and the P2 ledger left
  pd_dir=$(p2d_dir)
  pd_n=$(p2d_candidates)
  pd_cap=$($L2 d4-cap --root "$ROOT" --candidates "$pd_n") || stop_run topup "no money left for D4 on $PL_V under the P2D ceiling or the \$8.00 P2 ledger"
  $L balance --needed "$pd_cap" || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$pd_cap"
  event START "D4 on $PL_V: $pd_n candidates, cap \$$pd_cap"
  # D4 caches every answer, so a resumed D4 re-asks nothing it was already paid for
  $L2 identity-decide-d4 --root "$ROOT" --v "$PL_V" --allow-paid-calls --max-spend-usd "$pd_cap" \
    --cache-path "$ROOT/p2/identity/cache_d4.sqlite" > "$pd_dir/d4_summary.json" 2> "$LOGS/d4_$PL_V.log" \
    || { event CAP "D4 on $PL_V stopped (cap \$$pd_cap or an error), see $LOGS/d4_$PL_V.log"; stop_run topup "D4 on $PL_V did not finish"; }
}

p2d_parse_gate() {  # D4's parse-failure rate is within the registered limit; a failure needs a prompt rule, which is design work
  if smoke; then
    if forced parse; then gate_fail "parse" "forced: D4's parse-failure rate on $PL_V is above the limit"; fi
    return 0
  fi
  $L2 d4-gate --root "$ROOT" --v "$PL_V" > "$LOGS/d4_gate_$PL_V.txt" 2>&1 \
    || { cat "$LOGS/d4_gate_$PL_V.txt"; gate_fail "parse" "$(tail -n 1 "$LOGS/d4_gate_$PL_V.txt")"; }
  gate_pass "$(tail -n 1 "$LOGS/d4_gate_$PL_V.txt")"
}

p2d_score_and_links() {  # the frozen exp0004 commands, which only read the decision files
  pd_dir=$(p2d_dir)
  try $P -m plantgraph.exp0004 score "$pd_dir" > /dev/null
  for pd_arm in $P2_ARMS; do
    try $P -m plantgraph.exp0004 links "$pd_dir" --decider "$pd_arm" > /dev/null
  done
}

p2d_corpus() {  # everything P2D does for PL_V
  if smoke && [ "$(p2d_candidates)" = 0 ]; then
    event NOTE "SMOKE: $PL_V has no candidate pairs (too small), not decided"; return 0
  fi
  once "free_$PL_V" p2d_free
  if ! smoke; then once "d4_$PL_V" p2d_d4; fi
  p2d_parse_gate
  once "score_$PL_V" p2d_score_and_links
}

p2d_collect_dir() { P2D_DIRS="$P2D_DIRS $(p2d_dir)"; }

p2d_report() {  # the pair-level report over the five corpora (descriptive, no verdict)
  P2D_DIRS=; p2_for_each_plant p2d_collect_dir
  # shellcheck disable=SC2086
  try $P -m plantgraph.exp0004 report $P2D_DIRS --out "$ROOT/reports/p2/identity_deciders.md"
}

stage_P2D() {
  mkdir -p "$ROOT/p2/identity" "$ROOT/reports/p2"
  require_frozen_p2
  if ! smoke; then event NOTE "$($L2 estimate --root "$ROOT")"; fi
  p2_for_each_plant p2d_corpus
  if smoke; then   # tiny corpora have too few pairs for the report tool
    event NOTE "SMOKE: the decider report is skipped"; echo "smoke: decider report skipped" > "$ROOT/reports/p2/SMOKE.txt"
    outputs "$ROOT/reports/p2/SMOKE.txt"
  else
    once decider_report p2d_report
    outputs "$ROOT/reports/p2/identity_deciders.md"
  fi
}
