# EXP-0009 pre-registration, stage P2L: the ladder (TEMPLATE)

The main session fills every `<<FILL ...>>` marker, writes the result to `prereg/PREREG_P2L.md` and commits it on the
user's order, together with `prereg/plan_p2l.json`. P2LF's readiness check refuses to go on in any of these cases:
- a marker is left;
- this file or the plan is not committed;
- the scope sentence below is missing;
- the root runs ledger leaves less than the P2L cap.

Design: `docs/private/40-design/exp0009-p2l-ladder.md`. ADR-0072 (accepted, user, 2026-11-29: advance approval of the
ladder ADR and the paid run up to $4.11).

## Scope

This stage P2L runs the ladder half (X1/X2) of the P2 registered in PREREG A line 31, which PREREG_P2 deferred. It is registered after the P2 identity results were known and before any ladder plant, ladder question or ladder run exists. The identity arm (E1-E4) is neither re-run nor re-judged here.

What was known when this file was written:
- P2's identity results: E1-E3 pass, E4 fails for D2 and D4 (`reports/p2/summary.md`);
- EXP-0008's v2.1 ladder: X1 FAIL, X2 FAIL (`exp0008/reports/ladder/report.json`);
- the ladder plants' plans (sheet counts only, `plan_plant`, no plant written).

No v2.2 ladder plant, ladder question or ladder answer existed.

## Frozen code

The system is V2T-A2 with the policy `cascade_v4_iso`, the frozen E9 system, unchanged (gate G0f prints `[]`).
ContextRAG high is the frozen `context_rag` strategy with `inputs/pin_agent_luna_final_high.json` (sha256
`3591e4d8a35701cb814eaedfb38ab5da1d770b4df7c975a8a802e607aa6f46a4`, equal to EXP-0008's).

P2L code commit: <<FILL the 40-hex HEAD at the commit of this file>>

- **What may change before the freeze.** Between that commit and the E12 freeze, only `docs/` and
  `data/runs/exp0009/prereg/` may change.
- **What E12 hashes.**
  - the source: `src` (without `src/plantgraph/demo`);
  - every P1, P2 and P2L script: `stages/`, `stages_p2/`, `stages_p2l/` and `p2l_figure.py`;
  - the inputs: `inputs/`, `inputs_p2/` and `inputs_p2l/`;
  - the environment: `pyproject.toml` and `uv.lock`.
- **What must still verify.** `E10.sha256`, `E11.sha256` and `P2.sha256` keep verifying at every stage.

## Claims (EXP-0008 PREREG A section 2, from ADR-0054, carried by PREREG A line 31; quoted)

Δ(s) = acc@120(ContextRAG high) − acc@120(cascade_v4_iso) on the same questions at rung s. x(s) = log10(realized
sheets).

| Claim | Rule | Judged by |
|---|---|---|
| X1 (primary) | the slope's 95 % CI upper bound < 0 on the common-family scope | `qa/exp0001/report_claims.claim_x1` |
| X2 | non-inferiority at H1 (CI lower bound of Δ ≥ −0.05) | `claim_x2`, margin -0.05 |
| X3 (descriptive) | s_acc = smallest measured size whose Δ CI upper bound < 0. Reported as "between s_prev and s_acc" | `claim_x3` |
| X4 (descriptive) | s_cost = smallest size with mean $/q(ctx-high) > mean $/q(cascade); s_lat = same on median latency. Descriptive, with the ratios | `claim_x4` |
| X5 (descriptive) | r = median(prompt chars / prompt tokens) over ctx-high calls; c = chars per sheet from a least-squares fit of prompt chars on sheets; W = 922,000 × r / c sheets; whether H100 and H1000 fit | `claim_x5` |
| X6 | not run on v2 (ADR-0060) | `claim_x6` prints NOT_RUN |

**Reading the outcome** (EXP-0001 design §7, fixed before the run):
- **X2 PASS and X1 PASS:** "the single-sheet optimum is real on our pipeline and erodes with size". The result names
  where it flips: s_acc, s_cost and W.
- **X2 PASS, X1 FAIL:** "ContextRAG holds its accuracy up to" 10 "sheets; the inversion is driven by cost (X4) and fit
  (X5)".
- **X2 FAIL:** "on this model and these questions, the published optimum does not hold even on one sheet". The thesis
  says so and does not re-tune.
- **A ceiling** (both arms ≥ 0.98 everywhere) gives a flat slope: X1 FAIL, reported as such.

**Bootstrap** (R10): the ladder report's 10,000 resamples, seed 20261101, resampling questions within each rung.

## Resolutions (ADR-0072; copied verbatim from design §2.2)

<<FILL copy the R1-R4 and R9-R13 table of design §2.2 verbatim>>

## Plants (from `prereg/plan_p2l.json`, written by `launcher_p2l p2l-plan`)

| Id | Seed | Rule | n_units | Sheets (process + network) | Tagging | ContextRAG |
|---|---|---|---|---|---|---|
| <<FILL one row per rung from plan_p2l.json; the design expects H1g22 5993 one_process_sheet 1 2 (1+1); H3g22 5708 fewest_units_reaching 2 4 (2+2); H10g22 5708 6 10 (8+2); H30g22 5708 13 30 (21+9); all untagged; ContextRAG on the first three>> |

- `h1_candidates_tried`: <<FILL from plan_p2l.json>>
- `prereg/seeds.json` sha256 `2ba2f2b81af11444df7237e41418c6e0faa3f4c145382f3f4a2dec894864091b`
- `prereg/plan.json` sha256 `b65198f5fffc26ff3b5ec9207ebc5e47b6bfa559d5cdeb2b7a4395a2f8048c9a`
- `prereg/plan_p2l.json` sha256 <<FILL>>
- X5's big corpora (R11): `H100g22p1` and `H1000g22p1`, measured with `exp0001 prompt-size` at P2LB.

## Arms and questions

- **Arms.** `L9-CYP-<id>` and `L9-AG-<id>` on all four rungs; `L9-CTXH-<id>` on H1g22, H3g22 and H10g22.
- **Settings.**
  - Concurrency 4; 120 s per question for CYP and AG, 300 s for ContextRAG.
  - Each run is replayed cache-only at concurrency 1. A Cypher replay may stop as a prefix (ADR-0062).
  - The cache starts empty. There are no dry runs.
- **Questions** (R4): EXP-0008's ladder recipe, then the five pre-registered unavailable families dropped. The recipe
  is the frozen `sealed_set` functions, called through `p2l_sealed_set` (ADR-0072 amendment: only the corpus-id
  check differs) (seed 41, 500 per bin, 100 unanswerable, 20 per family, 1 per wording, sample seed 20261101), then
  `per_family` (splits dev-old, dev-new, held-out; 4 per family; seed 20261101). Every question is scored. The counts
  per rung are written at P2LB into `p2l/estimate.json` and hashed in `D12.sha256`.

## Money

- **The ledger.** The P2L ledger counts `*calls.jsonl` under `p2l/` only. Its hard cap is **$4.03**: the registered
  runs ledger leaves $26.87 − $22.8387 = $4.0313, rounded down to the cent. That is under the user's approved $4.11.
- **The run caps.** A run's cap is questions × its cost key × 1.5, never below 5 questions' cost, cut to the P2L ledger
  left and to the root runs ledger left. A resumed run adds what it already spent.
- **The estimate, $2.74:**
  - the cascade on four rungs, $0.42;
  - ContextRAG on three rungs, $2.32.

  The cost keys are EXP-0008's measured $/q per rung, with ContextRAG's rescaled by the v2.2/v2.1 prompt chars
  (design §8). The sum of the eleven runs' own caps is $4.11.
- **The early stops.**
  - At P2LB, the re-estimate from the real question counts and prompt sizes must be ≤ $4.03, before any paid call.
  - Before ContextRAG at H10g22, the projected spend, from H3g22's measured $/q scaled by prompt chars, must fit the
    P2L ledger left.
  - Either stop goes to the user.
- **Who resolves money stops.** Within $4.03, the main session resolves them. Going above $4.03 passes the registered
  runs ledger: it needs the user and a written deviation from PREREG A.
- **The balance.** OpenRouter balance read before the start: <<FILL the amount and date (`launcher balance --needed 4.03`)>>.
  P2LF reads it again and records it as a NOTE in `run_p2l.log`.

## Gates

- **The build gates:** G0c-rules, G0c-validation, G0g, G0k-ladder (flags, sheets and process sheets equal the plan)
  and the line view, on every rung.
- **The question gates:**
  - at least one question kept per rung;
  - no unavailable family left;
  - every kept line byte-identical to its sampled line;
  - a non-empty common-family set over H1g22-H10g22.
- **The prompt gates:** on H1g22-H10g22, `fits_window` is true and `above_price_step` is false.
- **The money gates:** the re-estimate ≤ $4.03, and the ContextRAG projection guard.
- **The freeze checks**, at the start of every stage after P2LF: `E10.sha256`, `E11.sha256`, `P2.sha256`,
  `E12.sha256`, `P2L.sha256`, `D12.sha256` and git.

Gate stops go to the user.

## Descriptive outputs (no verdict)

- **Per rung and arm:** the cells (n, acc@120 with CI, $/q, latency, outcomes).
- **Per rung:** realized sheets and prompt size.
- **v2.1 against v2.2:** EXP-0008's ladder beside P2L's, unpaired.
- **Records:** spend per stage, the P2L, runs, audit and program ledger lines, and machine time per stage.
- **The figure:** accuracy and cost against sheets on a log axis, with the context wall and the 1,000-sheet plant
  marked.

No scorer audit is run on P2L rows (R12).

## Database

Every rung load wipes Neo4j first, so one plant is in it at a time. The demo plant H1000g21p1 is restored after the
last Cypher replay (end of P2LC). It is restored again at P2LEND only if a rung was loaded since. The database ends
on H1000g21p1.
