# Phase 2.5 P3 - answer completeness (BRIEF PROPOSAL, NOT IMPLEMENTED)

Status: proposal, 2026-11-28. No code, prompt or dataset changed and no Groq calls made. Owner approval is required for
every step below.

## 1. Problem (all findings still OPEN, AI-assisted, not human-approved)
Answers are often correct but leave out a fact that matters to the customer:

| Finding | Question | What is missing |
|---|---|---|
| SR-008 | KB-013 (also P2-D01 under v2) | the separate INR 1,500 nearest-garage towing benefit when Roadside Assistance was not purchased |
| SR-002, SR-007 | original #16, KB-011 | the engine exclusion, or its "restarting" condition |
| SR-003 | original #4 | "zero depreciation does not apply to theft or total loss" |
| SR-012 | KB-021, original #16 | the deductible, or the exclusion, in some runs |

Two prompt experiments (P1 and P2) both **lost** the #16 engine exclusion. Adding general instructions to the prompt
seems to make completeness worse, not better (a single-run observation).

## 2. Approach: diagnose before changing anything
1. **P3 Step 0: root-cause classification, no API calls.** For each finding above, use the archived runs to check
   whether the omitted fact was **in the retrieved excerpts**. That splits the problem into:
   - **retrieval gap:** the fact was never shown to the model, which needs a retrieval or chunking fix
   - **generation omission:** the fact was shown but not used, which needs a prompt or answer-structure fix
   - **criteria issue:** the expected fact is arguably out of scope, which needs a human decision and a new criteria
     version
   This is cheap and could rule out a prompt change entirely.
2. **P3 Step 1: measurement design.** Freeze per-question "must mention" facts for the affected dev questions as a
   new criteria version. These are written from the PDFs, never from model answers, and the held-out test split is
   untouched.
   - The protocol includes repeat runs (3x), because single runs flipped (#16 restart condition: Step 0 no, Stage 1 yes).
   - The call and token estimate is presented for approval before any run.
3. **P3 Step 2: one candidate change, only if Step 0 supports it.** Exactly one experiment type at a time, kept
   separate per CLAUDE.md:
   - a retrieval change (e.g. a neighbouring-page benefit not retrieved), **or**
   - a minimal prompt change that does **not** touch the coverage sentence that P1 and P2 disturbed
   Fixed regression controls: original #16 (engine exclusion with its restart condition), KB-036 and KB-013.

## 3. Out of scope
Changes to the model, the token limit or the citation validator; app changes; the held-out split; P2 follow-ups.

## 4. Dependency
The observability proposal (`evaluation/phase25/observability_proposal.md`) should come first. Raw responses make
Step 2 omissions easier to diagnose, e.g. whether a fact was written but stripped by validation.

## 5. Approval requested
P3 Step 0 only (offline analysis of archived results; no API calls).
