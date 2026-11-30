# Design — EXP-0009 stage P2: the identity arm now, the ladder later (launcher specification)

Status: accepted (user, 2026-11-28) — revised for identity-only scope, ADR-0071.
ADR: `20-decisions/ADR-0071-exp0009-p2-identity-launcher.md`.
Implements: the identity half (E1–E4) of the P2 row of `data/runs/exp0009/prereg/PREREG_A.md` (line 31). The ladder
half (X1/X2) is deferred to a later stage P2L (§12). Builds on design `generator-v2-2-handbook-rules.md` §9 (ids),
§12.3 (money, lines 774–779) and §19 (the P1 launcher).

## 0. Recommendation

- **What P2 is now.** V2T-A2 (freeze E9, policy `cascade_v4_iso`) on the identity arm `H1000g22p1V…p5V` for E1–E4,
  with resolver arms d0 / d2 / d4. The D4 decisions feed the d4 arm.
- **The ladder is deferred** (user, 2026-11-28). X1/X2 are not run in this stage. §12 keeps the ladder analysis as
  deferred proposals and states how a later stage P2L is added with its own freeze (`E12`/`D12`) and its own
  pre-registration addendum, without touching anything this stage freezes or re-running anything.
- **F1 is out** (user). Nothing of V2T-A2 changes, and G0f stays `[]`.
- **A separate entry script.** `run_p2.sh` has stages `P2F P2B P2D P2E P2END`. It reuses the P1 libraries and
  commands, and leaves every P1 launcher file byte-identical, so `E10.sha256` keeps verifying.
- **Its own freeze.** `E11` (code) and `D11` (the built identity inputs), written before any paid call.
- **Its own ledger.**
  - Estimate $3.42 (P2D $0.28 + P2E $3.14).
  - Step ceilings: P2D $0.50, P2E $4.71 (Σ $5.21).
  - P2 ledger hard cap **$8.00** (user, 2026-11-28); reserve $2.79 above the ceilings.
  - Worst case (P2E with no cache hit, P2D at its ceiling) $7.78, under the cap by $0.22.
  - Balance today $14.02 (user).
- **Machine time ≈ 37–54 h.** The decider report (descriptive) is ready after ≈ 5–8 h; the first plant's three arms
  after ≈ 12–16 h. E1–E4 are judged at P2END.
- **R5–R8 are accepted** (user, 2026-11-28) and are fixed verbatim in `prereg/PREREG_P2.md` before the start.

## 1. Inputs and what is already fixed

| Fixed by | What |
|---|---|
| user, 2026-11-28 | P2 runs ("mehet", about $8); F1 is not run; balance $14.02; frozen system unchanged; one plant in Neo4j, wiped before each load |
| user, 2026-11-28 (scope) | identity arm only now; the ladder stays separately runnable later; R5–R8 accepted, R1–R4 deferred with the ladder; P2 hard cap $8.00; only the modules, tests and `run_p2.sh` the identity arm needs; money stops within $8 resolved by the main session, above $8 the user |
| PREREG A line 31 | "In P2: X1/X2 (ladder) and E1–E4 (identity), on V2T-A2, as registered" |
| PREREG A lines 50–54, 67–71 | the sealed 1,000-sheet seeds 5791, 5827, 5738, 5568, 5945 and their n_units 468, 558, 533, 531, 506 |
| PREREG A line 144 | bootstrap: 5,000 resamples, seed 1 |
| design §9 lines 604–605 | ids `H1000g22pkV` (and, for later, `H1g22 H3g22 H10g22 H30g22`) |
| design lines 774–779 | P2 estimate: P4 $4.48 (cap $6.72), D4 $0.33 (cap $0.50); ladder $3.02 (cap $4.53) |
| design line 2308–2310, §18.8 item 3 | spare numbering and the on-off letter follow the document, so the identity arm meets document-wide spare numbering |
| EXP-0008 PREREG A line 30 | the E1–E4 pass rules (quoted in §2.1) |
| EXP-0008 launcher | `m4_test_plants.sh` (I0), `m8_identity.sh` (D4, P4) |

## 2. What P2 measures

### 2.1 The registered claims (verbatim)

The sources are EXP-0008 `prereg/PREREG_A.md` lines 29–30, which point to ADR-0054 and ADR-0063, carried into EXP-0009
by PREREG A line 31.

| Claim | Pass rule (quoted) | Code that judges it | This stage |
|---|---|---|---|
| **E1** (primary) | "acc(V, D0) − acc(plain), CI upper bound < 0" | `exp0004/e2e_report_tables.py` lines 83–101 | judged |
| **E2** | "acc(V, D2) − acc(V, D0), CI lower bound > 0" | same | judged |
| **E3** | "acc(V, D4) − acc(V, D0), CI lower bound > 0" | same | judged |
| **E4** (D2 and D4 each) | "acc(V, Dx) − acc(plain), CI lower bound > −0.03" | same, `E4_MARGIN = -0.03` (line 37) | judged |
| **X1** (primary of the ladder) | "the slope's 95 % CI upper bound < 0 on the common-family scope" | `qa/exp0001/report_claims.claim_x1` | **deferred to P2L** (§12) |
| **X2** | "non-inferiority at H1 (CI lower bound of Δ ≥ −0.05)" | `claim_x2`, margin `NON_INFERIORITY_MARGIN` | **deferred to P2L** |

- **"plain"** is V2T-A2 on the same five 1,000-sheet plants without variants. In EXP-0009 those are P1c's
  `S9-CYP/AG-H1000g22p1…p5`.
- **Why these claims are the thesis.** E1–E4 test cross-sheet entity resolution at plant scale, one of the two places
  the novelty budget is spent. X1/X2 test the central scale claim directly; on v2.1 they stand from EXP-0008, and on
  v2.2 they wait for P2L.

### 2.2 Descriptive outputs (no verdict)

- **The D4 decisions.**
  - For d0, d1, d2 and d4 on each of the five V corpora: pair-level precision, recall and F1.
  - The candidate count.
  - I0, the blocking completeness (a gate, §6).
  - D4's spend, its parse-failure rate and its latency p50/p95, from `d4.json` `llm`.
  - The registered I1–I4 claims are **not** re-judged (R7).
- **The data effect, v2.2 against v2.1, unpaired**, beside EXP-0008's `reports/e2e/report.json`. No new bootstrap.
- **Records.** Spend per step and machine time per stage.

### 2.3 Resolutions of the identity arm (ACCEPTED, user 2026-11-28; fixed in PREREG_P2 before the start)

R1–R4 concern the ladder only and are deferred with it (§12.2).

| # | What is ambiguous | Resolution | Why |
|---|---|---|---|
| R5 | **The identity arm's question scope.** The A2 sealed file has 275 questions, 40 of them X. | Ask the 235 scope-R questions of each plant, which is the A2 file minus X, byte for byte. Score the 180-question headline scope (`--headline-n 180`). Measured on 2026-11-28: 180 on every one of the five plants. | 180 per plant is exactly EXP-0009's scope R (the note says 900 per scale, line 25), so "plain" is the Q4 population. Asking the full R file and scoring the headline is EXP-0008's practice (280 asked, 220 scored). |
| R6 | **The identity thresholds τ1, τ2.** EXP-0008 tuned them on its own v2.1 dev corpus (M2) and registered them (`PREREG_B.md` line 11: τ1 = 1.0, τ2 = 0.857…). | Reuse EXP-0008's `taus.json` unchanged. It is copied to `inputs_p2/taus.json` and its sha256 is checked against the source. | The resolver stays fixed like the rest of V2T-A2, so v2.1 → v2.2 differences in E1–E4 are data effects. Retuning would add an unregistered tuning step (ADR-0071 decision 6). |
| R7 | **"The D4 decisions."** EXP-0008 ran P3 on eight corpora: the I1–I4 set of two 100-sheet and two 1,000-sheet corpora, plus four more (`plan.py p3`). EXP-0009 registers only E1–E4. | Run d0, d1, d2 and d4 on the **five** 1,000-sheet V corpora only. D4 supplies the d4 arm's links. The decider scores are descriptive. I0 stays a gate. | It does what the registered claims need. The EXP-0008 per-corpus D4 spend says the cost falls from $0.33 to about $0.28 (§7). |
| R8 | **PREREG A line 31 has "—" in the pass column.** | The EXP-0008 rules of §2.1 apply verbatim and are judged. They are confirmatory for V2T-A2 in the sense EXP-0008 gave them, with R5–R7 stated beside every verdict. | "As registered" names the rules. The dash only says that EXP-0009 PREREG A wrote no new rule. |

**PREREG_P2 states the scope in so many words** (the template carries this sentence and T18c tests it):

> Of the P2 registered in PREREG A line 31 (X1/X2 on the ladder and E1–E4 on the identity arm), only the identity arm
> (E1–E4) runs in this stage. The ladder (X1/X2) is deferred to a later stage P2L with its own pre-registration
> addendum, its own freeze E12 and its own hash D12. No X1/X2 verdict is reported from this stage.

## 3. The plants and how they are built

### 3.1 The identity arm

- **Which plants.** `H1000g22pkV` for k = 1…5. Each is the sealed 1,000-sheet plant `H1000g22pk` of `plan.json`: the
  same `PlantSpec22`, seed, `n_units` and document flags.
- **The variant.** Families `format` and `naming` (the `V` suffix, EXP-0004), at the preset duplication rate 0.25.
  `VariantConfig(profile="exp0004", families=("format","naming"), rate=1.0, seed=<plant seed>)` is exactly what
  `ingest --tag-variants` and `exp0004.corpus.Corpus` use.
- **The seed** is the sealed plant's (5791, 5827, 5738, 5568, 5945). There is no new draw.
- **The decider corpus** (`identity_corpus.CorpusV22`). It is the v2.2 twin of `exp0004.corpus.Corpus`:
  1. generate with `spec.generator_config()`;
  2. split with `HeadlinePresetV22().split_config(seed)`;
  3. apply the variants;
  4. localize;
  5. block, with the same `_candidates` logic.
- **Why a twin.** `Corpus.__init__` hard-codes `HeadlinePresetV2` (v2.1) and `smallest_n_units_v2`
  (`exp0004/corpus.py` lines 89–92). exp0004 is hashed in E9 and E10, so it is not edited.
- **The loaded corpus per arm** (`p2_load.load_v`). `run_synthetic` with the same config, split and variants, plus
  `identity_links_path=<links/<arm>.json>`, `store_profile="plant_lines"` and `fresh_database=True`. The first load's
  `ingest.json` is kept once, as EXP-0008 `e2e_load` did.

### 3.2 `prereg/plan_p2.json` (written once by `launcher_p2 p2-plan`, before PREREG_P2 is filled)

```python
class IdentitySpec22(BaseModel):      # frozen
    v_id: str                         # H1000g22p1V
    plant_id: str                     # H1000g22p1, a sealed plant of plan.json
    seed: int                         # copied from plan.json, checked
    n_units: int                      # copied from plan.json, checked
    families: tuple[Family, ...] = ("format", "naming")
    duplication_rate: float = 0.25

class P2Plan(BaseModel):              # frozen
    identity: tuple[IdentitySpec22, ...]
    seeds_sha256: str                 # prereg/seeds.json
    plan_sha256: str                  # prereg/plan.json
    taus_sha256: str                  # inputs_p2/taus.json == EXP-0008's
    headline_n: int                   # 180, measured from the A2 files (R5)
```

The ladder has no field here. A later P2L writes its own `plan_p2l.json` (§12.1), so this file never changes.

## 4. Arms and question files per plant

| Plant | Arms (run id) | Live or replay | Questions | Families |
|---|---|---|---|---|
| H1000g22pkV, arm d0/d2/d4 | `E2E-CYP-<V>-<arm>`, `E2E-AG-<V>-<arm>` (the names `exp0004/e2e_report._v_input` reads) | live from a copy of `p1c/cache.sqlite` (unchanged prompts are free, EXP-0008 `m8_identity.sh` line 113), then replay | 235 asked, 180 scored (R5) | scope R |
| plain (H1000g22pk) | P1c `S9-CYP/AG-H1000g22pk`, read in place | none (already replayed in P1c) | 180 scored | scope R |

- **Settings.** Concurrency 4 and a 120 s deadline per question, as P1 (`lib_runs.sh`).
- **30 paid runs**: 5 plants × 3 arms × 2 tiers, each followed by a cache-only replay (`INF-<run>`).

## 5. Layout, ids and modules

**Folders** (all under `data/runs/exp0009/`; `ROOT` as in P1):

```
p2/identity/deciders/<V>/{corpus.json,pairs.json,decisions/,links/,score.json}   cache_d4.sqlite
p2/identity/source/<H1000g22pk>/questions.jsonl                                   (R-only filter of P1's A2 file)
p2/identity/e2e/<arm>/{questions/<V>/, live/{corpora/<V>/,runs,replays,cache.sqlite}, load_tmp/, rehome_proof_<V>.json}
reports/p2/{identity_deciders.md, e2e/, summary.md, summary.json}
prereg/{plan_p2.json, PREREG_P2.md, E11.commit, E11.sha256, P2.sha256}   D11.sha256
inputs_p2/taus.json                                                        (copy, sha-checked at P2F)
state/{P2F,P2B,P2D,P2E,P2END}.done   state/steps/P2*_<name>.ok   state/p2_ceilings.json (only if raised, §7)
run_p2.log
```

Nothing is written under `p2l/`, `reports/p2l/` or `inputs_p2l/`; those names are reserved for the ladder (§12.1).

**Scripts** (new; no P1 script and no existing file is edited):
- `run_p2.sh` (stages `P2F P2B P2D P2E P2END`, `--from`, `--smoke`, `--force`) and `launch_p2.sh`: a copy of
  `launch.sh` (the Neo4j home lookup, the `NEO4J_DATABASE=neo4j` guard) that execs `run_p2.sh` and appends to
  `run_p2.log`. It is started detached, so the run does not depend on the Claude session.
- `lib_p2.sh`. It is sourced after `lib.sh` and `lib_plants.sh`. It does three things:
  - it redefines one function, `resume_command`, to name `run_p2.sh`, with a comment saying `lib.sh` is frozen by E10;
  - it adds `require_frozen_p2`;
  - it adds `P2_FROZEN_PATHS`.
- `lib_p2_runs.sh`. It holds `p2_arm_spec` (CYP-A, AG), `p2_paid_run`, `p2_replay_run` and `p2_run_checks`. These are
  copies of `lib_runs.sh`'s functions, each docstring naming its original. `lib_runs.sh` is **not** sourced, because
  its caps and ledger are P1's. The functions take the ledger root and step as arguments, so a later P2L can source
  this file unchanged.
- `stages_p2/{p2f,p2b,p2d,p2e,p2end}.sh`; `prereg/PREREG_P2.template.md`; `README_P2.md` (a new file, so the
  existing `README.md` stays untouched).

**Python** (`src/plantgraph/qa/exp0009/`, new modules only; `$L2 = python -m plantgraph.qa.exp0009.launcher_p2`):

| Module | Holds |
|---|---|
| `p2_plan.py` | the models of §3.2; `build_p2_plan(seeds, plan, taus, questions_root)`; `write_p2_plan` (never overwrites); `read_p2_plan` |
| `identity_corpus.py` | `CorpusSpecV22(CorpusSpec)` adds `generator: GeneratorConfigV22`; `CorpusFileV22`; `CorpusV22(Corpus)`, whose own `__init__` builds the v2.2 plant (§3.1) |
| `identity_commands.py` | copies of `exp0004.commands.build`, `rebuild` and `decide`, and of `d4_commands.decide_d4`, on `CorpusV22`; `decide_free(dir, taus)` runs d0, d1 and d2 on **one** rebuild and never overwrites a decision file |
| `identity_source.py` | `identity_source(plant_id)` (the R-only filter, the 235 count); `headline_count` |
| `p2_load.py` | `load_v(arm_root, spec, plan, links, settings)`; `require_loaded_matches_v` |
| `p2_caps.py` | the identity cost keys and step ceilings of §7; `effective_ceilings(state_dir)` (frozen defaults, raised by `state/p2_ceilings.json` within the cap); `run_cap(n, key)`, which reuses `caps.run_cap_usd` |
| `p2_ledger.py` | `P2_LEDGER_CAP_USD = 8.00`; `spent(ledger_root)`, which reuses `ledger.runs_spent_usd`; `run_cap_usd(own, ledger_root, step_dir, ceiling, ledger_cap)`, a copy of `ledger.run_cap_usd` with the cap as an argument; the E2E projection guard |
| `p2_freeze.py` | readiness, `E11.*`, `P2.sha256` and `D11.sha256`, each never overwritten; the freeze id and path lists are arguments; reuses `exp0008.freeze` helpers |
| `identity_report.py` | the E2E report with plain = `S9-*` (§9) |
| `p2_summary.py` | `reports/p2/summary.{md,json}` (§9) |
| `launcher_p2.py`, `launcher_p2_commands.py` | the CLI; shared commands (`balance`, `stopped`, `state-*`, `records-check`, `check-run-config`, `replay-compare`, `memory-probe`, `g0f`) stay on `$L`, the P1 launcher, unchanged |

## 6. Stages and steps

Each stage runs in a subshell. Each finished stage writes `state/<stage>.done` (`$L state-write`). Steps are
`once <name>` (`state/steps/<stage>_<name>.ok`), and paid runs leave `<run>.complete` and `INF-<run>.replayed`. The
stops are P1's: `[needs the user]` for gates, `[top-up or restart]` for money, `[infrastructure]` for errors. Every
stop leaves `state/STOPPED` with `sh data/runs/exp0009/launch_p2.sh --from <stage>`.

**`require_frozen_p2`** runs at the start of every stage after P2F. It checks five things:
- `sha256sum -c` of `E11.sha256`;
- `P2.sha256`;
- `D11.sha256`, once it exists;
- `git status --porcelain` over `P2_FROZEN_PATHS` is empty;
- `git diff --name-only $(cat E11.commit) HEAD -- $P2_FROZEN_PATHS` is empty.

`P2_FROZEN_PATHS` is `src :!src/plantgraph/demo`, every P1 and P2 script, `stages/`, `stages_p2/`, `inputs/`,
`inputs_p2/`, `pyproject.toml` and `uv.lock`. `state/` is not in it, so a ceiling raise (§7) does not trip it.

### P2F — readiness and freeze (free)
1. `once readiness`: `$L2 readiness`.
   - `prereg/PREREG_P2.md` holds no `<<FILL`, holds the scope sentence of §2.3, and is committed.
   - The code commit it names is HEAD, or the changes since lie only in `docs/` and `data/runs/exp0009/prereg/`.
   - `state/END.done` exists, so P1 is closed.
   - `SMOKE_P2_PASSED` names HEAD's code commit.
   - At least 2 GB of disk is free. (This is a judgement: P2 writes a few hundred MB; EXP-0008 `m8b/` holds 261 MB,
     `du` on 2026-11-28.)
2. `once g0f`: `$L g0f` prints `[]`.
3. `once tests`: `pytest tests/qa/exp0009 -q -k p2` is green.
4. `once inputs`: the sha256 of `inputs_p2/taus.json` equals that of
   `data/runs/exp0008/tune/dev/D100g21d100Vf/taus.json`. `sha256sum -c E10.sha256` also still passes, which proves no
   P1 input, pin or script moved.
5. `once plan`: `$L2 p2-plan --check` recomputes `P2Plan` from `seeds.json`, `plan.json` and the A2 question files.
   The result must equal `plan_p2.json` byte for byte.
6. `once balance`: an event NOTE with the balance, then `$L balance --needed 8.00`. A shortfall is a money stop.
7. `once freeze`: write `E11.commit`, `E11.sha256` (`git ls-files $P2_FROZEN_PATHS`) and `P2.sha256` (over
   `PREREG_P2.md`, `plan_p2.json`, `seeds.json`, `plan.json`, `inputs_p2/taus.json`, `E10.sha256` and `D10.sha256`).
   Each is written once and never overwritten.

Outputs: `prereg/E11.sha256`, `prereg/P2.sha256`.

### P2B — build the identity corpora and question files (free)
1. `once identity_build`. For each V corpus, under `probed` (PL_SCALE=1000): `$L2 identity-build --v <V>` writes
   `corpus.json` and `pairs.json`.
   - **Gate I0:** `blocking.pair_completeness ≥ 0.99` (EXP-0008 `m4_test_plants.sh` line 14).
2. `once identity_sources`. For each plant: `$L2 identity-source --plant H1000g22pk`. It writes
   `p2/identity/source/<id>/questions.jsonl`.
   - **Gates:**
     - the A2 file's sha256 matches its `D10.sha256` line;
     - 235 lines are written;
     - the headline count equals `plan_p2.headline_n` (180) on every plant.
   - A failure stops `[needs the user]`.
3. `once d11`. Write `D11.sha256` over every V `corpus.json` and `pairs.json` and the five identity source files.
   It is written once and never overwritten.

Outputs: `D11.sha256`.

### P2D — the identity decisions (PAID, small; descriptive partial result at its end)
For each V corpus:
1. `once free_<V>`: `$L2 identity-decide-free --v <V> --taus inputs_p2/taus.json`, under `probed`. It runs d0, d1 and
   d2 on one rebuild.
2. `once d4_<V>`.
   - The cap is `round(1.5 × n_candidates × 0.000171, 4)`, the EXP-0008 rule (`m8_identity.sh` lines 12 and 37–41). It
     is cut to the P2D ceiling left and the P2 ledger left.
   - `$L balance --needed <cap>`.
   - `$L2 identity-decide-d4 --v <V> --allow-paid-calls --max-spend-usd <cap> --cache-path p2/identity/cache_d4.sqlite`.
   - A cap or error is a money stop.
3. **Gate:** `d4.json` `llm.parse_failure_rate ≤ 0.02` (`PARSE_FAILURE_LIMIT`, `d4_commands.py` line 24). A failure
   stops `[needs the user]`, because the remedy is a prompt rule, which is design work.
4. `once score_<V>`: `python -m plantgraph.exp0004 score <dir>`. Then `links <dir> --decider dX` for d0, d2 and d4.
   Both read files only, so the frozen CLI is used.
5. At the end, `once decider_report`: `python -m plantgraph.exp0004 report <5 dirs> --out reports/p2/identity_deciders.md`.

Outputs: `reports/p2/identity_deciders.md`.

### P2E — the identity arm end to end (PAID, long)
For k = 1…5 (plant-major), and for each arm in d0, d2 and d4:
1. Set `ARM_DIR=p2/identity/e2e/<arm>`, `SD=$ARM_DIR/live` and `CACHE=$SD/cache.sqlite`. The cache is copied from
   `p1c/cache.sqlite` once per arm, if absent.
2. If `needs_database E2E-CYP-<V>-<arm> yes`: `once load_<V>_<arm>`, which is `$L2 load-v --v <V> --arm <arm>`
   (wipes, loads `plant_lines`, keeps `$SD/corpora/<V>/ingest.json` once, and checks that the sheets equal the sealed
   plant's).
3. `once rehome_<V>_<arm>`: the frozen `python -m plantgraph.exp0004.rehome`, from `p2/identity/source/<id>` onto `<V>`,
   with the proof written to `$ARM_DIR/rehome_proof_<V>.json`.
   - **Gate:** `other_fields_equal`, `source_graph_hash_equal` and `manifest_equal_modulo_reference_tags` are all true.
4. `p2_paid_run CYP-A E2E-CYP-<V>-<arm>` and its replay; `p2_paid_run AG E2E-AG-<V>-<arm>` and its replay. The corpora
   root is `$SD/corpora` for both tiers, as EXP-0008.
5. After plant 1's three arms, `once e2e_guard`: `$L2 project-e2e` takes plant 1's spend × 4. If that exceeds the
   P2E ceiling left, it is a money stop.

Outputs: `p2/identity/e2e/completed_runs.txt`.

### P2END — reports and the database (free)
1. `end_try records`: `$L records-check` over every P2 run.
2. `end_try e2e`: `$L2 identity-report --headline-n 180 --out reports/p2/e2e`.
   - The 30 identity runs are **not** re-scored: one 1,000-sheet rebuild each, 30 × 5–13 min. Their records allow it
     later, at no cost (§18.8 measurement record).
3. `end_try summary`: `$L2 p2-summary --root $ROOT`.
4. `end_try ledger`: `$L2 spent`.
5. **LAST:** `demo_database` (from `lib_plants.sh`, unchanged): wipe, then H1000g21p1 with `plant_lines`.
   - **The database ends on H1000g21p1**, the demo's plant, as P1's END.
   - As in P1, a failed report is named, the restore still runs, and only then does the stage stop.

Outputs: `reports/p2/summary.json`, `state/P2END.done`.

## 7. Money

**Basis, measured on 2026-11-28.** `exp0008.ledger.paid_usd_of_calls` over the call files, divided by the answers.

| Source | Figure |
|---|---|
| EXP-0008 P4 `E2E-*` | d0 CYP $0.1513 / AG $1.0909; d2 $0.1756 / $1.0136; d4 $0.1634 / $1.8451 (5 plants × 280 q). That is 0.149 / 0.455, 0.173 / 0.423 and 0.161 / 0.770 of a full-miss run at EXP-0008's keys `cyp-1000` 0.000725 and `ag-1000` 0.001711 (`caps.py`) |
| EXP-0009 P1c A2, scope R only, 1,000 sheets | CYP $0.000631/q, AG $0.001434/q (1,175 R questions each; X costs 0.001118 / 0.004674) |
| EXP-0008 D4 on the five 1,000-sheet V corpora | $0.2846 for 2,453 candidates (H1000g21p1V–p5V `d4_llm_calls.jsonl`) |

**Cost keys** (`p2_caps.py`). The identity keys are P1c's scope-R $/q. A run's cap is `caps.run_cap_usd(n, key)`:
n × key × 1.5, never below 5 questions' cost. At n = 235 that is $0.2224 (CYP) and $0.5055 (AG) per run. It is then
cut to the step ceiling left and the P2 ledger left. A resumed run adds what it already spent. There are **no dry
runs** (ADR-0068 decision 1). The capped dry runs of EXP-0008 M8b are what stopped its d2 arm over and over (log,
2026-11-14 20:06 → 2026-11-15 04:36).

**Estimate, ceilings and the cap.**

| Step | Basis | Estimate | Step ceiling |
|---|---|---|---|
| **P2D** D4, 5 corpora | EXP-0008 $0.2846 on the same five plants' v2.1 twins | **$0.28** | **$0.50** (design line 776) |
| **P2E** 5 plants × 3 arms × 235 q | EXP-0008 spend share × P1c R full-miss cost per arm (CYP 1,175 × 0.000631 = $0.741, AG 1,175 × 0.001434 = $1.685): 0.741 × (0.149 + 0.173 + 0.161) + 1.685 × (0.455 + 0.423 + 0.770) = $3.135 | **$3.14** | **$4.71** (1.5×) |
| **P2** | | **$3.42** | Σ $5.21; **P2 ledger hard cap $8.00** (user) |

- **The cap arithmetic.**
  - Ceilings $5.21 + reserve $2.79 = $8.00.
  - The cap sits $6.02 under the $14.02 balance.
- **Worst case against $8.00.** A P2E with no cache hit at all costs 3 × ($0.741 + $1.685) = $7.28. With P2D at its
  full ceiling, P2 costs $7.78, which is $0.22 under the cap. So even the worst case finishes inside $8.00, after one
  money stop:
  1. the E2E guard after plant 1 projects 4 × $1.456 = $5.82 against $4.71 − $1.456 = $3.25 left, and stops;
  2. the main session raises the P2E ceiling to at most $8.00 − $0.50 = $7.50, which covers $7.28;
  3. `launch_p2.sh --from P2E` resumes; the `once` markers and `.complete` files skip what is done.
- **How a ceiling is raised without editing frozen code.** The ceilings are code constants, frozen by E11, as P1's are
  (`qa/exp0009/caps.py` line 29). A raise goes into `state/p2_ceilings.json` (outside `P2_FROZEN_PATHS`) through
  `$L2 raise-ceiling --step P2E --to <usd> --reason "<text>"`, which writes an event NOTE.
  - The code refuses a ceiling below its frozen default, and any set whose sum exceeds `P2_LEDGER_CAP_USD` ($8.00).
  - `P2_LEDGER_CAP_USD` cannot be raised from `state/`. Going above $8.00 needs a code change, which breaks E11 and
    therefore needs the user and a PREREG_P2 amendment.
  - `p2_summary` prints every raise.
- **Who resolves a money stop.** A stop within $8.00 (a cap, a ceiling, the balance, the guard) is resolved by the main
  session without asking (user, 2026-11-15 and 2026-11-28). Anything that needs more than $8.00 goes to the user. Gate
  stops always go to the user.
- **The P2 ledger** counts `*calls.jsonl` under `$ROOT/p2/` only. `reports/` and `audit/` are skipped by the reused
  `ledger.runs_spent_usd`. D4's `d4_llm_calls.jsonl` is counted, as EXP-0008 counted it. A later P2L writes under
  `$ROOT/p2l/` and so never moves this ledger (§12.1).
- **The P1 ledger line moves.** P1's `$L spent` over `$ROOT` would now include P2's spend. P1's recorded END line is
  history, and `p2_summary` prints both.
- **The balance** is checked before every paid run (`$L balance --needed <cap>`, `exp0008.balance`) and once at P2F
  against $8.00.

## 8. Machine time

| Stage | Basis | Estimate |
|---|---|---|
| P2F | EXP-0008 M3 18 s (design line 2803); the P2 tests; a plan recompute (seconds) | ≤ 0.5 h |
| P2B | five V builds: EXP-0008 6.5–7.2 min per 1,000-sheet V corpus (M4 log, 04:31 → 05:12 for five), plus the slower v2.2 generation, +1.3 to +5.3 min each (design §19.10): 5 × 7.8–12.5 min; the identity sources take seconds | ≈ 0.7–1.1 h |
| P2D | EXP-0008 M8a 59–75 min per 1,000-sheet corpus with four rebuilds (log, D4 start to D4 start); P2 rebuilds twice | ≈ 4–6 h |
| P2E | EXP-0008 M8b, one plant's three arms 6 h 36 min (p5: 06:07:54 → 12:43:33), so 33 h for five on v2.1; plus slower v2.2 generation (+1.3 to +5.3 min each, design §19.10, × about 7 generations per arm × 15 arms ≈ +2.3 to +9.3 h); less 45 questions per run | ≈ 30–42 h |
| P2END | 20 arm views at 1,000 sheets in the E2E report (5–13 min each, user note) ≈ 1.7–4.3 h; summary small; demo restore 404.8–421.6 s + 27.1 s (design §19.10) | ≈ 2–4.5 h |
| **P2** | | **≈ 37–54 h** |

- **Partial results.** The decider report after P2D, ≈ 5–8 h from the start. Plant 1's three arms after ≈ 12–16 h
  (P2D's end plus 6 h 36 min and its share of the v2.2 generation time). The E1–E4 verdicts come at P2END.
- **Within P2E, per arm:** the load, two rehome generations, the Cypher run, a 25–45 min Cypher replay (user note;
  P1c measured 44 min at H1000g22p3), the agent run and the agent replay.
- **The one lever.** The 15 Cypher replays are 6–11 h of P2E. They stay, as EXP-0008 M8b and ADR-0068 decision 4.
- **Nothing else runs on the machine** during P2E, as in P1c. This is not for a latency claim, because P2 makes none;
  it is for the replays' 30 s Cypher limit.

## 9. Analysis and reports

| File | Written by | Holds |
|---|---|---|
| `reports/p2/identity_deciders.md` | frozen `exp0004 report` (P2D) | pair P/R/F1 per decider and corpus; I0 |
| `reports/p2/e2e/report.{md,json}` | `identity_report.py` (P2END) | `E2EReport`: acc@120 per arm, E1–E4 rows, exposed and unexposed groups, spend |
| `reports/p2/summary.{md,json}` | `p2_summary.py` (P2END) | the tables below |

**`identity_report.py`.**
- **What it is.** The frozen `exp0004.e2e_report` with one difference: the plain arm reads
  `p1c/runs/S9-CYP-<id>` and `S9-AG-<id>`, where `_r5_input` hard-codes `S7-` (line 37 of `e2e_report.py`). The prefix
  is a parameter.
- **What it reuses.** `headline_ids`, `load_arm`, `build_pooled_e2e_report`, `render_markdown`, the policy file
  `cascade_v4_iso.json` and setting A's 120 s cutoff.
- **The V input.** A public copy of `_v_input`.
- **The title.** "EXP-0009 P2 end-to-end identity report (v2.2 plants)".
- **No renamed copies** of the P1 runs are made.

**`p2_summary.py`.**
- **What it reads.** `E2EReport` and `ScoreFile` by `model_validate_json`, never by parsing Markdown, plus EXP-0008's
  `reports/e2e/report.json`.
- **What it writes:**
  1. the identity table: plain, V-d0, V-d2, V-d4, then E1–E4 with difference, interval and verdict, then exposed and
     unexposed accuracy;
  2. the decider table: d0, d1, d2 and d4, with P/R/F1, candidates, I0, D4 spend and parse failures;
  3. v2.1 against v2.2 for the identity arm, unpaired and descriptive;
  4. the P2 spend per step, the ledger, every ceiling raise; machine time per stage from `run_p2.log` START and DONE
     lines;
  5. one banner stating R5–R8, and the line "X1/X2: not run in this stage (deferred to P2L)".

**Joining the EXP-0009 note** (main session, after P2END):
- Add `## Stage P2: identity arm` to `docs/private/30-experiments/EXP-0009-v22-sealed.md`, with Setup (R5–R8, the
  plants of §3, F1 not run, the ladder deferred), Result (the summary's tables 1–4, figures cited to `reports/p2/`),
  Reading and Threats.
- The note keeps one frontmatter. The `date` moves to P2's end.

## 10. Coder tasks (Sonnet, one at a time)

**Rules for all three tasks.**
- New files only. `sha256sum -c data/runs/exp0009/prereg/E10.sha256` passes before and after each task. That
  mechanical check proves no P1 or system file changed. `src/plantgraph/exp0004` and the P1 launcher files are not
  touched.
- `$L g0f` prints `[]`.
- No paid call and no Neo4j. No P2 corpus is built under `data/runs/exp0009/`.
- `pytest`, `ruff` and `mypy --strict` are green. Tests go in new files `tests/qa/exp0009/test_p2_*.py`.
- Small functions, docstrings, at most two levels of nesting, Pydantic models frozen.
- If frozen code raises on a v2.2 V corpus (`tag_variants`, `rehome`, the harness, the cascade join), the task stops
  and reports. The case returns to the architect.
- No ladder code (§12 is not for this round).
- Each task ends with one commit proposal (files listed, one-line message).

### T18a — the free identity path: plan, decider corpus, decisions, sources, V load
- **Modules:** `p2_plan.py`, `identity_corpus.py`, `identity_commands.py`, `identity_source.py`, `p2_load.py`, and the
  first part of `launcher_p2.py` / `launcher_p2_commands.py`.
- **Commands:** `p2-plan [--check]`, `identity-build`, `identity-decide-free`, `identity-decide-d4`, `identity-source`,
  `load-v`.
- **Acceptance and tests:**
  1. **The plan.** On the real `seeds.json` and `plan.json`, `build_p2_plan` gives five specs whose plant ids, seeds
     (5791, 5827, 5738, 5568, 5945) and n_units (468, 558, 533, 531, 506) equal `plan.json`'s; `headline_n` is 180;
     `taus_sha256` equals the EXP-0008 file's. `write_p2_plan` refuses an existing file. `--check` fails on a one-byte
     change.
  2. **The decider corpus.** On a tiny dev-seed v2.2 plant:
     - `CorpusV22` builds;
     - `build` then `rebuild` agree (`pairs.json` equal);
     - `decide_free` writes d0, d1 and d2 with one rebuild (counted by a spy) and refuses to overwrite;
     - `CorpusFileV22` round-trips `generator`;
     - the I0 field is present.
  3. **The D4 copy.** On the same tiny corpus, without `--allow-paid-calls` and with an empty cache, the copy behaves
     as the frozen `decide_d4` does (cache-only, commit `67a38f9`): zero transport calls, counted by a spy.
  4. **The V load.** On the same tiny plant, with `settings=None`:
     - `load_v` with the d2 links file from test 2 runs;
     - the kept copy is written once;
     - the merged-link count the ingest record reports equals the links file's count (the coder names the field);
     - `exp0004.rehome` on the result writes a proof whose three booleans are true.
  5. **The identity source.** On `questions/H1000g22p1` it writes 235 lines, all R, byte-identical to the source
     lines, with a headline count of 180. Spoiling the D10 line fails it.

### T18b — money, freeze, report, summary
- **Modules:** `p2_caps.py`, `p2_ledger.py`, `p2_freeze.py`, `identity_report.py`, `p2_summary.py`, and their
  commands in `launcher_p2_commands.py`.
- **Commands:** `run-cap`, `d4-cap`, `estimate`, `spent`, `raise-ceiling`, `project-e2e`, `readiness`, `freeze`,
  `d11`, `identity-report`, `p2-summary`.
- **Acceptance and tests:**
  1. **The keys, ceilings and cap.**
     - The keys equal §7 (0.000631, 0.001434); the ceilings are P2D $0.50 and P2E $4.71; `P2_LEDGER_CAP_USD` is 8.00;
       a test asserts that the ceilings sum to at most the cap.
     - `run_cap` has the 1.5× factor and the 5-question floor ($0.2224 and $0.5055 at n = 235).
     - The cut to the ceiling left and the ledger left works; a resume adds what the run already spent.
     - The ledger counts `p2/**/calls.jsonl` and `d4_llm_calls.jsonl`, skips a byte copy under `reports/`, and ignores
       P1's `p1c/` files and anything under `p2l/`.
     - The ledger and freeze functions take root, cap and freeze id as arguments: a test calls them with a second
       root and cap and gets independent results.
  2. **The ceiling raise.** `raise-ceiling` accepts P2E → $7.50 (sum $8.00), refuses P2E → $7.51, refuses a value
     below the frozen default, writes the NOTE, and `effective_ceilings` reads the result.
  3. **The guard.** The E2E projection guard passes under the ceiling left and stops over it, on fake call files.
  4. **The freeze**, on stub git facts:
     - readiness refuses a `<<FILL`, a missing scope sentence, an uncommitted PREREG_P2, a change outside `docs/` and
       `prereg/`, a missing `END.done` and a stale `SMOKE_P2_PASSED`;
     - `freeze` and `d11` write once and refuse to overwrite.
  5. **The identity report.**
     - On EXP-0008's own files, with the plain prefix set to `S7`, it reproduces EXP-0008's `reports/e2e/report.json`
       claim rows exactly.
     - With `S9` it reads P1c's paths.
  6. **The summary.** On EXP-0008's E2E report and score files, standing in for P2's, it renders every table without
     error; every number in `summary.md` is present in `summary.json`; the deferred-ladder line is present.

### T18c — the shell launcher and the smoke
- **Files:**
  - the scripts: `run_p2.sh`, `launch_p2.sh`, `lib_p2.sh`, `lib_p2_runs.sh`, `stages_p2/{p2f,p2b,p2d,p2e,p2end}.sh`;
  - the documents: `prereg/PREREG_P2.template.md` (with the scope sentence of §2.3), `README_P2.md`;
  - the input: `inputs_p2/taus.json` (the copy).
- **The smoke.** `run_p2.sh --smoke` makes a temporary `E10_ROOT`, runs `run_all.sh --smoke` into it (P1 smoke), then
  P2F → P2END:
  - the smoke plan's 1,000-sheet stand-ins as the V corpora;
  - the fake transport (`smoke_harness a2`);
  - no Neo4j, and no D4, so the arms are d0 and d2, as EXP-0008 `m8_identity.sh` line 67.

  It ends with `SMOKE_P2_PASSED` holding HEAD.
- **Acceptance and tests:**
  1. The smoke passes with zero paid calls.
  2. **The forced stops.** `--force i0|headline|rehome|parse|cap|e2e-guard|dirty-tree|wrong-head` each stops as §6
     says. Each resumes with `--from <stage>`, and the resume redoes only what is left (the `once` markers and
     `.complete` files are honoured).
  3. A rerun of `--from P2F` refuses to overwrite `E11.*`.
  4. `sha256sum -c E10.sha256` passes and `git diff --name-only` over the P1 launcher files, `stages/` and `README.md`
     is empty.
  5. `launch_p2.sh` refuses a non-`neo4j` `NEO4J_DATABASE` and appends to `run_p2.log`.
  6. `README_P2.md` gives the detached start command, the resume command, the ceiling-raise command, and how to
     restore the demo plant by hand (`sh data/runs/exp0009/demo_load.sh`).

**After T18c (main session).**
1. Run `$L2 p2-plan` (free).
2. Fill `PREREG_P2.md` from the template: the scope sentence, R5–R8, the plan table, the ceilings, the cap, the gates
   and the code commit.
3. On the user's order, commit PREREG_P2, `plan_p2.json` and `inputs_p2/`.
4. Run `run_p2.sh --smoke` at HEAD, then start `launch_p2.sh` detached.

## 11. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| exp0004 machinery (tag variants, blocking, rehome) has never met a v2.2 plant | T18a fails | T18a's tests 2–4 meet it first; a failure in frozen code returns to the architect |
| Document-wide spare numbering (design line 2309) breaks blocking | I0 < 0.99, P2B stops | a gate stop `[needs the user]`; it would itself be a finding |
| v2.2 changes the identity cache-hit share | P2E costs more than $3.14 (worst $7.28) | the guard after plant 1; the $2.79 reserve; worst case $7.78 fits $8.00 |
| v2.2 V corpora have many more D4 candidates than v2.1's 2,453 | D4's caps sum above the $0.50 ceiling | the cap is cut to the ceiling left, so the stop is a money stop the main session resolves inside $8.00 |
| EXP-0008 M8b's cap loop | runs stop repeatedly | caps from question counts, so a run's own cap never binds below its full-miss cost |
| Other code work (e.g. EXP-0010, ADR-0070) edits `src/` on the same checkout during the run | `require_frozen_p2` stops at the next stage start (`git status` over `src`) | do that work in a separate `git worktree` on a branch, or after P2END (§13) |
| Memory pressure kills background waiters | the main session loses its watcher | the launcher is detached and resumable (`once`, `.complete`, `.replayed`); 1,000-sheet steps run under `probed` at 10 GiB |
| Disk: 36 GB free of 655 GB, 95 % used (`df`, 2026-11-28) | a write fails | the readiness gate requires at least 2 GB |
| Battery: Cypher is about 3× slower (EXP-0008 threats) | Cypher replays stop early | the prefix is allowed (ADR-0062); run on mains |
| P1's `run_all.sh` resumed by mistake | `require_frozen` stops on the P2 src | `README_P2.md` says P1 is closed; P1 stages are done |

## 12. Deferred, later: the ladder (stage P2L) — NOT in this round

> **Superseded for planning (architect, 2026-11-30).** The ladder is now specified in `exp0009-p2l-ladder.md`, under
> ADR-0072. R1–R4 were taken unchanged, and their measurements were repeated with the same numbers. Two points of this
> section do not hold and are corrected there:
> - P2L cannot source `lib_p2_runs.sh` unchanged (§12.1): its paid run carries P2's ceiling and $8.00 ledger, and it
>   has no ContextRAG arm and no 300 s deadline. P2L copies four functions into `lib_p2l_runs.sh` (ADR-0072 decision 7).
> - The P2L cap is $4.03, what the registered runs ledger leaves, not a 1.5× ceiling of $4.11 (ADR-0072 decision 2).
>
> The text below is kept as the record of what was deferred.

Nothing in this section is specified for coding now. It records (a) how the ladder is added later without touching
the identity freeze, and (b) the ladder analysis as **deferred proposals, not accepted**.

### 12.1 How P2L is added later (the separation rules this round guarantees)

- **Its own files, all new:** `run_p2l.sh`, `launch_p2l.sh` (appending to `run_p2l.log`), `lib_p2l.sh`,
  `stages_p2l/`, its own Python modules, `prereg/PREREG_P2L.md` (an addendum citing PREREG A line 31 and PREREG_P2),
  `prereg/plan_p2l.json`, `prereg/E12.commit`, `E12.sha256`, `P2L.sha256`, `D12.sha256`, `inputs_p2l/`.
- **Its own roots:** `$ROOT/p2l/` and `reports/p2l/`. The P2 ledger counts `$ROOT/p2/` only, so the identity spend
  record never moves.
- **What it reuses unchanged:** `lib.sh`, `lib_plants.sh`, `lib_p2.sh`, `lib_p2_runs.sh` (sourced, not edited), and
  `p2_ledger` / `p2_freeze` through their root, cap and freeze-id arguments (T18b test 1).
- **What stays verifying:** `E10.sha256` and `E11.sha256`, at P2L's readiness. New files cannot break them.
- **One launcher at a time:** P2L's readiness requires `state/P2END.done`, so the two never share `state/STOPPED` or
  Neo4j. P2L ends on the demo database, as P2 does.
- **Its own money:** its own ledger cap, set by the user when P2L is planned (basis below).
- **R1–R4** are decided then, in PREREG_P2L and a new ADR.

### 12.2 The deferred ladder proposals (architect, 2026-11-28; NOT accepted)

| # | What is ambiguous | Proposal | Why |
|---|---|---|---|
| R1 | **No one-sheet plant exists on v2.2.** EXP-0008's rule takes "the first candidate whose one-unit plant is drawn on one sheet" (`exp0008/plan.py` `single_sheet_seed`). Measured on 2026-11-28 (free, `plan_plant` only, no plant written): every one of the 30 candidates plans to **2 or 3 sheets**. v2.2 adds a utility network sheet to every plant. | `H1g22` is the first candidate, in order, whose one-unit v2.2 plan has **exactly one process sheet** (`process_sheet_count == 1`). Its total is that sheet plus its network sheet. X2 is judged at this rung. | It is the smallest plant v2.2 draws, and it keeps one process drawing, the closest v2.2 analogue of a single-page P&ID. The generator stays unchanged. The thesis must say "2 sheets, one of them the utility network sheet". Alternatives: drop X2, or switch off network sheets for that one plant (no longer the v2.2 population). |
| R2 | **The size rule of H3/H10/H30.** v2.2's size search takes the *nearest* total (`size_search_networked.py`), built for the 90–110 and 900–1,100 bands. For target 3 at seed 5708 it returns 1 unit = **2 sheets** (measured), which would equal H1's size. | The ladder keeps EXP-0008's rule, "the fewest units whose total reaches the target" (`--target-sheets`). Measured at seed 5708: 3 → 2 units, 4 sheets; 10 → 6 units, 10 sheets; 30 → 13 units, 30 sheets. | The ladder has no band. "At least" is the registered EXP-0008 behaviour (H10g21 = 11 sheets, H30g21 = 32), and it keeps the four rungs distinct: 2 / 4 / 10 / 30 sheets. |
| R3 | **The ladder's tagging.** S9's allocation covers sealed plants only. | Every document of every ladder plant is **untagged**, forced with `handbook.document_untagged`. | Untagged is the sealed population's modal member (4 of 5 sealed 100-sheet plants; 80 % of 1,000-sheet documents). One tagging across the rungs keeps the slope a function of size only. *Disclosure:* while checking R1 the architect saw that seed 5993 draws untagged and seed 5708 tagged; the rule rests on the population argument, not on those flags. |
| R4 | **The ladder's question scope.** | Scope R: EXP-0008's ladder recipe with the five pre-registered unavailable families removed. No X family. | A2 cannot name an untagged valve (ADR-0069), so X would measure the format, not the strategy. |

**The plants (measured on 2026-11-28 with `plan_plant`; recomputed in code at P2L):**

| Id | Seed | Rule | n_units, sheets | Tagging |
|---|---|---|---|---|
| `H1g22` | first candidate with one process sheet (R1) | — | 5993: 1 unit, 2 sheets (1 process + 1 network) | untagged (R3) |
| `H3g22` | 5708 | fewest units with total ≥ 3 (R2) | 2 units, 4 sheets | untagged |
| `H10g22` | 5708 | total ≥ 10 | 6 units, 10 sheets | untagged |
| `H30g22` | 5708 | total ≥ 30 | 13 units, 30 sheets | untagged |

**Arms and questions.** `L9-CYP-<id>`, `L9-AG-<id>` on all four rungs; `L9-CTXH-<id>` (ContextRAG high, pin
`pin_agent_luna_final_high.json`, deadline 300 s) on H1/H3/H10 only (EXP-0008 PREREG A line 39). Questions: EXP-0008
`m4_test_plants.sh` lines 20–33 (the frozen `sealed_set` and `per_family`), then a drop filter of the five
unavailable families; estimated ≈ 58 / 66 / 74 / 76 per rung (EXP-0008's 72 / 82 / 90 / 92 less the dropped
families present). The report is the frozen `exp0001 report` over `L9` runs. Gates then: G0c, G0g, the line view,
G0k-ladder, `fits_window` on H1–H10 (`WINDOW_TOKENS` 922,000), a non-empty common-family set.

**Money basis for P2L (to be re-measured at P2L's build).**
- EXP-0008 ladder `E8-*` total $3.0193. $/q: CYP 0.000517 / 0.000561 / 0.000599 / 0.000651 (H1 / H3 / H10 / H30); AG
  0.000461 / 0.000627 / 0.001045 / 0.001495; CTXH 0.002235 / 0.006098 / 0.020501 (H1 / H3 / H10).
- Prompt chars: H1g21 38,356; H3g21 110,515; H10g21 393,086; template 2,087. v2.2 density 38,325 chars per sheet
  (D100g22) against 38,874 (D100g21).
- Estimate on these: CYP + AG $0.42, CTXH $2.32 (v2.2 chars ≈ 78,737 / 155,387 / 385,337), total $2.74; a 1.5×
  ceiling would be $4.11. Design §12.3 gave $3.02 (cap $4.53).

**Machine time basis for P2L.** EXP-0008 M5 1 h 02 min, runs and replays (log 05:47:13 → 06:49:23), plus small
builds: ≈ 2.5–3.5 h with its own readiness, freeze and demo restore.

## 13. Decisions taken and open questions

**Taken (user, 2026-11-28):** identity arm only now; ladder deferred and separately runnable later; R5–R8 accepted;
P2 hard cap $8.00; only the needed modules; detached, resumable launcher ending on H1000g21p1.

**The architect's recommendations inside that** (ADR-0071 decisions 2, 3, 4b–4c and 9): the P2L separation rules of
§12.1; the separate entry script and E11/D11 freeze; the ceilings $0.50 / $4.71 and the bounded `state/` raise file;
no dry runs, every run replayed, the cache seeded from P1c, no identity rescore at P2END.

**Open questions for the user.**
1. **Parallel code work during the ≈ 37–54 h run.** Any uncommitted or committed change under `src/` in this checkout
   (e.g. EXP-0010 coding) stops P2 at its next stage start. Recommendation: do such work in a separate `git worktree`
   on a branch, or after P2END.
2. **Shared balance.** P2 can draw up to $8.00 of the $14.02 balance. Any other paid work started during P2 (EXP-0010)
   must fit in the other $6.02, or the balance check will stop P2 as a money stop.
3. **Commit orders:** this note and ADR-0071 now; each coder task after review; PREREG_P2 before the start.

## 14. Source log (architect, 2026-11-28, all free, read-only, no plant written to `data/runs`)

- **Spend.** `exp0008.ledger.paid_usd_of_calls` over `exp0009/p1c/runs/S9-*` (A2), `exp0008/ladder/runs/E8-*`,
  `exp0008/m8b/e2e/*/live/runs/E2E-*` and `exp0008/p3/*/decisions/d4_llm_calls.jsonl`. P1c was split into R and X by
  family.
- **Plans.** `plan_plant(HeadlinePresetV22().generator_config(1, s))` for the 30 candidates. `smallest_n_units_v2` and
  `plan_plant` at seed 5708 for 1, 2, 3, 6 and 13 units.
- **Prompt sizes.** `python -m plantgraph.qa.exp0001 prompt-size` on `D100g22` and `D100g21`, the dev plants.
- **Counts.** The headline count on `questions/H1000g22p1…p5` with `counted_ids ∩ split_ids(HEADLINE_SPLITS)`.
- **Timings.** Stage times from `exp0008/run_all.log` and `exp0009/run_all.log`; the v2.2 generation overhead from
  design §19.10.
- **Integrity.** `sha256sum -c prereg/E10.sha256` passes. `git diff --name-only 91c1139 HEAD -- src` is empty.
- **Revision (identity-only).** The cap arithmetic of §7 recomputed from the figures above: 1,175 × 0.000631 = 0.741;
  1,175 × 0.001434 = 1.685; P2E estimate 3.135; worst case 7.28; 235 × key × 1.5 = 0.2224 / 0.5055. P1's step ceilings
  are code constants (`qa/exp0009/caps.py` line 29), hence the `state/` raise file. `E10.sha256` (650 lines) does not
  hash `README.md`, but the P2 guide is a new `README_P2.md` all the same (new files only). The seeds and n_units of
  §10 T18a are PREREG A lines 50–54 and 67–71.
