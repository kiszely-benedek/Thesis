---
adr: 0072
title: Run the EXP-0009 ladder (X1/X2, with X3-X5 descriptive) as stage P2L under a new pre-registration addendum, its own freeze E12/D12 and its own $4.03 ledger that fits the registered runs ledger
status: accepted (user, 2026-11-29: advance approval of the ladder ADR and paid run up to $4.11)
date: 2026-11-30
supersedes: none. Takes up the ladder that ADR-0071 decision 1B deferred, and corrects ADR-0071 decision 2C's assumption that P2L can source `lib_p2_runs.sh` unchanged (decision 7). Leaves ADR-0054, ADR-0060, ADR-0068, ADR-0069 and ADR-0071 unchanged.
design: 40-design/exp0009-p2l-ladder.md
---

# ADR-0072 — How EXP-0009's ladder (stage P2L) is registered, scoped, paid for and launched

The user's approval covers this ADR and a paid run up to $4.11. Every point below stays inside it. Points that would
go beyond it are listed under "Open, beyond the approval" and are **not** decided here.

## Context

- **What is registered.**
  - PREREG A line 31: "In P2: X1/X2 (ladder) and E1–E4 (identity), on V2T-A2, as registered".
  - The X1/X2 rules are EXP-0008's (ADR-0054): X1 "the slope's 95 % CI upper bound < 0 on the common-family scope";
    X2 "non-inferiority at H1 (CI lower bound of Δ ≥ −0.05)".
  - PREREG_P2 ran only the identity arm. It deferred the ladder to "a later stage P2L with its own pre-registration
    addendum, its own freeze E12 and its own hash D12".
- **What is known now.**
  - P2's identity results: E1–E3 pass, E4 fails for D2 and D4.
  - EXP-0008's v2.1 ladder: X1 FAIL (−0.048 [−0.190, +0.096]), X2 FAIL (−0.206 [−0.309, −0.118]).
  - No v2.2 ladder plant, question or run exists.
- **The money.**
  - The program cap is $35.00 hard (PREREG A line 107). Its runs ledger, $26.87, is a frozen code constant
    (`qa/exp0009/ledger.py`).
  - Runs have spent $22.8387, leaving $4.0313. The audit has spent $3.5122 of $8.13 and closed with P1.
  - The user approved up to $4.11.
- **The plan's figures**, recomputed on 2026-11-30 (design §8):
  - estimate $2.7391: cascade $0.4199, ContextRAG $2.3192;
  - 1.5× = $4.1086, which is also the sum of the eleven runs' own caps.
- **The v2.2 generator draws no one-sheet plant.** Every plant has a utility network sheet. Measured with
  `plan_plant`: candidates 5993 and 5006 plan to 1 process sheet + 1 network sheet.
- **Frozen files.** P1's and P2's launchers, `src` and `pyproject.toml`/`uv.lock` are hashed by E10 and E11. The
  project environment has no matplotlib.

## Options considered

**1. Registration form**
- **A. Amend `PREREG_P2.md`.** It is hashed in `P2.sha256`, so P2's freeze would stop verifying. It would also mix a
  closed stage's record with a new one written after its results.
- **B. Amend PREREG A.** It is hashed in `PREREG.sha256`. A parent registration amended after P1 and P2 results would
  blur what was fixed when.
- **C. A new addendum `PREREG_P2L.md`** with its own `P2L.sha256`. It cites PREREG A line 31 and PREREG_P2's "Scope".
  It fixes R1–R4 and R9–R13, the plants, the money and the gates, before any ladder plant exists. This is the form
  PREREG_P2 promised.
- **D. No registration**, with the ladder reported as exploratory. That throws away a claim that is already
  registered.

**2. Ledger and cap**
- **A. Its own ledger at the user's $4.11.** It may pass the registered $26.87 runs ledger by up to $0.0787, a PREREG A
  deviation the user would have to approve. That money only matters if every run hits its own cap.
- **B. Its own ledger at $4.03**, what the runs ledger leaves, rounded down to the cent. Every run cap is also cut to
  the root runs ledger left.
  - The headroom is 1.47× the estimate.
  - It stays under every registered cap and under the approval.
  - P2L's spend stays a separate record (§12.1 of the P2 design).
- **C. No own ledger.** Use P1's `ledger.run_cap_usd` (the root runs ledger) directly. This is equivalent in money,
  but P2L's spend has no line of its own, and the summary must subtract.
- **D. Raise the runs ledger** by moving the closed audit's unspent $4.6178 inside the $35 program cap. It is not
  needed at $2.74, and it is a user decision.

**3. Early stops**
- **A. P2's pattern:** step ceilings (P2LC 1.5 × $0.42, P2LX the rest), a `state/` raise file and a guard. With a
  $4.03 ledger and $4.11 of own caps there is no reserve for a raise, so this is machinery that cannot act.
- **B. No step ceilings.** The ledger, the per-run caps and the balance check stay, plus two early stops:
  1. a free re-estimate from the real question counts and prompt sizes, before any paid call (≤ $4.03, else the
     user);
  2. a projection guard before ContextRAG at 10 sheets, the run that is 64 % of the estimate.
- **C. Ledger only.** The cheapest code, but the first warning would come inside the dearest run.

**4. The ladder resolutions R1–R4** (P2 design §12.2, re-measured 2026-11-30)
- **R1, the smallest rung.**
  - **A.** The first candidate with exactly one process sheet: 5993, 2 sheets. This is the fallback ADR-0054 named:
    "fall back to the two-sheet seed … and state it".
  - **B.** Drop X2.
  - **C.** Switch off the network sheet for that plant. It would no longer be a v2.2 population plant.
  - **D.** Reuse v2.1's H1g21: another generator, unpaired with the rest of the ladder.
- **R2, the size rule.**
  - **A.** The fewest units whose total reaches the target (EXP-0008's rule). It gives 2 / 4 / 10 / 30 sheets.
  - **B.** v2.2's nearest-total search. For target 3 it gives 2 sheets, which collides with H1.
- **R3, tagging.**
  - **A.** All documents untagged, the sealed population's modal member.
  - **B.** The seed's own draw: 5993 untagged, 5708 tagged. The slope would then mix size with tagging.
  - **C.** All tagged. Closer to v2.1, but the minority of the v2.2 population.
- **R4, questions.**
  - **A.** Scope R: EXP-0008's ladder recipe minus the five pre-registered unavailable families.
  - **B.** Add the X families. A2 cannot name an untagged valve (ADR-0069), so X would measure the answer format.
  - **C.** The sealed recipe at 10 per family: about 2.5× the cost.

**5. New resolutions R9–R13**
- **R9, the ContextRAG rungs.**
  - **A.** H1–H10, as registered (EXP-0008 PREREG A §3), with the cascade alone at H30.
  - **B.** Add ContextRAG at H30. The prompt is about 453,800 tokens, above the 272,000-token price step, at ≥ $4.57
    for that run (derived). That is beyond the approval.
- **R10, the bootstrap.**
  - **A.** The ladder report's own 10,000 resamples, seed 20261101, with which EXP-0001 design §7 fixes ADR-0054's
    rules and EXP-0008 judged X1/X2.
  - **B.** PREREG A line 144's 5,000 resamples, seed 1. That line governs the cascade claims code, and applying it here
    would edit frozen report constants.
- **R11, X5's big corpora.**
  - **A.** The measured prompt sizes of `H100g22p1` and `H1000g22p1`, free.
  - **B.** None, as EXP-0008 did.
  - **C.** All ten sealed plants: more reads, the same statement.
- **R12, the audit.**
  - **A.** No audit of P2L rows. ADR-0069 limits EXP-0009's audit to A2 sealed scope R, and EXP-0008 judged 0
    ContextRAG rows.
  - **B.** Judge ContextRAG's wrong rows: about $1.1 (derived), a deviation.
- **R13, the ids.**
  - **A.** The registered nominal ids `H1g22…H30g22`, with realized sheets printed everywhere (EXP-0008's practice).
  - **B.** Rename to `H2g22`/`H4g22`, which breaks the ids P2's design reserved.

**6. Figure**
- **A. matplotlib in an external interpreter.** A standalone `p2l_figure.py` reads the frozen report's `figure.csv`
  and `figure_marks.csv`. A missing matplotlib gives a NOTE, not a stop. The system `python` has matplotlib 3.10.7.
- **B. Add matplotlib to `pyproject.toml`.** This changes `uv.lock`, which breaks E10 and E11.
- **C. A hand-written SVG renderer in `src/`.** No new dependency, but about 150 lines of drawing code for one figure.

**7. Launcher**
- **A. Source `lib_p2_runs.sh` unchanged**, as ADR-0071 2C assumed. That is not possible:
  - its paid-run function calls `$L2 run-cap`, which carries P2's ceiling and $8.00 ledger;
  - it has no ContextRAG arm;
  - it fixes 120 s for every arm, where ContextRAG needs 300 s.
- **B. Edit `lib_p2_runs.sh` to take those as parameters.** It is hashed by E11.
- **C. A new `lib_p2l_runs.sh`** with four copied functions, each comment naming its original. This is P2's own
  precedent towards `lib_runs.sh`.

**8. Smoke**
- **A. P2's way.** Run the whole P1 smoke first, about 35–70 min.
- **B. A self-contained P2L smoke** on stub prereg files and a tiny dev-seed plan, with the fake transport and no
  Neo4j, about 15–25 min (estimate). P2L reads nothing P1's smoke produces except the seeds and pins.

**9. Demo database**
- **A. Restore at the end only** (P2LEND), as P2 did.
- **B. Restore right after the last Cypher replay** (end of P2LC), because ContextRAG and the reports need no
  database. P2LEND restores again only if a marker says a rung was loaded since. A stop in P2LX then leaves the demo in
  place.

## Decision

1C, 2B, 3B, R1-A, R2-A, R3-A, R4-A, R9-A, R10-A, R11-A, R12-A, R13-A, 6A, 7C, 8B, 9B.

## Rationale

- **1C is what P2 registered.** It keeps every earlier freeze verifying, and it states plainly what was known when it
  was written: P2's identity results and EXP-0008's ladder. Nothing of v2.2's ladder was known.
- **2B is the boring option that needs no one's further permission.** It stays under the user's $4.11 and under every
  registered cap, at 1.47× the estimate. The $0.08 it gives up is reachable only in the case where every run hits its
  own cap.
- **3B puts the warnings where the money is.**
  - The re-estimate catches a wrong basis before a cent is spent.
  - The guard catches a dear ContextRAG before the run that is 64 % of the estimate.
  - Step ceilings without a reserve could not be raised, so they would only add stops.
- **R1–R4 keep the ladder the v2.2 population, and change size only.** That is what X1 needs to be a test of the scale
  claim. R1 uses the fallback ADR-0054 already named. R9 and R10 keep the registered design and the registered
  statistics. R11 makes the registered X5 wording concrete on the thesis's own plants, for free.
- **6A, 7C and 8B are "new files only".** That rule has kept E10 whole through P2. 9B protects the user's demo database
  at the moment it stops being needed.
- **Thesis claim.** X1/X2 are its most direct test. The novelty budget is spent here, and everywhere else the boring,
  already-proven pattern of P1 and P2 is reused.

## Consequences

- **Makes easy:**
  - four small coder tasks (T19a–T19d), mostly reuse of the EXP-0001 report, the EXP-0008 question recipe, P1's load,
    and P2's ledger and freeze helpers;
  - a partial result (the cascade from 2 to 30 sheets) about 1–1.5 h after the start, and X1–X5 with the figure after
    about 2–3 h;
  - every money stop within $4.03 resolved by the main session.
- **Makes hard or forecloses:**
  - ContextRAG at 30 sheets, an audit of ContextRAG rows, and any spend above $4.03. Each would be a user decision and
    a written deviation.
  - X1 is fitted on three points (2, 4, 10 sheets), a narrower log span than v2.1's.
  - "One sheet" becomes "one process sheet plus its network sheet", and the thesis must say so.
- **Revisit if:**
  - frozen code fails on a 2-sheet untagged v2.2 plant (back to the architect);
  - the common-family set is empty;
  - the re-estimate or the guard exceeds $4.03 (back to the user);
  - Luna's price or window changes before the run (re-estimate, then ask).

## Open, beyond the approval (not decided here)

1. **Any spend above $4.03.** It would pass the registered runs ledger, and the only room is the closed audit's unspent
   $4.6178 under the $35 program cap. The user decides, and only if a stop asks for it.
2. **ContextRAG at 30 sheets** (R9-B, ≥ $4.57 derived): not run unless the user approves new money.
3. **An audit of ContextRAG's wrong rows** (R12-B, about $1.1 derived, from the audit ledger): not run unless the user
   asks for a deviation.

## Amendment 2026-11-30 — the question tool's corpus-id check

Recorded under the same pre-approval (user, 2026-11-29); the user's 2026-11-30 "commitolj, mehet minden" covers
proceeding with P2L. No claim, rule, plant, recipe parameter or money figure changes.

**Why.** T19a found that the frozen CLI `python -m plantgraph.qa.questions.sealed_set` refuses the ladder ids.
- Its first step, `require_test_corpus`, only accepts ids matching `H\d+(g2(d\d+)?|g21(p\d+)?(d\d+)?)?`
  (`qa/questions/sealed_set.py` line 59). `H1g22`, `H3g22`, `H10g22` and `H30g22` do not match.
- With the pattern widened in a test, `sealed_set` and `per_family` produce valid questions on a v2.2 untagged rung.
  So only the id check is in the way.
- `per_family` has no id check.

**Options.**
- **A. A wrapper module `qa/exp0009/p2l_sealed_set.py`.** Its `main` is a copy of `sealed_set.main`, with the same
  arguments plus `--plan`. It calls the frozen `load_corpus_artifacts`, `build_pool`, `write_question_set`,
  `sample_sealed_set`, `build_availability` and `write_sealed_set` with the CLI's parameters. Only the id check
  differs: it replaces `require_test_corpus` with a check that the id is one of `plan_p2l.json`'s rungs. The new check
  is stricter than the old pattern, and it keeps that pattern's purpose: never draw held-out families on a dev corpus.
  The ladder rungs are drawn test seeds (5993, 5708), and the build already enforces that through
  `require_drawn_test_seed`.
- **B. A wrapper that patches `_TEST_CORPUS_ID` at run time.** This is the same code path, but it changes a frozen
  module's state in-process. A reader of the run cannot see from the call what was accepted.
- **C. Edit `sealed_set.py`.** This breaks E10 and E11.

**Decision.** A.

**Rationale.** New files only, as everywhere in P1, P2 and P2L. The questions come from the same frozen functions with
the same parameters. A byte-identity test (design §12, T19b) proves the wrapper adds nothing but the id check.

**Consequences.**
- P2LB step 2 calls `python -m plantgraph.qa.exp0009.p2l_sealed_set`, with the EXP-0008 arguments unchanged plus
  `--plan`.
- The wrapper joins T19b, and E12 freezes it with the rest of `src`.
- Revisit if the frozen `sealed_set.main` is ever found to do more than the copied steps. The byte-identity test would
  then fail.
