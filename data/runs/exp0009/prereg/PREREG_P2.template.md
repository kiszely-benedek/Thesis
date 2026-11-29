# EXP-0009 pre-registration, stage P2 (TEMPLATE)

The main session fills every `<<FILL ...>>` marker, writes the result to `prereg/PREREG_P2.md` and commits it on the
user's order, together with `prereg/plan_p2.json` and `inputs_p2/`. P2F's readiness check refuses to go on while a
marker is left, while this file or the plan is not committed, or while the scope sentence below is missing.
Design: `docs/private/40-design/exp0009-p2-launcher.md`. ADR-0071.

## Scope

Of the P2 registered in PREREG A line 31 (X1/X2 on the ladder and E1-E4 on the identity arm), only the identity arm (E1-E4) runs in this stage. The ladder (X1/X2) is deferred to a later stage P2L with its own pre-registration addendum, its own freeze E12 and its own hash D12. No X1/X2 verdict is reported from this stage.

## Frozen code

The system is V2T-A2 with the policy `cascade_v4_iso`, the frozen E9 system, unchanged (gate G0f prints `[]`).
F1 is not run.

P2 code commit: <<FILL the 40-hex HEAD at the commit of this file>>

Between that commit and the E11 freeze only `docs/` and `data/runs/exp0009/prereg/` may change. E11 hashes `src`
(without `src/plantgraph/demo`), every P1 and P2 script, `stages/`, `stages_p2/`, `inputs/`, `inputs_p2/`,
`pyproject.toml` and `uv.lock`.

## Claims (EXP-0008 PREREG A lines 29-30, carried by PREREG A line 31; the rules are quoted)

| Claim | Pass rule | Judged by |
|---|---|---|
| E1 (primary) | <<FILL verbatim from EXP-0008 PREREG A: acc(V, D0) - acc(plain), CI upper bound < 0>> | `exp0004/e2e_report_tables.py` |
| E2 | <<FILL verbatim: acc(V, D2) - acc(V, D0), CI lower bound > 0>> | same |
| E3 | <<FILL verbatim: acc(V, D4) - acc(V, D0), CI lower bound > 0>> | same |
| E4 (D2 and D4 each) | <<FILL verbatim: acc(V, Dx) - acc(plain), CI lower bound > -0.03>> | same, margin -0.03 |

"plain" is V2T-A2 on the same five 1,000-sheet plants without variants: P1c's `S9-CYP/AG-H1000g22p1...p5`.
Bootstrap: 5,000 resamples, seed 1 (PREREG A line 144). X1 and X2 are not run here.

## Resolutions of the identity arm

<<FILL R5-R8 verbatim from design section 2.3 (the table of resolutions)>>

## Plants

<<FILL the table printed by `launcher_p2 p2-plan`: V corpus, sealed plant, seed, n_units; headline_n; the sha256 of
seeds.json, plan.json and inputs_p2/taus.json>>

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
- <<FILL the balance read at P2F>>

## Gates

I0 (blocking completeness at least 0.99 on every V corpus); the A2 question file matches its D10 line, 235 scope-R
questions, headline count 180 on every plant; D4 parse-failure rate at most 0.02; the rehome proof's three booleans
true; the E2E projection guard after plant 1; `E10.sha256`, `E11.sha256`, `P2.sha256`, `D11.sha256` and git at the start
of every stage after P2F. Gate stops go to the user; money stops within $8.00 are resolved by the main session.

## Descriptive outputs (no verdict)

The decider scores (precision, recall, F1 for d0, d1, d2, d4 per V corpus), I0, D4's spend and parse failures; the
v2.2-against-v2.1 identity comparison, unpaired; spend per step and machine time per stage.
