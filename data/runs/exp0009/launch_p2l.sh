#!/bin/sh
# Launch wrapper for the detached P2L run (README_P2L.md, "Start"): sets the environment run_p2l.sh needs, then runs it.
#   bash.exe -l C:/path/to/repo/data/runs/exp0009/launch_p2l.sh [run_p2l.sh options, e.g. --from P2LX]
# The wrapper itself does not detach: the start command in README_P2L.md does (a process created through WMI belongs
# to no terminal and no Claude session). Output is appended to data/runs/exp0009/run_p2l.log.
# E10_NEO4J_HOME is the Neo4j server's home folder (order: the environment, a line in the git-ignored .env, then the
# Neo4j Desktop folder that launch.sh names). A copy of launch_p2.sh.
set -eu
cd "$(dirname "$0")/../../.."

if [ -z "${E10_NEO4J_HOME:-}" ] && [ -f .env ]; then
  E10_NEO4J_HOME=$(sed -n 's/^E10_NEO4J_HOME=//p' .env | tail -n 1 | tr -d '\r"')
fi
if [ -z "${E10_NEO4J_HOME:-}" ]; then
  E10_NEO4J_HOME="${USERPROFILE:-$HOME}/.Neo4jDesktop2/Data/dbmss/dbms-056b4b53-d140-455c-a624-5850769f9dbc"
fi
if [ ! -d "$E10_NEO4J_HOME" ]; then
  echo "ERROR: expected the Neo4j home at $E10_NEO4J_HOME, found no such folder (set E10_NEO4J_HOME)" >&2
  exit 2
fi
export E10_NEO4J_HOME

# Every load runs CREATE OR REPLACE DATABASE on the database named by NEO4J_DATABASE, and an exported variable beats the
# git-ignored .env (store/neo4j_settings.py). A login profile exporting another name (a database that is not ours)
# would have it replaced, so refuse to start on anything but `neo4j` and pin the name for every child process.
if [ -n "${NEO4J_DATABASE:-}" ] && [ "$NEO4J_DATABASE" != neo4j ]; then
  echo "ERROR: expected NEO4J_DATABASE unset or 'neo4j', found '$NEO4J_DATABASE' (every load replaces that database)" >&2
  exit 2
fi
export NEO4J_DATABASE=neo4j

exec sh data/runs/exp0009/run_p2l.sh "$@" >> data/runs/exp0009/run_p2l.log 2>&1
