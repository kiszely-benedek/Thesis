#!/bin/sh
# EXP-0009 stage P2LH: the full graph (ContextRAG high) on the 30-sheet plant H30g22, which P2L left out, and the full graph
# against the agent on four rungs. P2LHF -> P2LHX -> P2LHEND, one resumable launch (ADR-0073, design
# exp0009-p2lh-full-graph-h30.md). Exploratory supplement after P2L closed: it edits nothing of P1, P2 or P2L.
#
# NOTHING IN THIS FILE RUNS THE PAID STAGE BEFORE THE USER SAYS "mehet". Start (README_P2LH.md has the detached form):
#   sh data/runs/exp0009/launch_p2lh.sh
#
#   --from <stage>   run <stage> and everything after it (earlier stages must be done and unchanged);
#                    the default resumes at the first stage that is not done
#   --smoke          the chain on H30g22's real corpus in a temporary folder, with a fake transport: zero paid calls, no
#                    Neo4j, no network, no balance read. It ends by writing SMOKE_P2LH_PASSED into that folder.
#   --force <what>   smoke only, to prove a stop works: cap | window | dirty-tree | wrong-head (cap makes the run hit its
#                    cap; window makes the prompt reach the wall W; the last two spoil the git facts of the frozen check).
#                    To continue a smoke folder after a stop:  E10_ROOT=<folder> sh run_p2lh.sh --smoke --from <stage>
#
# Stages: P2LHF (checks, free), P2LHX (the paid run and its replay, about $6.86, cap $8.25), P2LHEND (report, figure, free).
# State is in state_p2lh/ (never P2L's state/), outputs in p2lh/ and reports/p2lh/. Every event is one line:
#   === <UTC> <stage> <START|DONE|SKIP|NOTE|GATE PASS|GATE FAIL|CAP|STOP> <detail>
# This script never commits and never pushes.
set -eu
cd "$(git rev-parse --show-toplevel)"

FORCES="cap|window|dirty-tree|wrong-head"
SMOKE=no; FORCE=; FROM=
while [ $# -gt 0 ]; do
  case $1 in
    --smoke) SMOKE=yes ;;
    --from) [ $# -ge 2 ] || { echo "ERROR: --from needs a stage" >&2; exit 2; }; FROM=$2; shift ;;
    --force) [ $# -ge 2 ] || { echo "ERROR: --force needs $FORCES" >&2; exit 2; }; FORCE=$2; shift ;;
    *) echo "ERROR: unknown option $1 (expected --smoke, --from <stage> or --force <what>)" >&2; exit 2 ;;
  esac
  shift
done
if [ -n "$FORCE" ] && [ "$SMOKE" != yes ]; then echo "ERROR: --force is for --smoke only" >&2; exit 2; fi
if [ -n "$FORCE" ]; then
  case "|$FORCES|" in *"|$FORCE|"*) ;; *) echo "ERROR: expected --force $FORCES, found $FORCE" >&2; exit 2 ;; esac
fi
export SMOKE FORCE
exec 4>&1; LAUNCHER_FD4=yes   # a STOP raised inside `try ... > step.log` still reaches this script's own log (lib.sh)
if [ "$SMOKE" = yes ] && [ -z "${E10_ROOT:-}" ]; then   # a fresh temporary folder, as a path Python can open too
  E10_ROOT=$(mktemp -d); if command -v cygpath > /dev/null 2>&1; then E10_ROOT=$(cygpath -m "$E10_ROOT"); fi
fi
export E10_ROOT="${E10_ROOT:-}"
if [ -z "$E10_ROOT" ]; then unset E10_ROOT; fi

SCRIPTS=data/runs/exp0009
. "$SCRIPTS/lib.sh"
. "$SCRIPTS/lib_p2l.sh"
. "$SCRIPTS/lib_p2l_runs.sh"
. "$SCRIPTS/lib_p2lh.sh"
. "$SCRIPTS/stages_p2lh.sh"

STAGES="P2LHF P2LHX P2LHEND"
if [ -n "$FROM" ]; then
  case " $STAGES " in *" $FROM "*) ;; *) echo "ERROR: unknown stage $FROM (stages: $STAGES)" >&2; exit 2 ;; esac
fi

ensure_dirs
rm -f "$STATE/STOPPED"
CUR_STAGE=launcher
if smoke; then
  if [ ! -d "$P2L_LADDER/corpora/$P2LH_RUNG" ]; then p2lh_smoke_prepare; fi
  event NOTE "SMOKE in $ROOT: H30g22's corpus, fake transport, no Neo4j, no network; forced: ${FORCE:-nothing}"
  if [ "$FORCE" = cap ]; then E10_SMOKE_COST_USD=0.5; else E10_SMOKE_COST_USD=0.00005; fi
  export E10_SMOKE_COST_USD
else
  event NOTE "real run into $ROOT (resume with: $(resume_command P2LHF))"
fi

run_stage() {  # run_stage <stage>: the stage in a subshell, so a stop or a failure leaves only files behind (copy of run_p2l.sh)
  rs_stage=$1; CUR_STAGE=$rs_stage
  event START "$rs_stage"
  rm -f "$STATE/$rs_stage.outputs"
  rs_rc=0
  set +e
  ( set -eu; CUR_STAGE=$rs_stage; "stage_$rs_stage" )
  rs_rc=$?
  set -e
  if [ $rs_rc -ne 0 ]; then
    if [ ! -f "$STATE/STOPPED" ]; then   # not a designed stop: say so, with the resume point
      event STOP "[infrastructure] stage $rs_stage failed unexpectedly (exit $rs_rc), see the lines above"
      $L stopped --dir "$STATE" --stage "$rs_stage" --reason "[infrastructure] unexpected failure (exit $rs_rc)" \
        --resume "$(resume_command "$rs_stage")"
    fi
    exit 10
  fi
  # shellcheck disable=SC2046
  $L state-write --dir "$STATE" --stage "$rs_stage" $(cat "$STATE/$rs_stage.outputs") \
    || stop_run infra "stage $rs_stage did not leave the outputs it listed"
  event DONE "$rs_stage"
}

started=no; if [ -z "$FROM" ]; then started=yes; fi
for stage in $STAGES; do
  CUR_STAGE=$stage
  if [ "$started" = no ] && [ "$stage" = "$FROM" ]; then started=yes; fi
  if [ "$started" = no ]; then   # before --from: it must be done and unchanged
    $L state-check --dir "$STATE" --stage "$stage" || stop_run user "stage $stage comes before --from $FROM but is not done"
    event SKIP "$stage (done)"
    continue
  fi
  if [ -z "$FROM" ]; then   # the default skips what is done and still hashes as recorded; --from reruns
    if $L state-check --dir "$STATE" --stage "$stage" 2> /dev/null; then event SKIP "$stage (done)"; continue; fi
  fi
  run_stage "$stage"
done

CUR_STAGE=launcher
event DONE "all stages: $($L4 spent --root "$ROOT" | tr '\n' ' ')"
if smoke; then
  git rev-parse HEAD > "$ROOT/SMOKE_P2LH_PASSED"
  event NOTE "SMOKE_P2LH_PASSED: every stage reached with zero real calls; evidence $ROOT/SMOKE_P2LH_PASSED"
fi
