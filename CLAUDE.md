# CLAUDE.md

**Read [PROJECT_STATUS.md](PROJECT_STATUS.md) first.** It holds the current phase, metrics, evaluation history, open review findings and the exact next task.

## Working rules for this project

- Work phase by phase. Do only the approved steps, report, then stop and wait for approval.
- Explain commands and concepts in beginner-friendly language (the owner is a UI/UX designer learning Python and Gen AI).
- Never read, print or expose API keys. Do not open `.env`; check only whether it exists.
- Do not change the Groq model, embedding model, prompt, chunk size, Top-K, the 700-token limit or the citation validator without explicit approval.
- Do not install or upgrade dependencies without approval. Use the project venv: `.venv\Scripts\python.exe`.
- Never run, inspect answers from, or tune against the frozen kb_v1 **test** split (`evaluation/kb_v1/questions.json`, `test_split_sha256`).
- Archive before re-running evaluations; never overwrite `evaluation/results/history/`. Record a new criteria/dataset version for any rule change made after seeing answers, and report rule-driven score changes separately from model improvements.
- Keep `data/synthetic_motor_policy.pdf` unchanged. Use synthetic documents only.
- Semantic review findings stay OPEN until a human decides (`evaluation/review/semantic_findings.json`).
- Start Streamlit with `--server.address localhost` and stop background servers after testing.
- Do not commit or push without approval. Publishing is allowed only from this sanitized public repository (remote `github.com/manimaran1708/insureai-motor-copilot`), only with the owner's explicit approval for each push, and only when every commit uses the GitHub noreply identity. Never publish from the private development repository, and never push tags or branches other than `main` without approval.
- Every live Groq evaluation needs explicit approval with a call and token estimate. Stop and report on persistent API errors, rate limits or unexpected cost.
- Before a live comparison, freeze semantic acceptance criteria in a file and record its SHA-256; never edit it afterwards. Handle unforeseen situations with a dated protocol amendment file, not by changing criteria.
- AI-assisted semantic verdicts are not human approval; say so in every report.
- Preprocessing (`strip_repeated`, `strip_layout`) stays off by default and must not be enabled in `app.py` or for user uploads without approval. Evaluation configuration: five-document knowledge base = Variant D (`--strip-layout --layout-drop-disclaimer-copy`); original PDF = Variant A (no flag).
- Keep prompt changes, token-budget changes and citation-validator changes as separate experiments.
- Every live API call (even a single diagnostic) needs explicit approval with a stated call count and token budget.

## Evaluation observability (`--capture-raw-responses`)

- Optional and **off by default**. When on, sanitised raw model responses and citation-validation diagnostics go to `raw_responses.jsonl` in that run's history folder only (never `latest.*`, never overwritten). Code: `evaluation/observability.py`.
- Diagnostic only: it never changes answers, scores or benchmark results. The production `src/rag.py` `validate()` remains authoritative; `classify_validation()` only explains it.
- Synthetic evaluation datasets only: `legacy`, `kb --split dev`, `p2diag`. Never capture or run the held-out test split; never use capture for the app or user uploads.
- Never store API keys, authorization headers, request messages or model reasoning content. Text is redacted (key + secret patterns) and size-capped; check the `redacted`/`truncated` flags.
- If `validate()` (or the prompt's JSON contract) changes, re-verify diagnostic parity (`tests/test_observability.py`, 38 parity cases) and update the classifier before relying on capture again.
- The Groq client in `src/rag.py` has its own `max_retries=1`; `--max-attempts 1` limits runner attempts but cannot rule out one internal SDK retry on connection/429/5xx errors.

## Commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q                                              # expect 601 passed
# retrieval only (no Groq calls)
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset kb --split dev --retrieval-only --strip-layout --layout-drop-disclaimer-copy --label <name>
.\.venv\Scripts\python.exe -m evaluation.run_eval --compare-retrieval <base>\retrieval.json <cand>\retrieval.json
# live (Groq calls - approval required)
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset kb --split dev --strip-layout --layout-drop-disclaimer-copy --delay 10 --label <name>   # 25 calls
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset legacy --label <name>                                                            # 16 calls
# targeted (history only, never updates latest.*)
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset kb --split dev --ids KB-001,KB-036 --targeted-review-spec <frozen.json> --stop-after-token-limit-errors 3 --label <name>
# diagnostics with raw response capture (approval + budget required; synthetic data only)
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset p2diag --ids P2-D06 --strip-layout --layout-drop-disclaimer-copy --max-attempts 1 --capture-raw-responses --targeted-review-spec <frozen.json> --label <name>
```
