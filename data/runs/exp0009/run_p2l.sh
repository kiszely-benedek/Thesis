#!/bin/sh
# EXP-0009 stage P2L: the ladder (X1/X2) on four v2.2 plants of 2, 4, 10 and 30 sheets, P2LF -> P2LEND, one resumable
# launch (ADR-0072, design exp0009-p2l-ladder.md). The identity arm (E1-E4) is not part of this stage. P2 must be closed
# (state/P2END.done).
#
# NOTHING IN THIS FILE RUNS A PAID STAGE BEFORE THE USER SAYS "mehet". The free steps before it are done by hand (README_P2L.md):
#   python -m plantgraph.qa.exp0009.launcher_p2l p2l-plan      (free; writes prereg/plan_p2l.json once)
# Start (README_P2L.md has the Windows form that survives the end of a terminal or a Claude session):
#   sh data/runs/exp0009/launch_p2l.sh
#
#   --from <stage>   run <stage> and everything after it (earlier stages must be done and unchanged);
#                    the default resumes at the first stage that is not done
#   --smoke          the whole chain on tiny plants in a temporary folder, with a fake transport: zero paid calls,
#                    no Neo4j, no network. Self-contained: it needs neither P1's nor P2's smoke. It ends by writing
#                    SMOKE_P2L_PASSED (the commit it ran at) into that folder; copy the file to data/runs/exp0009/
#                    for P2LF's readiness check.
#   --force <what>   smoke only, to prove a stop works: g0k | questions | common | window | estimate | ctx-guard | cap |
#                    dirty-tree | wrong-head (the first five fail the named gate; ctx-guard fails the guard before the
#                    10-sheet ContextRAG run; cap makes a run hit its cap; dirty-tree and wrong-head spoil the git facts
#                    of require_frozen_p2l). To continue a smoke folder after a stop:  E10_ROOT=<folder> sh run_p2l.sh --smoke --from <stage>
#
# Stages: P2LF P2LB P2LC P2LX P2LEND (see stages_p2l/ and README_P2L.md). P2LF, P2LB, P2LEND are free; P2LC (the cascade)
# and P2LX (ContextRAG) are paid. Each finished stage writes state/<stage>.done with the sha256 of its outputs; a rerun
# skips it after re-checking. Every event is one line:
#   === <UTC> <stage> <START|DONE|SKIP|NOTE|GATE PASS|GATE FAIL|CAP|STOP> <detail>
# Stops: [needs the user] for gates, [top-up or restart] for money, [infrastructure] for errors; each leaves state/STOPPED
# with the exact resume command. This script never commits, never pushes, and writes only under its output folder
# (data/runs/exp0009, or the smoke's temporary folder).
set -eu
cd "$(git rev-parse --show-toplevel)"

FORCES="g0k|questions|common|window|estimate|ctx-guard|cap|dirty-tree|wrong-head"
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
if [ "$SMOKE" != yes ] && [ ! -d "${E10_NEO4J_HOME:-}" ]; then
  echo "ERROR: expected E10_NEO4J_HOME to name the Neo4j server's home folder, found '${E10_NEO4J_HOME:-}' (start with launch_p2l.sh)" >&2
  exit 2
fi
# Every load replaces the database named by NEO4J_DATABASE (launch_p2l.sh pins it; this catches a direct start too)
if [ "$SMOKE" != yes ] && [ "${NEO4J_DATABASE:-neo4j}" != neo4j ]; then
  echo "ERROR: expected NEO4J_DATABASE unset or 'neo4j', found '$NEO4J_DATABASE' (every load replaces that database)" >&2
  exit 2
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
. "$SCRIPTS/lib_plants.sh"
. "$SCRIPTS/lib_p2l.sh"
. "$SCRIPTS/lib_p2l_runs.sh"
for stage_file in "$SCRIPTS"/stages_p2l/*.sh; do . "$stage_file"; done

STAGES="P2LF P2LB P2LC P2LX P2LEND"
if [ -n "$FROM" ]; then
  case " $STAGES " in *" $FROM "*) ;; *) echo "ERROR: unknown stage $FROM (stages: $STAGES)" >&2; exit 2 ;; esac
fi

# A smoke has no filled PREREG_P2L and no committed plan: stand-ins for them (and the real hash files of the older
# freezes, which verify against the repository) go into its temporary folder, once.
smoke_prepare() {
  ensure_dirs
  if [ ! -e "$PREREG/PREREG_P2L.md" ]; then $P2L_SMOKE prepare --root "$ROOT" || stop_run infra "the smoke folder could not be prepared"; fi
  event NOTE "SMOKE in $ROOT: tiny plants, fake transport, no Neo4j, no network; forced: ${FORCE:-nothing}"
  if [ "$FORCE" = cap ]; then E10_SMOKE_COST_USD=0.005; else E10_SMOKE_COST_USD=0.00005; fi
  export E10_SMOKE_COST_USD
}

ensure_dirs
rm -f "$STATE/STOPPED"
CUR_STAGE=launcher
if smoke; then smoke_prepare; else event NOTE "real run into $ROOT (resume with: $(resume_command P2LF))"; fi

run_stage() {  # run_stage <stage>: the stage in a subshell, so a stop or a failure leaves only files behind (copy of run_p2.sh)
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
event DONE "all stages: $($L3 spent --root "$ROOT" | tr '\n' ' ')"
if smoke; then
  git rev-parse HEAD > "$ROOT/SMOKE_P2L_PASSED"   # readiness compares this with HEAD
  event NOTE "SMOKE_P2L_PASSED: every stage reached with zero real calls; evidence $ROOT/SMOKE_P2L_PASSED (copy it to $SCRIPTS/ for P2LF)"
fi
