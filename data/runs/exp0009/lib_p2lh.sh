# Core of the stage-P2LH launcher (the full graph on H30g22): sourced by run_p2lh.sh after lib.sh and lib_p2l.sh, never run alone.
#
# P2LH is a small supplement to P2L (ADR-0073, design exp0009-p2lh-full-graph-h30.md): one paid ContextRAG run on the 30-sheet
# plant that P2L left out, its replay, and a four-rung report. Nothing of P1, P2 or P2L is edited. What is reused:
# lib.sh (log lines, stops), lib_p2l.sh (`require_frozen_p2l`'s hash list and the frozen-path list) and lib_p2l_runs.sh
# (`p2l_arm_spec`, the harness command). What is P2LH's own and lives here: its state folder (`state_p2lh/`, so P2L's
# `state/` is never touched), the stop/resume text that names run_p2lh.sh, the frozen check, and copies of the three
# run functions that need corpora from the P2L ladder but write runs, replays and the cache under `p2lh/`.

L4="$P -m plantgraph.qa.exp0009.launcher_p2lh"
STATE=$ROOT/state_p2lh           # lib.sh set it to $ROOT/state, which is P1's and P2L's: P2LH keeps its own
P2LH_DIR=$ROOT/p2lh              # runs, replays, cache.sqlite, estimate.json
P2LH_RUNG=H30g22
P2LH_RUN_ID=L9-CTXH-$P2LH_RUNG   # the P2L naming (`L9-CTXH-<rung>`), in P2LH's own runs folder
P2LH_REPORT=reports/p2lh
# The new Python files of P2LH sit under `src`, a path P2L froze in E12. They are not part of what P2L ran, so the git
# checks leave exactly these out (a test keeps this list equal to the files that exist).
P2LH_NEW_SOURCE=":!src/plantgraph/qa/exp0009/p2lh_money.py :!src/plantgraph/qa/exp0009/p2lh_models.py :!src/plantgraph/qa/exp0009/p2lh_report.py :!src/plantgraph/qa/exp0009/p2lh_render.py :!src/plantgraph/qa/exp0009/launcher_p2lh.py"

resume_command() {  # what the user types to continue from a stage; README_P2LH.md has the detached form (launch_p2lh.sh)
  if smoke; then echo "E10_ROOT=$ROOT sh $SCRIPTS/run_p2lh.sh --from $1 --smoke"; return; fi
  echo "sh $SCRIPTS/run_p2lh.sh --from $1"
}

stop_run() {  # stop_run <user|main|topup|infra> <reason>: log it, write state_p2lh/STOPPED with the resume command, leave
  case $1 in
    user) sr_who="needs the user" ;;
    main) sr_who="needs the main session" ;;
    topup) sr_who="top-up or restart" ;;
    *) sr_who="infrastructure" ;;
  esac
  stop_event "[$sr_who] $2"
  $L stopped --dir "$STATE" --stage "$CUR_STAGE" --reason "[$sr_who] $2" --resume "$(resume_command "$CUR_STAGE")"
  exit 10
}

once() {  # once <name> <command...>: skip when its marker exists (lib.sh's, but the markers go to P2LH's own state folder)
  on_name=$1; shift
  on_marker=$STATE/steps/${CUR_STAGE}_$on_name.ok
  if [ -e "$on_marker" ]; then event NOTE "skip step $on_name (done)"; return 0; fi
  "$@" || stop_run infra "step $on_name failed (exit $?)"
  mkdir -p "$STATE/steps"
  : > "$on_marker"
}

# ---- the frozen check -------------------------------------------------------------------------------------------------

p2lh_git_facts() {  # the two git facts: frozen files dirty now, frozen files changed since E12 (P2LH's own new source excluded)
  if smoke; then   # the smoke's tree is not a frozen one: stub facts, which --force can spoil
    : > "$LOGS/p2lh_porcelain"; : > "$LOGS/p2lh_changed"
    if forced dirty-tree; then printf ' M src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2lh_porcelain"; fi
    if forced wrong-head; then printf 'src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2lh_changed"; fi
    return 0
  fi
  # shellcheck disable=SC2086
  git status --porcelain -- $P2L_FROZEN_PATHS $P2LH_NEW_SOURCE > "$LOGS/p2lh_porcelain" || stop_run infra "git status failed"
  # shellcheck disable=SC2086
  git diff --name-only "$(cat "$PREREG/E12.commit")" HEAD -- $P2L_FROZEN_PATHS $P2LH_NEW_SOURCE > "$LOGS/p2lh_changed" \
    || stop_run infra "git diff since E12.commit failed"
}

require_frozen_p2lh() {  # nothing P1, P2 or P2L froze changed (E10, E11, P2, E12, P2L, D12, git); a copy of require_frozen_p2l
  rf_log=$LOGS/frozen_check_p2lh.txt
  : > "$rf_log"
  for rf_file in E10 E11 P2 E12 P2L D12; do
    sha256sum -c --quiet "$PREREG/$rf_file.sha256" >> "$rf_log" 2>&1 \
      || stop_run user "a file hashed in $rf_file.sha256 changed since it was written, see $rf_log"
  done
  p2lh_git_facts
  rf_dirty=$(head -n 1 "$LOGS/p2lh_porcelain")
  [ -z "$rf_dirty" ] || stop_run user "a frozen path has an uncommitted or untracked change since E12: $rf_dirty"
  rf_changed=$(head -n 1 "$LOGS/p2lh_changed")
  [ -z "$rf_changed" ] || stop_run user "a frozen path changed in a commit since E12: $rf_changed"
}

# ---- the paid run and its replay --------------------------------------------------------------------------------------
# Each is a copy of its P2L twin (lib_p2l_runs.sh). A stage sets SD=$P2LH_DIR, QROOT (the P2L ladder's questions), CACHE and
# EXPERIMENT first. The difference from P2L: corpora are read from the P2L ladder (read-only) while runs go under $SD, and
# the cap and the cost key come from `$L4` (the P2L ones refuse ContextRAG on H30g22).

p2lh_arm_spec() {  # the ContextRAG arm of P2L, with the corpora read from the P2L ladder
  p2l_arm_spec CTX
  AR_CORPORA=$P2L_LADDER/corpora
}

p2lh_run_checks() {  # p2lh_run_checks <run-id>: the records check, the F7 hashes, the ContextRAG health check
  rc_dir=$SD/runs/$1
  $L records-check --run-dir "$rc_dir" || stop_run infra "$1: the measurement record is incomplete (calls, tokens, cost, latency, provider)"
  $L check-run-config --run-dir "$rc_dir" --corpora-root "$AR_CORPORA" \
    || stop_run infra "$1: its run_config.json lacks the code or corpus hashes"
  if smoke; then return 0; fi
  $P -m plantgraph.qa.exp0007 health --run-dir "$rc_dir" --kind "$AR_HEALTH" || stop_run infra "$1: technical fault, read $LOGS/$1.log"
}

p2lh_paid_run() {  # p2lh_paid_run: the one capped run, then its record checks. A copy of p2l_paid_run
  pr_id=$P2LH_RUN_ID
  p2lh_arm_spec
  if [ -f "$SD/runs/$pr_id.complete" ]; then event NOTE "skip $pr_id (complete)"; return 0; fi
  pr_cap=$($L4 run-cap --root "$ROOT" --run-dir "$SD/runs/$pr_id") \
    || stop_run topup "no money left for $pr_id under the \$8.25 P2LH ledger"
  pr_cap=$(p2l_strip_cr "$pr_cap")
  # the balance need only cover what is still to be spent: on a resume the cap also counts what the run already paid
  pr_need=$($P -c "from pathlib import Path; from plantgraph.qa.exp0009 import p2lh_money as m; print(m.p2lh_left_usd(Path('$ROOT')))") \
    || stop_run infra "the P2LH ledger left cannot be read"
  pr_need=$(p2l_strip_cr "$pr_need")
  # shellcheck disable=SC2046
  $L balance --needed "$pr_need" $(p2l_balance_args) \
    || stop_run topup "the OpenRouter balance cannot be read or does not cover \$$pr_need left of the \$$pr_cap cap for $pr_id"
  pr_cost=$($L4 cost-key --root "$ROOT") || stop_run infra "no cost per question for $pr_id"
  pr_cost=$(p2l_strip_cr "$pr_cost")
  event START "$pr_id on $P2LH_RUNG, cap \$$pr_cap"
  pr_rc=0
  # shellcheck disable=SC2046
  $(p2l_harness_cmd) --run-id "$pr_id" --experiment "$EXPERIMENT" --corpus "$P2LH_RUNG:test" \
    --strategy "$AR_STRATEGY" $(p2l_params_args) --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/runs" --cache-path "$CACHE" \
    --allow-paid-calls --cost-per-question-usd "$pr_cost" --max-spend-usd "$pr_cap" --concurrency 4 \
    --question-deadline-s "$AR_DEADLINE" >> "$LOGS/$pr_id.log" 2>&1 || pr_rc=$?
  case $pr_rc in
    0) ;;
    3) event CAP "$pr_id reached its cap \$$pr_cap"; stop_run topup "$pr_id reached its spend cap of \$$pr_cap" ;;
    *) stop_run infra "$pr_id: harness exit $pr_rc, see $LOGS/$pr_id.log" ;;
  esac
  p2lh_run_checks "$pr_id"
  : > "$SD/runs/$pr_id.complete"
  event DONE "$pr_id"
}

p2lh_replay_run() {  # cache-only replay at concurrency 1, compared with the run, no prefix allowed. A copy of p2l_replay_run
  rp_id=$P2LH_RUN_ID; rp_new=INF-$P2LH_RUN_ID; rp_rc=0
  p2lh_arm_spec
  rp_marker=$SD/replays/$rp_new.replayed
  if [ -e "$rp_marker" ]; then event NOTE "skip replay $rp_new (done)"; return 0; fi
  rm -rf "$SD/replays/$rp_new"
  # shellcheck disable=SC2046
  $(p2l_harness_cmd) --run-id "$rp_new" --experiment "$EXPERIMENT-REPLAY" --corpus "$P2LH_RUNG:test" \
    --strategy "$AR_STRATEGY" $(p2l_params_args) --pin-json "$AR_PIN" \
    --corpora-root "$AR_CORPORA" --questions-root "$QROOT" --runs-root "$SD/replays" --cache-path "$CACHE" \
    --concurrency 1 --question-deadline-s "$AR_DEADLINE" > "$LOGS/$rp_new.log" 2>&1 || rp_rc=$?
  [ $rp_rc -eq 0 ] || stop_run infra "replay $rp_new failed (exit $rp_rc; 2 is a cache miss, which ContextRAG must not have), see $LOGS/$rp_new.log"
  rp_verdict=$($L replay-compare --replay-dir "$SD/replays/$rp_new" --run-dir "$SD/runs/$rp_id" --allow-prefix no) \
    || stop_run infra "replay $rp_new differs from $rp_id"
  event NOTE "replay $rp_new: $rp_verdict"
  echo "$rp_id $rp_verdict" >> "$SD/replay_verdicts.txt"
  : > "$rp_marker"
}

# ---- the smoke --------------------------------------------------------------------------------------------------------

p2lh_smoke_prepare() {  # a temporary root with H30g22's corpus and questions, the hash files and the reference run's answers
  real=$SCRIPTS/p2l/ladder
  mkdir -p "$PREREG" "$P2L_LADDER/corpora" "$P2L_LADDER/questions" "$P2L_LADDER/runs/L9-CTXH-H10g22"
  for sp_name in E10 E11 P2 E12 P2L D12; do cp "$SCRIPTS/prereg/$sp_name.sha256" "$PREREG/"; done
  cp "$SCRIPTS/prereg/E12.commit" "$PREREG/"
  cp -r "$real/corpora/$P2LH_RUNG" "$P2L_LADDER/corpora/"
  cp -r "$real/questions/$P2LH_RUNG" "$P2L_LADDER/questions/"
  cp "$real/prompt_size.json" "$P2L_LADDER/"
  cp "$real/runs/L9-CTXH-H10g22/answers.jsonl" "$P2L_LADDER/runs/L9-CTXH-H10g22/"
  cp -r "$SCRIPTS/inputs_p2l" "$ROOT/"
  if forced window; then sed -i 's/"sheets": 30,/"sheets": 71,/' "$P2L_LADDER/prompt_size.json"; fi
}
