# EXP-0009 stage P2L: the ladder

Does the published optimum (paste the whole serialized plant graph into one prompt, ContextRAG) hold on a one-sheet-sized
plant and then erode as the plant grows? P2L runs V2T-A2 (the cascade `cascade_v4_iso`) and ContextRAG high on four v2.2
plants of 2, 4, 10 and 30 sheets (`H1g22 H3g22 H10g22 H30g22`; ContextRAG on the first three only) and judges the
registered claims X1 and X2, reporting X3-X5 descriptively. The identity arm (E1-E4) is **not** part of this stage.
Design: `docs/private/40-design/exp0009-p2l-ladder.md`; ADR-0072. **P1 and P2 are closed**: do not start `run_all.sh` or
`run_p2.sh` again. Everything here is new files; no P1 or P2 script or README was changed, so `prereg/E10.sha256`,
`E11.sha256` and `P2.sha256` still verify. **Nothing paid runs before the user says "mehet".**

## Order of work

1. `python -m plantgraph.qa.exp0009.launcher_p2l p2l-plan` (free). Writes `prereg/plan_p2l.json` once.
2. Fill `prereg/PREREG_P2L.template.md` into `prereg/PREREG_P2L.md` (the commit line and every `<<FILL`); commit it, the
   plan and `inputs_p2l/` on the user's order.
3. `sh data/runs/exp0009/run_p2l.sh --smoke` at that commit (free, no Neo4j, self-contained: about 15-25 minutes). It prints
   the temporary folder; copy its `SMOKE_P2L_PASSED` to `data/runs/exp0009/`.
4. Read the OpenRouter balance and tell the user the estimate ($2.74), the cap ($4.03) and the balance.
5. Start the detached run (below). P2LF checks readiness, freezes E12 and P2L.sha256, then the other stages follow.

## Stages (`run_p2l.sh --from <stage>` resumes)

| Stage | What | Paid |
|---|---|---|
| P2LF | readiness, G0f, tests, inputs, plan check, balance, the E12 freeze | no |
| P2LB | the four plants (gate G0k-ladder), their question files, prompt sizes (window gate), the wall sizes, the re-estimate (estimate gate), `D12.sha256` | no |
| P2LC | per rung: load into Neo4j, Cypher tier and agent tier, each run replayed; then the **demo database restore** and a partial report | yes, about $0.42 |
| P2LX | ContextRAG high on H1, H3, H10 (a projection guard before H10); no database needed | yes, about $2.32 |
| P2LEND | record check, ladder report (X1-X6), figure, summary, ledger; the demo restore again if a ladder plant is still loaded | no |

Stops: `[needs the user]` for a gate, `[top-up or restart]` for money, `[infrastructure]` for an error. Each leaves
`state/STOPPED` with the resume command. P2LEND restores the demo database even if a report failed, then stops.

## Start (detached: it survives the end of a terminal or a Claude session)

From PowerShell, with the repository's full path in forward slashes:

```powershell
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='"C:\Program Files\Git\bin\bash.exe" -l C:/path/to/repo/data/runs/exp0009/launch_p2l.sh'}
```

From a Git Bash prompt: `nohup sh data/runs/exp0009/launch_p2l.sh > /dev/null 2>&1 &`.
`launch_p2l.sh` finds the Neo4j home (`E10_NEO4J_HOME`, the git-ignored `.env`, or the Neo4j Desktop folder), refuses a
`NEO4J_DATABASE` other than `neo4j`, and appends to `data/runs/exp0009/run_p2l.log`.
Watch it with `grep '^===' data/runs/exp0009/run_p2l.log`.

## Resume

After a stop, `state/STOPPED` names the stage and the command. It is always of the form

```sh
sh data/runs/exp0009/launch_p2l.sh --from P2LX
```

(detached the same way). Finished steps are skipped (`state/steps/P2L*_<name>.ok`, `<run>.complete`,
`INF-<run>.replayed`). A run stopped at its own cap resumes with `--from P2LC` or `--from P2LX`; it may spend another own
cap, cut to the ledgers left. `--from P2LF` after P2LF is done is refused: the E12 freeze is written once.

## The money

The P2L ledger is **$4.03** (what the registered $26.87 runs ledger leaves, to the cent). `launcher_p2l spent` prints it
with the root ledgers and the program line. There are no dry runs and no step ceilings: a run's cap is its question count
x its arm's cost key x 1.5, cut to both ledgers; the balance must cover it before each run. Two early stops come before
the dear runs: the P2LB re-estimate (before any paid call) and the ContextRAG guard (before H10). More than $4.03 is the
user's decision and a PREREG A deviation.

## Neo4j

One corpus at a time: every load wipes first. P2LC loads one rung at a time and restores the demo plant at its end. A stop
inside P2LC can leave a ladder plant loaded (`state/p2l_db_ladder` marks it, and the stop message says so). To restore the
demo plant by hand:

```sh
sh data/runs/exp0009/demo_load.sh
```

(wipe, then H1000g21p1 with `plant_lines`, ADR-0064).

## The figure

The project's Python has no matplotlib, and `pyproject.toml` is frozen. `p2l_figure.py` therefore runs under another
interpreter: set `P2L_PLOT_PY` to one that has matplotlib (default: `python` on the PATH). Without matplotlib P2LEND prints a
NOTE and goes on: the figure CSVs stand and the figure can be drawn later:

```sh
python data/runs/exp0009/p2l_figure.py --report-dir data/runs/exp0009/reports/p2l/ladder --v21-dir data/runs/exp0008/reports/ladder
```

## The smoke

`run_p2l.sh --smoke` runs P2LF -> P2LEND in a temporary folder on tiny plants (dev seeds, at most 4 sheets), with a fake
transport: zero paid calls, no Neo4j, no network, no balance read. It copies the real hash files of the older freezes into
that folder, so they are really verified. The Cypher tier is stood in by the agent. `--force g0k|questions|common|window|estimate|ctx-guard|cap|dirty-tree|wrong-head`
makes one gate or cap fail to prove the stop; resume with the printed command, e.g.
`E10_ROOT=<folder> sh data/runs/exp0009/run_p2l.sh --smoke --from P2LB`.

## Parallel work

Any change under `src/` in this checkout stops the run at its next stage start (`require_frozen_p2l`). Do such work in a
separate `git worktree` or after P2LEND.
