---
adr: 0073
title: Add the full-graph arm (ContextRAG high) on the 30-sheet ladder rung H30g22 as an exploratory supplement P2LH, compare it with the agent tier on all four rungs, and pay for it from its own ledger outside PREREG A's program cap
status: accepted (user, 2026-12-03: "mehet" for the paid run, which approves the deviation from the PREREG A program cap)
date: 2026-12-03
supersedes: none. Deviates from PREREG_P2L / ADR-0072 rule R9 ("ContextRAG is not run on H30g22") by adding a run after P2L closed; changes no P1, P2 or P2L file.
design: 40-design/exp0009-p2lh-full-graph-h30.md
---

# ADR-0073 — The full graph on the 30-sheet rung (stage P2LH)

## Context

- **What P2L registered and ran** (ADR-0072, PREREG_P2L, results `37636d2`): the cascade tiers on H1g22, H3g22,
  H10g22, H30g22 and ContextRAG high (the whole serialized plant in one prompt) on the first three only. Rule R9 left
  H30g22 out because its prompt passes the model's price step (272,000 tokens), so the registered cost keys would be
  too low there.
- **Why it is needed now.** The thesis compares the full graph with the system at every rung of the ladder, and the
  strongest single arm at plant scale is the agent tier (`always_g_v2t`), not the cascade: on the common families the
  agent scores 0.929 / 0.966 / 1.000 / 1.000 against the cascade's 0.911 / 0.949 / 0.922 / 0.969 (P2L report). Without
  H30 the full-graph line stops at 10 sheets and the trend rests on three points.
- **The prompt** (`p2l/ladder/prompt_size.json`, written by P2LB and hashed in D12): H30g22 is 897,231 characters,
  about 353,450 tokens by the EXP-0001 fit (354,900 by H10g22's measured 2.528 characters per token). It is below the
  71-sheet context wall W (X5) and below the 922,000-token window, but above the price step.
- **The price.** On the three run rungs every call was billed exactly $0.125 per million prompt tokens and $0.50 per
  million completion tokens (recomputed from the answers files to 1e-5). The OpenRouter listing read on 2026-12-03
  for `openai/gpt-6-luna` has the endpoint with those prices and an override for prompts of at least 272,000 tokens:
  $0.25 prompt, $0.75 completion (×2 and ×1.5). Prompt caching gave no discount on any measured call.
- **The money.** Runs ledger $24.8616 of $26.87 spent (left $2.0084); audit $3.5122 of $8.13; program $28.3737 of
  $35.00 (left $6.6263). OpenRouter balance $8.7332 (read 2026-12-03).

## Options considered

1. **Leave H30 without the full graph** and say so in the thesis. Free, honest, but the agent comparison stops at
   10 sheets and the trend has three points.
2. **Run H30 on the 64 common-family questions only.** About $5.78. Saves $1.08, but differs from how the other rungs
   were run (all their questions), so the "all" scope would have no full-graph cell at H30.
3. **Run H30 on all 76 questions, exactly as the other rungs were run.** About $6.86. Same question file, same arm,
   same 300 s deadline, same replay and record checks.

## Decision (proposed)

1. **Option 3.** One run `L9-CTXH-H30g22`, `always_ctx_high`, pin `pin_agent_luna_final_high.json`, question deadline
   300 s, concurrency 4, then its cache-only replay compared with the run (the P2L rules `p2l_paid_run` /
   `p2l_replay_run`, the records check, the F7 hash check and the ContextRAG health check).
2. **Exploratory, not confirmatory.** It is added after the P2L results were known, so X1 and X2 keep their
   registered verdicts on three rungs. The four-rung numbers are reported as a supplement, next to the registered ones.
3. **New files only.** P2LH lives in `data/runs/exp0009/p2lh/` (runs, replays, its own response cache) and reads the
   H30g22 corpus and question file from `p2l/ladder/` read-only. Before the paid call it verifies E10, E11, P2, E12,
   P2L and D12 and the git facts of `require_frozen_p2l` (P2L's frozen paths unchanged since E12). No prereg file,
   hash file, README or report of P1, P2 or P2L is written to.
4. **Cost key above the step:** 353,450 prompt tokens × $0.25/M + 2 × 1,280 completion tokens (H10g22's measured
   mean, doubled as in `exp0007/ctx_caps.py`) × $0.75/M = **$0.0903 per question**; 76 questions → **$6.86**.
   **Cap $8.25** (1.2 × the estimate, rounded up to $0.05; lower than P2L's 1.5 because the price is measured, not
   assumed). The OpenRouter balance must cover the cap before the call.
5. **Own ledger, outside PREREG A's program cap.** $8.25 is above the runs ledger left ($2.01) and the program left
   ($6.63). The user's "mehet" is the approval of this deviation; the program total is reported with and without P2LH.
6. **The extended report** (`reports/p2lh/`), on all four rungs: accuracy (acc@120 and uncut) and mean cost per
   question in thousandths of a dollar for the full graph, the agent tier, the cascade and the Cypher tier; the paired
   difference full graph − agent per rung with its 95 % CI; the slope of that difference over log10(sheets) with its
   95 % CI; the same for full graph − cascade, kept in a separate table. Bootstrap n_boot 10,000, seed 20261101,
   common families (the frozen `report_cells` / `ladder_stats` functions). It also lists every question whose
   latency passed 120 s (the scoring cutoff) or 300 s (the deadline), per arm and rung.

## Consequences

- The thesis can show the full graph and the agent side by side at 2, 4, 10 and 30 sheets.
- The registered X1/X2 verdicts do not change; a four-rung slope sits beside them, labelled exploratory.
- The program spend passes the PREREG A cap of $35.00 by up to about $1.62 (at the cap). That is recorded here and
  in the EXP-0009 note as a deviation approved by the user.
- If a ContextRAG answer at H30 takes more than 120 s it counts as wrong in acc@120 (as on every rung); the report
  shows the uncut accuracy next to it so the effect is visible.

## Outcome (2026-12-03)

- Ran 10:01Z–10:10Z. The first launch answered 41 of 76 questions, then 35 calls ended as `provider_error` (no
  message recorded, none billed); the stage stopped on the health check. The resume re-asked only those rows and all
  76 were answered. A second stop came from a bug in the new `lib_p2lh.sh`: on a resume it asked the balance to cover
  the whole $8.25 cap instead of the $4.62 still unspent; fixed (the balance check uses the P2LH ledger left).
- Replay `INF-L9-CTXH-H30g22`: identical. Records check, report self-check (X1 reproduced to 4 decimals): pass.
- Spend $6.7625 (estimate $6.8615, cap $8.25). Program total $35.1363 with P2LH, $28.3737 without (PREREG A cap $35.00).
- Results: `data/runs/exp0009/reports/p2lh/report.md`.
