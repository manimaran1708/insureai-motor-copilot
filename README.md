# InsureAI Motor Copilot

A portfolio proof of concept for motor insurance policy research using retrieval-augmented generation (RAG). Built with Python, Streamlit, PyMuPDF, ChromaDB, local MiniLM embeddings and Groq. Not a real insurer or claim decision system.

## Quick start (Windows / VS Code)

Install Python 3.11 from https://www.python.org/downloads/ (enable PATH), VS Code and its Python extension. Extract the ZIP, open the `insureai-motor-copilot` folder in VS Code and open a PowerShell terminal. Run each line:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Create a key at https://console.groq.com/keys and edit `.env` locally in VS Code:

```dotenv
GROQ_API_KEY=your_actual_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Never commit `.env`. If your account cannot access the default model, choose an available JSON-mode chat model at https://console.groq.com/docs/models. Launch:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501 if the browser does not open. Keep the synthetic sample selected, confirm the data permission checkbox, click **Index documents**, and ask a question. First indexing requires internet to download the local MiniLM ONNX embedding model; it does not require a Groq call. Generation requires a working Groq key, model access and network. You may also enter a key in the app instead of `.env`. Stop with Ctrl+C.

## Architecture

```mermaid
flowchart TD
    A[PDF upload] --> B[PyMuPDF: page text]
    B --> C[Overlapping chunks with page metadata]
    C --> D[Local MiniLM embeddings]
    D --> E[ChromaDB session collection]
    Q[User question] --> F[Local question embedding]
    F --> E
    E --> G[Top four relevant chunks]
    Q --> H[Groq LLM]
    G --> H
    H --> I[Validate JSON and citation IDs]
    I --> J[Answer and source excerpts]
```

- `app.py`: Streamlit UI, user consent, session and error handling.
- `src/documents.py`: extract PDF text and attach one-based page metadata.
- `src/retrieval.py`: create unique ephemeral Chroma collections, embed documents, retrieve nearest chunks.
- `src/rag.py`: prompt construction, Groq API call, JSON and citation-ID validation.
- `data/`: fictional three-page policy.
- `tests/`: unit tests and Chroma integration test with deterministic fake embeddings.
- `evaluation/questions.csv`: 15 manual evaluation cases with expected answers/pages.

## Test and evaluate

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q
```

Run from the repository root. Core tests require PyMuPDF; Chroma integration test skips if Chroma is not installed. Test suite does not call Groq or download the embedding model. At generation time, 11 tests passed and 1 skipped; syntax compilation passed. The full UI, real embeddings, real Chroma integration and live API were not run in the authoring environment. Dependency ranges are not a verified lockfile.

For live evaluation, index the sample, ask each CSV question separately and record actual answer, citation page, correct/incorrect, elapsed time and notes. Report answer correctness as correct cases / total cases, citation correctness separately for answerable cases, refusal correctness for unanswerable cases, and median latency. Do not claim measured results until you run this. Citation validation checks ID consistency only, not factual entailment.

## GitHub

Create an empty repository named `insureai-motor-copilot` (private first if preferred). Install Git from https://git-scm.com/downloads if needed. From the project root:

```powershell
git init
git add .
git status
git commit -m "Build insurance RAG copilot MVP"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/insureai-motor-copilot.git
git push -u origin main
```

Inspect `git status` before commit: `.env` and virtual environment must not be included. Replace YOUR_USERNAME. Add your own screenshots and actual evaluation results to the README. Explain AI assistance accurately.

## Optional deployment

Connect GitHub at https://share.streamlit.io/ and create an app using this repository, main branch, `app.py`, and Python 3.11 if offered. Configure secrets in advanced settings:

```toml
GROQ_API_KEY = "your_actual_key_here"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

For an unrestricted public demo, avoid a shared server API key: users could consume your quota. Prefer a local management demo or access-controlled hosting; otherwise have users supply their own keys. Cloud memory, model download, API quotas and platform changes can affect deployment. No deployment has been performed.

## Limitations and safety

Text PDFs only (no OCR), maximum five PDFs, 10 MB and 100 pages each; page-level citations not line-level. Questions independent, no follow-up history sent to the model. Embeddings are local; questions and retrieved excerpts are sent to Groq. Chroma is ephemeral and collections are unique per indexing session; explicit clearing deletes the current collection, but abandoned sessions may retain data in server memory until restart. Not hardened for multi-tenant or confidential data. Prompt injection resistance and citation checks are limited. No access controls, durable storage, automated claims decisions, production SLA, or accuracy guarantee. Use fictional/public approved data only. Human review required.

## Management demo (3 minutes)

1. Explain manual policy search problem and the fictional document.
2. Index it live, ask about compulsory own-damage deductible, open page 1 evidence.
3. Ask about claim documents, open page 3 evidence.
4. Ask an unsupported premium question; check that the answer refuses to invent.
5. Show architecture, actual test results, limitations and next steps.

## References

- https://console.groq.com/docs/text-chat
- https://console.groq.com/docs/models
- https://docs.trychroma.com/
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app
