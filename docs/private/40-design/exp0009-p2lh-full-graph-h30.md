# EXP-0009 stage P2LH — the full graph on H30g22, and the full graph against the agent on four rungs

ADR-0073 (proposed). A short supplement to `exp0009-p2l-ladder.md`; everything not said here is as in P2L.

## 1. What runs

One paid run and its replay, nothing else:

| Run | Arm | Rung | Questions | Deadline | Concurrency |
|---|---|---|---|---|---|
| `L9-CTXH-H30g22` | ContextRAG high (`inputs_p2l/always_ctx_high.json`, pin `inputs/pin_agent_luna_final_high.json`) | H30g22 | all 76 of `p2l/ladder/questions/H30g22/questions.jsonl` | 300 s | 4 |
| `INF-L9-CTXH-H30g22` | the cache-only replay of it, concurrency 1, compared with `replay-compare` (no prefix allowed) | | | 300 s | 1 |

The run uses the P2L shell functions unchanged where they fit (`p2l_arm_spec CTX`, `p2l_replay_run`,
`p2l_run_checks`), and a P2LH copy of `p2l_paid_run` whose cap and cost key come from `launcher_p2lh` (§3), because
`launcher_p2l run-cap` / `cost-key` refuse H30 ContextRAG (no key, P2L ledger).

## 2. Files (all new; no P1, P2, P2L file is edited)

| File | Holds |
|---|---|
| `src/plantgraph/qa/exp0009/p2lh_money.py` | the price constants above the step, the cost key, the estimate, the cap, the P2LH ledger |
| `src/plantgraph/qa/exp0009/p2lh_report.py` | the four-rung comparison (§4), pure functions + one writer |
| `src/plantgraph/qa/exp0009/launcher_p2lh.py` | CLI: `estimate`, `cost-key`, `run-cap`, `spent`, `report` |
| `data/runs/exp0009/run_p2lh.sh` | the launcher: stages `P2LHF` (checks), `P2LHX` (the paid run + replay), `P2LHEND` (report, figure); `--smoke`, `--from` |
| `data/runs/exp0009/launch_p2lh.sh` | detached start, as `launch_p2l.sh` (no Neo4j needed: ContextRAG reads the corpus files) |
| `data/runs/exp0009/p2lh_figure.py` | the redrawn ladder figure (§5), standalone matplotlib |
| `data/runs/exp0009/README_P2LH.md` | order of work, money, resume, smoke |
| `tests/qa/exp0009/test_p2lh_money.py`, `test_p2lh_report.py` | unit tests on synthetic scores |

Outputs: `data/runs/exp0009/p2lh/{runs,replays,cache.sqlite,estimate.json,ledger.json}`, `data/runs/exp0009/reports/p2lh/{report.md,report.json,figure.csv}`, `logs/L9-CTXH-H30g22.log`, `state_p2lh/`.

## 3. Money (`p2lh_money.py`)

- `PROMPT_USD_PER_M_ABOVE_STEP = 0.25`, `COMPLETION_USD_PER_M_ABOVE_STEP = 0.75` — OpenRouter listing of
  `openai/gpt-6-luna` read 2026-12-03, the override (`min_prompt_tokens` 272,000) of the endpoint whose base prices
  ($0.125 cache write / $0.50) match every measured P2L ContextRAG call.
- Prompt tokens: `est_prompt_tokens` of H30g22 in `p2l/ladder/prompt_size.json` (353,450). Refuse if
  `fits_window` is false or the rung has 71 sheets or more (`W` of X5).
- Completion tokens: `COMPLETION_FACTOR` (2.0) × the mean completion tokens of `p2l/ladder/runs/L9-CTXH-H10g22` (1,280).
- Cost key = (prompt × 0.25 + completion × 0.75) / 1e6 ≈ $0.0903. Estimate = 76 × key ≈ $6.86.
- `P2LH_LEDGER_CAP_USD = 8.25`; a run's cap = min(ceil_0.05(1.2 × n × key), ledger left). A resume adds what the run
  already spent (as `resumed_run_cap_usd`).
- `spent` prints P2LH spend, its ledger, and the program total with and without P2LH.

## 4. Report (`p2lh_report.py`)

Scores with the frozen `exp0001.report_load.score_corpus` and the P2L policies (`p2l_report._policies`), building
`CorpusInputs` by hand so that the ctx-high run dir of H30g22 is `p2lh/runs/L9-CTXH-H30g22` and every other run dir is
P2L's. Scopes from the frozen `make_scopes` over the four rungs (the same 16 common families). Then:

1. **Arms table**, per rung × arm (ctx-high, ag, cascade_v4_iso, cyp) × scope (common, all): n, acc@120 [95 % CI],
   uncut accuracy, mean and median cost per question in thousandths of a dollar.
2. **Full graph − agent**, per rung, common (and all): `build_delta(corpus, scope, (CTX_HIGH, AG), …)`.
3. **Trend of full graph − agent** over log10(sheets), four rungs, common: `slope_interval(samples, N_BOOT, SEED)`
   exactly as `exp0001.report._trend`, with AG in place of CASCADE.
4. **Full graph − cascade** (separate section): per-rung deltas and the four-rung trend; plus the three-rung trend,
   which must equal the registered X1 (−0.2974 [−0.5015, −0.0920]) — a self-check the report prints as PASS/FAIL.
5. **Deadline table**: per rung × arm, questions with latency > 120 s and > 300 s, and outcomes other than ANSWERED,
   with the question ids for ctx-high at H30.

`report.json` holds every number; `report.md` renders it; `figure.csv` holds per rung × arm: sheets, acc@120 common,
CI low/high, mean $/q.

## 5. Figure (`p2lh_figure.py`)

As `p2l_figure.py` (same colours, Hungarian labels, decimal comma, log x axis with 2, 4, 10, 30, 100, 1000 ticks,
context-wall and 1000-sheet marks), with these changes: the full-graph line runs to 30 sheets; the agent line is
bold next to the full graph; the y label of the accuracy panel is "pontosság"; no bars of any kind (the user's
"oszlopdiagram nélkül", read as: no error-bar whiskers — to be confirmed). Writes `reports/p2lh/letra.png` (200 dpi) and
`.svg`; they are copied to `docs/private/90-thesis/abrak/ch8/letra.*` by hand.

## 6. Smoke

`run_p2lh.sh --smoke` copies H30g22's corpus and question file into a temporary root, runs `P2LHF → P2LHEND` with
`smoke_harness a2` (fake transport, fake balance), and writes `SMOKE_P2LH_PASSED` there. `--force cap` proves the cap
stop. Zero paid calls, no network.
