#!/bin/sh
# Launch wrapper for the detached P2LH run (README_P2LH.md, "Start"): runs run_p2lh.sh and appends its output to
# data/runs/exp0009/run_p2lh.log. It does not detach itself: the start command in README_P2LH.md does (a process created
# through WMI belongs to no terminal and no Claude session). A copy of launch_p2l.sh without Neo4j: ContextRAG reads the
# corpus files, so no database is touched.
#   bash.exe -l C:/path/to/repo/data/runs/exp0009/launch_p2lh.sh [run_p2lh.sh options, e.g. --from P2LHX]
set -eu
cd "$(dirname "$0")/../../.."

exec sh data/runs/exp0009/run_p2lh.sh "$@" >> data/runs/exp0009/run_p2lh.log 2>&1
