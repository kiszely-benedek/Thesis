# EXP-0009 stage P2LH: the full graph on the 30-sheet plant

P2L ran ContextRAG high (the whole serialized plant in one prompt, "the full graph") on the 2-, 4- and 10-sheet plants
only: the 30-sheet prompt is above the model's price step (272,000 tokens), so P2L's cost keys would have been too low
(rule R9). P2LH adds that one run, `L9-CTXH-H30g22`, **after P2L closed**, so it is an **exploratory supplement**: X1 and X2
keep their registered three-rung verdicts, and the four-rung numbers sit beside them. Design:
`docs/private/40-design/exp0009-p2lh-full-graph-h30.md`; ADR-0073. Everything here is new files; no P1, P2 or P2L file
was edited, so `prereg/{E10,E11,P2,E12,P2L,D12}.sha256` still verify. **Nothing paid runs before the user says "mehet".**

## Order of work

1. Free: `python -m plantgraph.qa.exp0009.launcher_p2lh estimate` prints the estimate, the cap and the ledger.
2. Free: `sh data/runs/exp0009/run_p2lh.sh --smoke` (about 1.5 minutes, no Neo4j, no network); `--force cap|window|dirty-tree|wrong-head`
   proves a stop.
3. The user commits the new files (the frozen check of P2LHF refuses a dirty or uncommitted frozen path; the five new
   Python files under `src` are the only exception, see "Frozen check").
4. Tell the user the estimate, the cap and the OpenRouter balance; wait for "mehet".
5. Start the detached run (below). P2LHF checks, P2LHX pays, P2LHEND reports.

## Stages (`run_p2lh.sh --from <stage>` resumes)

| Stage | What | Paid |
|---|---|---|
| P2LHF | P2L closed, inputs, estimate gate (window, wall W = 71 sheets, price, ledger), hash files and git facts, balance covers the cap | no |
| P2LHX | `L9-CTXH-H30g22` (all 76 questions, deadline 300 s, concurrency 4), then its cache-only replay at concurrency 1 compared with `replay-compare` (no prefix allowed); records, F7 hashes and health checks | yes, about $6.86 |
| P2LHEND | record check, the report (`reports/p2lh/report.{md,json}`, `figure.csv`), the figure `letra.png/.svg`, the ledger | no |

State is in `state_p2lh/` (P2L's `state/` is only read: `P2LEND.done`). Outputs: `p2lh/{runs,replays,cache.sqlite,estimate.json}`,
`reports/p2lh/`, `logs/L9-CTXH-H30g22.log`. Stops: `[needs the user]` for a gate, `[top-up or restart]` for money,
`[infrastructure]` for an error; each leaves `state_p2lh/STOPPED` with the exact resume command.

## Start (detached: it survives the end of a terminal or a Claude session)

```powershell
Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='"C:\Program Files\Git\bin\bash.exe" -l C:/path/to/repo/data/runs/exp0009/launch_p2lh.sh'}
```

From a Git Bash prompt: `nohup sh data/runs/exp0009/launch_p2lh.sh > /dev/null 2>&1 &`. `launch_p2lh.sh` runs `run_p2lh.sh` and appends
to `data/runs/exp0009/run_p2lh.log`; watch with `grep '^===' data/runs/exp0009/run_p2lh.log`. No Neo4j is needed.

## Resume

`state_p2lh/STOPPED` names the command, always `sh data/runs/exp0009/run_p2lh.sh --from <stage>`; to resume detached, use
`launch_p2lh.sh --from <stage>` (the same arguments). Finished steps are skipped (`state_p2lh/steps/*.ok`, `<run>.complete`,
`INF-<run>.replayed`). A run stopped at its cap resumes with `--from P2LHX`; the harness counts the whole run against the
cap, so a resume gets "what it already spent + what the ledger has left".

## The money

| | |
|---|---|
| Price above the step (listing of `openai/gpt-6-luna`, read 2026-12-03) | $0.25 per million prompt tokens, $0.75 per million completion tokens |
| Prompt | 353,450 tokens (`p2l/ladder/prompt_size.json`, H30g22) |
| Completion | 2 x the mean of `L9-CTXH-H10g22` (1,280) = 2,560 tokens |
| Cost key | $0.090283 per question; 76 questions = **$6.8615** |
| Run cap | 1.2 x estimate, rounded up to $0.05 = **$8.25**, which is also the P2LH ledger |

The P2LH ledger is every call file under `p2lh/`. It is **outside PREREG A's $35.00 program cap**: P2L left $2.01 on the runs
ledger and $6.63 on the program, so the user's "mehet" is the approval of the deviation. `launcher_p2lh spent` prints the P2LH
ledger and the program total with and without P2LH. No dry runs: the balance must cover the cap before the call.

## Frozen check

P2LHF, P2LHX and P2LHEND verify E10, E11, P2, E12, P2L and D12 and the git facts of `require_frozen_p2l` (a copy: paths
under `P2L_FROZEN_PATHS` must be clean and unchanged since `E12.commit`). `src` is one of those paths, and the five new
files (`p2lh_money.py`, `p2lh_models.py`, `p2lh_report.py`, `p2lh_render.py`, `launcher_p2lh.py`) are in it, so the git
check excludes exactly these five (`P2LH_NEW_SOURCE` in `lib_p2lh.sh`; a test keeps the list equal to the files on disk).
Any other change under `src` stops the run.

## The figure

`p2lh_figure.py` is standalone (standard library and matplotlib; the project's Python has none). Set `P2L_PLOT_PY` to an
interpreter that has matplotlib (default: `python` on the PATH); without it P2LHEND notes a failure only if the interpreter is
missing, and the CSVs stand:

```sh
python data/runs/exp0009/p2lh_figure.py --report-dir data/runs/exp0009/reports/p2lh --v21-dir data/runs/exp0008/reports/ladder
```

It writes `reports/p2lh/letra.png` (200 dpi) and `letra.svg`; they are copied to `docs/private/90-thesis/abrak/ch8/letra.*` by hand.
Two panels (accuracy "pontosság", cost per question on a log axis), lines with markers, no error-bar whiskers and no bars
(a reading of the user's "oszlopdiagram nélkül", to be confirmed); the full graph (red) and the agent (black) are bold.

## The self-check

The report recomputes the full graph - cascade slope over the three P2L rungs and prints PASS only if it equals the registered
X1 to four decimals: -0.2974 [-0.5015, -0.0920]. A FAIL writes the files, then stops P2LHEND.

## Parallel work

Any change under `src` (other than the five files above) stops the run at its next stage start. Do such work in a separate
`git worktree` or after P2LHEND.
