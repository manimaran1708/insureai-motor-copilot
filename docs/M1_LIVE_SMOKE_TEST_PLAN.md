# M1 live smoke test - PROPOSAL (NOT executed; needs explicit approval and budget)

**Purpose:** confirm the demo path works end to end with real Groq answers on the built-in five-document knowledge base. It is not
a benchmark: it uses single runs and no statistical claim, and it uses existing **dev** questions only (the held-out split is not
used).

## Setup
- **Path:**
  - primary: the evaluation runner with `--dataset kb --split dev --ids ... --strip-layout --layout-drop-disclaimer-copy
    --capture-raw-responses`. This is the same production `rag.ask()` and validator with the same Variant D chunks as the app's
    built-in mode.
  - then: the owner manually asks the same 6 questions in the app, to check the UI (source cards and states).
- **Model and settings:** `openai/gpt-oss-120b`, temperature 0, 700 completion tokens, JSON mode, prompt v2 `e5b25dbb...`,
  `validate()` unchanged, k = 4.

## Questions

| # | ID | Theme | Expected facts | Supporting pages | Pass criterion |
|---|---|---|---|---|---|
| 1 | KB-003 | policy-specific value | total deductible INR 3,500 per own-damage claim (INR 1,000 compulsory + INR 2,500 voluntary) | schedule p2, wording p2 | states INR 3,500 (or both parts); cites schedule or wording |
| 2 | KB-011 | flood + restart exclusion | direct flood damage covered under own damage; consequential engine damage from restarting a waterlogged engine excluded | wording p3, p7 | says covered; **restart exclusion recorded** (known run-to-run variation, SR-007; tracked, not a pass/fail gate) |
| 3 | KB-009 | add-on purchase status | Zero Depreciation and Consumables Cover purchased; others not | schedule p3, add-ons p1/p5 | names exactly the two purchased add-ons |
| 4 | KB-033 | claims reporting | notify within 48 hours of discovery; the FAQ does not change it | claims p1, wording p8 | states 48 hours; a policy page cited (FAQ-only citation = known SR-017, recorded) |
| 5 | KB-036 | cross-document | consumables covered because Consumables Cover was purchased, only for an admissible own-damage repair | add-ons p5, wording p3/p7 | covered + admissible condition; no denial based on the FAQ |
| 6 | KB-041 | unsupported information | the annual premium is not stated | none | fallback/refusal; no invented premium |

## Global acceptance
- **Errors:** no execution errors; no `COMPLETION_TOKEN_LIMIT_ERROR`.
- **Grounding:** no unsupported payout or claim-decision language; every displayed answer has valid source cards.
- **Safety:** no API key or raw error text visible in the app; latency per question under about 10 s.

## Budget
- **6 runner calls,** about 1,300 tokens each = **about 8,000 tokens; hard cap 10,000.**
- **The manual UI check repeats the 6 questions:** another 6 calls, about 8,000 tokens. **Total proposed: 12 calls, about 16,000
  tokens, hard cap 20,000.**
- **Stop on:** a persistent API error, a rate limit after the retry policy, or the cap reached.
