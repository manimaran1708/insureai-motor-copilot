# SR-016 follow-up: response status design (PROPOSAL ONLY, NOT IMPLEMENTED)

Status: brief design, 2026-11-28. No change to the prompt, `validate()`, the JSON contract or the app. The empty-sources rule stays
exactly as it is.

## Problem
In the SR-016 diagnostic the model wrote a correct, useful answer: "The provided excerpts give conflicting time frames (48 hours vs
7 days)...". It returned `sources: []`, because the prompt says "If insufficient evidence, return an empty sources list".
`validate()` correctly refuses to show any uncited text, so the user saw only the generic fallback. The useful part of an
uncertainty answer is lost, even though it was grounded in specific excerpts.

## Proposed statuses
The model would return a `status` field next to `answer` and `sources`.

| Status | Meaning | Citation requirement (never weaker than today) | What the user sees |
|---|---|---|---|
| `ANSWERED` | evidence supports an answer | unchanged: >= 1 valid source and inline markers must match | the answer |
| `INSUFFICIENT_EVIDENCE` | the excerpts do not contain the answer | `sources` may be empty; the answer text must not state policy facts (deterministic check: no amounts or coverage verbs) | a fixed, labelled message, optionally naming what is missing |
| `CONFLICTING_EVIDENCE` | excerpts disagree with no resolution rule | **>= 2 valid sources required**, each conflicting statement cited inline; no deadline or value chosen | "The documents disagree: [1] says ..., [2] says ... Please confirm with the insurer." |
| `REQUIRES_HUMAN_REVIEW` | approval, payout decision or out-of-scope request | sources optional; no policy facts unless cited | a fixed escalation message |
| `VALIDATION_ERROR` | set by the application, never by the model: malformed JSON, invalid IDs or a citation mismatch | n/a | today's fallback |

## How grounding stays as strict as today
- `CONFLICTING_EVIDENCE` must cite **more** evidence than an ordinary answer (at least two excerpts), so its text is never uncited.
- `INSUFFICIENT_EVIDENCE` and `REQUIRES_HUMAN_REVIEW` show templated text, or model text that passes a "no policy facts" check.
  Uncited facts still never reach the user.
- An unknown or missing status, a status/sources contradiction or any current validation failure leads to `VALIDATION_ERROR`, which
  shows the current fallback. Failure stays closed.
- The observability classifier (`classify_validation`) gains a status dimension, and parity with the new validator would have to be
  re-verified.

## Required process (separate approvals)
1. **Prompt/JSON-contract change and validator change.** These touch different components. CLAUDE.md asks for prompt, token and
   validator changes as separate experiments, so the design needs either a joint-change exception or a staged plan, for example
   validator-side tolerance first, then the prompt. That decision belongs to the owner.
2. Frozen protocol with dev-only questions for each status (conflict, insufficient, injection, normal), plus parity tests, before
   any live call.
3. Regression criteria: no new uncited facts shown, no drop in correct `ANSWERED` responses, and the P2-D06 / P2-D06C fixtures as
   controls.

Not in scope now: implementation, prompt edits, relaxing the empty-sources rule.
