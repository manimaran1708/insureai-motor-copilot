# SR-011 citation formatting - proposal (NOT implemented; separate from the SR-016 prompt experiment)

## Evidence (archived answers, no API calls)
- **8 of 257** archived answers (3.1%) contain full-width markers `【n】`, sometimes with a source-locator suffix (`【3†L1-L4】`).
- `validate()` only recognises `[n]`. It therefore treats these answers as having **no** inline markers, accepts them, and
  **appends** `[n]` for every source. The answer then shows both kinds of marker, e.g. KB-003 in the M1 smoke test:
  `...voluntary)【2】【1】 [2] [1]`.
- **All 8 are consistent** (checked programmatically over the full answer text): the set of full-width markers equals the
  source list in every case (KB-003 x3, KB-038 x2, KB-023, KB-027, KB-031). An initial reading of truncated answer tails suggested
  4 inconsistent cases; the full-text check corrected this.

## Key regression risk
No archived answer would change its accept/reject outcome. In future, however, an answer could cite only some sources in
full-width form. If `validate()` simply learned to read `【n】`, such an answer would become a **mismatch and therefore a
fallback**, where today it is accepted. That would be a hidden behaviour change (more refusals), not a formatting fix. The
proposal below avoids it.

## Proposal (conservative, fail-closed preserved)
A display normaliser runs **inside** validation, before the existing rules. Steps 1-3 are deterministic:
1. **Recognise** `【n】` and `【n†anything】` (n = digits) as candidate markers, and `[n]` as today.
2. **Consistent case:** every full-width n is a valid ID and the set of all markers (full-width + standard) **equals** the sources.
   Rewrite each full-width marker as `[n]` (dropping a `†...` locator suffix) and do **not** append markers. This covers all
   8 archived cases.
3. **Inconsistent or invalid case** (an n out of range, or a set that differs from the sources): **keep today's behaviour exactly**
   (accept and append, as now). Record a reason code `NONSTANDARD_CITATION_MARKERS` in observability. The acceptance decision does
   not change in phase 1.
4. **Duplicates:** consecutive identical standard markers (`[2][2]`) are collapsed in the displayed text only (sources are already
   de-duplicated).
5. **Fabricated formats** (`(source 2)`, `^2`, `[a]`, `[1-3]`): not recognised. Today's rules apply (no inline markers -> appended
   markers), so nothing becomes more permissive.
6. **Citation and source-list mismatch with standard `[n]` markers:** unchanged (fallback). Fail-closed is preserved.

**Effect:** phase 1 changes **only displayed text** for consistent full-width answers. The accept/reject outcome is identical to
today for every input. A later, separate decision could treat inconsistent full-width answers as mismatches, accepting more
fallbacks.

## Verification plan (before any live call)
- Offline replay over all 257 archived raw/final answers (zero API): **0 accept/reject changes**; display changes only for the
  8 consistent cases.
- Add cases to `tests/test_validation.py`. Re-verify **observability parity** (`tests/test_observability.py`, 38 cases + new
  ones): `classify_validation()` must learn the same normaliser.
- Re-run the response-contract prototype legacy tests (legacy output must still equal `validate()`).

## Constraints
- It is a production validator change, so it needs explicit approval.
- It is a separate experiment from SR-016 Stage B, so each effect can be measured on its own.
- The prompt is unchanged (the "use ASCII brackets" wording stays out of the SR-016 candidate).
