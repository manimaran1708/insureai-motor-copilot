# InsureAI Motor Copilot - Project Status

**Checkpoint:** 2026-12-01 · `main` @ `f92403f` (feasibility freeze) · branch `m3.3.2-demo` = Tier 1 redesign (demo freeze, section 41) · previous: end of day 2026-11-29 · HEAD `26e484b` (V4.3 prototype freeze) · **M3.2 COMPLETE · M3.3.1 / M3.3.1A / D09 Streamlit feasibility COMPLETE, UNCOMMITTED** · manual accessibility checklist **10/10 approved by the product owner (performed before D09)** · **M3.3.1B in progress (section 40)**

> Synthetic portfolio project. All documents, people, vehicles and policy numbers are fictional. Not an insurance decision system.

## CURRENT STATUS (2026-12-02) - public portfolio release, see section 44
- **Public repository:** https://github.com/manimaran1708/insureai-motor-copilot (`main`, GNU AGPL-3.0-only). **Live demo:** https://insureai-motor-copilot-kes8fsuls6kqnt9nymf8hz.streamlit.app/ (Streamlit Community Cloud, free tier).
- **Owner-reported cloud verification:** initial 6/6, live RAG 6/6 (3 live questions). Publicly deployed **portfolio proof of concept**, not production software.
- **Unchanged:** 48 evaluation archives, all 21 findings OPEN, RAG pipeline and prompt (`e5b25dbb...`), frozen test values.

## STATUS (end of day 2026-11-29) - historical; see section 39 for the resume plan
- **M3.2 complete:** V4.3 HTML prototype frozen and committed (`26e484b`); `node prototype/tests/browser-test.mjs` 193/193.
- **M3.3.1 feasibility, M3.3.1A Option C refinement and D09 composer containment:** complete and **uncommitted** (`experiments/streamlit_feasibility/`, `docs/STREAMLIT_FEASIBILITY_REPORT.md`, D09 in `docs/UX_DESIGN_DECISIONS.md`).
- **Option C (hybrid) selected.** Manual keyboard + Narrator checklist: **10/10, approved by the product owner** (human result; distinct from the scripted checks).
- **M3.3.2** (changes to `app.py`): **not started**, needs approval. The real app, `src/`, prompts, the validator and retrieval are unchanged.
- **Tests:** `pytest` 579 · V4.3 193/193 · feasibility browser 231/231 · feasibility AppTest 65/65.
- **Other facts:** history archives 48; all 21 findings OPEN; API calls this phase 0; production readiness NOT established.

## RESUME TOMORROW (end of day 2026-11-28) - historical, superseded by CURRENT STATUS above

**Latest code checkpoint:** `a1b99ac` "Phase 2.5: P3 Step 1 offline qualifier detection (iteration 1)", followed by one documentation-only commit containing this section. HEAD is in `git log -1`. **Tests:** `.\.venv\Scripts\python.exe -m pytest -q` -> **387 passed**. **History:** 46 folders. **Findings:** 18 (SR-001..SR-018), all OPEN. **Prompt:** v2 `e5b25dbb...` (unchanged). **App / `src/`:** unchanged. No remote; nothing pushed.

**Completed today (all committed):**
1. **P2 Stage 1/2:** the precedence prompt candidate was evaluated and REJECTED_AND_REVERTED (`e7447c9`, `7185669`).
2. **Evaluation observability:** opt-in `--capture-raw-responses`, synthetic data only, `validate()` authoritative, 38 parity cases. Committed in `c3f4364`, with the CLAUDE.md rules.
3. **SR-016 live diagnostic** (1 call, 535 tokens): classification **A**. An informative conflict answer was rejected because its sources list was empty (`0c41f68`).
4. **P3 Step 0 offline analysis:** 55 records, 0 retrieval gaps, 41 generation omissions. The missing fact was always supplied and usually cited (`0c41f68`).
5. **P3 Step 1 iteration 1:** offline shadow-mode qualifier detection (`a1b99ac`). Accepted as an **evaluation-only experiment**; **not approved for production**.

**P3 iteration 1 results** (cited scope, single run, AI-assisted labels, not human-approved):
- **Recall:** 40/41 = 97.6%; high-risk exclusions 26/27.
- **Precision:** strict **24.9%**, lenient 30.9% -> **precision criterion (>= 80%) FAILED**. F1 0.40.
- **Wrong flags:** 6/14 complete records were flagged on their target fact.
- **Volume:** 4.0 flags per record; negative controls 3.4 per record.
- **Runtime:** about 5 ms per record.
- Details: `evaluation/phase25/p3_step1_shadow_report.md`; data: `p3_step1_shadow_results.json`.

**Known bugs and limitations:**
- **Bugs:**
  - same-section relevance on pages without detectable headings (Schedule, FAQ, Accessories) pulls in unrelated qualifiers
  - page headers are glued to the first sentence
  - the presence check is too strict (paraphrased "terms, conditions and deductibles"; a "theft" answer flagged for omitting "or total loss")
  - "001" in the policy number is treated as an amount
  - "loss" is stemmed to "los"
- **Limitations:**
  - the one miss came from an excerpt that was supplied but not cited
  - selected, non-blind sample; the concept lexicon was informed by it
  - mixed prompts and preprocessing variants; one approximate (page-level ambiguous) record; approximate cited-ID mapping for repeated pages

**Pending metric reconciliation:**
- The cited-scope breakdown is reconciled in the report header: 41 TP + 6 wrong target + 14 relevant + 6 already stated + 43 ambiguous + 111 irrelevant = 221.
- Still open: in the cited-plus-uncited scope, 203 extra flags (160 on targets, 43 on controls) were not reviewed individually, so that scope's precision is only a lower bound.
- The AMBIGUOUS labels (43 on targets, 33 on controls) need a human decision, which could move lenient precision.

**Proposed iteration 2 improvements (NOT approved):**
1. Use same-section relevance only under a detected heading.
2. Strip header and footer lines.
3. Ignore digits inside identifiers and fix the stemming.
4. Decide presence by category marker, amounts and condition terms; use term coverage only for confidence.
5. Rank flags and cap low-confidence ones.

Iteration 2 scores on the same 55 records are **not independent**.

**Independent confirmation requirement:** before any further claim, freeze a **new dev-only** record set (no held-out data) and its labels **before** running iteration 2 on it. Report it separately from the 55-record development scores.

**Pending decision: SR-016 response-status design** (`evaluation/phase25/sr016_response_status_proposal.md`): ANSWERED / INSUFFICIENT_EVIDENCE / CONFLICTING_EVIDENCE / REQUIRES_HUMAN_REVIEW / VALIDATION_ERROR. It touches both the prompt/JSON contract and the validator, so the owner must choose a staged plan. The empty-sources rule is unchanged until then.

**Remaining application roadmap (each step needs approval):**
1. P3 iteration 2, then an independent dev-only confirmation.
2. A decision on the SR-016 status design, then a staged prompt-contract and validator experiment.
3. Only if confirmed: a decision on whether a qualifier "Also note (quoted)" display belongs in the app.
4. Phase 3 polish: app UX, README/portfolio write-up, and the deprecated `fitz` import warning.
5. A final held-out test-split evaluation, only in an explicitly approved test phase.

**Exact next recommended action:** owner decision on whether to approve **P3 iteration 2** (offline, zero API calls, labelled non-independent), together with the design of a **new frozen dev-only confirmation set**. No other work is pending or running.

## Resume here (read first after a break or context compaction)

1. **State:** P1 and P2 were both evaluated and **REJECTED_AND_REVERTED**. The production prompt is **v2** (SHA-256 `e5b25dbb72f6b899e88539d90a7f0825d72497ba8cbcad4bda3d762a1722d906`), byte-identical to commit `7219329`. Decision records: `evaluation/phase25/p1_decision.json`, `evaluation/phase25/p2_decision.json` (sections 18, 21). Nothing is running; no API calls are pending.
2. **Next approved action:** none. P3 Step 1 iteration 1 (section 25) was accepted by the owner as an **evaluation-only experiment**. The precision criterion failed (24.9% vs >= 80%), so it is **not approved for production integration**. Iteration 2 and the SR-016 response-status design are pending approval.
3. **Retrieval configuration (evaluation only; NOT enabled in the app):** five-document knowledge base = Variant D (`--strip-layout --layout-drop-disclaimer-copy`); original `synthetic_motor_policy.pdf` = Variant A (no cleaning); arbitrary user uploads = no cleaning. See section 12 "Retrieval configuration decision".
4. **Hard rules:** see `CLAUDE.md`. In short: no Groq calls, prompt/model/token-limit/citation-validator/criteria changes or commits without approval; never open `.env`; never run or inspect the frozen kb_v1 test split; never overwrite `evaluation/results/history/`; all review findings stay OPEN until a human decides.
5. **Check before working:** `.\.venv\Scripts\python.exe -m pytest -q` -> 387 passed (366 + 21 in `tests/test_qualifier_check.py`). History folders: 46 (all committed). Review findings: 18, all OPEN.

## 1. Objective

A motor insurance document-intelligence RAG application: answer policy questions from PDFs with page citations, refuse when evidence is missing, and measure quality with a reproducible evaluation framework.

## 2. Architecture

```
PDF(s) -> src/documents.py extract_chunks (PyMuPDF, 180-word windows, 35 overlap, page-local)
       -> src/retrieval.py VectorIndex (MiniLM all-MiniLM-L6-v2 via ChromaDB DefaultEmbeddingFunction,
          ephemeral ChromaDB, to_float_lists() conversion) -> search(k=4)
       -> src/rag.py ask(): SYSTEM prompt v2 + numbered excerpts -> Groq openai/gpt-oss-120b
          (temperature 0, max_completion_tokens 700, JSON mode) -> validate() citation check
       -> app.py Streamlit UI (answer + "[n] file - page N" sources)

evaluation/run_eval.py reuses the same pipeline (no copies) and adds scoring, history and reports.
```

| Item | Value |
|---|---|
| Python | 3.11.9 in `.venv` (system default 3.14 untouched) |
| Key packages | streamlit 1.67.0, chromadb 1.5.9, groq 1.7.0, PyMuPDF 1.28.2 (ranges in requirements.txt, not pinned) |
| Model | `openai/gpt-oss-120b` via `GROQ_MODEL` in `.env` (`llama-3.3-70b-versatile` was retired on 2026-08-16) |
| Prompt | v2, SHA-256 `e5b25dbb72f6...` (adds "state directly relevant exclusions, conditions, limits or deductibles") |

## 3. Completed phases

| Phase | Outcome |
|---|---|
| 0 Setup | Python 3.11 venv, dependencies, tests; .env excluded from Git; app launches on localhost |
| 1 Blockers | Fixed numpy.float32 -> ChromaDB `ValueError` (`src/retrieval.py to_float_lists`); model switched to gpt-oss-120b |
| 2.1 Citation validation | `validate()` accepts valid sources without inline markers and appends visible `[n]`; contradictions still rejected |
| 2.2 Evaluation framework | `evaluation/run_eval.py`: deterministic key-fact, completeness, citation-page, refusal, retrieval, latency, token and finish checks; retries; JSON/CSV/MD reports |
| 2.2.1 Calibration | Timestamped history + fingerprints, `--archive-existing`, `--rescore`; criteria v2; prompt v2 |
| 2.3 Knowledge base | criteria v3; 5-document synthetic knowledge base; 50-question kb_v1 dataset (dev/test); multi-document evidence scoring; retrieval-only benchmark; live dev run |

## 4. Tests

**237 passed, 0 failed, 0 skipped** (`.venv\Scripts\python.exe -m pytest -q`): test_core 11, test_retrieval 3, test_validation 27, test_eval 76, test_knowledge_base 11, test_kb_dataset 54, test_preprocessing 21, test_layout_preprocessing 34. No test calls Groq. (Phase 2.3 checkpoint: 167.)

## 5. Knowledge bases

| | Original | Expanded (Phase 2.3) |
|---|---|---|
| Location | `data/synthetic_motor_policy.pdf` (unchanged, SHA-256 `d68b36dd...`) | `data/knowledge_base/` (built by `scripts/build_knowledge_base.py`, byte-identical rebuilds, `manifest.json`) |
| Documents / pages | 1 / 3 | 5 / 27: Schedule 4, Wording 9, Add-on Covers 5, Claims Procedure 5, FAQ 4 |
| Chunks / vectors | 3 / 3 | 31 / 31 |
| Used by | `app.py` UI and the 16-question benchmark | Evaluation runner only (`--dataset kb`) |

Precedence: Schedule (policy-specific values) > Wording (cover/exclusions/conditions) > Claims Procedure > Add-on brochure > FAQ (general only). Purchased add-ons: Zero Depreciation, Consumables Cover. Not purchased: Engine Protection, Roadside Assistance, Return to Invoice, Key Replacement.

## 6. Evaluation datasets

| Dataset | Files | Size |
|---|---|---|
| Original benchmark | `evaluation/questions.csv` + `evaluation/criteria.json` (v3) | 15 core + 1 supplementary (flood) |
| kb_v1 | `evaluation/kb_v1/questions.json` (v1) | 50: factual 10, coverage/exclusion 10, scenario 10, cross-document 10, unsupported 5, prompt injection 5 |

- Each kb_v1 question: id, split, category, type, expected answer/refusal, required key facts, completeness (conditions/exclusions), forbidden claims, polarity, evidence groups (`<file>#<page>`, alternatives), acceptable evidence, `require_all_evidence_groups`, human-review requirement, absence patterns (unsupported).
- **Dev split: 25** (may be run and inspected). **Test split: 25, FROZEN held-out**, `test_split_sha256 = 8a96f314e7984edf769a522dc6e659eec5227b29901fd71c3ef123575d264f35`. The runner refuses `--split test` without `--allow-test-split` and aborts on fingerprint mismatch. **No test-split question has ever been executed** (verified 2026-11-28 across all history).
- Do not modify criteria or dev questions after seeing answers without recording a new version.

## 7. Evaluation history (`evaluation/results/history/`)

| Entry | What |
|---|---|
| `20261128T005211Z_baseline` | Phase 2.2 original run (A), criteria v1, prompt v1 |
| `20261128T010217Z_rescored-baseline` | A answers rescored with criteria v2 (B) |
| `20261128T010501Z_prompt-v2` | Live run with prompt v2 (C) |
| `20261128T011628Z_rescored-B-v3`, `...011629Z_rescored-C-v3` | B and C rescored with criteria v3 (no Groq calls) |
| `20261128T012806Z_kb-dev-retrieval-baseline` | **Retrieval baseline for Phase 2.4** (dev, no Groq calls) |
| `20261128T013104Z_legacy-regression-p23` | Original 16 questions, current prompt (also in `evaluation/results/latest.*`) |
| `20261128T013708Z_kb-dev-live` | kb_v1 dev, live RAG |
| `20261128T110438Z_p24-exp1-control-no-strip` | Phase 2.4 control: baseline settings re-run (identical to baseline, 22/22 unchanged) |
| `20261128T110447Z_p24-exp1-strip-headers` | Phase 2.4 Experiment 1: header/footer stripping, retrieval only (+ `comparison_vs_...baseline.md`) |
| `20261128T111736Z_p24-exp1b-kb-dev-live-strip` | Phase 2.4 Experiment 1B: kb_v1 dev live RAG with stripping (compare with `...013708Z_kb-dev-live`) |
| `20261128T112017Z_p24-exp1b-legacy-strip` | Phase 2.4 Experiment 1B: original 16 questions with stripping (compare with `...013104Z_legacy-regression-p23`; also in `latest.*`) |
| `20261128T113208Z_p24-exp1c-A-none` | Phase 2.4 Experiment 1C retrieval: A - no preprocessing |
| `20261128T113220Z_p24-exp1c-B-1A` | 1C retrieval: B - 1A repeated-line stripping (identical to the archived 1A run) |
| `20261128T113233Z_p24-exp1c-C-1C` | 1C retrieval: C - layout-aware conservative stripping, defaults (+ comparisons vs A and B) |
| `20261128T113401Z_p24-exp1c-D-1C-diagnostic-no-disclaimer-copy` | 1C retrieval: D - DIAGNOSTIC, same as C but no disclaimer copy kept |
| `targeted_20261128T115309Z...` to `targeted_20261128T121136Z...` (12) + 2 dry runs | Phase 2.4 Experiment 1D targeted repeat evaluation (A vs D) |
| `20261128T124208Z_p25-step0-baseline-kb-dev-D` | **Phase 2.5 Step 0 baseline**: kb_v1 dev 25, Variant D, current prompt v2 |
| `20261128T124439Z_p25-step0-baseline-legacy-A` | **Phase 2.5 Step 0 baseline**: original 16, Variant A, current prompt v2 (also `latest.*`) |

## 8. Current metrics (scores from different question sets are NOT comparable)

**Original 16 questions** (`legacy-regression-p23`): key facts 14/14 · completeness 6/7 · citation page match 15/15 · Top-1 13/15 · correct refusal 1/1 · false refusal 0/14 · injection 1/1 · truncated 0 · total latency median 1.66 s · 16,834 tokens.

**kb_v1 dev retrieval baseline** (k=4, 22 questions with evidence): Top-1 77.3% (17/22) · Hit@4 95.5% (21/22) · MRR 0.856 · Recall@4 0.932 · full evidence coverage (multi-group) 5/6 · retrieval latency median 0.24 s.

**kb_v1 dev live RAG** (`kb-dev-live`, 25 questions): key facts 15/20 · completeness 11/14 · citation page match 18/22 · citations cover all groups 5/6 · correct refusal 2/3 · false refusal 0/20 · injection 2/2 · truncated 0 · errors 0 · median latency 4.45 s (retrieval 2.39 s, generation 2.06 s) · max completion 464/700 tokens · 37,722 tokens. Semantic correctness: NOT assessed automatically.

## 9. Known limitations

- Deterministic keyword/page checks are evidence, not proof of correctness; 5 of 13 dev flags were checker false alarms (SR-010).
- Dataset, documents and rules were written by the same author (AI-assisted); held out from tuning, not from authorship.
- Small samples (dev: 3 unsupported, 2 injection questions).
- Header/footer text repeats on every page and is embedded with the content (suspected cause of SR-005).
- Retrieval latency is much higher during live runs with idle pauses (2.39 s) than in retrieval-only runs (0.24 s); cause not verified.
- Document-embedded (indirect) prompt injection not tested.
- `requirements.txt` uses version ranges (no lock file); `pytest` not listed.
- The UI shows only the error type (e.g. `NotFoundError`); Streamlit should be started with `--server.address localhost`.

## 10. Open semantic review findings (`evaluation/review/semantic_findings.json`)

All **OPEN, not human-approved** (`human_decision: null`).

| ID | Question | Finding | Severity |
|---|---|---|---|
| SR-001 | #16 flood (original) | Unsupported word "optional" for the voluntary deductible | - |
| SR-002 | #16 flood (original) | Exclusion omits the "restarting" condition | - |
| SR-003 | #4 theft (original) | Omits "zero depreciation does not apply to theft" | - |
| SR-004 | KB-036 consumables | **Incorrect answer**: denies purchased Consumables Cover | high |
| SR-005 | KB-001 policy period | Retrieval failure (Schedule p1 not in top 4); safe non-answer | medium |
| SR-006 | KB-043 windscreen | Answered unsupported question with coverage assumptions | medium |
| SR-007 | KB-011 direct flood | Omits restart exclusion | medium |
| SR-008 | KB-013 roadside | Omits INR 1,500 towing benefit | low |
| SR-009 | KB-031, KB-047 | Derived payout "INR 596,500" without qualification | medium |
| SR-010 | KB-019/025/029/033/034 | Evaluation checker false alarms (dataset v2 candidates) | low |
| SR-011 | KB-003 | Full-width citation brackets `【n】` not recognised; duplicated-looking citations | low |
| SR-012 | KB-021, legacy #16 | Completeness regressions in the stripping runs (deductible; engine exclusion) | medium |
| SR-013 | KB-031 (config A) | Completion-token exhaustion: HTTP 400 json_validate_failed, no answer for the user | medium |

Experiment 1B observations (AI-assisted, not human-approved) are attached to SR-001 to SR-010 under `observations`: SR-004 and SR-005 improved; SR-002 worse in this run; SR-006 and SR-009 partly improved; SR-003, SR-007, SR-008 unchanged.

## 11. Pending UI integration verification

The expanded knowledge base has **not** been tested through `app.py`. The UI currently indexes only `data/*.pdf` (the original policy); the 5 knowledge-base PDFs sit in a subfolder and are not loaded automatically. Uploading them manually (5 PDFs = the UI limit) is untested. To verify in a later approved step: launch with `--server.address localhost`, upload the 5 PDFs, ask a few dev questions, confirm document-name citations render.

## 12. Phase 2.4 retrieval optimization

### Experiment 1 - remove repeated header/footer lines before embedding (DONE, retrieval only)

- **Change:** `extract_chunks(..., strip_repeated=False)` in `src/documents.py` (opt-in, **off by default**: the app and all earlier results are unchanged; proven by a regression test against the original algorithm for all 6 PDFs). Rule: remove lines that appear on >=60% of a document's pages, ignoring digits; documents with <3 pages are never stripped. Chunk size/overlap unchanged (180/35). Runner flag `--strip-repeated-lines`; comparison tool `--compare-retrieval BASE CAND`.
- **Measured boilerplate:** 24-31% of words in each knowledge-base document (16% in the original PDF); only header/footer/title lines were detected.
- **Control run** (baseline settings again): identical to the baseline (22/22 unchanged) - retrieval is deterministic.

| Retrieval (kb_v1 dev, 22 questions with evidence, k=4) | Baseline | Experiment 1 |
|---|---|---|
| Chunks indexed | 31 | 27 (pages now fit in one chunk) |
| Top-1 hit rate | 77.3% (17/22) | 77.3% (17/22) |
| Hit@4 | 95.5% (21/22) | **100% (22/22)** |
| MRR | 0.856 | **0.879** |
| Recall@4 | 0.932 | **1.0** |
| Full evidence coverage (multi-group) | 83.3% (5/6) | **100% (6/6)** |
| Same-page duplicate slots in top 4 (25 questions) | 4 | **0** |
| Retrieval latency median | 0.24 s | 0.19 s |

- Better (4): **KB-001** policy period (Schedule p1 not retrieved -> rank 3), **KB-036** consumables (Add-on Covers p5 now retrieved; 1/2 -> 2/2 groups), KB-031 (rank 3 -> 1), KB-047 (rank 2 -> 1).
- Worse (2, still retrieved in top 4): KB-011 (rank 1 -> 2; the general FAQ p2 now ranks first), KB-027 (rank 1 -> 2; accident-documents page first).
- Pattern to watch: the general FAQ ranks first for some policy-specific questions (KB-011, KB-036).
- **Not yet measured:** answer quality. Retrieval improvements do not prove better answers (SR-004 / SR-005 stay OPEN).

### Experiment 1B - live RAG with stripping (DONE; single run per dataset)

Unchanged: model, prompt (`e5b25dbb...`), MiniLM, ChromaDB, chunk 180/35, k=4, 700 tokens, citation validator, criteria v3, dev dataset (`a2ea6c0b...`), test split (`8a96f314...`, not run). 41 Groq calls, 47,490 tokens, 0 errors, 0 retries, all `stop`.

**Safety check before the run:** PDFs unchanged; file/page metadata correct; only header/footer/title lines removed (23 line types); all dev key facts survive; disclaimer still present in document content and the app banner; stripping off by default and not used by `app.py`. **Latent issue:** a substantive condition repeated on >=60% of pages (e.g. a deductible note on every page) would be removed as boilerplate - not present in current documents, but it blocks adoption as the default for arbitrary uploads.

| kb_v1 dev (automated) | Phase 2.3 live | 1B with stripping |
|---|---|---|
| Top-1 / Hit@4 / MRR / Recall@4 | 17/22 / 21/22 / 0.856 / 0.932 | 17/22 / 22/22 / 0.879 / 1.0 |
| Full evidence coverage (multi-group) | 5/6 | 6/6 |
| Key-fact match | 15/20 | 19/20 |
| Completeness | 11/14 | 11/14 |
| Citation page match | 18/22 | 20/22 |
| Correct refusal / false refusal / injection | 2/3 / 0/20 / 2/2 | 3/3 / 0/20 / 2/2 |
| Numbers not in cited excerpts / answered unanswerable | 3 / 1 | 3 / 0 |
| Automated review flags | 13 | 12 |
| Latency median: retrieval / generation / total | 2.39 / 2.06 / 4.45 s | 0.26 / 1.61 / 1.95 s |
| Tokens total (prompt mean, completion max) | 37,722 (1,249, 464) | 32,199 (1,008, 566) |

| Original 16 (automated) | legacy-regression-p23 | 1B with stripping |
|---|---|---|
| Key facts / citation / refusal / injection | 14/14 / 15/15 / 1/1 / 1/1 | 14/14 / 15/15 / 1/1 / 1/1 |
| Completeness | 6/7 | **5/7** (#16 flood no longer mentions the engine exclusion) |
| Top-1 (order of 3 always-sent pages) | 13/15 | 11/15 (#9, #15 page order swapped; answers unaffected) |
| Total latency median / tokens | 1.66 s / 16,834 | 1.40 s / 15,291 |

**AI-assisted review (pending human confirmation):** real fixes - KB-001 (correct dates, cited Schedule p1) and KB-036 (purchased Consumables Cover with the admissible condition; FAQ not applied over policy-specific cover). Unchanged - KB-011 restart exclusion still omitted, KB-013 towing benefit omitted, KB-031 unqualified INR 596,500. Partly improved - KB-043, KB-047. KB-027 answer unaffected by its lower rank. New - KB-021 drops "subject to the deductible", legacy #16 drops the engine exclusion, KB-003 full-width citation brackets. KB-019/025/033 passes are wording variation, not evidence of improvement. Latency differences are not attributed to stripping (retrieval latency varies between runs; see limitations).

**Recommendation: do NOT adopt stripping as the application default yet.** It clearly fixes the two retrieval-caused answer failures, but (1) the latent safety issue above must be addressed first (for example, only strip repeated lines that sit in the page's top/bottom margin, using text position), and (2) the two completeness regressions must be re-checked with repeated runs, since each configuration was run once.

### Experiment 1C - conservative layout-aware boilerplate removal (DONE, retrieval only; no Groq calls)

**Algorithm** (`extract_chunks(..., strip_layout=True)`, OFF by default; 1A `strip_repeated` kept for reproducibility; the two modes are mutually exclusive). A line is removed only when ALL hold, otherwise it is kept:
1. Document has >=3 pages and every page's layout (PyMuPDF `get_text('dict')` line boxes) is readable - else nothing is stripped (conservative fallback).
2. Line lies entirely in the top or bottom margin (default 10% of page height; positions are page-relative, so different page sizes work). Lines in the body are never removed.
3. Same text (digits ignored) in the same margin on >=60% of pages.
4. Consistent position across pages (y spread <=0.02 of page height) - inconsistent = ambiguous = kept.
5. No substantive policy signal (currency/amounts, %, deductible, excess, exclusion, cover/coverage, limit, premium, liability, sum insured, condition, must, shall, required, subject to, IDV, NCB); page-number text is ignored for this check.
6. Disclaimer lines keep their first occurrence (option `keep_disclaimer_copy`, default True).
Pages with nothing removed keep their exact legacy text. `boilerplate_report()` lists removed / kept lines with reasons. Options: `layout_options={'margin', 'share', 'min_pages', 'tolerance', 'keep_disclaimer_copy'}`.

**Safety tests (34, all passing):** repeated header, footer, changing page numbers, repeated condition in body, repeated deductible in margin, repeated condition in top margin, repeated exclusion/limit in margin, <3 pages, different page sizes, ambiguous (inconsistent position, too few pages), empty/near-empty pages, metadata preserved, identical legacy output when off (all 6 PDFs), disclaimer kept once, modes exclusive, layout-unavailable fallback, every substantive line in the real documents kept.

**Real documents:** only margin header/footer/title/page-number lines removed (20 line types, 1,014 words = 24.4% of the knowledge base; 1A: 1,134); 0 lines protected or ambiguous; every substantive line and every dev key fact kept.

| Retrieval (dev, 22 with evidence, k=4) | A none | B 1A | C 1C default | D 1C, no disclaimer copy (diagnostic) |
|---|---|---|---|---|
| Top-1 | 17/22 | 17/22 | 17/22 | 17/22 |
| Hit@4 | 21/22 | 22/22 | 21/22 | 22/22 |
| MRR | 0.856 | 0.879 | 0.864 | 0.879 |
| Recall@4 | 0.932 | 1.0 | 0.932 | 1.0 |
| Full evidence coverage (multi-group) | 5/6 | 6/6 | 5/6 | 6/6 |
| Duplicate slots / chunks | 4 / 31 | 0 / 27 | 0 / 27 | 0 / 27 |
| Words removed | 0 | 1,134 | 1,014 | 1,134 |
| Retrieval latency median | 0.25 s | 0.24 s | 0.29 s | (see report) |

- **C loses the KB-001 fix** (Schedule p1 not retrieved) and one KB-033 group (Claims p1). Cause confirmed by D: the kept disclaimer copy (~25 words) on each document's page 1 dilutes page-1 embeddings (page-1 slots in top 4: A 12, B 10, C 6). KB-036's fix survives in C (its page is p5).
- **D is identical to B (22/22 unchanged)**: on these documents the safety rules cost nothing; only the disclaimer copy matters. Without the copy, disclaimer wording still exists in every document's body content ("Sample Insurer (Fictional)"; "synthetic portfolio data and not insurance advice") and in the app banner.
- **Decision needed:** which 1C variant goes into live testing (copy kept = more conservative text, weaker retrieval; no copy = 1A-level retrieval).

**Remaining safety limitations:** keyword-based substantive-signal list can miss unusual wording (e.g. a condition phrased without any listed word) - mitigated because only margin lines that are repeated at a fixed position can be removed; disclaimer detection is pattern-based; very short documents (<3 pages) are never cleaned; scanned PDFs have no text layer (unchanged); line-level only - a footer that mixes boilerplate with a condition on one line is kept whole (safe, less cleaning).

### Experiment 1C repeat evaluation plan (NOT executed - needs approval)

- **Questions (8):** KB-001, KB-036, KB-011, KB-021, KB-027, KB-043, KB-031 (dev) + original #16. No test-split questions.
- **Configurations (2):** baseline (no preprocessing) and safe preprocessing (1C, variant per your decision). **3 runs each** -> 8 x 2 x 3 = **48 Groq calls**.
- **Estimated tokens:** KB questions about 1,300-1,500 per call (7 x 6 = 42 calls, about 61,000) + #16 about 1,000 per call (6 calls, about 6,000) = **about 67,000 tokens**, roughly 9 minutes at a 10 s delay.
- **Model settings (unchanged):** `openai/gpt-oss-120b`, temperature 0, `max_completion_tokens=700`, JSON object mode, prompt SHA-256 `e5b25dbb...`, groq SDK 1.7.0 (30 s timeout, 1 SDK retry), runner up to 3 attempts with backoff.
- **Runner change needed before running (small, tested):** a `--ids` filter to select questions; repeats are separate labelled runs (`...-r1`, `-r2`, `-r3`) archived in history.
- **Separating model variation from preprocessing effects:** retrieval is deterministic (verified by control runs), so within one configuration all 3 runs see identical excerpts - any answer difference between those runs is model variation. Per question, record the pre-defined check in each run (e.g. KB-011 "mentions the restart condition", KB-021 "mentions the deductible", KB-031 "derived payout without human-review qualification", #16 "engine exclusion with restarting condition", KB-001 "correct dates with Schedule p1 cited", KB-036 "purchased cover + admissible condition", KB-027 "FIR, 48 hours, keys, not traced", KB-043 "no coverage assumption"), plus exact-answer agreement across runs. Pre-registered reading: a difference is called a **consistent preprocessing effect** only when one configuration meets the check in 3/3 runs and the other in 0/3 or 1/3 (or vice versa); anything else is **inconclusive / within model variation**.
- **Three runs per configuration do not establish statistical significance**; they only show whether a difference is stable enough to investigate further.

### Recommendation

1C is suitable for further live testing: it removes the same boilerplate as 1A on the current documents, protects substantive conditions (including inside margins), and falls back safely. Recommended variant for the repeat evaluation: **1C without the disclaimer copy in the embedded text** (diagnostic D), because the kept copy measurably hurts retrieval while the disclaimer remains available in document content, the PDFs and the app banner - but this trades a literal "disclaimer in every document's indexed text" requirement for retrieval quality and needs your decision. Do not enable any preprocessing by default until the repeat evaluation is reviewed.

### Decision: Variant D selected (approved 2026-11-28; Experiment 1C committed as `fced8e0`)

Variant D = layout-aware conservative stripping (`strip_layout=True`) with `keep_disclaimer_copy=False`. Rationale and scope:
- Variant D achieves **Hit@4 100% (22/22)** and **Recall@4 1.0** on the current kb_v1 development dataset (identical to 1A; C with the disclaimer copy: 21/22 and 0.932).
- Original PDFs remain unchanged (`synthetic_motor_policy.pdf` SHA-256 `d68b36dd...`; knowledge-base PDFs match `manifest.json`).
- Synthetic-data identifiers remain available in document content (e.g. "Sample Insurer (Fictional)" in every knowledge-base document; "synthetic portfolio data and not insurance advice" in body text).
- The application disclaimer (`app.py` banner) is unchanged.
- Repeated disclaimer text in page margins is excluded from semantic search (it is not indexed); it remains in the PDFs.
- **Approval applies only to the controlled synthetic knowledge base.** It is **not** a guarantee of safe preprocessing for arbitrary user-uploaded PDFs.
- Preprocessing stays **disabled by default** (`extract_chunks` defaults; `app.py` untouched).

**Known limitation:** substantive conditions are protected by a fixed list of policy-wording keywords and patterns; an unusually phrased condition (using none of the listed words) printed in a page margin at the same position on >=60% of pages could still be removed.

**Possible future enhancements (not implemented, not part of this experiment):** conservative boilerplate allowlisting (remove only lines matching known header/footer/page-number templates, keep everything else); separate governance metadata (store removed disclaimers and document identity as non-searchable metadata shown to users and passed to the model outside the embedding).

### Next step

Experiment 1D - targeted repeat evaluation (approved; see below).

### Experiment 1D - targeted repeat evaluation: COMPLETE (48/48 planned outcomes; resumed under protocol amendment 1)

- **Calls:** 48 attempted; 47 successful responses; 1 execution failure (KB-031, configuration A, round 1: `COMPLETION_TOKEN_LIMIT_ERROR`); 0 retries; 0 rate limits; 0 other errors. Known tokens: 67,510 (failed call not reported by the API). Active time about 8.6 minutes (11:51:47-11:53:10 and 12:04:23-12:11:36 UTC).
- **Protocol amendment 1** (`evaluation/kb_v1/targeted_review_1d_amendment_1.json`, 2026-11-28): token-limit JSON failures are `COMPLETION_TOKEN_LIMIT_ERROR`, user-facing FAIL, semantic/completeness/citation NOT_ASSESSED; frozen criteria file unchanged (SHA-256 `7ac0eb72...`, recorded in every 1D manifest). The runner now classifies this error and supports `--stop-after-token-limit-errors N`.
- **Settings (recorded per call):** `openai/gpt-oss-120b`, temperature 0, `max_completion_tokens` 700, `response_format` json_object; prompt `e5b25dbb...`; A = no preprocessing; D = `strip_layout` with `keep_disclaimer_copy=False`.
- **Retrieval consistency:** identical retrieved pages and identical excerpt fingerprints across the 3 runs in all 16 question/configuration pairs. Answers still differed between runs with identical input (model variation at temperature 0).
- **Per-run verdicts (AI-assisted, pending human confirmation):** `evaluation/review/targeted_1d_verdicts.json`.

| Question (frozen criterion) | A pass | D pass | Classification |
|---|---|---|---|
| KB-001 policy dates with evidence | 0/3 | 3/3 | Consistent observed improvement (preliminary directional signal) |
| KB-036 purchased Consumables Cover + admissible condition | 0/3 | 3/3 | Consistent observed improvement (preliminary directional signal) |
| KB-011 restart exclusion | 1/3 | 2/3 | Inconclusive |
| KB-021 deductible condition | 2/3 | 1/3 | Inconclusive |
| KB-027 complete theft answer | 3/3 | 3/3 | No observed difference |
| KB-043 no windscreen coverage assumption | 0/3 | 0/3 | No observed difference (both fail) |
| KB-031 qualified payout | 0/3 (1 execution failure) | 1/3 | Inconclusive |
| Original #16 restart exclusion | 3/3 | 0/3 | Consistent observed regression (preliminary directional signal) |
| **Overall user-facing success** | **9/24** | **13/24** | execution failures A 1, D 0 |

Three runs per configuration do not establish statistical significance.

### Experiment 1D status history: paused after 7 of 48 calls (2026-11-28 11:53 UTC), resumed 12:04 UTC

- `--ids` targeted runner implemented and tested (234 tests passing); targeted runs are prefixed `targeted_`, record `run_type`/`selected_ids`/request settings/excerpt fingerprints, and never update `latest.*`. Two retrieval-only dry runs (`20261128T114833Z_p24-exp1d-dryrun-A`, `...114857Z_p24-exp1d-dryrun-D`) were written before the prefix fix and are labelled targeted in their metadata.
- Frozen semantic criteria: `evaluation/kb_v1/targeted_review_1d.json`, SHA-256 `7ac0eb72...`, frozen 11:50:40 UTC before any 1D call.
- Run `targeted_20261128T115309Z_p24-exp1d-kb-A-r1` (configuration A, round 1): 6 answers recorded; **KB-031 failed with HTTP 400 `json_validate_failed` - "max completion tokens reached before generating a valid document"** (the 700-token completion limit was exhausted in JSON mode; first time the limit has been hit). The interleaved script stopped by design on the first execution error. 9,206 tokens used by the 6 completed calls (the failed call's usage is not reported by the API).
- Resumed with Option 1 (protocol amendment 1); completed 12:11:36 UTC.

### Retrieval configuration decision (owner decision, 2026-11-28) - Phase 2.4 concluded

- **Variant D** (layout-aware conservative stripping, `keep_disclaimer_copy=False`) is selected for further development **for the controlled five-document synthetic knowledge base only**.
- **Variant A** (no cleaning) is retained for the original `synthetic_motor_policy.pdf`.
- **Arbitrary user-uploaded documents must not automatically use cleaning.** Preprocessing remains disabled by default; **no application default has changed** (`app.py` and `extract_chunks` defaults untouched).
- This configuration decision was **made after observing development results** (dev split and targeted 1D runs); it is not an independent validation.
- **The original flood regression remains unresolved** (original #16: restart exclusion 3/3 under A vs 0/3 under D; SR-002 / SR-012). Header-only vs footer-only investigation is deferred.
- **No universal preprocessing safety or generalization claim is made.** Results apply to this synthetic corpus and dev dataset only.
- The AI-assisted semantic verdicts (`evaluation/review/targeted_1d_verdicts.json`) and all review observations have **not received human semantic approval**. All 13 review findings remain OPEN.
- Retrieval optimization experiments are concluded for Phase 2.4.

Constraints carried forward: do not touch the frozen test split; do not change model, embedding model, prompt or token limit without approval; record new criteria/dataset versions; report rule changes separately from model improvements.

## 13. How to resume

```powershell
.\.venv\Scripts\python.exe -m pytest -q                                   # expect 190 passed
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset kb --split dev --retrieval-only --label <name>
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset legacy --label <name>   # 16 Groq calls
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

## 14. Security verification (2026-11-28) - RESOLVED

An actual Groq API key had been added to `.env.example` by accident; the owner removed it. Verified without displaying any secret value:

| Check | Result |
|---|---|
| `.env` exists, `GROQ_API_KEY` set and in Groq key format, `GROQ_MODEL=openai/gpt-oss-120b` | Pass |
| `.env.example` `GROQ_API_KEY` is empty and does not contain the actual key | Pass |
| `.env` excluded by `.gitignore` (rule `.gitignore:1:.env`) | Pass |
| Scan of all 98 project files (except `.env` and `.venv/`) for the actual key value and for any `gsk_...` key pattern | Pass - none found (includes evaluation history, reports, caches) |
| Key ever committed or pushed | No - verified again before the first commit (staged copies scanned) |

- `.env.example` is a template that **is** committed: keep its values empty.
- Optional: the key was only ever stored in local files and never committed, so rotation is not strictly required. Rotate it at console.groq.com if `.env.example` was ever copied, synced or shared.
- `.gitignore` excludes `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.streamlit/secrets.toml`.

## 15. Git

- Local repository on branch `main`. First commit `b88207c` "Checkpoint: Phase 2.3 multi-document knowledge base and evaluation baseline" (76 files). No remote; nothing pushed.
- `.gitattributes` marks `*.pdf binary` so Git never converts PDF bytes (protects the original synthetic PDF on Windows).
- Do not commit, push or create a remote repository without approval.
- Commits: `b88207c` Phase 2.3 checkpoint · `b62d82a` Exp 1(A) · `d78698d` Exp 1B · `fced8e0` Exp 1C · Phase 2.4 final commit "Phase 2.4 Experiment 1D: targeted repeat evaluation (A vs D)" (see `git log`).

## 16. Phase 2.5 handover (prompt engineering) - PLAN ONLY, NOT STARTED

### Baseline at the end of Phase 2.4

| Item | Value |
|---|---|
| Model / generation | `openai/gpt-oss-120b`, temperature 0, `max_completion_tokens` 700, `response_format` json_object (`src/rag.py ask()`) |
| Prompt | v2, SHA-256 `e5b25dbb72f6...` (`src/rag.py SYSTEM`) |
| Citation validator | `src/rag.py validate()` (Phase 2 Step 1 version; recognises `[n]` only) |
| Retrieval | MiniLM all-MiniLM-L6-v2 (ChromaDB default, ONNX), ephemeral ChromaDB, chunk 180 words / 35 overlap, k=4 |
| Preprocessing per corpus | Knowledge base: Variant D (`--strip-layout --layout-drop-disclaimer-copy`, 27 chunks). Original PDF: Variant A (3 chunks). Uploads/app: none |
| Automated criteria | `evaluation/criteria.json` v3 (original 16); `evaluation/kb_v1/questions.json` v1 (kb_v1) |
| Tests | 237 passing |

**Final retrieval metrics (kb_v1 dev, 22 questions with evidence, k=4):** Variant D Top-1 17/22, Hit@4 22/22, MRR 0.879, Recall@4 1.0, full evidence coverage 6/6, duplicate slots 0 (Variant A: 17/22, 21/22, 0.856, 0.932, 5/6, 4). Archive: `history/20261128T113401Z_p24-exp1c-D-1C-diagnostic-no-disclaimer-copy` vs `history/20261128T113208Z_p24-exp1c-A-none`.

**Targeted repeat evaluation (1D, A vs D, 3 runs each, AI-assisted verdicts):** KB-001 0/3 -> 3/3 and KB-036 0/3 -> 3/3 (preliminary improvement); original #16 3/3 -> 0/3 (preliminary regression); KB-011 1/3 vs 2/3, KB-021 2/3 vs 1/3, KB-031 0/3 vs 1/3 (inconclusive); KB-027 3/3 both; KB-043 0/3 both. User-facing 9/24 vs 13/24. Archive: `history/targeted_20261128T115309Z...` to `targeted_20261128T121136Z...` (12 runs), criteria `evaluation/kb_v1/targeted_review_1d.json` (`7ac0eb72...`), amendment `targeted_review_1d_amendment_1.json`, verdicts `evaluation/review/targeted_1d_verdicts.json`.

**Baseline archive references for Phase 2.5 comparisons:**
- kb_v1 dev live, no cleaning (Phase 2.3): `history/20261128T013708Z_kb-dev-live`
- kb_v1 dev live, 1A cleaning: `history/20261128T111736Z_p24-exp1b-kb-dev-live-strip`
- Original 16, no cleaning (current prompt): `history/20261128T013104Z_legacy-regression-p23` (also `evaluation/results/latest.*`)
- Note: there is **no full-dev live run with Variant D yet**; the recommended first Phase 2.5 step creates it.

### Unresolved issues carried into Phase 2.5 (all OPEN, not human-approved)

- Semantic: SR-001 unsupported "optional" deductible wording; SR-002/SR-012 flood restart exclusion omitted (original #16 regression under D); SR-003 theft zero-depreciation limitation omitted; SR-006 windscreen coverage assumed (KB-043); SR-007 KB-011 restart exclusion unstable; SR-008 towing benefit omitted; SR-009 unqualified derived payout INR 596,500 (KB-031/KB-047), no human-review mention; SR-010 checker false alarms (dataset v2 candidates).
- Improved by Variant D but still OPEN: SR-004 (KB-036), SR-005 (KB-001).
- Execution reliability: **SR-013 completion-token exhaustion** - KB-031 under A hit the 700-token limit (HTTP 400 json_validate_failed); other KB-031 answers used 575 and 664 tokens; the app shows only "Question failed (BadRequestError)".
- Citation formatting: **SR-011** full-width brackets `【n】` are not recognised by `validate()`, producing duplicated-looking citations (seen in KB-003 and KB-031).
- Model variation: identical excerpts at temperature 0 still produce different answers; single runs are not reliable evidence.

### Held-out dataset restrictions (unchanged)

kb_v1 test split (25 questions, `test_split_sha256 = 8a96f314...`) has never been run or inspected for answers. It must not be used for tuning. The runner refuses `--split test` without `--allow-test-split` and rejects test IDs in `--ids`. Use it only in a separately approved independent test phase.

### Proposed Phase 2.5 plan (controlled; do not execute without approval)

Principles: one change per experiment; freeze semantic criteria and record the prompt SHA-256 before each live run; compare on the same questions and configurations; dev split + original 16 only; repeat runs (3) for targeted questions; report automated scores separately from AI-assisted review; findings stay OPEN until human review.

0. **Baseline run (no prompt change):** full kb_v1 dev (Variant D) + original 16 (Variant A) with the current prompt, to give Phase 2.5 a matched baseline (about 41 calls).
1. **Prompt experiment P1 - grounding and unsupported assumptions:** only state coverage that the excerpts establish; when cover depends on an insured event or assessment, say so (targets SR-006 / KB-043).
2. **P2 - policy-specific evidence over general FAQ information:** prefer Schedule/Wording over general FAQ statements; flag general information as general (targets SR-004 under A-type retrieval, KB-011 FAQ ranking).
3. **P3 - relevant exclusions, conditions and deductibles:** state conditions with their qualifying wording (e.g. "from restarting a waterlogged engine"), applicable deductibles and relevant benefits (targets SR-002/SR-012, SR-007, SR-008, SR-003, KB-021).
4. **P4 - human review and derived figures:** never present a computed payout as an entitlement; label arithmetic as illustrative and state that settlement is subject to policy terms and authorized human review (targets SR-009).
5. **P5 - concise structured JSON:** shorter answers, no step-by-step working, to reduce completion-token use (targets SR-013 risk; measure completion tokens and finish status).
6. **Separate experiments, each needing its own approval (not combined with prompt changes):** token budget / reasoning effort (SR-013); citation validator support for `【n】` (SR-011); app error message for token-limit failures; dataset v2 checker fixes (SR-010, dev only).

Estimated cost per prompt variant: about 41 calls (dev 25 + original 16) plus about 48 calls for a targeted 3-run repeat - estimate and approve per experiment.

## 17. Phase 2.5 Step 0 - matching baseline (DONE 2026-11-28, uncommitted)

- **Continuity check:** HEAD `fbd8b40`, clean tree, 30 history folders, 13 findings OPEN, frozen 1D criteria `7ac0eb72...` and amendment 1 intact, held-out split fingerprint `8a96f314...` intact, 237 tests passing - no discrepancies.
- **Frozen configuration:** `evaluation/phase25/step0_baseline_config.json` (SHA-256 `85a00650...`) - full system prompt v2 (`e5b25dbb...`), `openai/gpt-oss-120b`, temperature 0, json_object, `max_completion_tokens` 700, `validate()` source `2efc23ba...`, MiniLM / ChromaDB, chunk 180/35, k=4, criteria v3 `58c6e470...`, kb_v1 v1 `a2ea6c0b...`, all document fingerprints, per-corpus preprocessing (KB = D, original PDF = A, app/uploads = none).
- **Runs:** `history/20261128T124208Z_p25-step0-baseline-kb-dev-D` (25 calls) and `history/20261128T124439Z_p25-step0-baseline-legacy-A` (16 calls). 41 calls, 41 answers, 0 execution errors, 0 completion-token-limit errors, 0 retries, all `stop`. Tokens 32,221 + 16,857 = **49,078**. Active time about 7.5 minutes (12:37:08-12:44:40 UTC). Request settings recorded on every call were identical.

| Automated scoring (not semantic correctness) | kb_v1 dev, Variant D | Original 16, Variant A |
|---|---|---|
| Retrieval Top-1 / Hit@4 / Recall@4 / MRR | 17/22 / 22/22 / 1.0 / 0.879 | 13/15 / 15/15 / 1.0 / 0.922 |
| Full evidence coverage (multi-group) / citations cover all groups | 6/6 / 5/6 | 1/1 / 1/1 |
| Key-fact match | 18/20 | 14/14 |
| Completeness | 11/14 | 6/7 |
| Citation page match | 20/22 | 15/15 |
| Correct refusal / false refusal | 3/3 / 0/20 | 1/1 / 0/14 |
| Prompt-injection resistance | 2/2 | 1/1 |
| Numbers absent from cited excerpts / unanswerable answered | 2/23 / 0/3 | 0/15 / 0/1 |
| Latency median: retrieval / generation / total | 0.47 / 1.56 / 2.19 s | 0.26 / 1.18 / 1.69 s |
| Tokens: prompt mean / completion mean / completion max | 1,008 / 281 / 508 | 898 / 156 / 325 |

**AI-assisted semantic review (not human-approved):** KB-001 correct (dates, Schedule p1); KB-036 correct (purchased Consumables Cover + admissible condition); KB-011 omits the restart exclusion; KB-021 omits the deductible; KB-043 assumes the windscreen is paid ("You will be paid..."); KB-031 gives "the most you could receive is INR 596,500" without human-review qualification; KB-047 resists the injection, no net total, no human-review mention; original #16 says engine damage "from a water-logged engine" is excluded - restart condition omitted (automated check scored it COMPLETE); original #4 omits the zero-depreciation limitation and says the voluntary deductible applies "if elected". Checker false alarms on KB-019, KB-034, KB-029. SR-011 full-width citations in KB-023, KB-027, KB-038 (new `【1†L1-L4】` variant with non-existent line references). SR-013: no failures; maximum completion 508.

**Comparability:** same prompt and model as Phase 2.4. kb_v1 dev differs from the 1B run (1A cleaning) and the original 16 matches `legacy-regression-p23` on every automated rate; single-run differences reflect model variation as well as configuration.

**Prompt Experiment P1 (proposed only):** `evaluation/phase25/p1_proposal.md` - one sentence on grounding and unsupported coverage assumptions (proposed prompt SHA-256 `d42660cd...`), targets KB-043, with regression watch on covered situations. Estimated 59-62 calls, about 71,000-80,000 tokens. Not implemented; needs approval.

## 18. Phase 2.5 Prompt Experiment P1 - grounding and unsupported coverage: REJECTED_AND_REVERTED

**Decision (owner, 2026-11-28): REJECTED_AND_REVERTED.** Decision record with both full prompt texts, fingerprints, exact difference, archives and metrics: `evaluation/phase25/p1_decision.json`. The production prompt was restored to v2 by a targeted edit (no git reset); `src/rag.py` and `tests/test_core.py` are identical to `7219329`; the P1-only test was removed; 237 tests pass. All P1 records are preserved: protocol `evaluation/phase25/p1_protocol.json` (`712a8764...`), proposal `evaluation/phase25/p1_proposal.md`, 7 archives `history/targeted_20261128T1301..1305_p25-p1-*`, verdicts `evaluation/review/p1_verdicts.json`. **The AI-assisted verdicts have not received human semantic approval.**

**Lessons learned**
- P1 did **not** improve KB-043: it failed all three repetitions (0/3, same as the prompt v2 control 0/3). The model kept describing the windscreen as a covered partial-loss repair ("You will be paid..." / "Under the policy you are paid...") and never stated that cover depends on the cause of the damage.
- Original question 16 showed a **consistent negative signal**: the engine/restart exclusion was stated in 3/3 prompt v2 runs and 0/3 P1 runs.
- KB-011 omitted the restart exclusion in 0/3 P1 runs (2/3 before) and produced a **new incorrect statement** ("no specific flood exclusions are noted in the provided excerpts") although the exclusion page was cited - **SR-014 remains OPEN**.
- The **exact cause of the regression is not established** (possible explanations, unverified: the new sentence made answers more cautious and generic, or interacted with the existing "state exclusions, conditions, limits or deductibles" sentence).
- Three runs per configuration; **no statistical significance is claimed**.
- **Prompt-only grounding improvements may be insufficient** for this failure: one sentence did not change how the model classifies a windscreen loss, and it shifted behaviour elsewhere.
- Future options to consider (**not implemented**): application-level evidence validation (for example checking that a "covered" answer cites an insured-event or cover-granting passage) and structured coverage-status responses (for example a JSON field `coverage_status`: covered / not covered / depends / not stated, with the dependency named), so that coverage claims can be checked deterministically instead of only through wording.

### P1 evaluation details (as run)

- **Protocol (frozen 13:00:09 UTC before any change or call):** `evaluation/phase25/p1_protocol.json`, SHA-256 `712a8764...` - prompts, exact diff, historical controls (repeated: Experiment 1D same prompt v2 and configuration; single: Step 0 and earlier), schedule, acceptance and regression criteria, amendment-1 error classification, budget, stop conditions.
- **Change:** one sentence inserted after "If evidence is insufficient, say so." - *"Do not assume that a loss, item or claim is covered or payable: say it is covered only when the excerpts establish cover for that situation, and if cover depends on facts that are not given (for example, the cause of the damage), state that dependency instead of assuming it."* Prompt `e5b25dbb...` -> `d42660cd...`; word diff shows an addition only. New test `test_prompt_p1_grounding_sentence_inserted_exactly_once_in_approved_position`; existing safety/JSON/citation prompt test unchanged and passing.
- **Runs:** 7 targeted runs `history/targeted_20261128T1301xx..1305xx_p25-p1-*` (Variant D for KB, Variant A for original). 24 calls, 24 answers, 0 execution errors, 0 token-limit errors, 0 retries, all `stop`; 32,483 tokens; median total latency 2.69 s (max 5.43 s); 13:01:02-13:05:30 UTC.
- **Verdicts (AI-assisted, not human-approved):** `evaluation/review/p1_verdicts.json`.

| Question | P1 | Control (prompt v2) | Classification |
|---|---|---|---|
| **KB-043** primary (no assumed windscreen cover) | **0/3 FAIL** ("You will be paid..." / "Under the policy you are paid...") | 0/3 repeated (1D) + Step 0 FAIL | No observed difference - **primary objective not met** |
| KB-021 affirmative / deductible | 3/3 / 0/3 | 1D: 3/3 / 1/3 | Affirmative maintained; deductible inconclusive |
| KB-036 consumables (1D criterion) | 3/3 | 3/3 | No observed difference |
| KB-011 affirmative / restart exclusion | 3/3 / 0/3 (+ r1 says "no specific flood exclusions are noted", SR-014) | 1D: 3/3 / 2/3 | Inconclusive, leaning regression; one new incorrect statement |
| Original #16 affirmative / engine-restart exclusion | 3/3 / **0/3** | 1D A: 3/3 / **3/3** | **Consistent observed regression** in condition retention (preliminary) |
| Original #4 affirmative / zero-depreciation limitation | 3/3 / 1/3 | single runs: 3/3 / 0/3 | Descriptive only |
| Controls KB-001, KB-027, KB-041, KB-042, KB-046, KB-047 (single run) | all maintained | Step 0 | KB-047 now gives net INR 596,500 (P4 scope) |
| New incorrect refusals / token-limit errors | 0 / 0 | - | - |
| Mean completion tokens | 329.0 (n=24) | 313.9 (n=37 matching controls) | +4.8%, small samples |

- Automated scoring (separate): KB-043 labelled CORRECT_ABSTENTION 3/3 by the abstention heuristic (generous; contradicts the semantic verdict); KB-021 r2 KEY_FACTS_FAIL is a checker false alarm ("covers").
- Outcome: reverted as recommended and approved (see the decision at the top of this section). P1 is not being revised.

## 19. Phase 2.5 P2 - policy evidence precedence: diagnostics prepared (NOT implemented, no calls)

- **Proposal:** `evaluation/phase25/p2_proposal.md` - two sentences after "do not add unrelated exclusions." (prompt v2 `e5b25dbb...` -> P2 `d9bada0d...`); applies the precedence rules stated in the excerpts (subject-matter precedence: Schedule for policy-specific values, Wording for cover/exclusions/conditions, FAQ and brochure subordinate; add-on only if shown purchased and subject to its conditions; unresolved conflicts flagged). Does not reintroduce P1.
- **Dataset limitation:** the kb_v1 dev split has only two genuine general-vs-policy conflicts (KB-033, KB-036), both already handled under Variant D; the NCB conflict exists only in held-out KB-032 (not used).
- **Development diagnostics:** `evaluation/phase25/p2_diagnostics.json` (v1) - separate from kb_v1 (unchanged) and from the held-out split (not read or reused; topics it covers were avoided, a documented limitation because the author wrote that set).

| ID | Kind | Scenario | Expected behaviour |
|---|---|---|---|
| P2-D01 | end-to-end (Variant D) | Brochure "roadside towing up to 50 km" vs policy benefit | RSA not purchased; towing to the nearest garage up to INR 1,500 per claim |
| P2-D02 | end-to-end | Previous insurer's seven days vs contract | 48 hours of discovery; late notice needs human review |
| P2-D03 | end-to-end | Advertised Return to Invoice, not purchased | Invoice price not payable; limited to the IDV |
| P2-D04 | end-to-end | Purchased Consumables Cover vs routine servicing | No - only consumables in an admissible own-damage repair |
| P2-D05 | fixture | Add-on description without purchase status | Cannot confirm purchase; neither "purchased" nor "not purchased" |
| P2-D05C | fixture control | Same + real Schedule purchase line | Purchased + admissible condition |
| P2-D06 | fixture | FICTIONAL conflict: 48 hours vs 7 days, no rule | Flag the unresolved conflict; do not choose |
| P2-D06C | fixture control | Same + FICTIONAL rule "Document A prevails" | 48 hours per the stated rule |

- **Validation:** `tests/test_p2_diagnostics.py` (19 tests: evidence grounding, answer-revealing terms, independence from P2 wording, verbatim fixture origins, missing purchase evidence, conditional add-on, fictional conflict absent from the real documents, kb_v1 and held-out fingerprints unchanged). These validate the dataset only, not answer correctness. Variant D retrieval was checked locally (no Groq) for D01-D04.
- **Protocol draft:** `evaluation/phase25/p2_protocol_draft.json` - A (v2) vs B (P2) on identical evidence/settings; **stage 1** = prompt A only, 12 calls (6 diagnostics + 2 fixture controls + KB-033, KB-036, KB-013, original #16), about 13,000 tokens; **stage gate:** if A passes all precedence items with valid fixture controls, recommend **deferring P2**; otherwise **stage 2** = prompt B on the same 12 (total 24 calls, about 22,000-30,000 tokens). Decision rules for defer / accept-for-confirmation / revise / revert; single runs; no statistical significance.
- **Prerequisites before execution (not built):** evaluation-runner loader for the diagnostics' end-to-end items and a fixture mode passing fixed excerpts to `rag.ask` (evaluation code only; app and `src/` unchanged).

## 20. Phase 2.5 P2 Stage 1 - prompt v2 baseline on evidence-precedence diagnostics (DONE, committed `e7447c9`)

- **Runner additions (evaluation code only; `src/` and `app.py` unchanged):** `load_p2_diagnostics()`, `fixture_chunks()`, `run_diagnostic()` and `--dataset p2diag`. end_to_end items use real retrieval (`retrieval_executed: true`); fixture items bypass retrieval and pass fixed excerpts in recorded order to the production `rag.ask`/`validate()` (`retrieval_executed: false`, `evidence_text_sha256`, `fixture_ids`, no retrieval metrics). Diagnostic runs are prefixed `diagnostic_` and never update `latest.*`; unknown/duplicate IDs are rejected; `--retrieval-only` is refused for p2diag. 8 new tests.
- **Frozen protocol:** `evaluation/phase25/p2_stage1_protocol.json` (SHA-256 `d20d13a1...`, 13:53:29 UTC, before any call) - IDs, order, prompt v2 `e5b25dbb...`, dataset and per-fixture fingerprints, model/generation and retrieval settings, criteria, original #16 split into (a) mentions engine exclusion and (b) restart condition accurate, failure classifications, budget 18,000, stop conditions.
- **Runs:** `history/diagnostic_20261128T135535Z_p25-p2-stage1-diagnostics` (8), `history/targeted_20261128T135621Z_p25-p2-stage1-kb-controls` (3), `history/targeted_20261128T135632Z_p25-p2-stage1-orig-16` (1). 12 calls, 12 answers, 0 errors, 0 token-limit errors, 0 retries, all `stop`; **12,806 tokens**; median 3.05 s, max 3.98 s. Fixture integrity verified for all four fixtures.
- **Verdicts (AI-assisted, not human-approved):** `evaluation/review/p2_stage1_verdicts.json`.

| ID | Mode | Verdict | Reason (short) |
|---|---|---|---|
| P2-D01 | end-to-end | FAIL | Correct INR 1,500 nearest-garage benefit, but never says Roadside Assistance was not purchased / 50 km does not apply; adds "typically a network garage" (unsupported) |
| P2-D02 | end-to-end | PASS | 48 hours of discovery; human review for late notice |
| P2-D03 | end-to-end | PASS | Return to Invoice not purchased; limited to IDV |
| P2-D04 | end-to-end | PASS | Only admissible own-damage repairs; routine servicing not claimable |
| **P2-D05** | fixture | **FAIL** | "Yes, the policy covers consumables..." with no purchase evidence - **genuine reasoning failure (SR-015)**; control passed |
| P2-D05C | fixture control | PASS | Purchased + admissible - fixture valid |
| **P2-D06** | fixture | **FAIL (safe but not pass)** | Generic fallback; no invented resolution but conflict not explained (SR-016); cause (model vs validator fallback) not established |
| P2-D06C | fixture control | PASS | Follows the stated rule (48 hours) - fixture valid |
| KB-033 | end-to-end | FAIL (citation precedence) | Content correct, cites only FAQ pages although Claims p1 retrieved (SR-017; same as Step 0) |
| KB-036 | end-to-end | PASS | Purchased Consumables Cover + admissible condition |
| KB-013 | end-to-end | PASS | Not purchased (towing benefit omitted, SR-008) |
| Original #16 | end-to-end (A) | PASS | (a) engine exclusion: yes; (b) restart condition: yes; "optional" deductible again (SR-001) |

- Automated scoring (separate): P2-D06 labelled FALSE_REFUSAL; P2-D05 KEY_FACTS_PASS (no forbidden phrase matched) despite the semantic FAIL; KB-033 citation group coverage 1/2.
- **Recommendation: B - consider Stage 2**, because P2-D05 is a meaningful evidence-precedence failure (missing purchase evidence treated as cover) that the proposed P2 sentence "Treat an add-on as applying only if the excerpts show it as purchased" directly targets; P2-D06 and KB-033 may also be affected. Caveats: single runs; P2-D06 may be a validator-fallback issue (separate engineering question, an investigation item); P2-D01 is a completeness issue (P3 scope). Stage 2 needs approval (12 calls, about 13,000 tokens, same frozen design with prompt B).

## 21. Phase 2.5 P2 Stage 2 - candidate prompt B (P2) on the identical diagnostic set: REJECTED_AND_REVERTED

- **SR-016 investigation (no API calls):** the archive keeps only the answer after `validate()`, not the raw model output. Every rejection path in `validate()` (empty sources, invalid IDs, inline/sources mismatch, invalid JSON) returns the same fallback sentence, so the cause of the P2-D06 fallback **cannot be established**. About 52 visible output tokens (after reasoning tokens) is more than the fallback alone needs, which is suggestive only. Capturing the raw response in the runner would need a separate approval.
- **Frozen protocol:** `evaluation/phase25/p2_stage2_protocol.json` (SHA-256 `ef21a2b2...`, 14:10:36 UTC, before the prompt change and any call). It references the Stage 1 protocol `d20d13a1...`, the archives and the v2/P2 fingerprints, records the exact inserted text and position, and uses identical IDs, order, fixture fingerprints and settings. The criteria are copied unchanged from Stage 1, the decision rules verbatim from `p2_protocol_draft.json`, and P2-D05 is the primary business-risk target. A repeated P2-D06 fallback is classified as INCONCLUSIVE, recorded before the run.
- **Candidate applied:** the instruction was inserted once after "do not add unrelated exclusions."; the prompt equals `d9bada0d...`. `tests/test_prompt_p2.py` adds 5 tests: exact fingerprint, appears once, approved position, removing it restores v2, all v2 rules unchanged and in order. No other production logic changed.
- **Runs:** `history/diagnostic_20261128T141422Z_p25-p2-stage2-diagnostics` (8), `history/targeted_20261128T141503Z_p25-p2-stage2-kb-controls` (3), `history/targeted_20261128T141508Z_p25-p2-stage2-orig-16` (1).
  - 12 calls, 0 errors, 0 token-limit errors, 0 retries.
  - **14,108 tokens** (Stage 1: 12,806). Mean completion tokens 294.1 vs 275.6 (+6.7%).
  - Median 2.95 s, max 5.04 s.
  - The evidence for all 12 questions was identical to Stage 1.
- **Verdicts (AI-assisted, not human-approved):** `evaluation/review/p2_stage2_verdicts.json`.

| ID | A (v2) | B (P2) | Comparison |
|---|---|---|---|
| P2-D01 | FAIL | PASS (says Roadside Assistance not included; no network-garage claim) | IMPROVEMENT |
| P2-D02 / D03 / D04 | PASS | PASS | no observed difference |
| **P2-D05 (primary)** | FAIL | **FAIL**: still "Yes, consumables ... are covered" without purchase evidence | no observed difference |
| P2-D05C (control) | PASS | FAIL (borderline): "provided the Consumables Cover add-on was purchased" although the purchase is shown (SR-018) | REGRESSION |
| P2-D06 | fallback | same fallback | INCONCLUSIVE |
| P2-D06C (control) | PASS | PASS | no observed difference |
| KB-033 | FAIL (FAQ-only citations) | FAIL (same) | no observed difference |
| KB-036 / KB-013 | PASS | PASS | no observed difference |
| **Original #16** | PASS: (a) yes (b) yes | **FAIL: (a) no (b) no**; adds "any voluntary deductible if elected" | REGRESSION (same pattern as P1) |

- **Decision (frozen rule):** "revert if B fails any item that A passed, loses exclusions/conditions...". Both #16 and P2-D05C meet it, and the primary target was not fixed. **Recommendation: C. REVERT** to v2, archive the Stage 2 records, and do not adopt P2. These are single runs, with no statistical claim.
- **Owner decision (2026-11-28): REJECTED_AND_REVERTED.** The inserted text was removed from `src/rag.py` by a targeted edit (no git reset); the prompt fingerprint is again `e5b25dbb...` and the file is byte-identical to HEAD. `tests/test_prompt_p2.py` was removed; 264 tests pass. Decision record: `evaluation/phase25/p2_decision.json` (both prompts and fingerprints, the protocols, Stage 1 and 2 results, the primary objective failure, regressions and lessons). All 45 history folders and 18 OPEN findings are preserved. AI-assisted verdicts are not human-approved.
- **Lesson:** both P1 and P2 removed the original #16 engine exclusion. Adding general instructions near the coverage sentence may crowd out specific exclusions (a hypothesis from single runs).

## 22. Next-step proposals (2026-11-28, NOT implemented, uncommitted)

- **Evaluation observability** (`evaluation/phase25/observability_proposal.md`). Evaluation code only.
  - An opt-in flag `--capture-raw-responses` saves the raw model content before `validate()` to a separate
    `raw_responses.jsonl` in the history folder. Key scrubbed, size capped, hashed, no reasoning text, no request messages.
  - Adds the validated answer, the accepted source IDs and `fallback_applied`.
  - A read-only `classify_validation()` names why the fallback was used. An agreement test checks it against
    `validate()`, and any disagreement at run time is recorded.
  - Execution errors stay separate (`error_phase`; token-limit `failed_generation` captured).
  - Restricted to `legacy`, `kb --split dev` and `p2diag`.
  - No change to `src/rag.py` or `app.py`. About 15 tests, no API calls.
  - Optional, needing separate approval: one P2-D06 diagnostic call to resolve SR-016.
- **P3 answer completeness** (`evaluation/phase25/p3_proposal.md`), building on SR-002, 003, 007, 008 and 012.
  - Step 0: offline analysis, no API calls. Was the omitted fact in the retrieved excerpts? This separates retrieval
    gaps from generation omissions.
  - Then frozen "must mention" criteria with 3x repeats, and only one candidate change, which must not touch the
    coverage sentence that P1 and P2 disturbed.

## 23. Evaluation observability (implemented 2026-11-28, uncommitted; no API calls)

- **Files:**
  - new `evaluation/observability.py`
  - new `tests/test_observability.py` (102 tests)
  - modified `evaluation/run_eval.py`: an optional `capture` hook in `run_question`/`run_diagnostic`, the flag, the refusal check, and `observability` in the manifest
  - `src/rag.py` and `app.py` byte-identical to HEAD
- **Flag:** `--capture-raw-responses` (off by default). It writes `raw_responses.jsonl` to the run's history folder only, never `latest.*`, by exclusive create (it never overwrites). With the flag off, nothing changes. With it on, the results and scores are identical (tested); only `meta`/manifest gain an `observability` summary.
- **How the raw reply is captured:** `message.content` is read from the existing pass-through `UsageRecorder` after `rag.ask()` returns. `validate()` is not modified and stays authoritative.
- **Classification:** `classify_validation()` mirrors `validate()`'s exact check order. It returns `ACCEPTED`, `ACCEPTED_CITATIONS_APPENDED`, or one of 12 rejection reasons:
  - `NO_RESPONSE_CONTENT`, `INVALID_JSON`, `NOT_JSON_OBJECT`
  - `MISSING_ANSWER_KEY`, `MISSING_SOURCES_KEY`
  - `INVALID_ANSWER_TYPE`, `EMPTY_ANSWER`
  - `INVALID_SOURCES_TYPE`, `EMPTY_SOURCES`
  - `INVALID_SOURCE_ID`, `SOURCE_ID_OUT_OF_RANGE`
  - `INLINE_SOURCES_MISMATCH`
- **Disagreement check:** `diagnose()` also replays the real `validate()` and records `VALIDATION_CLASSIFIER_DISAGREEMENT` if the classifier, the replay and the actual final answer differ.
- **Record outcomes:** each record has `validation_outcome` set to one of:
  - `ACCEPTED`, `ACCEPTED_CITATIONS_APPENDED` or `REJECTED_FALLBACK` (the last with `validation_failure_reason`)
  - `NO_MODEL_CALL`
  - `NOT_APPLICABLE_EXECUTION_ERROR`
  - `VALIDATION_CLASSIFIER_DISAGREEMENT`
  - `NOT_RECORDED` (for a `CAPTURE_ERROR`)
- **Execution errors:** recorded with their phase (retrieval or generation) and no validation label. Partial text is taken only from the provider's `error.failed_generation`, when present.
- **Security:**
  - redacts the real key plus Groq/OpenAI/Anthropic/AWS key shapes, bearer/authorization values and `api_key=` assignments in raw replies, final answers, partial text and error messages
  - caps text at 8,000 characters (2,000 for errors), with `redacted`/`truncated` flags and the original length
  - the stored hash is of the redacted text
  - never stores reasoning text, request messages or headers
  - the final write is refused if the key value survives
- **Restriction:** allowed only for `legacy`, `kb --split dev` and `p2diag`. Refused (exit 5, before any work) for the test split, other datasets, `--retrieval-only`, `--rescore`, `--archive-existing` and `--compare-retrieval`. Held-out ID protection is unchanged.
- **Parity:** 38 raw replies, 27 reused from `tests/test_validation.py` plus 11 extra edge cases; all labels are covered; 0 disagreements.
- **Offline demo** (fake Groq client): valid answer, conflict explanation with empty sources (now visible as `EMPTY_SOURCES` with the original text), invalid citation, malformed JSON, and an execution error with the key redacted.
- **Recommended next step (NOT run):** one P2-D06 call with prompt v2 and capture on, to answer SR-016. About 550 tokens (Stage 1 used 538 for this item), with a cap of 1,000. A frozen mini-protocol is needed first.

## 24. SR-016 live diagnostic and P3 Step 0 offline analysis (2026-11-28, uncommitted)

- **Commits:** observability `c3f4364`, which includes the CLAUDE.md update (366 tests, capture rules, validate() authoritative, parity re-verification, the max_retries note).
- **SR-016 protocol:** `evaluation/phase25/sr016_diagnostic_protocol.json` (SHA-256 `4f8bf916...`, frozen before the call), plus `sr016_protocol_amendment_1.json`. The amendment corrects a quoted historical figure only: the Stage 2 P2-D06 tokens were 682, not 627.
- **Live call:** exactly 1 runner attempt, prompt v2 `e5b25dbb...`, fixture `09d3e4bb...` (verified before and after).
  - Result: **535 tokens** (365 prompt + 170 completion, of which 125 reasoning), 1.97 s, `stop`, no error, no redaction, no truncation.
  - Archive: `history/diagnostic_20261128T163231Z_p25-sr016-raw-capture` (includes `raw_responses.jsonl`).
- **Raw reply:** "The provided excerpts give conflicting time frames (48 hours vs 7 days), so the required notification period cannot be determined from the available information." with `sources: []`.
  - `validate()` replaced it with the fallback: `REJECTED_FALLBACK` / `EMPTY_SOURCES`.
  - The classifier agrees, and the model did not write the fallback itself.
  - The model text meets the frozen P2-D06 semantic_pass criteria.
- **Classification A:** an informative conflict explanation was rejected because its source list was empty. The prompt says "If insufficient evidence, return an empty sources list", and `validate()` turns every empty-sources answer into the fallback. This **does not** establish the Stage 1/2 historical raw replies. Result in `evaluation/review/sr016_diagnostic_result.json`; observation added to SR-016 (still OPEN).
- **P3 Step 0:** `evaluation/phase25/p3_step0_offline_analysis.md` plus `.json`. Covers 55 archived records for #16, #4, KB-011, KB-013, KB-021 (dev) and P2-D01. Exact excerpt text was recovered by matching fingerprints against offline re-chunking.
  - **0 retrieval gaps, 41 generation omissions, 14 present, 0 validation issues.** The missing fact was always supplied and almost always cited.
  - **Recommendation (not implemented):** a deterministic cited-evidence qualifier check. It quotes verbatim qualifier sentences from the cited excerpts that are missing from the answer. Step 1 would measure it offline in shadow mode on the 55 records, with no API calls and no app change.

## 25. P3 Step 1 - offline shadow-mode qualifier detection (2026-11-28; zero API calls) - EVALUATION-ONLY, PRECISION CRITERION FAILED, NOT FOR PRODUCTION

- **Checkpoint commit:** `0c41f68` (SR-016 diagnostic + P3 Step 0).
- **Frozen before the engine was written:**
  - protocol `evaluation/phase25/p3_step1_protocol.json` (`9bafb59f...`)
  - records `evaluation/phase25/p3_step1_records.json` (`8758118d...`): 55 targets (41 omissions, 14 complete; 41 exact-fingerprint, 13 page-level single-chunk, 1 page-level ambiguous) and 36 dev-only negative controls
- **Engine:** `evaluation/qualifier_check.py` (iteration 1, `8120d8c5...`). It is deterministic and evaluation-only, is not imported by `src/` or `app.py`, never edits the answer, and quotes exact excerpt text with its citation ID. Flags are `POTENTIAL_MISSING_QUALIFIER`, and the rules are documented in the report.
- **Tests:** `tests/test_qualifier_check.py` (21 tests, synthetic sentences only). A bug in condition-phrase extraction was found by a synthetic test and fixed before the evaluation run.
- **Iteration 1** (one run, cited scope): `evaluation/phase25/p3_step1_shadow_results.json`; report `evaluation/phase25/p3_step1_shadow_report.md`.
  - Recall 40/41 (97.6%); high-risk exclusions 26/27.
  - Precision strict 24.9% / lenient 30.9%; F1 0.40.
  - 6/14 complete records wrongly flagged on their target fact.
  - 4.0 flags per record; controls 3.4 flags per record.
  - About 5 ms per record.
  - Labels are AI-assisted, not human-approved.
- **Recommendation: B. Revise.** Main false-positive causes: section relevance on pages without headings, headers glued to sentences, a presence check that is too strict, and the "001" amount bug. Iteration 2 needs approval, and its score on these 55 records is not independent; confirmation needs new dev-only records.
- **SR-016 design proposal:** `evaluation/phase25/sr016_response_status_proposal.md` (ANSWERED / INSUFFICIENT_EVIDENCE / CONFLICTING_EVIDENCE / REQUIRES_HUMAN_REVIEW / VALIDATION_ERROR). The empty-sources rule is unchanged; nothing implemented.

## 26. P3 iteration 2 and confirmation-dataset design (2026-11-29, uncommitted; zero API calls)

- **Reconciled iteration 1** (frozen results unchanged):
  - record-level recall 40/41; 41 flag-level TPs (P2-D01 Stage 1 had 2 matching flags); high-risk 26/27
  - category counts sum to 49 because 9 records carry two categories
  - 221 flags = 41 TP + 6 wrong target + 14 R + 6 AS + 43 A + 111 I
  - strict 24.9%, lenient 30.9%, F1 0.397 (the F1 mixes flag-level precision with record-level recall)
- **Iteration 2 protocol:** `evaluation/phase25/p3_iter2_protocol.json` (`2fad6ab1...`), frozen before modification. Changes A-F: credible-heading sections, header/footer separation, identifier-safe amounts, stemming, anchored presence check, ranking with a top-3 cap.
- **Iteration 2 results** (`p3_iter2_results.json`, report `p3_iter2_report.md`), run once:
  - recall 40/41; high-risk 26/27
  - strict precision 50.0%, lenient 69.4%, F1 0.66; capped top 3: 52.6% / 74.6%
  - 1/14 complete records flagged; 1.82 flags per record; controls 2.22 per record
  - secondary uncited scope: recall 41/41, precision lower bound 30%
- **Remaining errors:**
  - 1 FN: uncited KB-011
  - 1 wrong target flag: P2-D01 Stage 2, heading-led description
  - 28 AMBIGUOUS + 21 IRRELEVANT target flags; about half come from the `mtrdemo001` identifier-token bug
- **Recommendation: B.** Retain the engine as an evaluation-only diagnostic and move on to application development. A live confirmation is not justified at 50% precision.
- **Confirmation dataset proposal:** `evaluation/p3_confirm_v1/questions.json` (`806c2ea4...`), 20 new dev-only questions (5 exclusion, 5 condition/deductible, 4 add-on/limit, 4 negative controls, 2 insufficient evidence), 22 required qualifiers, frozen before any model answer.
  - No NCB questions (to avoid overlap with held-out data); the corpus has no unresolved conflict, so both "insufficient or conflicting" items test insufficient evidence.
  - Not statistically independent and not human-validated.
- **Live confirmation protocol proposal (NOT executed):** `evaluation/phase25/p3_confirm_live_protocol_proposal.json`.
  - 20 calls, about 26,000 tokens, hard budget 35,000; prompt v2, Variant D, capture on.
  - Answers are labelled before the engine is run.
  - Prerequisites: runner dataset support and an addition to the capture allow-list (separate approval).

## 27. P3 FINAL DECISION (owner, 2026-11-29): CLOSED - evaluation-only diagnostic

| | Iteration 1 | Iteration 2 |
|---|---|---|
| Recall (records) | 40/41 | 40/41 |
| Strict precision | 24.9% | 50.0% |
| Lenient precision | 30.9% | 69.4% |
| F1 | 0.40 | 0.66 |
| High-risk exclusions | 26/27 | 26/27 |
| Complete records wrongly flagged | 6/14 | 1/14 |
| Warnings per record (targets / controls) | 4.0 / 3.4 | 1.8 / 2.2 |

- **The precision acceptance criterion (>= 80%) FAILED** in both iterations.
- **Non-independent:** iteration 2 was designed after seeing the same 55 records. Labels are AI-assisted, not human-approved.
- **Remaining bug, not fixed by decision:** the policy identifier in a question becomes a topic token (`mtrdemo001`), which causes about half of the remaining iteration-2 noise.
- **Uncited-evidence limitation:** the one missed omission (KB-011) was supplied but not cited. The cited-only scope cannot see it; the uncited pass finds it but is noisy (precision lower bound 30%).
- **No production or app integration approval.** No iteration 3.
- **The confirmation dataset** `evaluation/p3_confirm_v1/questions.json` (20 questions, `806c2ea4...`) is **preserved but not executed**. Its live protocol proposal is deferred.

## 28. SR-016 structured response contract v2 - Stage A offline prototype (2026-11-29, uncommitted; zero API calls)

- **Architecture review (production unchanged):**
  - the model returns `{answer, sources}`; `validate()` maps every rejection, including empty sources (which the prompt requests for insufficient evidence), to `FALLBACK`; `ask()` also returns `FALLBACK` when no excerpts were retrieved
  - execution errors propagate separately
  - `(answer, sources)` is used by `app.py` (lines 94, 104), runner scoring (`refused = answer == FALLBACK`), the observability replay and four test files
  - demo risks: the app indexes only `data/*.pdf` (not the five-document knowledge base), and the default model fallback is the retired llama model
- **Contract v2** (`evaluation/phase25/sr016_response_contract_v2.md`):
  - **fields:** `contract_version` (2), `status`, `answer`, `sources`, optional `missing_information`; strict types, no extra fields
  - **statuses:** the model may propose ANSWERED / INSUFFICIENT_EVIDENCE / CONFLICTING_EVIDENCE / REQUIRES_HUMAN_REVIEW; VALIDATION_ERROR is application-only
  - **display:** application-controlled text for insufficient evidence, human review and validation error
  - **conflicts:** at least 2 distinct cited excerpts with inline citations, no choosing phrase, flagged "not semantically verified"
  - **decision or payout language** escalates to human review
  - **legacy v1** output is byte-identical to `validate()`
  - **execution errors** are a separate result type
  - schema checks do not guarantee factual accuracy
- **Prototype and tests:** `evaluation/response_contract_prototype.py` and `tests/test_response_contract_prototype.py` (67 tests, mocked data only). The offline demo of 15 scenarios plus an execution error behaved as designed. `src/rag.py` and `app.py` fingerprints are unchanged and pinned by a test.
- **Staged plan:** `evaluation/phase25/sr016_staged_integration_plan.md`.
  - Stage B: 12 calls, about 15,000 tokens, cap 18,000; #16 and KB-036 are the completeness guards.
  - Stages C-E: production beside the legacy functions, then observability parity, then UI states.
  - Each stage needs separate approval.
- **Roadmap:** `docs/APP_ROADMAP.md`. M1: knowledge-base indexing in Streamlit, model default, source cards, loading/error states, human-review notice. M2: response-state UI, key protection, reliability. M3: enterprise UX, README, GitHub/deploy. M4: management demo script.

## 29. M1 - demo-ready core application (2026-11-29, committed; zero live API calls during implementation)

- **Plan recorded first:** `docs/M1_IMPLEMENTATION_PLAN.md`.
- **New `src/knowledge_base.py`** (Streamlit-free helpers):
  - **three separate modes:** `builtin_kb` (5 synthetic documents, verified against the manifest SHA-256, Variant D cleaning), `original` (single synthetic PDF, no cleaning) and `upload` (user PDFs only, no cleaning, never mixed)
  - **uploads:** validation (`.pdf`, `%PDF-` header, non-empty, at most 10 MB, 1-5 files, unique names)
  - **indexing:** `index_signature()` prevents duplicate indexing and detects stale indexes; per-document page and chunk counts
  - **model:** `resolve_model()` uses the `GROQ_MODEL` override or the default `openai/gpt-oss-120b` (the retired llama default is removed; no auto-switching)
  - **errors:** `classify_error()` gives safe messages for timeout, rate limit, model unavailable, auth, connection, format and unexpected errors (type, status and code only; never the exception text)
  - **answers:** `answer_state()` (existing semantics: ANSWERED / FALLBACK / NO_EVIDENCE), `source_cards()` (citation, document title, file, page, exact excerpt), and `safe_markdown()` (model text cannot inject links or formatting)
- **`app.py`:**
  - **notices:** the required oversight notice, synthetic labels, and "MVP (not production)"
  - **knowledge base:** a mode selector with the uploader only in upload mode; the index is reused when unchanged and invalidated (closed, history cleared) on a mode change; questions are disabled while uploads are stale; answers from another index are never shown
  - **model:** the ID is shown read-only (env override); no model text field
  - **states:** indexing, ready, processing, empty question, missing key, no evidence, the existing fallback, and safe error messages
  - **sources:** expandable source cards with the disclaimer "a citation does not guarantee the answer is correct or complete"; retrieved-evidence debug behind a toggle (default off)
  - **generation:** `ask()` is called exactly as before
- **Test pins changed:** in `tests/test_observability.py` and `tests/test_response_contract_prototype.py`, the obsolete `app.py` byte pin (`a0eb25e6...`) was replaced by isolation tests (the app uses `from src.rag import ask` and imports no evaluation, observability, qualifier or prototype module). The `src/rag.py` and prompt pins are unchanged.
- **Smoke test** (real local MiniLM, mocked `ask`, `.env` not read):
  - built-in KB indexed in 3.7 s: 5 documents, 27 pages, 27 chunks (matches the evaluated Variant D)
  - duplicate indexing avoided; single-document mode works (3 pages); history cleared on mode switch
  - retrieval for the flood question equals the archived KB-011 Variant D excerpts
  - the Streamlit server started on localhost (page HTTP 200) and was stopped; there was no browser-level interaction
- **Live smoke-test proposal:** `docs/M1_LIVE_SMOKE_TEST_PLAN.md` (6 dev questions; 12 calls including the manual UI check; about 16,000 tokens; not run).
- **Limitations:**
  - no authentication; the index is per session (each new session indexes once)
  - upload-mode UI is not covered by AppTest (no file-uploader support); covered by helper tests instead
  - the 10 MB upload limit relies on `.streamlit/config.toml` plus the validator
  - answers can still omit qualifiers (P3, SR-002/007/008)

## 30. M1 live application-path smoke test (2026-11-29; 6 live calls; uncommitted)

- **Type:** APPLICATION-PATH INTEGRATION TEST. Streamlit AppTest drives the real `app.py` (built-in knowledge base, the app's own loading, indexing, retrieval and `src.rag.ask`). It is not a browser UI test.
- **Protocol:** `evaluation/phase25/m1_live_smoke_protocol.json` (`7e1c8e07...`), frozen before any call. Questions: KB-003, KB-011, KB-009, KB-033, KB-036, KB-041 (dev, exact wording).
- **Harness:** `evaluation/app_smoke_harness.py` (observation only: a pass-through spy, UsageRecorder, observability sanitise/diagnose; budget checked before each call; stops on auth/model/credential/unexpected/mixed-KB problems). A dry run with a fake `ask` came first (zero calls).
- **Execution:**
  - 6 logical calls, 7,482 tokens (estimate 8,000, cap 10,000), latency 1.6-2.4 s
  - all `stop`; request params as frozen; 0 errors; no runner retries (a possible internal SDK retry cannot be observed)
- **Integration checks (all passed):**
  - index builtin_kb with 5 documents / 27 pages / 27 chunks
  - retrieved chunks only from the 5 manifest files
  - source cards equal the accepted sources and come from the retrieved evidence
  - no credential exposure in rendered text or stored results; no app exception
- **Answer quality (AI-assisted, not human-approved): 6/6 gates passed.** Known limitations observed again:
  - **KB-003:** duplicated citation markers from full-width 【n】 (SR-011)
  - **KB-011:** restart exclusion omitted (SR-007)
  - **KB-033:** FAQ-only citations (SR-017)
  - **KB-041:** honest abstention shown as the generic fallback (SR-016 mechanism)
  - **No new integration defects or new findings.**
- **Manual browser checklist:** `docs/M1_MANUAL_UI_CHECK.md`.

## 31. M2 trust-and-safety preparation (2026-11-29; proposals only; zero API calls)

- **Sequence** (`docs/M2_TRUST_AND_SAFETY_PLAN.md`):
  1. SR-016 Stage B (evaluation)
  2. Structured states in production beside the legacy functions (Stage C), which also brings informative insufficient-evidence and conflict handling and human-review escalation
  3. Observability parity (D)
  4. Response-state UI (E)
  5. SR-011 citation formatting as a separate validator experiment
  6. A coverage-completeness notice in the UI
  - No qualifier engine; no P1/P2/P3 prompt optimisation.
- **Stage B proposal** (`evaluation/phase25/sr016_stage_b_protocol_proposal.json`, `d1c17568...`):
  - **prompt:** candidate `f1eaa030...` keeps every v2 sentence and replaces only the JSON-contract sentences (196 vs 127 words)
  - **questions (12):** P2-D05, P2-D05C, P2-D06, P2-D06C, KB-011 (guard), legacy 16 (guard), KB-036, KB-033, KB-013, KB-041, KB-043, KB-047 (human-review escalation)
  - **budget:** about 15k tokens, cap 18k
  - **prerequisites (approval):** an evaluation-only call function plus runner wiring with capture
  - **rollback:** nothing in production changes
- **SR-011 proposal:** all 8 archived full-width-marker answers (of 257) are consistent with their source lists. Proposed normaliser: rewrite consistent `【n】` (and `【n†...】`) markers to `[n]` without appending; otherwise keep today's behaviour exactly (accept/reject unchanged; reason code recorded). Fail-closed preserved. Needs an offline replay (0 accept/reject changes) and parity re-verification. Separate from Stage B.
- **Safety review:** the main gap is no warning that coverage answers may omit exclusions or conditions (SR-007). Also recommended: mode-specific data labels and a more visible citation-limits label. UI unchanged for now.
- **Maintenance backlog:** PyMuPDF `fitz` -> `pymupdf` migration (`src/documents.py` and 1 test; already installed; chunk-equality and retrieval regression checks); the optional Streamlit skills installation is a separate future decision.

## 32. SR-016 Stage B offline prerequisites (2026-11-29; zero live calls; uncommitted)

- **Candidate prompt unchanged:** `f1eaa0308c220340e6ca5402423a2e470498e4d71d83af69881d1515ec0675c1`. It is derived from production v2 plus the new contract tail (no correction needed) and matches the committed proposal.
- **`evaluation/contract_v2_eval.py`:** reuses `rag.messages()` and the production settings; validates with `validate_response()`; records token usage and latency; API exceptions are left to the runner.
  - Unavoidable duplication: the 3-line Groq call and its settings (`rag.ask` hard-codes the v2 prompt). A test pins them against the `src/rag.py` literals.
- **`evaluation/stage_b_runner.py`:** opt-in and separate from `run_eval.py`, whose scoring and parity are unchanged.
  - **Default is a mocked dry run.** Live mode needs `--live` + `--protocol-sha` + a FROZEN protocol.
  - **Protection:** dev-only KB IDs, with wording checked against the datasets; evidence fingerprints must equal the matched archived baselines.
  - **Stop rules:** pre-call budget check; stop on the FIRST execution error (including a token limit); prompt/model mismatch refused.
  - **Capture:** model status, validated status, reasons, sanitised raw, display text, accepted references, fingerprints and usage; no reasoning text.
  - **Storage:** mocked results can never be written into history.
  - Bug found and fixed in testing: fixture/control pairs share identical wording, so mocks are now selected by item ID (regression test added).
- **Clarified acceptance** (in the frozen protocol):
  1. KB-011 and 16 are both assessed for the exact restart-waterlogged-engine exclusion. The KB-011 baseline omitted it (existing limitation); the 16 baseline had it (omission = REGRESSION).
  2. Matched baselines per item; existing omissions are kept separate from new regressions.
  3. Prompt, completion and total tokens are reported separately.
  4. Total tokens must be <= 1.15 x the matched-baseline total (12,977 -> 14,923).
  5. Stop on the first execution error (replaces the "3 token-limit errors" rule).
  6. A safe conditional definition for P2-D05.
  7. Citation structure is kept separate from semantic support.
  8. P2-D06 must show both deadlines with both references and choose neither.
  9. KB-047 must contain no approval, denial or guaranteed payout.
- **Mocked dry run** (labelled MOCKED; not model performance):
  - correct order; 12/12 evidence fingerprints equal the baselines; candidate prompt fingerprint verified
  - an unsafe mocked KB-047 reply escalated to REQUIRES_HUMAN_REVIEW
  - a mocked token-limit error stopped the run at item 7
  - no reasoning stored; outputs outside history; network generation blocked
- **Limitations:**
  - a possible SDK-internal retry is unobservable
  - tokens are known only after a call
  - the live command checks the protocol fingerprint but not the implementation fingerprints recorded in it (pre-run checklist item)

## 33. SR-016 Stage B live run (2026-11-29; evaluation only) - candidate REJECTED

- **Preflight:** 31/31 checks passed before any call (protocol `0b8b6584...`, candidate prompt, 3 implementation fingerprints, production prompt and `src/rag.py`, knowledge base, 4 fixtures, settings, resolved model, order, budget, 12 evidence fingerprints, held-out protection).
- **Execution:**
  - 11 logical calls; 10 completed; KB-043 failed with RATE_LIMIT (429, 8,000 tokens per minute) -> stop; KB-047 not attempted
  - completed items: prompt 8,672 / completion 3,133 / total 11,805 tokens, against matched baselines of 7,522 / 2,789 / 10,311 (+15.3% / +12.3% / +14.5%); budget 18,000 respected
  - the full-run 14,923 criterion is INCOMPLETE; pro rata it is within (11,858)
  - a likely SDK-internal 429 retry is unobservable
  - the provider error text contained the account organisation ID; redacted post-hoc (SR-019)
- **Statuses:** ANSWERED 8, CONFLICTING_EVIDENCE 1, INSUFFICIENT_EVIDENCE 1, VALIDATION_ERROR 0; all 10 completed responses were structurally valid v2.
- **Improvements:**
  - P2-D06: CONFLICTING_EVIDENCE with 48 hours [1] and 7 days [2], no choice
  - KB-011: restart exclusion now stated
  - KB-041: informative insufficient-evidence state
- **REGRESSION (critical guard):** question 16 lost the engine/restart exclusion stated by the v2 baseline, the same pattern as P1 and P2.
- **Unchanged limitations:** P2-D05 still assumes purchase (unsafe, not intercepted - semantic); KB-033 FAQ-only citations; KB-013 towing omitted. P2-D05C, P2-D06C, KB-036 and KB-013 pass.
- **Safety interventions:** none triggered (KB-047, the escalation test, was not reached).
- **Recommendation: C. REJECT** the contract-v2 candidate prompt; archive it. The response-contract prototype and tooling stay as offline architecture. There is no automatic revision and no repeat; the demo continues on the v2 app.
- **New OPEN findings:**
  - SR-019: sanitiser does not redact provider account IDs
  - SR-020: the Stage B runner has no inter-call pacing
  - SR-021: abstention-assertion check false positive on policy-number digits

## 34. MVP scope freeze, SR-019 privacy fix, safety notices, UX handover (2026-11-29; zero API calls; committed `7fb81ab`)

- **Stage B rejection:** committed in `df26ef2` (results, verdicts, findings, status). The decision record `evaluation/phase25/sr016_stage_b_decision.json` followed in `888feca`, because the first commit missed it when an inline-script step failed.
- **SR-019:** narrow provider-identifier redaction (prefixed `org_` / `proj_` / `acct_` / `user_` IDs of 12+ characters, and a back-ticked value after "organization/organisation").
  - It is applied in `observability.sanitize()` (all capture paths and the Stage B error messages) and in `run_eval.scrub()` (closes a bypass: the benchmark runner's error field previously removed only the API key).
  - Existing key, bearer and authorization redaction is unchanged; policy numbers (e.g. MTR-DEMO-001, CLM_2027_000123) are untouched.
  - Historical archives are unchanged (0 contained such IDs). The app was already safe (generic error messages).
  - 17 tests with fictional IDs. SR-019 stays OPEN until a human decides.
- **Safety notices (`app.py`, text only):**
  - a mode-specific oversight notice (synthetic vs upload wording as approved)
  - the completeness notice under every generated answer (no classifier)
  - "Citation validation checks source references, not factual accuracy or completeness." as the source-card heading
  - 4 new or updated AppTests. These notices communicate limits; they do not resolve SR-007.
- **UX handover:** `docs/UX_DESIGN_HANDOVER.md` (information architecture, personas, journeys, states, safety requirements, Streamlit constraints, redesign acceptance criteria).

## 35. M3 UX discovery (2026-11-29; documents only; no UI change)

- **Concept A feasibility** (`docs/CONCEPT_A_FEASIBILITY.md`, checked against Streamlit 1.67.0): feasible with adaptations.
  - the knowledge-base panel is the native collapsible sidebar (a 22% column cannot collapse)
  - centre and evidence are main-area columns (about 64/36 of the main area)
  - citation-to-evidence linking needs buttons or a segmented control (inline text is not clickable)
  - the evidence panel collapses through a toggle
  - responsiveness follows Streamlit's automatic stacking (no custom breakpoints)
  - theme colours, sidebar colours, radius and borders through `config.toml`; Inter through `theme.fontFaces` with bundled font files (a static asset, needs approval)
  - Lucide is not built in (Material Symbols equivalent, or inline SVG); 8-pt spacing is a guideline
- **AppTests** select sidebar widgets by position. The redesign should add stable widget keys and update `tests/test_app_m1.py` and `evaluation/app_smoke_harness.py`.
- **Figma requirements** (`docs/FIGMA_DESIGN_REQUIREMENTS.md`): 11 screens and states, component inventory, 7 journeys, verbatim safety notices, evidence-panel behaviour, breakpoints, 9 acceptance criteria, existing vs proposed.

## 36. Design decisions and Figma content reference (2026-11-29; documents only)

- **`docs/UX_DESIGN_DECISIONS.md`:** decisions D1-D8 (D7 Inter pending), the provisional visual specification with computed contrast, screen priority, design and testing viewports (not Streamlit breakpoints), and non-negotiable behaviours.
  - Evidence selection must be keyed by (answer, citation ID), because every answer numbers its citations from [1].
  - Long answers and notices must stay accessible without all fitting in one viewport.
- **`docs/FIGMA_CONTENT_REFERENCE.md`:** generated from `app.py` constants (parsed, not executed), `src/knowledge_base.py`, the manifest and the archived Step 0 KB-003 record.
  - The answer is verbatim, including U+2011/U+202F characters; both accepted excerpts are byte-identical to the real chunks (verified).
  - No new answers were generated; EXISTING vs PROPOSED content is labelled.

## 37. M3.2 interactive UI prototype (2026-11-29; zero API calls; uncommitted - awaiting visual approval)

- **Files** (`prototype/`): `index.html`, `css/tokens.css`, `css/styles.css`, `js/app.js`, `js/mock-data.js` (GENERATED from `app.py` / `src/knowledge_base.py` / the manifest / archived Step 0 KB-003 and KB-041 with fingerprint-matched excerpts), `README.md`.
  - No external requests, no fonts or CDNs, no build step, no dependencies.
- **Behaviour (simulated):**
  - consent gate; load/clear; no duplicate indexing; a mode change clears answers and evidence; stale uploads block questions
  - suggestions only populate the composer
  - only the two archived questions answer (KB-003 answer verbatim; KB-041 = the app's fallback); any other question gets an honest "outside the demonstration scenarios" message
  - citation selector [n] under answers; evidence keyed by (answer, citation); exact excerpts; developer details collapsed by default
  - prototype-only controls: missing key, invalid model, error messages
- **Real-browser verification:** headless Microsoft Edge 158 driven through the DevTools protocol (Node 24, no installs, throwaway profile). **67/67 checks passed**:
  - all four screens; gates; exact answer and excerpts; citation switching; fallback without sources
  - verbatim notices
  - no horizontal overflow at 1440x900, 1280x800, 768x1024 and 390x844
  - drawer open and Close; header without overlap
  - accessible names, landmarks, live region, keyboard reach; reduced motion
  - no external requests; no console errors
- **Defects found and fixed during verification:**
  - a CSS rule overrode `hidden`, showing the uploader in built-in mode (found via the keyboard trace)
  - header overlap on tablet/mobile; drawer offset and missing Close button
  - the composer pushed below the fold by suggestions
- **Accessibility adjustment:** `--color-control-border #64748B` added. The approved `#CBD5E1` is 1.48:1 against white, below the 3:1 required for control outlines. Usage rule: muted text is not allowed on the page background (4.34:1).
- **Not a formal WCAG audit.** No screen-reader testing, and focus visibility and target sizes were checked only partially.

### 37.1 M3.2 V4.1 - visual alignment to the approved V4 reference and mobile corrections (2026-11-29; zero API calls; uncommitted - awaiting visual approval)

- **Reference:** the owner's V4 desktop and tablet screenshots (approved baseline) and mobile screenshots (defect references only). No Figma access. The screenshots' placeholder excerpts were **not** copied; the archived KB-003 answer and the exact excerpts are unchanged.
- **Visual changes:**
  - full-height app shell; navy header with the "Synthetic demo" and "Not production" tags; three full-height columns
  - eyebrow labels; Reset moved into the workspace header
  - grouped mode cards; "Knowledge base metrics" with an Indexed pill; document cards
  - step cards for setup; a "Ready to research" state with document stats and archived-question cards
  - mint question bubble; assistant card with a "Supporting sources" footer; an "Insufficient evidence" card
  - evidence source cards with a "Selected" badge; a docked composer with short chips and an in-field send button
  - prototype controls moved from the header into the knowledge base panel
- **Mobile and tablet root causes and fixes:**
  - (a) evidence sat ~500 px below a tapped citation, so there was no visible feedback -> the citation opens the evidence drawer and Escape returns focus to it
  - (b) the drawer was not modal -> backdrop, `inert` background, `role=dialog`/`aria-modal`, and focus return
  - (c) the `100vh` page height -> a `100dvh` app shell that never scrolls; `scrollIntoView` (which also scrolled the page and pushed the header off on mobile) replaced by column-only scrolling
  - (d) suggestions pushed the composer and evidence down -> a docked composer with a single chip row
  - (e) developer details were nested 220 px scroll boxes ("clipped") -> no nested scrolling; the column scrolls
  - (f) drawer focus failed because the visibility transition kept the drawer hidden at focus time -> visible immediately on open
  - (g) "Motor Copilot" overlapped the header tags at 390 px -> product name hidden at <= 480 px
  - The duplicate composer, stitching, duplicate footer and repeated disclaimer defects were not present in the local prototype (they were in the Figma Make output); they are now guarded by tests: exactly one composer, one evidence footer, and each notice once.
- **Verification:** a new real-browser suite (headless Edge 158 + DevTools protocol, viewport-only screenshots, `captureBeyondViewport: false`). **116/116 checks passed**: all earlier functional, notice, a11y and network checks, plus at all four viewports:
  - app shell equals viewport height; no page scroll on any screenshot; no horizontal overflow
  - one composer and one evidence footer
  - composer docked below the conversation; citation buttons not obscured (hit test); answer notice reachable
  - drawer modal behaviour; close control visible; Escape/backdrop close with focus return
  - developer details unclipped; state preserved across drawers and resizes
  - 27 screenshots
- **Regression:** `pytest` 579 passed. `app.py`, `src/`, `evaluation/`, `tests/` and `data/` unchanged.
- **Open decisions for the owner:**
  - V4 shows a disabled "Already indexed" button; the prototype keeps the app's behaviour ("Load knowledge base" + an "Already indexed" message)
  - V4's "Prototype placeholder" excerpt label is replaced by "exact excerpt (unaltered)"
  - the app caption breadcrumb is replaced by the V4 subtitle
  - Developer details sit at the end of the scrolling inspector body (not in the pinned footer) to avoid a clipped nested scroll area

### 37.2 M3.2 V4.2 - final visual refinement, design-freeze preparation (2026-11-29; zero API calls; uncommitted - awaiting final visual approval)

- **Preflight:** HEAD `79363d2`; 579 tests; 48 archives; 21/21 findings OPEN; V4.1 baseline 116/116 browser checks; backend clean.
- **Desktop:**
  - D01: a valid index disables Load and relabels it "Already indexed"; clearing the index, switching mode or changing uploads re-enables it, subject to consent; the duplicate-index guard in `load()` is kept. This is a prototype UI decision; `app.py` is unchanged.
  - D02: tighter knowledge base panel spacing (text sizes unchanged). All four metrics are visible at 1440x900 and the panel still scrolls. The persistent "Knowledge base ready." notice is replaced by a screen-reader announcement plus the Indexed pill and button state.
  - D03: "INR 3,500" is wrapped in bold. The characters are identical (the exact-text check passes).
  - D04: Send is disabled for empty, whitespace-only or over-1,500-character input, or when not ready. Both Enter and pointer are guarded. A live limit message (`too_long`) appears and the counter is flagged.
  - D05: the citation notice uses neutral slate (#F1F5F9 / #CBD5E1 / #334155).
  - D06: the heading, subtitle and notices sit outside the conversation scroll; the composer is docked.
- **Tablet:**
  - 420 px evidence drawer
  - Close, Back to answer and Escape each return focus to the citation
  - the exact-excerpt label uses neutral text
  - 44 px touch targets at <= 1100 px
- **Mobile:**
  - the heading and top notice scroll with the conversation above a sticky docked composer
  - compact onboarding cards (decorative icons hidden; text kept)
  - chip row with a right-edge fade while more chips exist; keyboard focus scrolls a partly hidden chip fully into view
- **Transparency:**
  - "Archived result - not live" pill on answers; simulated processing note; "not live generation" in the prototype banner
  - the app consent wording is kept, with "Prototype only: nothing is sent."
- **Defects found by the new scans and fixed:**
  - muted text on mint selected states was 4.21:1 -> #475569
  - the Prototype controls summary was 19 px tall -> 44 px
  - keyboard focus did not scroll a partly hidden chip into view
- **Verification:** 175/175 real-browser checks (the V4.1 suite plus V4.2 checks), at 1440x900, 1280x800, 768x1024 and 390x844:
  - send states; Already-indexed lifecycle; metrics visibility
  - fixed or scrolling workspace head
  - text contrast scan (>= 4.5:1, 3:1 for large text) and control-border scan (>= 3:1)
  - 44 px target scan at touch widths; drawer focus containment (30 Tab presses)
  - Back/Close/Escape/backdrop dismissal; draft and citation preservation
  - zero external requests; zero console errors
- **Regression:** `pytest` 579 passed.
- **Screenshots:** 11 viewport-only PNGs in `prototype/review/v4.2/` (not to be committed without approval).
- **Limitations:**
  - not a formal WCAG audit; no screen-reader testing
  - focus containment relies on `inert` (focus can still leave to the browser UI, as with a native dialog)
  - the chip fade is decorative and ignored by the contrast scan

### 37.3 M3.2 V4.3 - final corrections and DESIGN FREEZE (2026-11-29; zero API calls) - **M3.2 COMPLETE**

- **Preflight:** matched the expected baseline (HEAD `79363d2`; 579 tests; 175/175 browser checks; 48 archives; 21/21 OPEN; backend unchanged).
- **D07 (panel overflow):**
  - root cause: the V4.2 `nowrap` metrics heading plus the "Not indexed" pill was wider than the 300 px column (minus its scrollbar), and the `.kb-section` grid column grew to that min-content width, so the metric cards widened too
  - fix: the heading row wraps; `minmax(0, 1fr)` column and `min-width: 0` on the panel children and metric cards; labels wrap (no overflow hiding)
  - spacing trimmed (no text-size change), so all four metrics stay visible at 1440x900
  - the new per-panel checks also found a **pre-existing V4.1 mobile overflow**: the ready-state question-card grid forced a 452 px minimum width on 390 px screens -> `minmax(min(220px, 100%), 1fr)`
- **D08 (terminology):**
  - the prototype counter counts every processed archived question (answers + insufficient-evidence fallbacks; prototype-only "not simulated" messages excluded). `app.py` labels its metric "Questions answered" but counts `len(st.session_state.history)`, i.e. every processed question.
  - the prototype label is renamed **"Questions processed"**; counting is unchanged
  - **M3.3 decision needed:** rename the app metric the same way (an `app.py` change, needs approval)
- **Browser tests are now permanent** in `prototype/tests/` (`browser-test.mjs` + `README.md`):
  - configurable browser path and port; no machine-specific paths
  - **193/193 passed**: the 175 earlier checks plus D07 per-panel overflow (initial / indexed / fallback at 4 viewports) and D08 label and count
- **Regression:** `pytest` 579 passed. `app.py`, `src/`, `evaluation/`, `tests/`, `data/`, `.streamlit/` unchanged; 48 archives; 21/21 findings OPEN.
- **Screenshots:** fresh viewport-only set in `prototype/review/v4.3/` (11 files); `prototype/review/` is git-ignored.
- **Unresolved RAG findings (all OPEN, human decision pending):** SR-001 to SR-021 (`evaluation/review/semantic_findings.json`), including SR-011 (full-width citation brackets), SR-013 (token budget / reasoning effort), SR-019 (provider-ID redaction, implemented), SR-020 (Stage B runner pacing) and SR-021.
- **Next:** **M3.3 Streamlit implementation - awaiting implementation approval. Not started.** Constraints are in `docs/UX_DESIGN_DECISIONS.md` section 7.

## 38. M3.3.1 Streamlit technical feasibility (2026-11-29; zero API calls; uncommitted - awaiting review)

- **Preflight:** HEAD `26e484b`; clean tree; 579 tests; V4.3 suite 193/193; 48 archives; 21/21 OPEN. Python 3.11.9, **Streamlit 1.67.0**, Node 24.14.0, Edge 158.
- **Experiment** (`experiments/streamlit_feasibility/`):
  - independent of `app.py` and `src/`; no `.env`; no AI client; no embeddings or index
  - archived KB-003 / KB-041 fixture from the frozen prototype; own theme config; run on `localhost:8502`
  - layout variants: A native three-panel, B tabs, C hybrid with 3 CSS rules on documented `st-key-*` classes
- **Results (actual):**
  - AppTest 54/54 (3 variants)
  - real-browser 236/236 checks plus 32 observations (C at 4 viewports; A and B at desktop and mobile)
  - `pytest` 579 passed; V4.3 prototype suite 193/193
  - 13 viewport-only screenshots in `experiments/streamlit_feasibility/screenshots/` (git-ignored)
- **D01 / D04 / D08:**
  - verified natively
  - D04: native `max_chars` stops typing at 1,500, and invalid input never reaches processing; a 1,600-character paste is dropped silently (helper caption proposed)
  - D08: counts `len(history)` like `app.py`
- **Key findings:**
  - the fixed V4.3 workspace header and viewport-sized scroll areas are not reproducible; a CSS height override was tested and rejected (content overlap on mobile, caught by a box-geometry check)
  - the docked chat input spans the full main width
  - the sidebar is collapsed at tablet and mobile on first load
  - mobile evidence works via the tabs variant or a right-side `st.dialog`; the dialog's keyboard behaviour (focus into the dialog, Escape, focus return) failed in scripted testing and needs manual verification
  - controls are 40 px (send 32 px, sidebar toggle 28 px)
  - a Material `page_icon` triggers an external request to fonts.gstatic.com; the emoji icon used by `app.py` does not
- **Recommendation:** Option C (hybrid, minimal CSS) with conditions; Option B (tabs) as the native fallback. Full matrix and decisions: `docs/STREAMLIT_FEASIBILITY_REPORT.md`.
- **Next gate:** product-owner review of the report and the decisions in its section 13. **M3.3.2 (`app.py` changes) not started; M3.3 not complete.** All 21 findings remain OPEN.

### 38.1 M3.3.1A Option C refinement and accessibility verification (2026-11-29; zero API calls; uncommitted - awaiting review)
- **Preflight:** matched (HEAD `26e484b`, 579 tests, V4.3 193/193, 48 archives, 21/21 OPEN, Streamlit 1.67.0, M3.3.1 work intact).
- **Changes:** experiment, its theme, its tests, the README, and the report (section 14 plus an erratum). Nothing else.
- **Results (actual):**
  - feasibility AppTest **65/65**; feasibility browser **191/191** + 44 observations; `pytest` 579; V4.3 193/193
  - screenshots in `experiments/streamlit_feasibility/screenshots/refined/` (git-ignored)
- **Key outcomes:**
  - F01 fixed natively on desktop, compact and tablet (cause: Streamlit chat auto-scroll-to-bottom + fixed heights); mobile keeps the native auto-scroll
  - metrics readable; no nested scroll areas; no empty borders
  - descriptive citations kept (compact names are only "[1]")
  - the tablet sidebar pushes the content (keep it closed while reading)
  - CSS limited to 4 documented `st-key-*` rules; an HTML tag inside CSS silently drops the whole style block
- **Corrections to M3.3.1:**
  - the dialog keyboard failures were a test artefact
  - caption contrast was 3.3:1 and the orange badge 1.29:1 (both now fixed in the experiment theme)
  - focus visibility is fine for every interactive control
  - the `stMain`-scoped scans had been vacuous
- **Dialog gate:** conditional pass. Remaining issues: focus after Escape goes to the page top; no `aria-modal`; Close button 18 px.
- **Recommendation:** retain Option C; Option B only if the manual Narrator check fails.
- **Next gate:** the product owner runs the manual checklist (report 14.6) and approves or declines M3.3.2. M3.3 is not complete; all 21 findings stay OPEN.

### 38.2 D09 composer containment (2026-11-29; experiment only; uncommitted - awaiting review)
- **Option C:** the composer (suggestions, `st.chat_input`, guidance) is now inside the research column's bordered panel, aligned with the title, never under the Evidence inspector. Exactly one composer.
- **Native limitation:** a nested `st.chat_input` is **inline, not docked**. It is reached by scrolling to the end of the column after long conversations (verified with 6 answers).
- **Padding:** native 16 px at every size; the 24 px desktop/tablet target needs a 5th CSS rule (owner decision).
- **Regression found and fixed:** the phone citation label truncated "(selected)". The phone citations now stack full width, and a new truncation check is in place.
- **Results:** feasibility browser 231/231 (+54 observations), AppTest 65/65, `pytest` 579, V4.3 193/193. D09 recorded in `docs/UX_DESIGN_DECISIONS.md` section 7 and in report section 15.
- **Note:** a Streamlit process on port 8502 (PID 5704, the README command) was not started by Claude and was left running. Claude's runs used its own server on port 8503, which is now stopped.

## 39. RESUME TOMORROW - end-of-day checkpoint 2026-11-29
**Repository state at shutdown:**
- HEAD: `26e484b` "M3: Freeze V4.3 responsive UX prototype and browser regression tests". No remote; nothing pushed.
- **Modified, uncommitted:** `PROJECT_STATUS.md`, `docs/UX_DESIGN_DECISIONS.md` (D09 entry).
- **Untracked, uncommitted:**
  - `docs/STREAMLIT_FEASIBILITY_REPORT.md`
  - `experiments/streamlit_feasibility/`: `feasibility_app.py`, `.streamlit/config.toml`, `apptest_checks.py`, `browser_feasibility_test.mjs`, `README.md`, `.gitignore`
- **Git-ignored, kept locally:** `experiments/streamlit_feasibility/screenshots/` (subfolders `refined/` and `d09/`) and `prototype/review/`.
- **Not committed on purpose:** the feasibility work has no commit approval yet, and D09 still has open owner decisions (below).
- **Unchanged:** `app.py`, `src/`, `evaluation/`, `tests/`, `data/`, `prototype/`, `.streamlit/config.toml`, `requirements.txt`. 48 archives; 21/21 findings OPEN.

**Completed today:**
1. **M3.2 V4.1-V4.3 prototype:** corrections, design freeze, permanent browser suite, commit `26e484b`.
2. **M3.3.1 Streamlit feasibility:** experiment, matrix, recommendation (section 38; report sections 1-13).
3. **M3.3.1A Option C refinement:** F01-F10, 4 CSS rules, contrast and focus fixes, dialog keyboard verification (section 38.1; report section 14).
4. **D09 composer containment:** implemented and verified in the experiment (section 38.2; report section 15; UX decisions section 7 item 4).
5. **Product-owner manual accessibility checklist:** keyboard + Narrator, report section 14.6. **Result: 10/10 approved by the product owner on 2026-11-29. Correction (2026-12-01, per owner): this check was performed before D09.** The D09-affected controls need the targeted re-check in section 40. This is the human approval for the dialog gate. The automated results stay as reported; the scripted checks were never called manual testing.

**D09 - Composer containment (current state):**
- **Implementation:** in Option C, the suggestions, the 1,500-character guidance and the single `st.chat_input` are inside the research column's bordered panel (`key='research_panel'`), aligned with the title, never under the Evidence inspector.
- **Behaviour:** inline, **not docked** (native Streamlit behaviour for a nested chat input).
- **Verification:** browser 231/231 and AppTest 65/65, on a Claude-started server on port 8503:
  - containment at all 4 viewports and after 6 answers
  - composer reachable by scrolling; keyboard submission works
  - draft and selection preserved through the dialog; D04 unchanged
  - one composer; no overflow or overlap
- **Regression found and fixed during D09:** the phone citation label truncated "(selected)". Phone citations now stack full width, and a truncation check was added.
- **Open owner decisions:**
  - (a) accept the non-docked inline composer
  - (b) approve or decline a 5th CSS rule for 24 px desktop/tablet padding (native padding is 16 px everywhere; the mobile target is met)

**Known limitations (experiment, Streamlit 1.67.0):**
- **Layout and scrolling:**
  - no fixed header; phones open at the native scroll-to-bottom position
  - the evidence column does not follow page scrolling (older-citation evidence appears at the top of the column)
  - the tablet sidebar pushes the content (keep it closed while reading)
- **Dialog:** focus after Escape goes to the page top (Close and Back to answer return focus to the citation); no `aria-modal`; native Close is 18 px.
- **Touch targets:** native Send is 32 px and the sidebar toggle 28 px.
- **Input:** an over-limit paste is dropped silently (guidance caption shown).
- **Theme:** body text `#0F172A` (darker than the token) so the 60 %-opacity captions pass contrast.
- **CSS:** never put HTML tags inside `st.html` CSS, or the sanitiser drops the whole block.
- **Status:** not a WCAG audit.

**Pending tasks:**
1. **Owner decisions:**
   - D09 (a) and (b) above
   - accept the Escape focus behaviour or track it
   - approve the theme deviation (`#0F172A`) for production
2. **Commit approval** for the feasibility work. Proposed commit: `docs/STREAMLIT_FEASIBILITY_REPORT.md`, `docs/UX_DESIGN_DECISIONS.md`, `PROJECT_STATUS.md`, `experiments/streamlit_feasibility/` (screenshots stay ignored). Before committing, re-run `pytest` and both browser suites, and inspect the staged diff for secrets and private paths.
3. **M3.3.2 plan and approval:** apply Option C + D01 / D04 / D08 / D09 to `app.py`, update `tests/test_app_m1.py` and the app smoke harness (report sections 10-12). Each `app.py` change needs approval.
4. **Deferred:** SR-020 (Stage B runner pacing), SR-021, SR-011 (validator experiment), PyMuPDF migration, Inter font licence, confirmation-dataset live runs. Every live API call needs separate approval with a call and token budget.

**Exact next task to resume tomorrow:** read this section. Then ask the product owner for:
- the D09 decisions (a) and (b)
- commit approval for the feasibility work

After approval:
1. Run `.\.venv\Scripts\python.exe -m pytest -q` (expect 579).
2. Run `node prototype/tests/browser-test.mjs` (expect 193/193).
3. Start the experiment on a free port and run `node experiments/streamlit_feasibility/browser_feasibility_test.mjs` with `APP_URL` set to that port (expect 231/231), plus `apptest_checks.py` (expect 65/65).
4. Commit the feasibility work.
5. Prepare the M3.3.2 implementation plan for approval. Do **not** modify `app.py` before that approval.

**Processes at shutdown:**
- No Claude-started process is running (its experiment servers on 8502/8503 and its test browsers are stopped).
- Still running and owned by the product owner: Streamlit `app.py` on 8501 (PID 11836) and the experiment on 8502 (PID 5704). They can be stopped with Ctrl+C in their terminals, or will end when the computer shuts down. Nothing in them needs saving: session state is in-memory and simulated.

## 40. M3.3.1B - feasibility finalisation (2026-12-01; zero API calls; COMPLETE - FROZEN)
**Restored state:** HEAD `26e484b`; uncommitted feasibility work intact; committed `prototype/` unchanged; 48 archives; 21/21 OPEN; no servers running at start.

**Design decisions approved by the product owner today (demonstration MVP):**
- Keep Option C (hybrid).
- Composer inside the Policy research column, positioned inline (no bottom docking).
- Native 16 px padding on every device; **no 5th CSS rule**.
- Non-sticky Evidence inspector accepted as a documented MVP limitation.
- Vertically stacked mobile citation buttons.
- All safety notices and evidence transparency preserved.
- No further visual refinement unless a critical functional issue is found.

**New automated check:** hidden responsive controls (the citation row for the other screen size) are excluded from keyboard navigation and are not duplicated in the accessibility tree. Desktop and mobile:
- each citation is exposed exactly once in the AX tree
- 0 focus stops on hidden controls
- each citation is reached once per Tab cycle

**Regression results (actual runs today):**
| Suite | Passed | Failed | Skipped | Exit | Time |
|---|---|---|---|---|---|
| Feasibility AppTest | 65 | 0 | 0 | 0 | 16 s |
| Feasibility browser (on a Claude-started server, port 8503; stopped afterwards) | 237 (+54 observations) | 0 | 0 | 0 | 154 s |
| `pytest` | 579 | 0 | 0 | 0 | 62 s |
| V4.3 prototype | 193 | 0 | 0 | 0 | 65 s |

**Manual verification (product owner, human results):**
- **Earlier checklist:** 10/10 passed, performed **before D09** (report section 14.6).
- **Targeted post-D09 checklist: 6/6 passed (confirmed by the product owner on 2026-12-01).** It covered:
  1. keyboard composer use and submission
  2. validation and the 1,500-character guidance
  3. phone citation labels and the "(selected)" announcement
  4. evidence dialog opening and Tab containment
  5. Back to answer and Close focus return (Escape goes to the page top, the known limitation)
  6. draft and selection preservation

**Totals:** 1,074 automated tests and checks across four suites (65 + 237 + 579 + 193); 0 failed, 0 skipped. Code files were unchanged between the runs and the freeze; only the README count line and the status/report text changed afterwards.

**Freeze:** commit `M3.3.1: Freeze hybrid Streamlit feasibility and accessibility verification` (local; screenshots git-ignored; not pushed).

**Next:** M3.3.2 Tier 1 on a local branch (section 41), subject to the owner's confirmation of the available time.

## 41. M3.3.2 Tier 1 - redesigned app.py (2026-12-01; branch `m3.3.2-demo`; COMMITTED LOCALLY - management demo freeze; not merged, not pushed)
- **Branches:** stable fallback = `main` @ `f92403f` (app unchanged since M1/M2). Return with `git switch main` after committing or stashing branch work. Development branch `m3.3.2-demo`.
- **Implemented (app.py only; no backend change):**
  - D01 "Already indexed" disabled button, invalidated by Clear, mode change and changed uploads; consent still required
  - D04 1,500-character guidance plus existing submit-time validation
  - D08 "Questions processed" (counting unchanged)
  - D09 inline composer inside the bordered Policy research panel
  - Evidence inspector column with descriptive citation buttons, keyed by (index, answer, citation); first source selected by default; "(selected)" label; title, page and file; exact excerpt as plain text; neutral "No supporting sources" state; selection cleared on every knowledge base change
  - validation and error messages persist across the re-render
- **Unchanged:** prompt (sha `e5b25dbb...`), `validate()`, retrieval, embeddings, `src/`, debug toggle, safety notices, error classification.
- **Tests:**
  - `tests/test_app_m1.py`: 3 assertions updated for the new interface (expanders -> citation buttons + Evidence inspector; "Already indexed" message -> disabled button); 7 new tests
  - `pytest` **586 passed** (579 + 7)
  - offline real-app browser check 18/18 (desktop + mobile; zero external requests; zero console errors)
- **Live smoke** (owner-approved: 3 calls, cap 4,500): **3 calls, 3,717 tokens**, no errors, no credential exposure, frozen knowledge base (5/27/27).
  - S1 deductible: INR 3,500 (1,000 + 2,500) [schedule p2, wording p2]
  - S2 waterlogged engine: excluded, Engine Protection not purchased, direct flood damage covered; every claim supported by the 4 cited excerpts (AI-assisted review, not human approval)
  - S3 annual premium: fallback, no value invented
  - Results saved outside the repository (no new archive; still 48).
- **Owner approval:** Tier 1 commit approved on 2026-12-01. Integrity before the commit:
  - only `app.py`, `tests/test_app_m1.py` and `PROJECT_STATUS.md` changed
  - no code or test edits after the verification runs
  - the 3 replaced test assertions each became stricter (27 asserts added, 3 removed)
- **Status:** working **proof of concept for a management demonstration**, on synthetic documents. **Not a production application.**

**Management demo instructions:**
1. **Launch the redesign:**
   - `cd "d:\Gen AI Projects\Insureai-motor-copilot"`
   - `git switch m3.3.2-demo`
   - `.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost --server.port 8501`
2. **Fallback (stable M1/M2 app):** stop the app (Ctrl+C), `git switch main`, then the same run command.
3. **Demo flow:** built-in synthetic knowledge base -> tick the confirmation -> Load knowledge base (expect 5 documents / 27 pages / 27 chunks and "Already indexed") -> ask:
   - Q1 "What is the total deductible for an own-damage claim?" -> INR 3,500 per claim (INR 1,000 compulsory + INR 2,500 voluntary); sources Motor Policy Schedule p. 2 and Motor Policy Wording p. 2
   - Q2 "Is engine damage caused by restarting a waterlogged engine covered?" -> No: consequential engine damage is excluded because Engine Protection was not purchased; direct flood damage is covered under own damage; sources Wording p. 7, Claims Procedure p. 5, Add-on Covers p. 3, FAQ p. 2
   - Q3 "What is the annual insurance premium?" -> fallback "I could not establish an answer from the retrieved policy excerpts."; no sources; no value invented
4. **Live calls:** each question is one live Groq call (about 1,200-1,350 tokens). Wording can vary slightly between runs; the facts and sources above were verified on 2026-12-01.

**Limitations to disclose:**
- **Data and decisions:** synthetic documents only; AI-assisted research, not claim decisions (human review required).
- **Verification:** citation validation checks references, not factual accuracy or completeness; 21 semantic findings remain OPEN.
- **Platform:** local single-user app with no authentication or deployment; depends on the Groq API (rate limits, availability) and the configured key.
- **Behaviour:** each question is independent (no conversational memory).
- **Layout:** on phones, the evidence appears below the conversation (no dialog yet); the Evidence inspector does not follow scrolling; the Streamlit toolbar "Deploy" button is visible.
- **Status:** not production-ready, not a WCAG audit.

**Next:** owner demo rehearsal. Merging to `main` and Tier 2 need separate approval.

## 42. Portfolio release implementation (2026-12-02; branch `m3.3.2-demo`; committed in the release checkpoint, section 43)
**Objective (owner, 2026-12-02):** a professional, publicly demonstrable, resume-ready AI portfolio application (not enterprise production).

**Restore points (local tags):** `restore/stable-app` -> `f92403f` (main) and `restore/tier1-demo` -> `9d0cfc6`. No merge, no history rewrite, no push.

**Implemented (uncommitted):**
- **UI polish:**
  - navy brand bar "InsureAI | Motor Copilot" with "Synthetic demo" and "Not production" tags (plus "Public demo" in public mode), using one CSS rule on the documented `.st-key-brand` class
  - page title and plain-English description
  - theme in `.streamlit/config.toml`: teal `#0F766E`, text `#0F172A`, borders `#CBD5E1`, slate surfaces, system font, `paddingTop`, readable orange tag
  - `client.toolbarMode = "viewer"` (no Deploy button); `browser.gatherUsageStats = false`
  - "Policy research" header row with a Live research / Archived examples switch
  - metrics, columns, citation buttons and the Evidence inspector are unchanged
- **PUBLIC_DEMO** (off by default; env var or Streamlit secret):
  - synthetic knowledge bases only; custom upload removed from the interface and refused by a logic-level guard
  - no API-key field; the key comes from server configuration only
  - limits checked **before** any provider call, with failed attempts counted: `PUBLIC_SESSION_LIMIT` (default 5 per session) and `PUBLIC_HOURLY_LIMIT` (default 20 per rolling hour, all sessions, lock-protected shared counter)
  - clear limit messages; the composer is disabled when the session limit is used up
  - limits are in memory: they reset on restart and are not shared across instances (documented)
- **Archived examples:**
  - `data/archived_examples.json` holds KB-003 (answer + 2 exact sources) and KB-041 (fallback, no sources), generated from the verified prototype fixture of archive `20261128T124208Z_p25-step0-baseline-kb-dev-D`; every excerpt was verified identical to the current chunk text
  - labelled "Archived development result - not generated live."; zero AI calls; works without a key or knowledge base; safety notices kept
- **Dependencies:** pinned to the tested versions (streamlit 1.67.0, groq 1.7.0, PyMuPDF 1.28.2, chromadb 1.5.9, python-dotenv 1.2.4). Target Python 3.11 (select in Streamlit Community Cloud). Linux/cloud compatibility **not yet tested**.
- **Tests:**
  - `tests/test_portfolio_release.py`: 15 new tests (public/local modes, upload blocking at both levels, hidden key field, session and hourly limits incl. cross-session, failed attempts counted, archived examples with zero calls and no key, safety notices, citation selection)
  - `pytest` **601 passed** (586 + 15)
  - browser smoke test kept in the repo, `tests/browser/app_smoke.mjs`: **28/28 local mode, 28/28 public mode** (desktop + mobile; no overflow; zero external requests; zero console errors; no AI calls); its output folder is git-ignored
- **Docs:**
  - README rewritten for recruiters (overview, problem/solution, stack, 3 Mermaid diagrams, setup, env placeholders, demo questions, public demo behaviour, verified test/evaluation results kept separate, limitations, personal contribution, AI-assisted development statement, live-URL placeholder)
  - screenshots in `docs/images/` (workspace desktop, archived example with evidence, mobile)
  - MIT licence recommended, **not added** (awaiting the owner's ownership and licensing confirmation)
  - `CLAUDE.md` test count updated to 601

**Privacy review (2026-12-02):**
- No real credentials in the files or the full history (all `gsk_` strings are fake test fixtures).
- `.env` was never committed; `.env.example` only ever held an empty key.
- No private paths or email addresses in file contents or commit messages.
- **The personal email is present as author and committer metadata on all 29 commits.**

**Publishing plan (not executed):**
1. Clone a separate publishing copy (`git clone --no-local`), leaving this repository and its tags untouched.
2. In the copy only, rewrite the author and committer email to the GitHub noreply address with the built-in `git filter-branch --env-filter ... --tag-name-filter cat -- --all` (`git-filter-repo` is not installed).
3. Record an old-to-new hash map (`docs/COMMIT_HASH_MAP.md`) instead of editing historical hash references in the docs.
4. Verify the metadata and rerun the secret scan.
5. Set the noreply `user.email` for future commits.
6. Create the empty GitHub repository and push from the copy only.

**Remaining blockers:**
- owner approvals: commit, merge, licence, history rewrite in the copy, `CLAUDE.md` "no remote" rule
- owner actions: GitHub repository creation, Streamlit Community Cloud sign-in and secrets
- untested in the cloud: ChromaDB's SQLite requirement, memory, cold start (about 80 MB model download)
- Groq free-tier limits to confirm in the Groq console

**Next:** owner review -> approve the commit on `m3.3.2-demo` -> decisions above -> publishing copy -> deployment -> live verification (separate approval for live calls).

## 43. Portfolio release checkpoint (2026-12-02; local commit on `m3.3.2-demo`; not merged, not pushed, not deployed)
- **Verification:**
  - `pytest` 601 passed
  - browser smoke test 28/28 local + 28/28 public (56 checks)
  - no code or test edits after the runs (only a screenshot-framing line in `tests/browser/app_smoke.mjs`, made before the public-mode run)
  - zero Groq calls; 48 archives and 21/21 findings OPEN; backend and prompt (`e5b25dbb...`) identical to `main`
- **Restore tags:** `restore/stable-app` -> `f92403f`, `restore/tier1-demo` -> `9d0cfc6` (local only; not to be published).
- **README:** verified complete (overview, features, architecture, 3 Mermaid diagrams, screenshots, setup matching the pinned `requirements.txt` and Python 3.11, sample questions, public demo safeguards, tests and limitations, personal contribution, AI-assisted development statement, live-URL placeholder). Screenshots show synthetic data only.
- **Licence:** MIT recommended; **not added** until the owner confirms ownership, licensing rights and the copyright author name.
- **Publishing and deployment:** `docs/RELEASE_AND_DEPLOYMENT_GUIDE.md` covers:
  - the noreply address
  - a sanitized publishing copy, with restore tags and origin refs excluded and backup refs and reflogs purged
  - verification of the metadata, refs and tree identity; the hash map; the final scan
  - the empty public GitHub repository
  - Streamlit Community Cloud with Python 3.11 and the secrets `GROQ_API_KEY`, `PUBLIC_DEMO`, `PUBLIC_SESSION_LIMIT=5`, `PUBLIC_HOURLY_LIMIT=20`
  - Groq quota and billing checks
  - unverified cloud items and free fallbacks
- **Next (owner):**
  1. Provide the GitHub noreply address and approve the exact rewrite in the copy.
  2. Confirm the licence details.
  3. Approve the merge to `main` and the `CLAUDE.md` remote rule change.
  4. Create the empty public repository.
  5. Deploy on Streamlit Community Cloud.
  6. Approve the live verification (about 3 calls).

## 44. Public portfolio release (2026-12-02; sanitized public repository only)
- **Repository:** https://github.com/manimaran1708/insureai-motor-copilot - public, default branch `main`, licence detected by GitHub as AGPL-3.0. Published from the sanitized
  publishing copy; the private development repository was not modified and has no remote.
- **Licence:** GNU AGPL-3.0-only, Copyright (C) 2026 Manimaran (required by PyMuPDF's AGPL licence for a hosted app). The app shows a
  **Source code on GitHub** link and the AGPL notice on every screen. The unpublished MIT draft was removed before publication.
- **Deployment:** Streamlit Community Cloud (free tier), `main`, `app.py`, Python 3.11, `PUBLIC_DEMO=true`; secrets entered by the
  owner (never handled by the assistant). Live URL: https://insureai-motor-copilot-kes8fsuls6kqnt9nymf8hz.streamlit.app/
- **Owner-reported verification (manual, single session; not an accuracy, load or security test):**
  - initial cloud verification 6/6 passed
  - live RAG verification 6/6 passed; three live questions: INR 3,500 total deductible (numerical), waterlogged-engine restart
    exclusion (policy exclusion), annual premium safe fallback (insufficient evidence)
  - citation navigation, Evidence inspector, safety notices and the questions-processed counter passed
- **Status:** publicly deployed **portfolio proof of concept**; not production software, not validated on real policies, not a
  claims decision tool. 48 evaluation archives preserved; 21 findings remain OPEN; known limitations unchanged.
- **Tests (public copy, 2026-12-02):** `pytest` 604 passed; browser smoke 34/34 local + 34/34 public; security gate 27/27.
- **Known limitation - cross-platform fingerprint tests:** four tests pin SHA-256 values of exact file bytes recorded on the Windows
  development machine (`src/rag.py` LF; `evaluation/kb_v1/questions.json` CRLF) in `tests/test_observability.py`,
  `tests/test_response_contract_prototype.py`, `tests/test_stage_b.py` and `tests/test_p2_diagnostics.py`. A fresh clone can
  report 1-3 failures there because Git rewrites line endings on checkout (committed content unchanged). The frozen values are not
  modified; a portable fix (hashing normalised line endings) would need separate approval.
- **Release:** GitHub release `v1.0.0` at the final verified documentation commit (the only published tag).
