---
adr: 0071
title: Run EXP-0009 P2 as the identity arm only, under its own launcher, freeze E11/D11 and an $8.00 ledger, and keep the ladder as a separate later stage P2L
status: accepted (user, 2026-11-28), all decisions — the user accepted the ADR as a whole ("vedd úgy hogy elfogadtam az adrt", "mindennel egyetértek")
date: 2026-11-28
supersedes: none. Extends ADR-0065 (EXP-0008 launcher pattern) and ADR-0068 (EXP-0009 P1 launcher choices) to P2. Leaves ADR-0069 and ADR-0070 unchanged.
design: 40-design/exp0009-p2-launcher.md
---

# ADR-0071 — How EXP-0009 stage P2 is scoped, launched, frozen and paid for

## Context

- **What is registered.** PREREG A line 31: "In P2: X1/X2 (ladder) and E1–E4 (identity), on V2T-A2, as registered".
  The pass rules are EXP-0008's (PREREG A lines 29–30 there).
- **What P1 left.** P1 is closed (`state/END.done`). Its launcher files are hashed in `E10.sha256` and may not change.
  The ceilings are code constants (`qa/exp0009/caps.py` line 29).
- **What the user decided (2026-11-28).**
  - Run the identity arm (E1–E4) now. Defer the ladder (X1/X2), but keep it separately runnable later.
  - Accept R5–R8; defer R1–R4 with the ladder.
  - A P2 hard cap of $8.00. Money stops within $8 are resolved by the main session; above $8 needs the user.
  - Only the modules, tests and launcher the identity arm needs.
- **The measured basis** is in design §7 and §8: P2D estimate $0.28, P2E $3.14, worst-case P2E $7.28; ≈ 37–54 h.

## Options considered

**1. What P2 runs now**
- **A. Both halves, as registered.** Ladder and identity in one launcher. Estimate $6.16 (design, first draft); one
  freeze; X1/X2 known after ≈ 3 h. It needs the ladder build, ladder gates, ContextRAG keys and the ladder report now,
  and it brings the R1 question (no one-sheet v2.2 plant) to a decision today.
- **B. Identity only now, ladder later as its own stage.** Estimate $3.42; fewer modules; R1–R4 wait. X1/X2 on v2.2
  stay unmeasured until P2L; EXP-0008's v2.1 ladder stands meanwhile.
- **C. Ladder only now.** The cheapest ($2.74) and the earliest partial result on the central claim. It leaves entity
  resolution at plant scale, the other novelty claim, unmeasured on v2.2.

**2. How the ladder stays runnable later**
- **A. Add a P2L stage to `run_p2.sh` later.** It edits a file E11 hashes, so the identity freeze would no longer
  verify.
- **B. Write the ladder stages now and skip them.** The freeze stays whole, but code is written and frozen that this
  round does not run and nobody tests on real plants. It contradicts "only the necessary modules".
- **C. A separate later stage with its own files, roots and freeze.** `run_p2l.sh`, `p2l/`, `reports/p2l/`,
  `PREREG_P2L.md`, `E12`, `D12`, its own ledger; it sources the P2 libraries unchanged and calls the P2 ledger and
  freeze functions with its own arguments. This round only has to make those functions take root, cap and freeze id
  as arguments.

**3. The launcher and its freeze**
- **A. Extend P1's `run_all.sh`.** It is hashed in E10, so this breaks P1's freeze.
- **B. A separate `run_p2.sh` with E10 as the only freeze.** P2's new code would run unhashed.
- **C. A separate `run_p2.sh` with its own freeze E11 (code) and D11 (built inputs).** Both are written before any paid
  call; `E10.sha256` keeps verifying. The pattern is P1's (ADR-0068) and EXP-0008's (ADR-0065).

**4. Money**
- **4a. The ledger cap.** **A.** $12.00 (first draft, both halves). **B.** $8.00 (user).
- **4b. The step ceilings.** **A.** 1.5× the estimate: P2D $0.50 (design line 776), P2E $4.71; Σ $5.21, reserve
  $2.79. **B.** P2E sized to its worst case, $7.28; reserve $0.22. B never stops for money, but it gives up the guard
  after plant 1 as an early warning that v2.2 changes the cache-hit share.
- **4c. How a ceiling is raised.** **A.** Edit the constant and re-freeze: breaks E11 mid-run. **B.** No step
  ceilings, only the $8.00 ledger: one fewer moving part, but no early stop. **C.** A raise file
  `state/p2_ceilings.json` outside the frozen paths, written by `raise-ceiling`; code refuses any set whose sum
  exceeds the frozen $8.00 cap, and any value below a frozen default.

**5. R5, the identity question scope**
- **A.** Ask the 235 scope-R questions (A2 file minus X, byte for byte); score the 180 headline.
- **B.** Ask only the 180 headline questions: about 23 % cheaper (180 of 235), but not EXP-0008's ask-all, score-headline
  practice.
- **C.** Ask all 275 including X: A2 cannot name an untagged valve (ADR-0069), so X answers are wrong by construction.

**6. R6, the identity thresholds**
- **A.** Reuse EXP-0008's `taus.json` (τ1 = 1.0, τ2 = 0.857…), sha-checked.
- **B.** Retune on a v2.2 dev corpus: an unregistered tuning step, and E1–E4 would mix a resolver change with the
  data change.

**7. R7, where D4 runs**
- **A.** The five 1,000-sheet V corpora only (≈ $0.28).
- **B.** EXP-0008's eight corpora (≈ $0.33), re-judging I1–I4, which EXP-0009 does not register.

**8. R8, the pass rules**
- **A.** EXP-0008's rules verbatim, judged, confirmatory in EXP-0008's sense, with R5–R7 beside every verdict.
- **B.** Descriptive only, because PREREG A line 31 has "—" in the pass column.

**9. Run practice** (carried from ADR-0068)
- **A.** No dry runs (caps from question counts); every paid run replayed; each arm's cache seeded from
  `p1c/cache.sqlite`; plain = P1c's `S9-*` runs read in place; no re-score of the 30 identity runs at P2END.
- **B.** EXP-0008's dry runs and an END re-score: about 12 min per dry run at 1,000 sheets and 30 × 5–13 min of
  rebuilds, for no claim.

## Decision

1B (user), 2C, 3C, 4a-B (user), 4b-A, 4c-C, 5A (user), 6A (user), 7A (user), 8A (user), 9A.

## Rationale

- **1B is the user's scope decision.** It keeps entity resolution at plant scale, one of the two places the novelty
  budget is spent, on the critical path, and it costs under half the full stage.
- **2C keeps the identity result immutable.** Whatever P2L later finds, the E1–E4 numbers rest on files no later
  change can touch, and nothing has to be re-run. It is the same "new files only" rule that kept E10 whole through
  P2.
- **3C is the boring option.** It is the P1 pattern, already proven over P1's stages.
- **4a-B is the user's cap.** 4b-A keeps the early warning; 4c-C lets the main session resolve every money stop inside
  $8.00 without editing frozen code, which is exactly the user's split (within $8 the main session, above $8 the
  user). The worst case, P2E without any cache hit ($7.28) plus P2D at its ceiling ($0.50), is $7.78 and fits.
- **5A–8A are accepted by the user.** Each keeps V2T-A2 and the resolver fixed, so the v2.1 → v2.2 difference in E1–E4
  is a data effect, which is what the scale claim needs.
- **9A** repeats ADR-0068 decisions 1 and 4: accuracy and reproducibility over machine time (consultant,
  2026-10-27).

## Consequences

- **Makes easy:**
  - a smaller code round (T18a–T18c, no ladder build, ContextRAG keys, prompt sizes or ladder report);
  - a P2L that can be added at any later point with no edit to E10- or E11-hashed files;
  - money stops resolved inside $8.00 by the main session, recorded in the summary.
- **Makes hard:**
  - X1/X2, the most direct test of the central claim, have no v2.2 number until P2L runs;
  - P2L will need its own readiness, freeze, smoke and money decision;
  - no code under `src/` may change in this checkout during the ≈ 37–54 h run, or the next stage start stops.
- **Revisit if:**
  - frozen exp0004 code fails on a v2.2 V corpus (back to the architect);
  - I0 < 0.99 on v2.2 (a gate stop, and itself a finding);
  - the guard after plant 1 projects more than the $8.00 cap allows (back to the user).
