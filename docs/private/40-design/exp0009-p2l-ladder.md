# Design — EXP-0009 stage P2L: the ladder (X1–X5 on v2.2 plants), launcher specification

Status: accepted (user, 2026-11-29: advance approval of the ladder ADR and the paid run up to $4.11). ADR:
`20-decisions/ADR-0072-exp0009-p2l-ladder.md`. Points that go beyond that approval are in §14 and are **not** decided.
Revised 2026-11-30 (ADR-0072 amendment). The frozen `sealed_set` CLI refuses the ladder ids, so the questions go
through a wrapper, `p2l_sealed_set` (§5, §6 P2LB step 2, T19b).
Implements: the ladder half (X1/X2) of the P2 row of `data/runs/exp0009/prereg/PREREG_A.md` line 31, which
`prereg/PREREG_P2.md` ("Scope") deferred to this stage. Replaces, for planning, §12 of `exp0009-p2-launcher.md`. §12
stays as the record of what was deferred. Its R1–R4 are taken here unchanged, and its §12.1 claim that P2L "sources
`lib_p2_runs.sh` unchanged" is corrected in §7.

## 0. Recommendation

- **What P2L is.** V2T-A2 (freeze E9, policy `cascade_v4_iso`) against ContextRAG high, which pastes the whole plant
  graph, serialized (ADR-0022), into one prompt. The arms run on a four-rung ladder of v2.2 plants: 2, 4, 10 and 30
  sheets (`H1g22 H3g22 H10g22 H30g22`).
  - The cascade and its two tiers run on all four rungs. ContextRAG runs on the first three, as registered (R9).
  - The ladder judges X1 and X2. It reports X3–X5 descriptively. X6 is not run on v2 (ADR-0060).
- **Registration.** A new addendum, `prereg/PREREG_P2L.md`, filled from `PREREG_P2L.template.md`. It has its own
  freeze, `E12` (code) and `D12` (built inputs), and its own hash, `P2L.sha256`. Nothing P1 or P2 froze is touched,
  and `E10.sha256`, `E11.sha256` and `P2.sha256` keep verifying.
- **Money.**
  - Estimate **$2.74**: cascade $0.42, ContextRAG $2.32.
  - P2L ledger cap **$4.03**: what the registered runs ledger leaves, $26.87 − $22.8387 = $4.0313, rounded down to
    the cent. That is under the user's $4.11.
  - No step ceilings. Two early stops instead:
    1. a free re-estimate from the real question counts and prompt sizes, before any paid call;
    2. a projection guard before the dearest run (ContextRAG at 10 sheets, 64 % of the estimate).
- **Partial results.**
  - The cascade curve over 2 → 30 sheets: ≈ 1–1.5 h after the start, free, as a partial report.
  - X1–X5 and the figure: at the end, ≈ 2–3.5 h after the start.
- **Neo4j.** The database is restored to the demo plant H1000g21p1 as soon as the last Cypher replay is done (end of
  P2LC), because ContextRAG and the reports need no database.
- **Code.** Four small Sonnet tasks, T19a–T19d (§12). Mostly reuse: the EXP-0001 ladder report and claims, the
  EXP-0008 question recipe, the P1 load, and the P2 ledger and freeze helpers.

## 1. Inputs and what is already fixed

| Fixed by | What |
|---|---|
| user, 2026-11-29 | run the ladder: "X1/X2 at 2, 4, 10 and 30 sheets, the compressed full graph in the prompt against the cascade, per the plan (P2L)"; paid; estimate $2.74, cap $4.11; advance approval of this ADR and of the paid run up to $4.11; estimate, cap and balance to be told before launch; result = the X1–X5 rows and a figure of accuracy and cost against sheets on a log axis |
| PREREG A line 31 | "In P2: X1/X2 (ladder) and E1–E4 (identity), on V2T-A2, as registered" |
| PREREG A lines 43–44 | ladder seed 5708 (3/10/30 sheets) and the 30 one-sheet candidates in order, starting 5993, 5006, 5048 |
| PREREG A line 107 | program cap $35.00 hard: runs ledger $26.87, audit cap min($8.13, $35 less the runs) |
| PREREG_P2 "Scope" | the ladder is deferred to "a later stage P2L with its own pre-registration addendum, its own freeze E12 and its own hash D12" |
| EXP-0008 PREREG A §2 (ADR-0054) | the X1 and X2 pass rules (§2.1) |
| EXP-0008 PREREG A §3 | "the R4 ladder (1, 3, 10, 30 sheets; ContextRAG high on 1, 3, 10)" |
| EXP-0001 design §7 | the wording and rules of X3–X5 and the reading of the outcome |
| ADR-0069 (PREREG A amendment) | the audit's main sample is drawn from the A2 sealed runs only |
| `exp0009-p2-launcher.md` §12 | R1–R4 proposals, the money and time basis, the P2L separation rules |
| `reports/p2/summary.md` | whole-root ledger "runs $22.8387 of $26.87 (left $4.0313); audit $3.5122 of $8.13"; P2 ledger $3.2581 of $8.00, closed (`state/P2END.done`) |

## 2. What P2L measures

### 2.1 The claims

Notation (EXP-0001 design §7):
- Δ(s) = acc@120(ContextRAG high) − acc@120(cascade) on the same questions at rung s;
- x(s) = log10(realized sheets).

The cascade is `cascade_v4_iso`, the V2T-A2 policy, as in EXP-0008 (ADR-0060/0061).

| Claim | Rule (quoted) | Code that judges it | Here |
|---|---|---|---|
| **X1** (primary) | "the slope's 95 % CI upper bound < 0 on the common-family scope" (EXP-0008 PREREG A §2) | `qa/exp0001/report_claims.claim_x1` | judged |
| **X2** | "non-inferiority at H1 (CI lower bound of Δ ≥ −0.05)" | `claim_x2`, `NON_INFERIORITY_MARGIN = -0.05` | judged, at `H1g22` (R1) |
| X3 | "s_acc = smallest measured size whose Δ CI upper bound < 0. Reported as 'between s_prev and s_acc'" | `claim_x3` | descriptive |
| X4 | "s_cost = smallest size with mean $/q(ctx-high) > mean $/q(cascade); s_lat = same on median latency. Descriptive, with the ratios" | `claim_x4` | descriptive |
| X5 | "r = median(prompt chars / prompt tokens) over ctx-high calls; c = chars per sheet from a least-squares fit of prompt chars on sheets; W = 922,000 × r / c sheets", and whether H100 and H1000 fit | `claim_x5` | descriptive (R11) |
| X6 | effort sensitivity | `claim_x6` | not run on v2 (ADR-0060), printed as NOT_RUN |

**The reading of the outcome** is fixed in advance and quoted from EXP-0001 design §7:
- **X2 PASS and X1 PASS:** "the single-sheet optimum is real on our pipeline and erodes with size". The result names
  where it flips: s_acc (accuracy), s_cost (cost) and W (fit).
- **X2 PASS, X1 FAIL:** "ContextRAG holds its accuracy up to 30 sheets; the inversion is driven by cost (X4) and fit
  (X5)". Here the sentence reads "up to 10 sheets" (R9).
- **X2 FAIL:** "on this model and these questions, the published optimum does not hold even on one sheet". The thesis
  says so and does not re-tune.
- **A ceiling** (both arms ≥ 0.98 everywhere) gives a flat slope: X1 FAIL, reported as such.

**Why this is the thesis claim.** X1/X2 test it directly: the single-sheet optimum, serialize the graph into the
prompt, either holds and erodes with size, or never holds. On v2.1 both failed (EXP-0008: X1 −0.048 [−0.190, +0.096];
X2 −0.206 [−0.309, −0.118]). P2L asks the same question of v2.2, the generation whose sealed results (Q4, E1–E4) the
thesis reports.

### 2.2 Resolutions (accepted with ADR-0072; fixed verbatim in PREREG_P2L)

R1–R4 are the P2 design's §12.2 proposals. Their measurements were repeated on 2026-11-30 and gave the same numbers.
R9–R13 are new. R5–R8 belong to P2.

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

### 2.3 Descriptive outputs (no verdict)

- **Per rung and arm:** n; acc@120 with CI; mean and median $/q; latency median and p90; outcome counts (the frozen
  report's cells).
- **Per rung:** realized sheets, prompt chars, estimated tokens, `fits_window`, `above_price_step`.
- **v2.1 against v2.2, unpaired.** EXP-0008's `reports/ladder/report.json` beside P2L's, per rung and per claim. No
  new bootstrap.
- **Records:** spend per stage, the P2L ledger, the root ledgers, machine time per stage.

### 2.4 The scope sentence

PREREG_P2L carries this sentence. `p2l_freeze.P2L_SCOPE_SENTENCE` holds it, compared with whitespace collapsed, and
T19b and T19d test it:

> This stage P2L runs the ladder half (X1/X2) of the P2 registered in PREREG A line 31, which PREREG_P2 deferred. It is
> registered after the P2 identity results were known and before any ladder plant, ladder question or ladder run
> exists. The identity arm (E1-E4) is neither re-run nor re-judged here.

## 3. The plants

| Id | Seed | Rule | n_units | Sheets (process + network) | Documents | Tagging | ContextRAG |
|---|---|---|---|---|---|---|---|
| `H1g22` | 5993, the first candidate (R1) | one process sheet | 1 | 2 (1 + 1) | 1 | untagged | yes |
| `H3g22` | 5708 | fewest units with total ≥ 3 (R2) | 2 | 4 (2 + 2) | 1 | untagged | yes |
| `H10g22` | 5708 | total ≥ 10 | 6 | 10 (8 + 2) | 1 | untagged | yes |
| `H30g22` | 5708 | total ≥ 30 | 13 | 30 (21 + 9) | 1 | untagged | no (R9) |

The rows were measured on 2026-11-30 with `plan_plant` on the forced-untagged config; no plant was written. Forcing the
tagging changes no sheet count. Candidate 5006 also has one process sheet; 5048 has two. `p2l-plan` recomputes all of
this in code, and the test of T19a fixes these numbers.

**`prereg/plan_p2l.json`** (written once by `launcher_p2l p2l-plan`, before PREREG_P2L is filled):

```python
class LadderRung22(BaseModel):              # frozen
    corpus_id: str                          # H1g22 ...
    nominal_sheets: Literal[1, 3, 10, 30]   # the registered rung (ADR-0054)
    seed: int                               # from seeds.json, checked
    rule: Literal["one_process_sheet", "fewest_units_reaching"]
    n_units: int
    predicted_sheets: int                   # 2, 4, 10, 30
    predicted_process_sheets: int           # 1, 2, 8, 21
    document_untagged: tuple[bool, ...]     # all True, one per document (R3)
    contextrag: bool                        # True on H1-H10 (R9)

    def generator_config(self) -> GeneratorConfigV22: ...   # HeadlinePresetV22 + forced flags, as PlantSpec22 does

class P2LPlan(BaseModel):                   # frozen
    rungs: tuple[LadderRung22, ...]         # ascending
    h1_candidates_tried: tuple[int, ...]    # the candidates scanned up to the chosen one, in order
    wall_plants: tuple[str, str]            # ("H100g22p1", "H1000g22p1") (R11)
    seeds_sha256: str                       # prereg/seeds.json
    plan_sha256: str                        # prereg/plan.json
```

`PlantSpec22` cannot hold a rung: its `scale` is `Literal[100, 1000]`. Hence the new model.

## 4. Arms, questions and run settings

| Arm | Run id | Strategy, params, pin | Rungs | Deadline | Corpora root |
|---|---|---|---|---|---|
| Cypher tier | `L9-CYP-<id>` | `cypher_rag_lines`, `inputs/params_cypher_v2t_a.json`, `inputs/pin_cypher_luna_low.json` | all four | 120 s | `p2l/ladder/cypcorp/plant_lines` (the kept copy of the load, as P1) |
| Agent tier | `L9-AG-<id>` | `graph_agent_lines`, `inputs/params_agent_v2t.json`, `inputs/pin_agent_luna_final_high.json` | all four | 120 s | `p2l/ladder/corpora` |
| ContextRAG high | `L9-CTXH-<id>` | `context_rag`, `inputs/pin_agent_luna_final_high.json` (sha256 `3591e4d8…`, equal to EXP-0008's `exp0007/inputs` pin) | H1–H10 | 300 s | `p2l/ladder/corpora` |

- **Run settings.** Concurrency 4. The experiment name is `EXP-0009-P2L-LADDER`. Each run is replayed cache-only at
  concurrency 1 (`INF-<run>`). A Cypher replay may stop as a prefix (ADR-0062).
- **The cache.** `p2l/ladder/cache.sqlite` starts empty, since these are new plants with no hits to expect.
- **No dry runs** (ADR-0068 decision 1).
- **The cascade** is `cascade_v4_iso` over CYP + AG, joined by the report at the 120 s cutoff.
- **Questions.** R4's recipe; the estimate assumes 58 / 66 / 74 / 76 questions per rung. Those are EXP-0008's
  72 / 82 / 90 / 92 less the dropped families present, counted on 2026-11-30. The real counts are known at P2LB and
  feed the re-estimate (§8).

## 5. Layout, reuse and new modules

**Folders** (under `data/runs/exp0009/`; `ROOT` as in P1 and P2):

```
p2l/ladder/corpora/<id>/{ingest.json,rules.json,gates.json}      built, free (P2LB)
p2l/ladder/{qfull,qpool,qsel}/<id>/                               the EXP-0008 recipe's intermediate files
p2l/ladder/questions/<id>/questions.jsonl                         after the R4 drop filter
p2l/ladder/{neo4jplant,cypcorp/plant_lines}/<id>/                 load.load_a(root=p2l/ladder)
p2l/ladder/{runs,replays}/  p2l/ladder/cache.sqlite  p2l/ladder/replay_verdicts.txt
p2l/ladder/prompt_size.json  p2l/walls/prompt_size.json  p2l/estimate.json
reports/p2l/{partial/, ladder/{report.md,report.json,figure.csv,figure_marks.csv,figure.png,figure.svg}, summary.md, summary.json}
prereg/{plan_p2l.json, PREREG_P2L.md, E12.commit, E12.sha256, P2L.sha256, D12.sha256}
inputs_p2l/{always_ctx_high.json, always_ctx_low.json}           byte copies of exp0007/inputs (sha-checked at P2LF)
state/{P2LF,P2LB,P2LC,P2LX,P2LEND}.done  state/steps/P2L*_<name>.ok  state/p2l_db_ladder (present while Neo4j holds a rung)
run_p2l.log  SMOKE_P2L_PASSED
```

`p2l/ladder` is at once the build root, the load root and the report root, because the frozen report reads
`<root>/corpora`, `<root>/questions` and `<root>/runs`. No copies are needed.

**Reused unchanged** (no edit to any E10- or E11-hashed file):

| What | From |
|---|---|
| Ladder report, X1–X6, figure CSVs | `qa/exp0001/{report,report_load,report_cells,report_claims,report_render,ladder_stats}.py` (`build_ladder_report`, `score_corpus`, `write_report`, `parse_wall_chars`) |
| ContextRAG prompt size, `fits_window`, `above_price_step` | `python -m plantgraph.qa.exp0001 prompt-size` (`prompt_size.py`) |
| Question recipe | the frozen `qa/questions/sealed_set` functions (`build_pool`, `sample_sealed_set`, `build_availability`, `write_question_set`, `write_sealed_set`), called through `p2l_sealed_set` because the CLI's `require_test_corpus` refuses `H*g22` ids (ADR-0072 amendment); `python -m plantgraph.qa.questions.per_family` unchanged (no id check). The parameters are EXP-0008 `m4_test_plants.sh` `ladder_questions`, verbatim |
| Drop set | `qa/exp0009/questions.R_UNAVAILABLE` |
| Neo4j load, one plant, wipe first, kept Cypher copy | `qa/exp0009/load.load_a(root, plant_id, settings)` through `$L load-a --root $ROOT/p2l/ladder` |
| Build gates | `qa/exp0009/gates.{g0c_rules,g0g,line_view}`; the frozen ingest writer `ingest.__main__._write_result` |
| Ledger arithmetic | `qa/exp0009/p2_ledger.{spent_usd,run_cap_usd,resumed_run_cap_usd}` (root and cap as arguments, T18b test 1); `qa/exp0009/ledger.{runs_spent_usd,RUNS_CAP_USD,PROGRAM_CAP_USD,summary}`; `qa/exp0008/ledger.audit_spent_usd`; `qa/exp0009/caps.run_cap_usd` |
| Freeze writing, git facts | `qa/exp0009/p2_freeze.write_freeze`, `exp0008.freeze.write_hash_file`, `FreezeRefused`; `qa/exp0009/p2_git` |
| Shell | `lib.sh` (event, once, stop_run, smoke, forced, state); `lib_plants.sh` (`demo_database`, `probed`, `memory_note`); `$L` commands `balance`, `records-check`, `check-run-config`, `replay-compare`, `memory-probe`, `g0f`, `load-a`, `state-write`, `stopped`; `python -m plantgraph.qa.exp0007 health --kind tier|ctx`; `qa/exp0009/smoke_harness a2` |

**New Python** (`src/plantgraph/qa/exp0009/`, new files only; `$L3 = python -m plantgraph.qa.exp0009.launcher_p2l`):

| Module | Holds |
|---|---|
| `p2l_plan.py` | the models of §3; `h1_seed(candidates)`; `fewest_units_reaching(target, seed)`; `build_p2l_plan(seeds, plan)`; `write_p2l_plan` (never overwrites); `read_p2l_plan` |
| `p2l_build.py` | `build_rung(rung, ladder_root, seeds)`, a copy of `build.build_a` with the rung's config (A corpus only: no B twin, no positions); `g0c_validation_of(config)` (a copy of `gates.g0c_validation` that takes a config); `g0k_ladder(rung, ingest)` (built flags = plan's, built sheets = predicted, built process sheets = predicted; no band); `gates.json` |
| `p2l_sealed_set.py` | `main(argv)`: a copy of `sealed_set.main`, with the same arguments plus `--plan`. The one difference is `require_ladder_corpus(corpus_id, plan)`, which accepts only the ids of `plan_p2l.json`'s rungs, in place of `require_test_corpus`. Every other step is a call to the frozen function with the CLI's parameters (ADR-0072 amendment) |
| `p2l_questions.py` | `drop_unavailable(src, out)` (byte-identical surviving lines, returns kept and dropped counts per family); `common_families(question files)` |
| `p2l_money.py` | the cost keys and estimate of §8; `P2L_LEDGER_CAP_USD = 4.03`; `run_cap(n, key, root)` (own cap cut to the P2L ledger left **and** the root runs ledger left); `resumed_run_cap`; `reestimate(plan, counts, prompt sizes)`; `project_ctx(...)` (the guard) |
| `p2l_freeze.py` | `P2L_FROZEN_PATHS`; `P2L_SCOPE_SENTENCE`; the readiness rules of §6; the P2L.sha256 and D12 file lists; it writes through `p2_freeze.write_freeze` |
| `p2l_report.py` | the ladder report with this stage's settings: a copy of `report_cli.report_command` (≈ 25 lines) with the title "EXP-0009 P2L ladder report (v2.2 plants)", ids `H1g22…H30g22`, prefix `L9`, system `v2t`, the ContextRAG policies from `inputs_p2l/`, and `--wall-chars` and `--h1000-sheets` from `p2l/walls/` (R11). `report_cli.py` is frozen, and its editions hard-code titles. |
| `p2l_summary.py` (+ `_models`, `_render` if over ≈ 200 lines) | `reports/p2l/summary.{md,json}` (§10) |
| `launcher_p2l.py`, `launcher_p2l_commands.py` | the CLI |
| `p2l_smoke.py` | the smoke's stand-ins: a tiny plan on dev seeds, stub prereg files |

**New outside `src/`:** `data/runs/exp0009/p2l_figure.py`, a standalone script using only the standard library and
matplotlib (§10). The project environment has no matplotlib, and `pyproject.toml` / `uv.lock` are frozen by E10 and E11.

## 6. Stages and steps

Every stage runs in a subshell and writes `state/<stage>.done`. Steps are `once <name>`. Paid runs leave
`<run>.complete`; their replays leave `INF-<run>.replayed`. The stops are P1's:
- `[needs the user]` for gates;
- `[top-up or restart]` for money;
- `[infrastructure]` for errors.

Every stop leaves `state/STOPPED` with `sh data/runs/exp0009/launch_p2l.sh --from <stage>`.

**`require_frozen_p2l`** runs at the start of every stage after P2LF:
- `sha256sum -c` passes for `E10.sha256`, `E11.sha256`, `P2.sha256`, `E12.sha256` and `P2L.sha256`, and for
  `D12.sha256` once it exists;
- `git status --porcelain` over `P2L_FROZEN_PATHS` is empty;
- `git diff --name-only $(cat E12.commit) HEAD -- $P2L_FROZEN_PATHS` is empty.

`P2L_FROZEN_PATHS` is P2's list plus `run_p2l.sh`, `launch_p2l.sh`, `lib_p2l.sh`, `lib_p2l_runs.sh`, `stages_p2l/`,
`inputs_p2l/` and `p2l_figure.py`.

### P2LF — readiness and freeze (free)
1. `once readiness`: `$L3 readiness`. Every rule must hold:
   - `PREREG_P2L.md` has no `<<FILL` and holds `P2L_SCOPE_SENTENCE`. It and `plan_p2l.json` are committed.
   - Its line `P2L code commit: <40 hex>` is HEAD, or the changes since lie only in `docs/` and
     `data/runs/exp0009/prereg/`.
   - `state/P2END.done` exists, so P2 is closed and the two launchers never share `state/STOPPED` or Neo4j.
   - `SMOKE_P2L_PASSED` names HEAD's code commit.
   - At least 2 GB of disk is free.
   - The root runs ledger leaves at least `P2L_LEDGER_CAP_USD`: `RUNS_CAP_USD − runs_spent_usd(ROOT) ≥ 4.03`.
2. `once g0f`: `$L g0f` prints `[]`.
3. `once tests`: `pytest tests/qa/exp0009 -q -k p2l` is green.
4. `once inputs`. Three sha256 checks and the older freezes:
   - `inputs_p2l/always_ctx_high.json` and `always_ctx_low.json` each equal `exp0007/inputs`' file;
   - `inputs/pin_agent_luna_final_high.json` is `3591e4d8…`;
   - `sha256sum -c` passes for `E10.sha256`, `E11.sha256` and `P2.sha256`.
5. `once plan`: `$L3 p2l-plan --check` recomputes `P2LPlan` from `seeds.json` and `plan.json`. The result must equal
   `plan_p2l.json` byte for byte.
6. `once balance`: an event NOTE with the balance, then `$L balance --needed 4.03`. A shortfall is a money stop.
7. `once freeze`: write `E12.commit`, `E12.sha256` (`git ls-files $P2L_FROZEN_PATHS`) and `P2L.sha256`. P2L.sha256
   covers these files:
   - under `prereg/`: `PREREG_P2L.md`, `plan_p2l.json`, `seeds.json`, `plan.json`, `PREREG.sha256`, `E10.sha256`,
     `E11.sha256`, `D11.sha256` and `P2.sha256`;
   - `data/runs/exp0009/D10.sha256`.

   Each file is written once.

### P2LB — plants, questions, prompt sizes, re-estimate (free)
1. **`once build_<id>`**, for the four rungs, ascending: `$L3 ladder-build --rung <id>`. The gates:
   - G0c-rules;
   - G0c-validation;
   - G0g (round trip, identity P = R = 1);
   - G0k-ladder;
   - the line view.

   A failure stops `[needs the user]`.
2. **`once questions_<id>`**. Run `python -m plantgraph.qa.exp0009.p2l_sealed_set` (EXP-0008's `sealed_set` arguments
   plus `--plan prereg/plan_p2l.json`), then `per_family` with R4's parameters, then
   `$L3 ladder-drop --rung <id>`. The gates:
   - at least one question is kept on every rung;
   - no `R_UNAVAILABLE` family remains;
   - every kept line is byte-identical to its `per_family` line.
3. **`once common`**: `$L3 ladder-common`.
   - **Gate:** the common-family set over H1–H10, X1's scope, is not empty.
   - A NOTE lists the families and the common-scope count per rung.
4. **`once prompt_sizes`**: `exp0001 prompt-size` on the four rungs writes `p2l/ladder/prompt_size.json`.
   - **Gate** on H1–H10: `fits_window` is true and `above_price_step` is false. A ContextRAG prompt over the 272,000-token
     step would make the cost keys wrong.
5. **`once walls`** (R11): `exp0001 prompt-size` on `$ROOT/corpora/H100g22p1` and `H1000g22p1`, from P1's built
   corpora. The 1,000-sheet one runs under `probed` (10 GiB). The output is `p2l/walls/prompt_size.json`.
6. **`once estimate`**: `$L3 estimate` writes `p2l/estimate.json`.
   - **The re-estimate** takes the real question count per rung and the real prompt chars per ContextRAG rung (§8).
   - **Gate:** the re-estimate must be ≤ $4.03. A failure stops `[needs the user]`, because more money is beyond the
     approval.
   - A NOTE prints the re-estimate beside the plan's $2.74.
7. **`once d12`**: write `D12.sha256`, once, over every built `ingest.json`, `rules.json` and `gates.json`, the four
   question files, both prompt-size files and `estimate.json`.

### P2LC — the cascade on all four rungs (PAID, ≈ $0.42; partial result at its end)
For each rung, ascending:
1. **The load.** A Cypher run or replay still to do triggers it: touch `state/p2l_db_ladder`, then
   `$L load-a --root $ROOT/p2l/ladder --plant <id>`, which wipes the database, loads `plant_lines`, keeps the
   `cypcorp` copy once and checks the sheets.
   - The load is **not** a `once` step: it is redone on every resume that still has Cypher work, as P2E does, because
     a stop may be followed by anything.
2. `p2l_paid_run CYP-A L9-CYP-<id>` and its replay.
3. `p2l_paid_run AG L9-AG-<id>` and its replay.

After the four rungs:

4. **`once demo_restore`**: `demo_database` (from `lib_plants.sh`, unchanged) wipes the database and loads H1000g21p1
   with `plant_lines`. Then remove `state/p2l_db_ladder`. **From here on the database holds the demo plant**: nothing
   later needs Neo4j.
5. **`once partial_report`**: `$L3 ladder-report --out reports/p2l/partial`.
   - With the ContextRAG runs absent, it holds the cascade, agent and Cypher cells per rung, and X1–X5 read NOT_RUN or
     "no comparison".
   - It is free and descriptive, and is the first partial result.

### P2LX — ContextRAG high on H1–H10 (PAID, ≈ $2.32; no database)
1. `p2l_paid_run CTX L9-CTXH-H1g22` and its replay (health `--kind ctx`).
2. The same for `H3g22`.
3. **`once ctx_guard`**: `$L3 project-ctx`. It projects H10's spend as n(H10) × (H3's measured spend / n(H3)) ×
   (prompt chars H10 / prompt chars H3).
   - If the projection exceeds the P2L ledger left, the stage stops `[needs the user]`, because the money needed is
     above $4.03.
   - A NOTE prints the projection and what is left.
4. `p2l_paid_run CTX L9-CTXH-H10g22` and its replay.

### P2LEND — reports, figure, summary (free)
1. `end_try records`: `$L records-check` over every L9 run.
2. `end_try report`: `$L3 ladder-report --out reports/p2l/ladder`.
3. `end_try figure`: `"${P2L_PLOT_PY:-python}" data/runs/exp0009/p2l_figure.py --report-dir reports/p2l/ladder --v21-dir ../exp0008/reports/ladder`.
   - An interpreter without matplotlib gives a NOTE, not a stop: the CSVs stand and the figure can be drawn later.
   - On this machine, `python` is 3.10 with matplotlib 3.10.7 (checked 2026-11-30).
4. `end_try summary`: `$L3 p2l-summary`.
5. `end_try ledger`: `$L3 spent`, which prints the P2L ledger, the root runs and audit ledgers, and the program line.
6. **LAST:** if `state/p2l_db_ladder` exists (P2LC was resumed after its restore, or a hand run loaded a rung), run
   `demo_database` again. The database ends on H1000g21p1.
   - As in P2, a failed report is named, the restore still runs, and only then does the stage stop.

**Resume behaviour.**
- `launch_p2l.sh --from <stage>` redoes only what is left: the `once` markers, the `.complete` and `.replayed` files,
  and the reload rule of P2LC.
- A run stopped at its own cap is resumed with `--from P2LC` or `--from P2LX`. The resume grants up to another own cap,
  plus what the run already spent, cut to the ledger left (`p2_ledger.resumed_run_cap_usd`).
- A stop inside P2LC can leave a rung in Neo4j. The stop message and `README_P2L.md` say so, and name
  `sh data/runs/exp0009/demo_load.sh` for a manual restore.

## 7. Launcher files

- **Entry scripts.** `run_p2l.sh` has stages `P2LF P2LB P2LC P2LX P2LEND` and the options `--from`, `--smoke` and
  `--force`. `launch_p2l.sh` is a copy of `launch_p2.sh` (Neo4j home lookup, `NEO4J_DATABASE=neo4j` guard) that execs
  `run_p2l.sh` and appends to `run_p2l.log`. It is started detached.
- **`lib_p2l.sh`.** It is sourced after `lib.sh` and `lib_plants.sh`, and holds four things:
  - `resume_command`, redefined to name `run_p2l.sh`;
  - `require_frozen_p2l`;
  - `P2L_FROZEN_PATHS`, read from `p2l_freeze`;
  - the rung loop `p2l_for_each_rung`, which reads `$L3 rung-list`.
- **`lib_p2l_runs.sh`.** It holds `p2l_arm_spec` (CYP-A, AG, CTX), `p2l_paid_run`, `p2l_replay_run` and
  `p2l_run_checks`. Each is a copy of its `lib_p2_runs.sh` original, which the comment names. `lib_p2_runs.sh` is
  **not** sourced.
  - **Why not.** §12.1 of the P2 design said P2L would source it unchanged. That does not hold:
    - `p2_paid_run` calls `$L2 run-cap`, which cuts to the P2E ceiling and the $8.00 P2 ledger;
    - its stop text names "the \$8.00 P2 ledger";
    - `p2_arm_spec` has no ContextRAG arm;
    - `P2_DEADLINE_S` is 120 s for every arm, where ContextRAG needs 300 s (EXP-0008 `arm_deadline`).

    Editing it would break E11. The copies are four functions; ADR-0072 decision 7 records this.
- **`stages_p2l/{p2lf,p2lb,p2lc,p2lx,p2lend}.sh`, `README_P2L.md`.** The README holds:
  - the detached start command and the resume command;
  - how to set `P2L_PLOT_PY`;
  - the manual demo restore;
  - "P1 and P2 are closed".

## 8. Money

**Basis.** Measured on 2026-11-30 with `exp0008.ledger.paid_usd_of_calls` over `exp0008/ladder/runs/E8-*`, divided
by the questions of each run. The EXP-0008 ladder total is $3.0193.

| Rung (v2.1 → v2.2) | CYP $/q | AG $/q | CTXH $/q, v2.1 | v2.1 prompt chars | v2.2 prompt chars (predicted) | CTXH key, v2.2 |
|---|---|---|---|---|---|---|
| H1g21 (1) → H1g22 (2) | 0.000517 | 0.000461 | 0.002235 | 38,356 | 78,737 | 0.004588 |
| H3g21 (3) → H3g22 (4) | 0.000561 | 0.000627 | 0.006098 | 110,515 | 155,387 | 0.008574 |
| H10g21 (11) → H10g22 (10) | 0.000599 | 0.001045 | 0.020501 | 393,086 | 385,337 | 0.020097 |
| H30g21 (32) → H30g22 (30) | 0.000651 | 0.001495 | — | — | — | — |

- **Where the numbers come from:**
  - the v2.1 prompt chars are EXP-0008's `prompt_size.json`;
  - the v2.2 prediction is 38,325 chars per sheet (measured on D100g22) × sheets + the 2,087-char frame;
  - the ContextRAG key is the v2.1 $/q × (v2.2 chars / v2.1 chars).
- **Cost keys** (`p2l_money.py`): the table above, keyed `cyp-<id>`, `ag-<id>` and `ctx-<id>`. A run's own cap is
  `caps.run_cap_usd(n, key)`: n × key × 1.5, never below 5 questions' cost.

**Estimate** (questions 58 / 66 / 74 / 76):

| Part | Arithmetic | Estimate |
|---|---|---|
| Cypher tier | 58×0.000517 + 66×0.000561 + 74×0.000599 + 76×0.000651 | $0.1608 |
| Agent tier | 58×0.000461 + 66×0.000627 + 74×0.001045 + 76×0.001495 | $0.2591 |
| **P2LC** | | **$0.42** |
| ContextRAG | 58×0.004588 + 66×0.008574 + 74×0.020097 = $0.2661 + $0.5659 + $1.4872 | **$2.32** (P2LX) |
| **P2L** | | **$2.7391 → $2.74** |

**Where the user's $2.74 / $4.11 come from.**
- $2.74 is the estimate above (P2 design §12.2, recomputed today to the same figure).
- $4.11 is 1.5 × $2.7391 = $4.1086. That equals the sum of all eleven runs' own caps, so it is the "every run hits
  its own cap" worst case.
- The older design §12.3 figures ($3.02, cap $4.53) were the v2.1 ladder's actual spend, $3.0193, before the v2.2
  rescaling.

**How it fits the ledgers.**

| Ledger | Cap | Spent before P2L | Left | P2L at its cap |
|---|---|---|---|---|
| Program (PREREG A line 107, hard) | $35.00 | runs $22.8387 + audit $3.5122 = $26.3509 | $8.6491 | $4.6191 left |
| Runs (`ledger.RUNS_CAP_USD`, frozen) | $26.87 | $22.8387 (P1 $19.5807 + P2 $3.2581) | $4.0313 | $0.0013 left |
| **P2L (new, `p2l/` only)** | **$4.03** | $0 | $4.03 | 0 |

- **Decision (ADR-0072 decision 2).** P2L gets its own ledger, as §12.1 of the P2 design said, so its spend is a
  separate record and the P2 line never moves. Its cap is $4.03, what the runs ledger leaves, rounded down to the cent.
  - Every run cap is also cut to the root runs ledger left, so the registered $26.87 can never be passed, even if
    something else spends under `ROOT`.
  - $4.03 is 1.47 × the estimate, and lies $0.08 under the user's $4.11. No ledger is raised.
- **Why not $4.11.** It would pass the registered runs ledger by up to $0.08. That needs a deviation from PREREG A,
  which the user would have to decide (open question 1). The money it buys only matters if every run hits its own cap.
- **No step ceilings** (ADR-0072 decision 3). The early stops are:
  1. the P2LB re-estimate (≤ $4.03, before any paid call);
  2. the ContextRAG guard before H10;
  3. the per-run caps and the balance check before each run.
- **Who resolves a money stop.**
  - Within $4.03 (a run at its own cap, the balance), the main session resumes without asking (user, 2026-11-15 and
    2026-11-29).
  - Anything that needs more than $4.03 is the user's, and is a PREREG A deviation.
  - Gate stops always go to the user.
- **The ledger** counts `*calls.jsonl` under `$ROOT/p2l/` only (`p2_ledger.spent_usd` skips `reports/` and `audit/`).
  P2's `$ROOT/p2/` line stays $3.2581.
- **The balance.**
  - It is read at P2LF (`$L balance --needed 4.03`) and before every paid run.
  - The last reading was $14.02 (user, 2026-11-29, before P2). P2 spent $3.2581, so the balance is about $10.76 if
    nothing else was spent. That is derived, not read: the main session reads it and tells the user before the launch.

**Worst cases.**
- **Every run at its own cap:** $4.1086 against $4.03. ContextRAG H10 is cut to the ledger left, which is a money stop
  for the user.
- **ContextRAG prompts dearer than predicted.** The P2LB re-estimate sees it before any paid call. The guard sees it
  again before H10.

## 9. Machine time

| Stage | Basis | Estimate |
|---|---|---|
| P2LF | P2F took 0.03 h (`reports/p2/summary.md`); `-k p2l` tests | ≤ 0.3 h |
| P2LB | four plants of 2–30 sheets and their questions (small); `prompt-size` on H1000g22p1, one 1,000-sheet corpus read (judgement: 5–13 min, the per-view figure of P2 design §8) | ≈ 0.3–0.5 h |
| P2LC | EXP-0008 M5, all runs and replays 1 h 02 min (log 05:47:13 → 06:49:23), of which the cascade is the larger share of calls; four loads; the demo restore 404.8–421.6 s + 27.1 s | ≈ 0.75–1.25 h |
| P2LX | three ContextRAG runs and replays (EXP-0008 median latency 4.6 / 10.6 / 20.6 s at H1/H3/H10, concurrency 4) | ≈ 0.3–0.6 h |
| P2LEND | scoring four small corpora, figure, summary | ≈ 0.2 h |
| **P2L** | | **≈ 2–3 h** (§12 of the P2 design said 2.5–3.5 h; either is an estimate) |

The smoke takes ≈ 15–25 min (judgement: P2's own smoke part was ≈ 25 min). Nothing else should run on the machine
during P2LC (the Cypher replays' 30 s limit).

## 10. Reports, figure and summary

| File | Written by | Holds |
|---|---|---|
| `reports/p2l/partial/` | `p2l_report` at P2LC's end | cascade, agent and Cypher cells per rung; X1–X5 NOT_RUN |
| `reports/p2l/ladder/report.{md,json}`, `figure.csv`, `figure_marks.csv` | `p2l_report` (P2LEND) | `LadderReport`: cells, paired Δ per rung and scope, the trend, X1–X6, wall |
| `reports/p2l/ladder/figure.{png,svg}` | `p2l_figure.py` | the figure below |
| `reports/p2l/summary.{md,json}` | `p2l_summary` | the tables below |

**The figure** (`p2l_figure.py`, matplotlib, 200 dpi PNG and SVG, English labels):
- **x axis:** realized sheets, log10, ticks at 2, 4, 10, 30, 100, 1,000. Vertical dashed lines mark X5's wall W and
  the 1,000-sheet plant ("ContextRAG does not fit"), from `figure_marks.csv`.
- **Top panel:** acc@120 on the **common** scope (X1's scope), with 95 % CI bars. Bold: ContextRAG high (2/4/10) and
  `cascade_v4_iso` (2/4/10/30). Thin: the agent and Cypher tiers.
- **Bottom panel:** mean $/question on the **all** scope (X4's scope), log y, the same arms.
- **The v2.1 overlay:** EXP-0008's points (1/3/11/32 sheets) as hollow grey markers, labelled "v2.1 (EXP-0008)",
  read from its `figure.csv`.
- **Code shape:** `read_series(figure_csv)` and `read_marks(marks_csv)` use the standard library only and are tested in
  the project environment. `draw(series, marks, out)` imports matplotlib inside the function.

**`p2l_summary.py`** reads `LadderReport` with `model_validate_json` and EXP-0008's `reports/ladder/report.json`,
never Markdown. It writes:
1. the per-rung table: realized sheets, n (all/common), acc@120 for ContextRAG / cascade / agent / Cypher (common),
   $/q for ContextRAG and the cascade and their ratio, the median-latency ratio, prompt chars and estimated tokens;
2. **the X1–X5 rows**, verbatim from `report.json` (X6 as NOT_RUN), with each rung id mapped to its realized sheets;
3. v2.1 against v2.2, per rung and per claim, unpaired and descriptive;
4. money: the estimate, the re-estimate and the spend per stage; the P2L ledger; the root runs, audit and program
   lines;
5. machine time per stage, from the `run_p2l.log` START and DONE lines;
6. a banner stating R1–R4 and R9–R13.

**Joining the EXP-0009 note** (main session, after P2LEND): add `## Stage P2L: ladder` to
`docs/private/30-experiments/EXP-0009-v22-sealed.md`, with these parts:
- Setup: R1–R4 and R9–R13, the plants of §3;
- Result: the summary's tables and the figure;
- Reading: by the fixed rules of §2.1;
- Threats (§13).

## 11. Smoke (`run_p2l.sh --smoke`, free, no Neo4j)

- **Self-contained.** No P1 smoke first. It makes a temporary `E10_ROOT` with these stand-ins:
  - stub `prereg/` hash files and `state/P2END.done`;
  - `p2l_smoke`'s tiny plan: dev seeds, rungs of at most 4 sheets, the EXP-0008 smoke question recipe
    (`lq_bin=2 lq_unans=2 lq_fam=1 lq_pick=1`, splits dev-old and dev-new).
- **The run.** P2LF → P2LEND:
  - the fake transport (`smoke_harness a2`) for every arm;
  - the Cypher tier stood in by the agent;
  - `prompt-size` on the tiny rungs and on a tiny wall stand-in;
  - the demo restore skipped (`demo_database` already does that in smoke).
- **The ending.** It writes `SMOKE_P2L_PASSED` with HEAD.
- **The forced stops:** `--force g0k|questions|common|window|estimate|ctx-guard|cap|dirty-tree|wrong-head`.

## 12. Coder tasks (Sonnet, one at a time)

**Rules for every task.**
- **New files only:**
  - `sha256sum -c` of `prereg/E10.sha256`, `E11.sha256` and `P2.sha256` passes before and after;
  - nothing under `src/plantgraph/qa/exp0001`, `qa/exp0004` or the P1/P2 launchers is edited.
- **The checks:**
  - `$L g0f` prints `[]`;
  - no paid call and no Neo4j;
  - no ladder plant is built under `data/runs/exp0009/` (tests use `tmp_path` and dev seeds only).
- **Style:**
  - `pytest`, `ruff` and `mypy --strict` are green, the whole of `tests/qa/exp0009` included. P2's
    `test_p2_smoke.py` copies the real `prereg/` folder, so it must stay green once P2L's files (template, plan, E12,
    PREREG_P2L) sit there;
  - tests go in `tests/qa/exp0009/test_p2l_*.py`, so `-k p2l` selects them;
  - small functions, docstrings, at most two levels of nesting, frozen Pydantic models.
- **Escalation:** if frozen code raises on a v2.2 ladder plant (`sealed_set`, `per_family`, `prompt-size`,
  `context_rag`, the report), the task stops and reports; it returns to the architect.
- **Hand-over:** each task ends with one commit proposal (files listed, one-line message).

### T19a — plan, build, questions (the free path) · size M
- **Modules:** `p2l_plan.py`, `p2l_build.py`, `p2l_questions.py`, and the first part of `launcher_p2l.py` /
  `launcher_p2l_commands.py`.
- **Commands:** `p2l-plan [--check]`, `rung-list`, `ladder-build`, `ladder-drop`, `ladder-common`.
- **Acceptance and tests:**
  1. **The plan.** On the real `seeds.json` and `plan.json`, `build_p2l_plan` gives exactly the four rungs of §3:
     - seeds 5993 and 5708; n_units 1 / 2 / 6 / 13; sheets 2 / 4 / 10 / 30; process sheets 1 / 2 / 8 / 21;
     - all flags True; `contextrag` True on the first three;
     - `h1_candidates_tried == (5993,)`.

     `write_p2l_plan` refuses an existing file, and `--check` fails on a one-byte change.
  2. **The H1 rule.** Candidates `(5048, 5006)` give 5006, because 5048 has two process sheets (measured 2026-11-30).
     An empty or all-failing list raises `ValueError`.
  3. **The build.** On a tiny dev-seed rung:
     - every gate passes;
     - G0k-ladder fails when the predicted sheets are altered;
     - the recorded generator config has every document untagged;
     - the build refuses an existing folder.
  4. **The questions.** On the same tiny rung:
     - the `sealed_set` and `per_family` CLIs run on its v2.2 `ingest.json` (smoke parameters);
     - `drop_unavailable` writes byte-identical surviving lines with no `R_UNAVAILABLE` family;
     - `common_families` is right on hand-made files.
  5. **The load reuse.** `load.load_a(root=<tmp ladder root>, plant_id, settings=None)` writes `neo4jplant/` and
     `cypcorp/plant_lines/` for a built rung (files only).

### T19b — money, freeze, and the question wrapper · size M (+S for the wrapper)
- **Modules:** `p2l_money.py`, `p2l_freeze.py`, `p2l_sealed_set.py` (ADR-0072 amendment), and their commands.
- **Order:** the wrapper comes first, so that the free question path is complete before T19d wires the launcher.
- **The wrapper's tests:**
  1. **Byte identity.** On a tiny dev-seed v2.2 plant, build the corpus under an id the frozen pattern accepts (e.g.
     `H3g21`). Run the frozen `sealed_set.main` and `p2l_sealed_set.main` with the same arguments; the wrapper's plan
     names that id. The two output folders are byte-identical: the pool's `questions.jsonl` and `availability.json`,
     and the sealed set's `questions.jsonl`, `splits.json` and `availability.json`.
  2. **The ladder id.** The same plant built as `H3g22` passes the wrapper, and the frozen `require_test_corpus`
     still refuses it. This is a regression record: if the frozen check ever changes, the test shows it.
  3. **Refusals.** The wrapper refuses an id that is not in the plan (e.g. `H3g21` against the real
     `plan_p2l.json`, and `D100g22`), and an unreadable plan.
- **Commands:** `run-cap`, `estimate`, `project-ctx`, `spent`, `readiness`, `freeze`, `d12`.
- **Acceptance and tests:**
  1. **The keys and estimate.**
     - The keys equal §8.
     - With 58/66/74/76 questions and the predicted chars, the estimate is $2.7391. The sum of the eleven own caps is
       $4.1086.
     - `P2L_LEDGER_CAP_USD` is 4.03.
  2. **The run cap.** It is min(own cap, P2L ledger left, root runs left), and a test makes each of the three bind in
     turn. A resume adds what the run already spent.
  3. **The ledger.** It counts `p2l/**/calls.jsonl`, skips a copy under `reports/`, and ignores `p2/` and `p1c/`.
  4. **The re-estimate.** It rescales the ContextRAG keys by real/predicted chars, and the gate fails above $4.03.
  5. **The guard.** On fake call files, `project-ctx` passes under the ledger left and stops over it.
  6. **The readiness rules**, on stub facts, refuse each of these:
     - a `<<FILL`;
     - a missing scope sentence;
     - an uncommitted PREREG_P2L;
     - a stray change;
     - a missing `P2END.done`;
     - a stale `SMOKE_P2L_PASSED`;
     - a failing E10, E11 or P2 hash;
     - root runs left below 4.03.

     `freeze` and `d12` write once and refuse to overwrite.

### T19c — report, summary, figure · size M
- **Files:** `p2l_report.py`, `p2l_summary.py` (with `_models` and `_render` if needed),
  `data/runs/exp0009/p2l_figure.py`, and the commands `ladder-report` and `p2l-summary`.
- **Acceptance and tests:**
  1. **The reproduction.** `p2l_report` with its settings pointed at EXP-0008's ladder root (prefix `E8`, ids
     `H1g21…H30g21`, EXP-0008's policies, no walls) gives X1–X6 verdicts and values equal to
     `exp0008/reports/ladder/report.json`.
  2. **The partial report.** With the ContextRAG run dirs left out, it renders. The cascade cells are present, and
     X1–X5 are NOT_RUN.
  3. **The walls.** Given a walls file, X5 names both plants with "fits" or "does not fit", and `figure_marks.csv` uses
     the given 1,000-sheet count.
  4. **The summary.** On EXP-0008's ladder report standing in for P2L's:
     - every table renders;
     - every number in `summary.md` is in `summary.json`;
     - each rung id is mapped to its realized sheets.
  5. **The figure.** `read_series` on EXP-0008's `figure.csv` returns the arms and points expected. A draw test runs
     only if matplotlib imports (`pytest.importorskip`); it then writes the PNG and the SVG.

### T19d — shell launcher, smoke, inputs · size M
- **Files:**
  - the scripts: `run_p2l.sh`, `launch_p2l.sh`, `lib_p2l.sh`, `lib_p2l_runs.sh`, `stages_p2l/*.sh`;
  - the documents: `README_P2L.md`;
  - the inputs: `inputs_p2l/always_ctx_{high,low}.json` (byte copies);
  - the smoke stand-ins: `p2l_smoke.py`.
- **Acceptance and tests:**
  1. The smoke passes with zero paid calls and ends with `SMOKE_P2L_PASSED`.
  2. Every forced stop of §11 stops as §6 says. Each resumes with `--from <stage>`, and the resume redoes only what is
     left.
  3. A rerun of `--from P2LF` refuses to overwrite `E12.*`.
  4. `sha256sum -c` passes for E10, E11 and P2. `git diff --name-only` over the P1 and P2 launcher files, `stages/`,
     `stages_p2/`, `README.md` and `README_P2.md` is empty.
  5. `launch_p2l.sh` refuses a non-`neo4j` `NEO4J_DATABASE` and appends to `run_p2l.log`.
  6. `PREREG_P2L.template.md` holds `P2L_SCOPE_SENTENCE` (a test compares them).

**After T19d (main session).**
1. Run `$L3 p2l-plan` (free).
2. Fill `PREREG_P2L.md` from the template.
3. On the user's order, commit PREREG_P2L and `plan_p2l.json`.
4. Run `run_p2l.sh --smoke` at HEAD.
5. Read the balance. Tell the user the estimate ($2.74), the cap ($4.03) and the balance.
6. Start `launch_p2l.sh` detached.

## 13. Risks and threats

| Risk | Effect | Mitigation |
|---|---|---|
| Frozen question or report code meets a 2-sheet untagged v2.2 plant for the first time | T19a/T19c fail, or P2LB stops | T19a test 4 and the smoke meet it first; a failure in frozen code returns to the architect |
| A family set on 2 sheets too thin for a common scope | X1 has few families | the P2LB common gate; EXP-0008's scored common scope held 68 / 76 / 76 questions at H1/H3/H10 (`exp0008/reports/ladder/figure.csv`) |
| The slope is fitted on three points over log10 0.30–1.0, a narrower span than v2.1's 0–1.04 | X1 has low power | stated as a threat; X3/X4/X5 and the per-rung Δ are reported beside it |
| One plant per rung | the CI ignores between-plant variance | stated, as in EXP-0008 |
| ContextRAG v2.2 prompts denser than D100g22's 38,325 chars per sheet | cost above the keys | the P2LB re-estimate; the guard before H10 |
| H1's second sheet is a network sheet | "single sheet" is not literal | R1 wording in the thesis |
| A stop inside P2LC | a rung is left in Neo4j | the stop text and README name `demo_load.sh`; P2LEND restores if `state/p2l_db_ladder` exists |
| Code work on `src/` during the ≈ 2–3 h run | `require_frozen_p2l` stops | work in a separate worktree, or after P2LEND |
| Battery: Cypher about 3× slower | Cypher replays stop early | prefix allowed (ADR-0062); run on mains |

## 14. Open questions for the user (beyond the approval; not decided here)

1. **Cap $4.03 rather than $4.11.** It is inside the approval, so it needs no answer. But anything beyond $4.03 means
   passing the registered runs ledger ($26.87). The only room is the closed audit's unspent $4.6178 under the $35
   program cap. If the re-estimate or the guard stops P2L, may the main session move up to $0.08 of it, or more, into
   the runs ledger as a written PREREG A deviation? Recommendation: decide only if the stop happens.
2. **ContextRAG at 30 sheets.** As registered, it is not run (R9): at 30 sheets the cascade runs alone. Adding it would
   cost ≥ $4.57 for that one run. That figure is derived: 76 questions × $0.020097 × 1,151,837 / 385,337 chars, before
   any price-step premium, because the prompt is above the 272,000-token step. It would need a new approval and a root
   ledger decision. Recommendation: no; X5 already says where ContextRAG stops fitting.
3. **An audit of ContextRAG's wrong rows** (R12). It is not registered for EXP-0009 (ADR-0069). If wanted later:
   - **Cost:** about 80 rows × $0.0142 per row, the rate of P1's audit ($3.5122 over 248 judged rows), so about $1.1.
     That is derived, not measured.
   - **Money:** the audit ledger would pay it, and it has $4.6178 left. So money is not the obstacle; the registration
     is.
   - **Recommendation:** no. It would be a deviation, and EXP-0008's X1/X2 also stand unaudited (0 ContextRAG rows
     judged).
4. **Commit orders.** This note, ADR-0072 and the template now; each coder task after review; PREREG_P2L before the
   start.
5. **Parallel work** during the run (EXP-0010 coding): do it in a separate `git worktree`, or after P2LEND.

## 15. Source log (architect, 2026-11-30; all free and read-only; no plant written to `data/runs`)

- **Plans.** `plan_plant` on the forced-untagged v2.2 config:
  - candidates 5993, 5006, 5048 had 1 / 1 / 2 process sheets and 2 / 2 / 3 sheets in total;
  - at seed 5708, the fewest units reaching 3 / 10 / 30 sheets are 2 / 6 / 13, with 4 / 10 / 30 sheets and 2 / 8 / 21
    process sheets;
  - each plan has one document, and the drawn tagging gives the same totals.
- **Spend.** `paid_usd_of_calls` over `exp0008/ladder/runs/E8-*`, with the question counts from
  `exp0008/ladder/questions/*/questions.jsonl` (72 / 82 / 90 / 92). Dropping the five families leaves
  58 / 66 / 74 / 76. The totals are in §8.
- **Prompt sizes.** `exp0008/prompt_size.json`. The v2.2 density, 38,325 chars per sheet, is the P2 design's §12.2
  D100g22 measurement.
- **Ledgers.** `reports/p2/summary.md`; `qa/exp0009/ledger.py` (`PROGRAM_CAP_USD` 35.0, `AUDIT_CAP_USD` 8.13,
  `RUNS_CAP_USD` 26.87); PREREG A line 107.
- **Claims.** `qa/exp0001/report_claims.py` (X1–X6); EXP-0001 design §7; EXP-0008 PREREG A §2–§3;
  `exp0008/reports/ladder.stdout.txt` (the v2.1 verdicts).
- **Environment.** No matplotlib in the project environment. The system `python` (3.10) has matplotlib 3.10.7.
  `pyproject.toml` and `uv.lock` are hashed in both `E10.sha256` and `E11.sha256`.
- **Integrity.** `E10.sha256` has 650 lines. `inputs/pin_agent_luna_final_high.json` equals
  `exp0007/inputs/pin_agent_luna_final_high.json` (sha256 `3591e4d8…`).
