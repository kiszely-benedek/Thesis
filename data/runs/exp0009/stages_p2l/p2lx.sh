# P2LX: ContextRAG high on the 2-, 4- and 10-sheet rungs. PAID, about $2.32; needs no database. Sourced by run_p2l.sh.
#
# ContextRAG pastes the whole plant, serialized, into one prompt, so its cost grows with the plant. It is not run on the
# 30-sheet rung (R9: that prompt passes the model's price step). Before the dearest run (10 sheets, 64 % of the estimate)
# a guard projects its spend from the 4-sheet run's measured cost and stops if the money left would not cover it.

p2lx_ctx() {  # p2lx_ctx <rung>: the ContextRAG run on one rung, then its replay
  p2l_paid_run CTX "L9-CTXH-$1" "$1"
  p2l_replay_run CTX "L9-CTXH-$1" "$1"
}

p2lx_guard() {  # projects H10g22's spend from H3g22's; above the money left is the user's decision (beyond the approval)
  if smoke && forced ctx-guard; then stop_run user "forced: the projected ContextRAG spend on H10g22 exceeds the money left"; fi
  px_text=$($L3 project-ctx --root "$ROOT" 2>&1) \
    || stop_run user "the ContextRAG run on H10g22 is projected above the money left (more than \$$P2L_LEDGER_CAP_USD is beyond the approval): $px_text"
  event NOTE "ContextRAG guard: $px_text"
}

stage_P2LX() {
  SD=$P2L_LADDER; QROOT=$SD/questions; CACHE=$SD/cache.sqlite; EXPERIMENT=EXP-0009-P2L-LADDER
  mkdir -p "$SD/runs" "$SD/replays"
  require_frozen_p2l
  p2lx_ctx H1g22
  p2lx_ctx H3g22
  once ctx_guard p2lx_guard
  p2lx_ctx H10g22
  find "$SD/runs" -name 'L9-CTXH-*.complete' | sort > "$SD/p2lx_completed_runs.txt"
  outputs "$SD/p2lx_completed_runs.txt"
}
