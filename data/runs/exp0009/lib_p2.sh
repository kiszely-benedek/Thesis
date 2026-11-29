# Core of the EXP-0009 stage-P2 launcher: sourced by run_p2.sh after lib.sh and lib_plants.sh, never run on its own.
#
# P2 is the identity arm only (design exp0009-p2-launcher.md). It reuses the P1 libraries unchanged and adds what is
# P2's own: the command module `$L2`, the frozen-file check against E11 (not E10), and the loop over the five
# 1,000-sheet plants. Arithmetic, hashing and parsing stay in Python (`$L2` and the P1 `$L`), where they have tests.

L2="$P -m plantgraph.qa.exp0009.launcher_p2"
P2_SMOKE="$P -m plantgraph.qa.exp0009.p2_smoke"   # stand-ins for `p2-plan` and `identity-source` on the smoke's tiny plants
# One list of frozen paths for Python (E11) and shell (the git checks below): read it from the module that owns it.
P2_FROZEN_PATHS=$($P -c "from plantgraph.qa.exp0009.p2_freeze import P2_FROZEN_PATHS; print(' '.join(P2_FROZEN_PATHS))") \
  || { echo "ERROR: expected plantgraph.qa.exp0009.p2_freeze to list the frozen paths, found an import error" >&2; exit 2; }

# lib.sh is frozen by E10, so this redefinition lives here: a stop must name run_p2.sh, never run_all.sh.
# (A function defined later wins in POSIX sh; lib.sh's `stop_run` calls whichever `resume_command` exists at that time.)
resume_command() {  # resume_command <stage>: what the user types to continue from there
  if smoke; then echo "E10_ROOT=$ROOT sh $SCRIPTS/run_p2.sh --from $1 --smoke"; return; fi
  echo "sh $SCRIPTS/launch_p2.sh --from $1"
}

p2_for_each_plant() {  # p2_for_each_plant <function>: the five 1,000-sheet sealed plants; the function sees PL_ID PL_SCALE PL_SEED PL_V
  plan_to_file sealed
  pf_fn=$1
  exec 3< "$PLAN_FILE"
  while read -r PL_ID PL_SCALE PL_SEED <&3; do
    if [ "$PL_SCALE" != 1000 ]; then continue; fi   # the identity arm is a 1,000-sheet claim
    PL_V=${PL_ID}V
    "$pf_fn"
  done
  exec 3<&-
}

p2_git_facts() {  # writes the two git facts require_frozen_p2 judges: files dirty now, files changed since E11
  if smoke; then   # the smoke's tree is not a frozen one: it reads stub facts, which --force can spoil
    : > "$LOGS/p2_porcelain"; : > "$LOGS/p2_changed"
    if forced dirty-tree; then printf ' M src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2_porcelain"; fi
    if forced wrong-head; then printf 'src/plantgraph/qa/final_answer.py\n' > "$LOGS/p2_changed"; fi
    return 0
  fi
  # shellcheck disable=SC2086
  git status --porcelain -- $P2_FROZEN_PATHS > "$LOGS/p2_porcelain" || stop_run infra "git status failed"
  # shellcheck disable=SC2086
  git diff --name-only "$(cat "$PREREG/E11.commit")" HEAD -- $P2_FROZEN_PATHS > "$LOGS/p2_changed" \
    || stop_run infra "git diff since E11.commit failed"
}

require_frozen_p2() {  # nothing the identity runs depend on changed since P2F froze it (E11, P2, D11, git)
  rf_log=$LOGS/frozen_check_p2.txt
  sha256sum -c --quiet "$PREREG/E11.sha256" > "$rf_log" 2>&1 \
    || stop_run user "a frozen file changed since the E11 freeze, see $rf_log"
  sha256sum -c --quiet "$PREREG/P2.sha256" >> "$rf_log" 2>&1 \
    || stop_run user "the P2 pre-registration inputs changed since the freeze, see $rf_log"
  if [ -f "$PREREG/D11.sha256" ]; then   # D11 exists once P2B has built the identity inputs
    sha256sum -c --quiet "$PREREG/D11.sha256" >> "$rf_log" 2>&1 \
      || stop_run user "a built identity input changed since P2B (D11.sha256), see $rf_log"
  fi
  p2_git_facts
  rf_dirty=$(head -n 1 "$LOGS/p2_porcelain")
  [ -z "$rf_dirty" ] || stop_run user "a frozen path has an uncommitted or untracked change since E11: $rf_dirty"
  rf_changed=$(head -n 1 "$LOGS/p2_changed")
  [ -z "$rf_changed" ] || stop_run user "a frozen path changed in a commit since E11: $rf_changed"
}
