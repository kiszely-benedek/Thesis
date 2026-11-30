# Core of the EXP-0009 stage-P2L launcher (the ladder): sourced by run_p2l.sh after lib.sh and lib_plants.sh, never run alone.
#
# P2L runs V2T-A2 and ContextRAG on four plants of growing size (design exp0009-p2l-ladder.md). It reuses the P1 libraries
# unchanged and adds what is P2L's own: the command module `$L3`, the frozen-file check against E12, the loop over the
# ladder rungs, and a hint on every stop that leaves a ladder plant in Neo4j. Arithmetic, hashing and parsing stay in
# Python (`$L3` and the P1 `$L`), where they have tests.

L3="$P -m plantgraph.qa.exp0009.launcher_p2l"
P2L_SMOKE="$P -m plantgraph.qa.exp0009.p2l_smoke"   # stand-ins for `p2l-plan` and the wall corpora on the smoke's tiny plants
P2L_LADDER=$ROOT/p2l/ladder                          # at once the build, load and report root of the ladder (design section 5)
# One list of frozen paths for Python (E12) and shell (the git checks below): read it from the module that owns it.
P2L_FROZEN_PATHS=$($P -c "from plantgraph.qa.exp0009.p2l_freeze import P2L_FROZEN_PATHS; print(' '.join(P2L_FROZEN_PATHS))") \
  || { echo "ERROR: expected plantgraph.qa.exp0009.p2l_freeze to list the frozen paths, found an import error" >&2; exit 2; }
P2L_LEDGER_CAP_USD=$($P -c "from plantgraph.qa.exp0009.p2l_money import P2L_LEDGER_CAP_USD; print(P2L_LEDGER_CAP_USD)") \
  || { echo "ERROR: expected plantgraph.qa.exp0009.p2l_money to name the P2L ledger cap, found an import error" >&2; exit 2; }

# lib.sh is frozen by E10, so these redefinitions live here (a function defined later wins in POSIX sh; lib.sh's
# `stop_run` calls whichever `resume_command` exists at that time).
resume_command() {  # resume_command <stage>: what the user types to continue from there; it names run_p2l.sh, never run_all.sh
  if smoke; then echo "E10_ROOT=$ROOT sh $SCRIPTS/run_p2l.sh --from $1 --smoke"; return; fi
  echo "sh $SCRIPTS/launch_p2l.sh --from $1"
}

p2l_db_hint() {  # a stop while a ladder plant is in Neo4j says how to put the demo plant back (state/p2l_db_ladder marks it)
  if smoke || [ ! -e "$STATE/p2l_db_ladder" ]; then return 0; fi
  echo " (Neo4j still holds a ladder plant; restore the demo plant with: sh $SCRIPTS/demo_load.sh)"
}

stop_run() {  # stop_run <user|main|topup|infra> <reason>: lib.sh's stop_run with the Neo4j hint added to the reason
  case $1 in
    user) sr_who="needs the user" ;;
    main) sr_who="needs the main session" ;;
    topup) sr_who="top-up or restart" ;;
    *) sr_who="infrastructure" ;;
  esac
  sr_reason="$2$(p2l_db_hint)"
  stop_event "[$sr_who] $sr_reason"
  $L stopped --dir "$STATE" --stage "$CUR_STAGE" --reason "[$sr_who] $sr_reason" \
    --resume "$(resume_command "$CUR_STAGE")"
  exit 10
}

p2l_for_each_rung() {  # p2l_for_each_rung <function> [--contextrag]: the function sees RUNG (H1g22 ...), smallest plant first
  pf_fn=$1; shift
  $L3 rung-list --root "$ROOT" "$@" > "$LOGS/p2l_rungs.raw" \
    || stop_run infra "cannot list the ladder rungs (is $PREREG/plan_p2l.json written?)"
  tr -d '\r' < "$LOGS/p2l_rungs.raw" > "$LOGS/p2l_rungs.txt"   # Python on Windows ends its lines with CR LF
  exec 3< "$LOGS/p2l_rungs.txt"
  while read -r RUNG <&3; do
    "$pf_fn"
  done
  exec 3<&-
}

p2l_git_facts() {  # writes the two git facts require_frozen_p2l judges: files dirty now, files changed since E12
  if smoke; then   # the smoke's tree is not a frozen one: it reads stub facts, which --force can spoil
    : > "$LOGS/p2l_porcelain"; : > "$LOGS/p2l_changed"
    if forced dirty-tree; then printf ' M src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2l_porcelain"; fi
    if forced wrong-head; then printf 'src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2l_changed"; fi
    return 0
  fi
  # shellcheck disable=SC2086
  git status --porcelain -- $P2L_FROZEN_PATHS > "$LOGS/p2l_porcelain" || stop_run infra "git status failed"
  # shellcheck disable=SC2086
  git diff --name-only "$(cat "$PREREG/E12.commit")" HEAD -- $P2L_FROZEN_PATHS > "$LOGS/p2l_changed" \
    || stop_run infra "git diff since E12.commit failed"
}

require_frozen_p2l() {  # nothing the ladder runs depend on changed since P2LF froze it (E10, E11, P2, E12, P2L, D12, git)
  rf_log=$LOGS/frozen_check_p2l.txt
  : > "$rf_log"
  for rf_file in E10 E11 P2 E12 P2L; do
    sha256sum -c --quiet "$PREREG/$rf_file.sha256" >> "$rf_log" 2>&1 \
      || stop_run user "a file hashed in $rf_file.sha256 changed since it was written, see $rf_log"
  done
  if [ -f "$PREREG/D12.sha256" ]; then   # D12 exists once P2LB has built the ladder inputs
    sha256sum -c --quiet "$PREREG/D12.sha256" >> "$rf_log" 2>&1 \
      || stop_run user "a built ladder input changed since P2LB (D12.sha256), see $rf_log"
  fi
  p2l_git_facts
  rf_dirty=$(head -n 1 "$LOGS/p2l_porcelain")
  [ -z "$rf_dirty" ] || stop_run user "a frozen path has an uncommitted or untracked change since E12: $rf_dirty"
  rf_changed=$(head -n 1 "$LOGS/p2l_changed")
  [ -z "$rf_changed" ] || stop_run user "a frozen path changed in a commit since E12: $rf_changed"
}
