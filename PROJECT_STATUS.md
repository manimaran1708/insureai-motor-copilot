# InsureAI Motor Copilot - Project Status

**Checkpoint:** 2026-11-28 · **Baseline:** Phase 2.3 accepted as the development baseline (Git commit `b88207c`) · **Current:** Phase 2.4 retrieval optimization - Experiments 1A (`b62d82a`), 1B (`d78698d`) and 1C (layout-aware, retrieval only) done; preprocessing NOT enabled by default; awaiting approval for the repeat evaluation

> Synthetic portfolio project. All documents, people, vehicles and policy numbers are fictional. Not an insurance decision system.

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

**226 passed, 0 failed, 0 skipped** (`.venv\Scripts\python.exe -m pytest -q`): test_core 11, test_retrieval 3, test_validation 27, test_eval 65, test_knowledge_base 11, test_kb_dataset 54, test_preprocessing 21, test_layout_preprocessing 34. No test calls Groq. (Phase 2.3 checkpoint: 167.)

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

### Next step (needs approval)

1. Decide the 1C variant (disclaimer copy kept vs not kept in the indexed text).
2. Approve the small `--ids` runner change and the 48-call repeat evaluation above.
3. Later (separate approval): application default (requires an `app.py` change); general FAQ ranking above policy-specific pages; k=4 vs k=6.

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
