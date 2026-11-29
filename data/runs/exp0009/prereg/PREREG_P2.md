# EXP-0009 pre-registration, stage P2

Filled by the main session on 2026-11-29 from `PREREG_P2.template.md`, before any P2 plant exists and before any
P2 paid call. Committed with `prereg/plan_p2.json` (inputs_p2/ is in the code commit) under the user's commit order
of 2026-11-28. Design: `docs/private/40-design/exp0009-p2-launcher.md`. ADR-0071 (accepted, user, 2026-11-28).

## Scope

Of the P2 registered in PREREG A line 31 (X1/X2 on the ladder and E1-E4 on the identity arm), only the identity arm (E1-E4) runs in this stage. The ladder (X1/X2) is deferred to a later stage P2L with its own pre-registration addendum, its own freeze E12 and its own hash D12. No X1/X2 verdict is reported from this stage.

## Frozen code

The system is V2T-A2 with the policy `cascade_v4_iso`, the frozen E9 system, unchanged (gate G0f prints `[]`).
F1 is not run.

P2 code commit: `cd5e19faef42c897d945747b30511cfdc64e5ab6`

Amendment (2026-11-29, before the E11 freeze and before any P2 plant or paid call): the code commit was re-pointed from
`2f8c707` to the commit above. P2F's test step failed because a smoke-test fixture copied the real `prereg/` folder,
which now holds `plan_p2.json`; the fix changes only `tests/qa/exp0009/test_p2_smoke.py`. No file under `src/`, no
script and no input changed, so the smoke at `2f8c707` still stands (`SMOKE_P2_PASSED`).

Between that commit and the E11 freeze only `docs/` and `data/runs/exp0009/prereg/` may change. E11 hashes `src`
(without `src/plantgraph/demo`), every P1 and P2 script, `stages/`, `stages_p2/`, `inputs/`, `inputs_p2/`,
`pyproject.toml` and `uv.lock`.

## Claims (EXP-0008 PREREG A line 30, carried by PREREG A line 31; the rules are quoted verbatim)

| Claim | Pass rule | Judged by |
|---|---|---|
| E1 (primary) | acc(V, D0) − acc(plain), CI upper bound < 0 | `exp0004/e2e_report_tables.py` |
| E2 | acc(V, D2) − acc(V, D0), CI lower bound > 0 | same |
| E3 | acc(V, D4) − acc(V, D0), CI lower bound > 0 | same |
| E4 (D2 and D4 each) | acc(V, Dx) − acc(plain), CI lower bound > −0.03 | same, margin -0.03 |

"plain" is V2T-A2 on the same five 1,000-sheet plants without variants: P1c's `S9-CYP/AG-H1000g22p1...p5`.
Bootstrap: 5,000 resamples, seed 1 (PREREG A line 144). X1 and X2 are not run here.

## Resolutions of the identity arm

Accepted by the user on 2026-11-28 (ADR-0071). Copied verbatim from design §2.3.

| # | What is ambiguous | Resolution | Why |
|---|---|---|---|
| R5 | **The identity arm's question scope.** The A2 sealed file has 275 questions, 40 of them X. | Ask the 235 scope-R questions of each plant, which is the A2 file minus X, byte for byte. Score the 180-question headline scope (`--headline-n 180`). Measured on 2026-11-28: 180 on every one of the five plants. | 180 per plant is exactly EXP-0009's scope R (the note says 900 per scale, line 25), so "plain" is the Q4 population. Asking the full R file and scoring the headline is EXP-0008's practice (280 asked, 220 scored). |
| R6 | **The identity thresholds τ1, τ2.** EXP-0008 tuned them on its own v2.1 dev corpus (M2) and registered them (`PREREG_B.md` line 11: τ1 = 1.0, τ2 = 0.857…). | Reuse EXP-0008's `taus.json` unchanged. It is copied to `inputs_p2/taus.json` and its sha256 is checked against the source. | The resolver stays fixed like the rest of V2T-A2, so v2.1 → v2.2 differences in E1–E4 are data effects. Retuning would add an unregistered tuning step (ADR-0071 decision 6). |
| R7 | **"The D4 decisions."** EXP-0008 ran P3 on eight corpora: the I1–I4 set of two 100-sheet and two 1,000-sheet corpora, plus four more (`plan.py p3`). EXP-0009 registers only E1–E4. | Run d0, d1, d2 and d4 on the **five** 1,000-sheet V corpora only. D4 supplies the d4 arm's links. The decider scores are descriptive. I0 stays a gate. | It does what the registered claims need. The EXP-0008 per-corpus D4 spend says the cost falls from $0.33 to about $0.28 (§7). |
| R8 | **PREREG A line 31 has "—" in the pass column.** | The EXP-0008 rules of §2.1 apply verbatim and are judged. They are confirmatory for V2T-A2 in the sense EXP-0008 gave them, with R5–R7 stated beside every verdict. | "As registered" names the rules. The dash only says that EXP-0009 PREREG A wrote no new rule. |

## Plants

| V corpus | sealed plant | seed | n_units |
|---|---|---|---|
| H1000g22p1V | H1000g22p1 | 5791 | 468 |
| H1000g22p2V | H1000g22p2 | 5827 | 558 |
| H1000g22p3V | H1000g22p3 | 5738 | 533 |
| H1000g22p4V | H1000g22p4 | 5568 | 531 |
| H1000g22p5V | H1000g22p5 | 5945 | 506 |

`headline_n` 180 (written by `launcher_p2 p2-plan`, `prereg/plan_p2.json`, 2026-11-29).

- `prereg/seeds.json` sha256 `2ba2f2b81af11444df7237e41418c6e0faa3f4c145382f3f4a2dec894864091b`
- `prereg/plan.json` sha256 `b65198f5fffc26ff3b5ec9207ebc5e47b6bfa559d5cdeb2b7a4395a2f8048c9a`
- `inputs_p2/taus.json` sha256 `5c3bea19dd2be39ef484dfb8bdf20d3dc4270ef9332df5e756eed7868fa35903` (equals EXP-0008's `tune/dev/D100g21d100Vf/taus.json`)

The variants are the families `format` and `naming` at the preset duplication rate 0.25, with the sealed plant's seed.
The resolver thresholds are EXP-0008's `taus.json`, copied unchanged to `inputs_p2/taus.json`.

## Arms and questions

Resolver arms d0, d2, d4 on each V corpus; 235 scope-R questions asked per plant, 180 scored (R5). Concurrency 4,
120 s per question, each run replayed cache-only. 30 paid runs: 5 plants x 3 arms x 2 tiers.

## Money

- Estimate $3.42 (P2D $0.28 + P2E $3.14). Step ceilings P2D $0.50, P2E $4.71. **P2 ledger hard cap $8.00.**
- A run's cap is questions x the scope-R cost per question (CYP $0.000631, AG $0.001434) x 1.5, never below 5
  questions' cost, cut to the step ceiling and the ledger left. No dry runs. D4's cap is 1.5 x candidates x $0.000171.
- A ceiling may be raised through `state/p2_ceilings.json` (never below its default, never above the cap in sum);
  every raise is a NOTE in `run_p2.log` and is printed in the summary. Going above $8.00 is a code change and needs a
  new pre-registration.
- OpenRouter balance read on 2026-11-29 before the start: $14.02 (`launcher balance --needed 8.00`); P2F reads it again
  and records it as a NOTE in `run_p2.log`.

## Gates

I0 (blocking completeness at least 0.99 on every V corpus); the A2 question file matches its D10 line, 235 scope-R
questions, headline count 180 on every plant; D4 parse-failure rate at most 0.02; the rehome proof's three booleans
true; the E2E projection guard after plant 1; `E10.sha256`, `E11.sha256`, `P2.sha256`, `D11.sha256` and git at the start
of every stage after P2F. Gate stops go to the user; money stops within $8.00 are resolved by the main session.

## Descriptive outputs (no verdict)

The decider scores (precision, recall, F1 for d0, d1, d2, d4 per V corpus), I0, D4's spend and parse failures; the
v2.2-against-v2.1 identity comparison, unpaired; spend per step and machine time per stage.
