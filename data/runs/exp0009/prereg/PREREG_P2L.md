# EXP-0009 pre-registration, stage P2L: the ladder

Filled from `PREREG_P2L.template.md` on 2026-11-30 by the main session and committed on the user's order with
`prereg/plan_p2l.json`.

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

P2L code commit: `33cc58298f05ee4d6f2f47a11f2b48adba421ba6`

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

| # | What is ambiguous | Resolution | Why |
|---|---|---|---|
| R1 | **No one-sheet plant exists on v2.2.** Every v2.2 plant has a utility network sheet. The EXP-0008 rule ("the first candidate whose one-unit plant is drawn on one sheet") finds none. | `H1g22` is the first candidate, in PREREG A order, whose one-unit v2.2 plan has exactly one process sheet. Its total is that sheet plus its network sheet: 2 sheets. X2 is judged at this rung. | It is the smallest plant v2.2 draws, with one process drawing, the closest v2.2 analogue of a single-page P&ID. ADR-0054 already named this fallback: "fall back to the two-sheet seed … and state it". The thesis says "2 sheets, one of them the utility network sheet". |
| R2 | **The size rule of H3/H10/H30.** v2.2's size search takes the nearest total. For target 3 at seed 5708 it gives 1 unit = 2 sheets, the same size as H1. | The fewest units whose total reaches the target (EXP-0008's `--target-sheets` rule). | The ladder has no band. "At least" keeps four distinct rungs: 2 / 4 / 10 / 30 sheets. |
| R3 | **Tagging.** S9's allocation covers sealed plants only. | Every document of every rung is untagged (`handbook.document_untagged` forced True). | Untagged is the modal member of the sealed population: 4 of 5 sealed 100-sheet plants, and 80 % of the documents of the 1,000-sheet plants. One tagging on every rung keeps the slope a function of size only. *Disclosure:* seed 5993 draws untagged and seed 5708 draws tagged; the rule rests on the population argument. |
| R4 | **Question scope.** | Scope R. That is EXP-0008's ladder recipe (`m4_test_plants.sh` lines 20–33: pool seed 41, 500 per bin, 100 unanswerable, 20 per family, sample seed 20261101, 4 per family from the dev-old, dev-new and held-out splits), then the five pre-registered unavailable families are dropped (`exp0009.questions.R_UNAVAILABLE`, equal to `questions/drop_sealed.json`). No X family, all questions scored. | A2 cannot name an untagged valve (ADR-0069), so an X question would measure the answer format, not the retrieval strategy. |
| R9 | **ContextRAG rungs.** The user's words name "2, 4, 10 and 30 sheets". | ContextRAG high on H1–H10 only. At H30 only the cascade and its tiers run. X1's slope is fitted over 2, 4 and 10 sheets. | This is the registered design (EXP-0008 PREREG A §3). At 30 sheets the prompt would be about 1,151,837 chars, about 453,800 tokens by the `prompt_size` fit. That is above Luna's 272,000-token price step, at ≥ $4.57 for that one run (§8), above the approval. |
| R10 | **The bootstrap.** PREREG A line 144 names 5,000 resamples, seed 1 (the cascade claims code). The ladder report uses 10,000, seed 20261101 (`exp0001/report_cells.py` lines 26–27). | X1–X5 use the ladder report's own bootstrap, 10,000 resamples, seed 20261101: resampling questions within each rung, one plant per rung. | "As registered" names ADR-0054's rules, which EXP-0001 design §7 fixes with that bootstrap, and EXP-0008 judged X1/X2 with it. Line 144 governs the cascade claims code. Changing the report's constants would edit frozen code. |
| R11 | **X5's big corpora.** The rule names H100 and H1000. EXP-0008 passed none (`--wall-chars` unset). | The ContextRAG prompt sizes of `H100g22p1` and `H1000g22p1`, the first sealed plant of each scale in `plan.json` order (the GLM arm's choice rule), are measured free with `exp0001 prompt-size` and passed as `--wall-chars`. `--h1000-sheets` is H1000g22p1's realized sheet count. The window is the frozen `WINDOW_TOKENS` = 922,000 (not re-read). | It follows the registered X5 wording more closely than EXP-0008 did, at no cost. It turns "ContextRAG cannot run at plant scale" into a measured statement on the thesis's own plants. |
| R12 | **The scorer audit.** EXP-0008's audit rule lists "ContextRAG's wrong rows". ADR-0069 replaced it for EXP-0009. | No audit of P2L rows. The verdicts use the frozen scorer, which P1's audit left unchanged (post-audit score = pre-audit score). | ADR-0069: the main sample is A2 sealed scope R only, and EXP-0009's audit closed with P1. EXP-0008's audit judged 0 ContextRAG rows (`exp0008/audit/main/report.md` line 7), so X1/X2 on v2.1 also stand unaudited. An optional audit is open question 3 (§14). |
| R13 | **Ids.** The rungs have 2/4/10/30 sheets. | The registered ids `H1g22 H3g22 H10g22 H30g22` (P2 design §1, line 39) name the nominal rung. Every table and the figure print the realized sheets. The slope uses realized sheets (`report.build_ladder_report`, `log10_sheets(n_sheets)`). | It is EXP-0008's practice (H10g21 = 11 sheets, H30g21 = 32). X3's text uses the nominal id (`_nominal_sheets`), so the summary maps each id to its sheets. |

## Plants (from `prereg/plan_p2l.json`, written by `launcher_p2l p2l-plan`)

| Id | Seed | Rule | n_units | Sheets (process + network) | Tagging | ContextRAG |
|---|---|---|---|---|---|---|
| H1g22 | 5993 | one_process_sheet | 1 | 2 (1 + 1) | all untagged | yes |
| H3g22 | 5708 | fewest_units_reaching | 2 | 4 (2 + 2) | all untagged | yes |
| H10g22 | 5708 | fewest_units_reaching | 6 | 10 (8 + 2) | all untagged | yes |
| H30g22 | 5708 | fewest_units_reaching | 13 | 30 (21 + 9) | all untagged | no |

- `h1_candidates_tried`: [5993]
- `prereg/seeds.json` sha256 `2ba2f2b81af11444df7237e41418c6e0faa3f4c145382f3f4a2dec894864091b`
- `prereg/plan.json` sha256 `b65198f5fffc26ff3b5ec9207ebc5e47b6bfa559d5cdeb2b7a4395a2f8048c9a`
- `prereg/plan_p2l.json` sha256 `6b535bd9c14edd5cfa62c7f820df3f7199cf065fd0b4b9770f744570aaaba2af`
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
- **The balance.** OpenRouter balance read before the start: $10.76 on 2026-11-30 (`launcher balance --needed 4.03`).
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
