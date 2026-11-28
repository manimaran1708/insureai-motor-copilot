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
- Do not commit or push without approval.

## Commands

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset kb --split dev --retrieval-only --label <name>
.\.venv\Scripts\python.exe -m evaluation.run_eval --dataset legacy --label <name>
```
