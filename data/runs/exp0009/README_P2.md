# EXP-0009 stage P2: the identity arm

Does V2T-A2 still answer when the same equipment is written differently on different sheets (`P-101A` on one drawing,
`P101A` on another)? P2 runs the five sealed 1,000-sheet plants with such re-written tags (a **V corpus**, `H1000g22pkV`),
under three **resolver arms** (d0 never merges, d2 merges by rule, d4 merges what a model decides), and judges the
registered claims E1-E4. The ladder (X1/X2) is **not** part of this stage; it will be a later stage P2L.
Design: `docs/private/40-design/exp0009-p2-launcher.md`; ADR-0071. P1 is closed: do not start `run_all.sh` again.
Everything here is new files; no P1 script or `README.md` was changed, so `prereg/E10.sha256` still verifies.
**Nothing paid runs before the user says "mehet".**

## Order of work

1. `python -m plantgraph.qa.exp0009.launcher_p2 p2-plan` (free). Writes `prereg/plan_p2.json` once.
2. Fill `prereg/PREREG_P2.template.md` into `prereg/PREREG_P2.md` (the commit line and every `<<FILL`); commit it, the
   plan and `inputs_p2/` on the user's order.
3. `sh data/runs/exp0009/run_p2.sh --smoke` at that commit (free, one to one and a half hours: it runs P1's smoke first, about 35-70 minutes, then P2's own 25). It prints
   the temporary folder; copy its `SMOKE_P2_PASSED` to `data/runs/exp0009/`.
4. Start the detached run (below). P2F checks readiness, freezes E11 and P2.sha256, then the other stages follow.

## Stages (`run_p2.sh --from <stage>` resumes)

| Stage | What | Paid |
|---|---|---|
| P2F | readiness, G0f, tests, inputs, plan check, balance, the E11 freeze | no |
| P2B | the five V corpora (gate I0), the scope-R question files (headline gate), `D11.sha256` | no |
| P2D | d0/d1/d2 on one rebuild, D4 under a cap, parse-failure gate, scores, links; the decider report | yes, small |
| P2E | plant by plant, arms d0/d2/d4: load, rehome with proof, both tiers run and replayed; guard after plant 1 | yes, long |
| P2END | record check, E1-E4 report, summary, ledger, then the **demo database restore** (H1000g21p1) | no |

Stops: `[needs the user]` for a gate, `[top-up or restart]` for money, `[infrastructure]` for an error. Each leaves
`state/STOPPED` with the resume command. P2END restores the demo database even if a report failed, then stops.

## Start (detached: it survives the end of a terminal or a Claude session)

From PowerShell, with the repository's full path in forward slashes:

```powershell
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='"C:\Program Files\Git\bin\bash.exe" -l C:/path/to/repo/data/runs/exp0009/launch_p2.sh'}
```

From a Git Bash prompt: `nohup sh data/runs/exp0009/launch_p2.sh > /dev/null 2>&1 &`.
`launch_p2.sh` finds the Neo4j home (`E10_NEO4J_HOME`, the git-ignored `.env`, or the Neo4j Desktop folder), refuses a
`NEO4J_DATABASE` other than `neo4j`, and appends to `data/runs/exp0009/run_p2.log`.
Watch it with `grep '^===' data/runs/exp0009/run_p2.log`.

## Resume

After a stop, `state/STOPPED` names the stage and the command. It is always of the form

```sh
sh data/runs/exp0009/launch_p2.sh --from P2E
```

(detached the same way). Finished steps are skipped (`state/steps/P2*_<name>.ok`, `<run>.complete`,
`INF-<run>.replayed`). `--from P2F` after P2F is done is refused: the E11 freeze is written once.

## Raising a ceiling (a money stop)

The step ceilings (P2D $0.50, P2E $4.71) are code constants, frozen by E11. A raise goes to `state/p2_ceilings.json`,
which the freeze does not hash. It never goes below the default and the ceilings never sum above the $8.00 ledger cap:

```sh
python -m plantgraph.qa.exp0009.launcher_p2 raise-ceiling --step P2E --to 7.50 --reason "<why>"
sh data/runs/exp0009/launch_p2.sh --from P2E
```

The raise is a NOTE in `run_p2.log` and is printed in the summary. More than $8.00 is a code change (it breaks E11) and
needs the user and a PREREG_P2 amendment.

## The money

`launcher_p2 spent` prints the P2 ledger; `estimate` prints the plan. Each paid run checks the OpenRouter balance first.
There are no dry runs: a run's cap is its question count x the tier's cost per question x 1.5.

## Neo4j

One corpus at a time: every load wipes first. A stop leaves the last plant loaded. To restore the demo plant by hand:

```sh
sh data/runs/exp0009/demo_load.sh
```

(wipe, then H1000g21p1 with `plant_lines`, ADR-0064).

## The smoke

`run_p2.sh --smoke` runs P1's smoke into a temporary folder, then P2F -> P2END on its tiny plants with a fake
transport: zero paid calls, no Neo4j, no D4 (arms d0 and d2). `--force i0|headline|rehome|parse|cap|e2e-guard|dirty-tree|wrong-head`
makes one gate or cap fail to prove the stop; resume with the printed command. `E10_ROOT=<folder> sh run_p2.sh --smoke`
reuses a finished smoke folder and skips P1's smoke.

## Parallel work

Any change under `src/` in this checkout stops the run at its next stage start (`require_frozen_p2`). Do such work in a
separate `git worktree` or after P2END.
