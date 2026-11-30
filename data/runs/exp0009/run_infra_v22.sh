#!/bin/sh
# INFRA-2 repeated on the final v2.2 sealed plants of EXP-0009: H100g22p1 and H1000g22p1, system V2T-A2 (setting A).
# It is data/runs/exp0007/run_infra_v2.sh (ADR-0051, design infra-cost.md "v2 addendum") with new inputs only.
# ZERO paid calls: no --allow-paid-calls anywhere; every replay reads the cache and nothing else.
#
#   sh data/runs/exp0009/run_infra_v22.sh --check   validates every input; touches no file and no Neo4j
#   sh data/runs/exp0009/run_infra_v22.sh           the measurement (needs the local Neo4j; read the notes below)
#
# Do NOT run pytest while it runs (the integration tests write to the same Neo4j). Keep the laptop plugged in, in one
# Windows power mode, with no other heavy process. Every ingest wipes the database `neo4j` (as EXP-0009's loads do),
# and the script ends by restoring the demo plant H1000g21p1 with plant_lines, exactly as demo_load.sh does.
#
# Per corpus the script
#   1. ingests REPS times (the plant as EXP-0009 loaded it: its generator config, store profile plant_lines) with
#      --fresh-database and --neo4j-home, so the store size is measured; the last repeat stays loaded;
#   2. re-executes the Cypher run's stored queries against Neo4j (`infra-cypher-replay`, DATABASE TIME ONLY), then
#      replays S9-CYP-<c> and S9-AG-<c> cache-only at concurrency 1 with the setting A parameters (new run ids
#      INF22-CYP-<c>, INF22-AG-<c>) and writes replay_check.txt: identical / different / cache_miss;
#   3. times the live-cascade startup REPS times (infra-probe) and measures memory once.
# Then it restores the demo database and writes the report next to the S9 runs it compares with.
#
# The probe uses cascade_v4, not cascade_v4_iso: the probe refuses label-routed policies (a free-text question has
# no need label) and cascade_v4_iso differs from cascade_v4 only by that routing, so the startup is the same.
#
# Overrides: INFRA_ROOT, REPS, CORPORA, NEO4J_HOME.
set -eu
cd "$(git rev-parse --show-toplevel)"

# EXP-0009's own helpers supply the paths, the deadline and the arm definitions. Sourcing them only defines
# variables and functions (nothing is read, written or checked). We pin the variables they take from the
# environment so a stray E10_ROOT/SMOKE cannot point them at another folder or at the fake-transport smoke.
unset E10_ROOT FORCE
SMOKE=no
. data/runs/exp0009/lib.sh        # P (interpreter), ROOT, INPUTS, SCRIPTS
. data/runs/exp0009/lib_runs.sh   # DEADLINE_S=120 (setting A) and arm_spec

die() { echo "ERROR: $*" >&2; exit 1; }

CHECK_ONLY=no
for arg in "$@"; do
  case $arg in
    --check) CHECK_ONLY=yes ;;
    *) die "unknown option $arg (the only option is --check)" ;;
  esac
done

INFRA=${INFRA_ROOT:-$ROOT/infra22}
REPS=${REPS:-3}
CORPORA=${CORPORA:-"H100g22p1 H1000g22p1"}
NEO4J_HOME=${NEO4J_HOME:-"${USERPROFILE:-$HOME}/.Neo4jDesktop2/Data/dbmss/dbms-056b4b53-d140-455c-a624-5850769f9dbc"}
P1C=$ROOT/p1c                          # the sealed runs: source runs and the cache they used
SRC_RUNS=$P1C/runs
CACHE=$P1C/cache.sqlite                # P1c's response cache (stages/p1c.sh: CACHE=$SD/cache.sqlite)
QROOT=$ROOT/questions
AG_CORPORA=$ROOT/corpora               # offline corpora: the agent tier reads their ingest.json
RUNS=$INFRA/runs                       # replay runs: a new folder, so no existing run is overwritten
PROBE_CORPORA=$INFRA/corpora           # ingest.json of each corpus's last ingest, for the probes and the Cypher replays
STAGE=$INFRA/stage                     # one ingest lands here before it is moved to ingest/<c>/rep<k>
POLICY=src/plantgraph/qa/cascade/policies_v2t/cascade_v4.json
PIN_CORPUS=H100g22p1                   # the tier runs the probes read their pins from (the pins are the same on every corpus)
EXPERIMENT=INFRA-COST-V22
SEEDS_E8=data/runs/exp0008/prereg/seeds.json   # the demo plant's seed (demo_database reads it from here)

# ---- preflight ---------------------------------------------------------------------------------

check_inputs() {  # read-only: every file the measurement reads must exist
  [ -x "$P" ] || [ -f "$P.exe" ] || die "expected $P, found no project interpreter"
  [ -d "$NEO4J_HOME" ] || die "expected the Neo4j home at $NEO4J_HOME, found none"
  [ -f "$NEO4J_HOME/metrics/neo4j.dbms.page_cache.usage_ratio.csv" ] \
    || die "expected the page-cache metric under $NEO4J_HOME/metrics, found none"
  [ -f "$POLICY" ] || die "expected the policy $POLICY, found none"
  [ -f "$CACHE" ] || die "expected the P1c cache $CACHE, found none"
  [ -f "$SEEDS_E8" ] || die "expected the demo plant's seeds $SEEDS_E8, found none"
  [ "$REPS" -ge 1 ] 2> /dev/null || die "expected REPS to be a positive integer, found '$REPS'"
  for src in S9-CYP-$PIN_CORPUS S9-AG-$PIN_CORPUS; do
    [ -f "$SRC_RUNS/$src/run_config.json" ] || die "expected the source run $SRC_RUNS/$src, found none"
  done
  for tier_arm in CYP-A AG; do
    arm_spec "$tier_arm"
    [ -f "$AR_PARAMS" ] || die "expected $AR_PARAMS (arm $tier_arm), found none"
    [ -f "$AR_PIN" ] || die "expected $AR_PIN (arm $tier_arm), found none"
  done
  for c in $CORPORA; do
    for src in S9-CYP-$c S9-AG-$c; do
      [ -f "$SRC_RUNS/$src/answers.jsonl" ] || die "expected the source run $SRC_RUNS/$src, found none"
      [ -f "$SRC_RUNS/$src.complete" ] || die "expected $SRC_RUNS/$src.complete (the run finished), found none"
    done
    [ -f "$AG_CORPORA/$c/ingest.json" ] || die "expected $AG_CORPORA/$c/ingest.json, found none"
    [ -f "$QROOT/$c/questions.jsonl" ] || die "expected $QROOT/$c/questions.jsonl, found none"
  done
}

refuse_existing() {  # a measurement is never overwritten
  for c in $CORPORA; do
    for existing in "$INFRA/ingest/$c" "$INFRA/probe/$c" "$RUNS/INF22-CYP-$c" "$RUNS/INF22-CYPDB-$c" "$RUNS/INF22-AG-$c"; do
      [ ! -e "$existing" ] || die "$existing exists; refusing to overwrite a measurement"
    done
  done
  [ ! -e "$STAGE" ] || die "$STAGE exists (a stopped run?); remove it by hand"
  [ ! -e "$INFRA/report.md" ] || die "$INFRA/report.md exists; refusing to overwrite a measurement"
  [ ! -e "$INFRA/demo_restore" ] || die "$INFRA/demo_restore exists; refusing to overwrite a measurement"
}

require_neo4j_database() {  # every load replaces the database it runs on, so it must be the default one (as launch.sh)
  if [ -n "${NEO4J_DATABASE:-}" ] && [ "$NEO4J_DATABASE" != neo4j ]; then
    die "expected NEO4J_DATABASE unset or 'neo4j', found '$NEO4J_DATABASE' (every load replaces that database)"
  fi
  NEO4J_DATABASE=neo4j; export NEO4J_DATABASE
}

preflight() {  # checks only; creates nothing
  check_inputs
  refuse_existing
  if [ "$CHECK_ONLY" = no ]; then require_neo4j_database; fi
}

# ---- step 1: ingests ---------------------------------------------------------------------------

# EXP-0009's `launcher load-a` does the same load but passes no --neo4j-home, so it would not measure the store size
# and it rewrites neo4jplant/<id>/ in the EXP-0009 folder. These few lines are load.load_a with the measurement on and
# the output moved to $STAGE: same offline generator config, same split, same plant_lines profile, same sheet check.
LOAD_PY='
import json, shutil, sys
from pathlib import Path
from plantgraph.benchmark.v2.config_v22 import GeneratorConfigV22
from plantgraph.ingest.__main__ import _write_result
from plantgraph.ingest.headline_v22 import HeadlinePresetV22
from plantgraph.ingest.load_step import StoreMeasurement
from plantgraph.ingest.pipeline import run_synthetic
from plantgraph.store.neo4j_settings import from_env

corpus_id, offline_ingest, neo4j_home, out_dir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
settings = from_env()
if settings is None:
    raise ValueError("expected NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD, found them unset")
record = json.loads(offline_ingest.read_text(encoding="utf-8"))
config = GeneratorConfigV22.model_validate(record["config"]["generator"])
result = run_synthetic(
    corpus_id=corpus_id, generator_config=config, split_config=HeadlinePresetV22().split_config(config.seed),
    check=False, settings=settings, store_profile="plant_lines",
    measurement=StoreMeasurement(fresh_database=True, neo4j_home=neo4j_home),
)
shutil.rmtree(out_dir, ignore_errors=True)
_write_result(result, out_dir)
built = record["counts"]["n_sheets"]
loaded = json.loads((out_dir / "ingest.json").read_text(encoding="utf-8"))["counts"]["n_sheets"]
if built != loaded:
    raise ValueError(f"expected the loaded {corpus_id} to have {built} sheets, found {loaded}")
'

load_stage() {  # load_stage <corpus>: one fresh-database ingest into $STAGE/<corpus>, logs next to it
  echo "=== $(date +%T) load $1 (plant_lines) into $NEO4J_DATABASE"
  $P -c "$LOAD_PY" "$1" "$AG_CORPORA/$1/ingest.json" "$NEO4J_HOME" "$STAGE/$1" \
    > "$STAGE/load_$1.out" 2> "$STAGE/load_$1.err" || die "loading $1 failed, see $STAGE/load_$1.err"
}

ingest_repeats() {  # ingest_repeats <corpus>: REPS fresh-database ingests; the last stays loaded
  c=$1; k=1
  mkdir -p "$INFRA/ingest/$c"
  while [ "$k" -le "$REPS" ]; do
    echo "=== $(date +%T) ingest $c repeat $k/$REPS"
    mkdir -p "$STAGE"
    load_stage "$c"
    mv "$STAGE/$c" "$INFRA/ingest/$c/rep$k"
    mv "$STAGE/load_$c.out" "$INFRA/ingest/$c/rep$k.stdout.txt"
    mv "$STAGE/load_$c.err" "$INFRA/ingest/$c/rep$k.err"
    rmdir "$STAGE"
    k=$((k + 1))
  done
  mkdir -p "$PROBE_CORPORA/$c"
  cp "$INFRA/ingest/$c/rep$REPS/ingest.json" "$PROBE_CORPORA/$c/ingest.json"
}

# ---- step 2: replays ---------------------------------------------------------------------------

same_answers() {  # same_answers <replay-id> <source-run-dir>: the same answers, byte for byte
  # The run_id and the from_cache flag are neutralised on BOTH sides (the replay has a new id, and calls that
  # were live in the source run come from the cache in any replay); neither changes what was computed.
  sa_source_id=$(basename "$2")
  sa_normalised=$RUNS/$1/.replay_normalised
  sed -e "s/^{\"run_id\":\"$1\"/{\"run_id\":\"$sa_source_id\"/" -e 's/"from_cache":false/"from_cache":true/g' \
    "$RUNS/$1/answers.jsonl" > "$sa_normalised"
  sa_same=1
  sed 's/"from_cache":false/"from_cache":true/g' "$2/answers.jsonl" | cmp -s - "$sa_normalised" || sa_same=0
  rm -f "$sa_normalised"
  [ $sa_same -eq 1 ]
}

record_replay_check() {  # record_replay_check <run-id> <source-run-dir> <exit-code>: the three-way verdict
  if [ "$3" -eq 2 ]; then rr_status=cache_miss   # the harness stops at the first cache miss (exit 2)
  elif [ "$3" -ne 0 ]; then die "replay $1 failed with exit code $3, see $RUNS/$1.log"
  elif same_answers "$1" "$2"; then rr_status=identical
  else rr_status=different; fi
  echo "$rr_status" > "$RUNS/$1/replay_check.txt"
  echo "    $1: $rr_status"
}

infra_replay() {  # infra_replay <arm CYP-A|AG> <source-run-id> <new-run-id> <corpus>
  ir_arm=$1; ir_source=$SRC_RUNS/$2; ir_id=$3; ir_corpus=$4; ir_rc=0
  arm_spec "$ir_arm"   # sets AR_STRATEGY, AR_PARAMS, AR_PIN: the setting A parameters the S9 runs used
  # the same corpora root as EXP-0009's own replay_run (arm_spec's AR_CORPORA: cypcorp/plant_lines for the Cypher
  # tier), so the prompts and therefore the cache keys are exactly those of the S9 runs; the database is the fresh load
  ir_root=$AR_CORPORA
  echo "=== $(date +%T) replay $ir_id (cache-only: no --allow-paid-calls)"
  $P -m plantgraph.qa.harness --run-id "$ir_id" --experiment "$EXPERIMENT" --corpus "$ir_corpus:test" \
    --strategy "$AR_STRATEGY" --strategy-params-json "$AR_PARAMS" --pin-json "$AR_PIN" \
    --corpora-root "$ir_root" --questions-root "$QROOT" \
    --runs-root "$RUNS" --cache-path "$CACHE" --concurrency 1 --question-deadline-s "$DEADLINE_S" \
    > "$RUNS/$ir_id.log" 2>&1 || ir_rc=$?
  record_replay_check "$ir_id" "$ir_source" $ir_rc
}

replay_all() {  # replay_all <corpus>: Cypher first, so the page cache is warm for the probes
  c=$1
  echo "=== $(date +%T) cypher query-timing replay INF22-CYPDB-$c (database time only, no model)"
  $P -m plantgraph.qa.cascade infra-cypher-replay --source-run "$SRC_RUNS/S9-CYP-$c" --corpus "$c" \
    --corpora-root "$PROBE_CORPORA" --out-run "$RUNS/INF22-CYPDB-$c" > "$RUNS/INF22-CYPDB-$c.log" 2>&1 \
    || die "cypher query-timing replay of $c failed, see $RUNS/INF22-CYPDB-$c.log"
  infra_replay CYP-A "S9-CYP-$c" "INF22-CYP-$c" "$c"
  infra_replay AG "S9-AG-$c" "INF22-AG-$c" "$c"
}

# ---- step 3: probes ----------------------------------------------------------------------------

probe() {  # probe <corpus> <extra infra-probe args...>
  pr_c=$1; shift
  $P -m plantgraph.qa.cascade infra-probe --corpus "$pr_c" --corpora-root "$PROBE_CORPORA" --policy "$POLICY" \
    --run cypher-v2t="$SRC_RUNS/S9-CYP-$PIN_CORPUS" --run agent-v2t="$SRC_RUNS/S9-AG-$PIN_CORPUS" "$@" \
    > /dev/null || die "infra-probe on $pr_c failed"
}

probe_repeats() {  # probe_repeats <corpus>: REPS timing probes, then one memory probe
  c=$1; k=1
  mkdir -p "$INFRA/probe/$c"
  while [ "$k" -le "$REPS" ]; do
    echo "=== $(date +%T) infra-probe $c repeat $k/$REPS"
    probe "$c" --neo4j-home "$NEO4J_HOME" --out "$INFRA/probe/$c/rep$k.json"
    k=$((k + 1))
  done
  echo "=== $(date +%T) infra-probe $c memory"
  probe "$c" --memory --out "$INFRA/probe/$c/memory.json"
}

# ---- restore -----------------------------------------------------------------------------------

# demo_database() of lib_plants.sh, copied rather than sourced: it calls stop_run/try, which write EXP-0009's state/
# markers, and it writes into neo4jplant/ and logs/ of the EXP-0009 folder. Same load, output moved under $INFRA.
restore_demo_database() {
  echo "=== $(date +%T) restore the demo database: H1000g21p1 with plant_lines"
  rd_seed=$($P -c "import json;print(json.load(open('$SEEDS_E8'))['sealed']['1000'][0])") \
    || die "cannot read the EXP-0008 seed of H1000g21p1 from $SEEDS_E8"
  mkdir -p "$INFRA/demo_restore"
  $P -m plantgraph.ingest synthetic --headline-v2 --target-sheets 1000 --seed "$rd_seed" \
    --headline-duplication-rate 0.25 --corpus-id H1000g21p1 --store-profile plant_lines --fresh-database \
    --neo4j-home "$NEO4J_HOME" --out "$INFRA/demo_restore/H1000g21p1" \
    > "$INFRA/demo_restore/load.json" 2> "$INFRA/demo_restore/load.err" \
    || die "restoring the demo database failed, see $INFRA/demo_restore/load.err"
}

# ---- report ------------------------------------------------------------------------------------

write_report() {
  echo "=== $(date +%T) infra-report"
  corpus_args=""
  for c in $CORPORA; do corpus_args="$corpus_args --corpus $c --compute-corpus $c"; done
  # a missing reference_price.json simply means no money table (never invent a price)
  # shellcheck disable=SC2086
  $P -m plantgraph.qa.cascade infra-report --ingest-root "$INFRA/ingest" --probe-root "$INFRA/probe" \
    --runs-root "$RUNS" $corpus_args \
    --run "cypher=INF22-CYP-{c}" --db-replay "cypher_db_only=INF22-CYPDB-{c}" --run "agent=INF22-AG-{c}" \
    --old-run "cypher=S9-CYP-{c}" --old-run "agent=S9-AG-{c}" --old-runs-root "$SRC_RUNS" \
    --price-json "$INFRA/reference_price.json" --out "$INFRA/report.md" > "$INFRA/report.stdout.txt" \
    || die "infra-report failed, see $INFRA/report.stdout.txt"
  echo "report: $INFRA/report.md"
}

# ---- main --------------------------------------------------------------------------------------

preflight
if [ "$CHECK_ONLY" = yes ]; then
  echo "check ok: corpora [$CORPORA], REPS=$REPS, deadline ${DEADLINE_S}s, cache $CACHE, output $INFRA; nothing was touched"
  exit 0
fi
mkdir -p "$INFRA/logs" "$RUNS" "$PROBE_CORPORA"
for corpus in $CORPORA; do
  ingest_repeats "$corpus"
  replay_all "$corpus"
  probe_repeats "$corpus"
done
restore_demo_database
write_report
echo "=== $(date +%T) done"
