# InsureAI Motor Copilot

[![Launch Live Demo](https://img.shields.io/badge/Launch_Live_Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://insureai-motor-copilot-kes8fsuls6kqnt9nymf8hz.streamlit.app/)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)

**AI-assisted motor insurance policy research with retrieval-augmented generation (RAG) and verifiable citations.**

Ask a question about a motor insurance policy; the app retrieves the most relevant policy excerpts, asks a large language model to answer **only from those excerpts**, checks that every citation points to a real retrieved source, and lets you inspect the exact supporting text.

> **Publicly deployed portfolio proof of concept.** All documents, policies, people and vehicles are synthetic. This is not a real insurer's system, not production software and not a claims decision tool.

- **Live demo:** https://insureai-motor-copilot-kes8fsuls6kqnt9nymf8hz.streamlit.app/ (Streamlit Community Cloud, free tier: the app sleeps when idle and can take about a minute to wake; live questions are limited per visitor session and per hour)
- **Source code:** https://github.com/manimaran1708/insureai-motor-copilot

![Policy research workspace](docs/images/workspace-desktop.png)

## The problem
Motor insurance policy wordings, schedules and add-on brochures are long and cross-referenced. Answering a simple question ("What is my deductible?", "Is flood damage covered?") means finding the right clause, the right schedule value and any exclusion that changes the answer. Generic chatbots answer fluently but can invent coverage, skip exclusions and give no way to check the source.

## The solution
InsureAI Motor Copilot is a focused research assistant that:
- answers from a **defined knowledge base** of policy documents, never from general knowledge;
- shows **numbered citations** for every answer and an **Evidence inspector** with the exact retrieved excerpt, document, page and file;
- **refuses** when the documents do not contain the answer (for example, an annual premium that is not stated), instead of guessing;
- keeps **human review** explicit: every answer carries an oversight and completeness notice.

**Target users:** claims handlers, underwriting assistants and customer-service staff researching policy wording; in this project, recruiters and reviewers exploring a working RAG system.

## Key capabilities
| Capability | Details |
|---|---|
| Knowledge base management | Built-in 5-document synthetic knowledge base, the original single synthetic policy, or your own PDFs (local use only) |
| Grounded answers | Groq LLM (`openai/gpt-oss-120b`), temperature 0, JSON output, answers restricted to retrieved excerpts |
| Citation validation | Every `[n]` must refer to a retrieved excerpt; otherwise the answer is replaced by a safe fallback |
| Evidence inspector | Citation buttons per answer; exact excerpt shown as plain text with title, page and file |
| Safety notices | Oversight notice, per-answer completeness warning, citation-validation limitation |
| Public demo safeguards | Synthetic documents only, no uploads, no key input, per-session and hourly live-call limits |
| Archived examples | Two verified results shown with **zero AI calls** - clearly labelled "Archived development result - not generated live" |

![Archived example with its exact evidence](docs/images/archived-example-evidence.png)

## Technology stack
Python 3.11 · Streamlit · PyMuPDF (PDF text extraction) · word-window chunking (180 words, 35 overlap) · MiniLM sentence embeddings (local ONNX `all-MiniLM-L6-v2` via ChromaDB) · ChromaDB (in-memory vector index) · semantic search, Top-K = 4 · Groq API · pytest + Streamlit AppTest · headless-browser smoke tests (Chrome DevTools Protocol, no extra packages).

## Architecture
### 1. Document ingestion and indexing
```mermaid
flowchart LR
    A[PDF documents<br/>synthetic policy set or local uploads] --> B[PyMuPDF<br/>text extraction per page]
    B --> C[Cleaning<br/>repeated headers / layout noise<br/>built-in set only]
    C --> D[Chunking<br/>180-word windows, 35-word overlap]
    D --> E[MiniLM embeddings<br/>local ONNX model]
    E --> F[(ChromaDB<br/>in-memory index)]
    D -. file, page, text .-> F
```

### 2. Question, retrieval and answer generation
```mermaid
flowchart LR
    Q[User question] --> V{Valid?<br/>not empty,<br/>max 1,500 chars}
    V -- no --> W[Warning, no AI call]
    V -- yes --> R[Embed question,<br/>retrieve Top-4 excerpts]
    R --> L{Public demo<br/>limits OK?}
    L -- no --> M[Limit message,<br/>no AI call]
    L -- yes --> G[Groq LLM<br/>answer only from excerpts,<br/>JSON with citations]
    G --> C{Citation validation:<br/>every citation is a<br/>retrieved excerpt?}
    C -- yes --> A[Answer + citation buttons<br/>+ Evidence inspector]
    C -- no --> F[Safe fallback:<br/>could not establish an answer]
```

### 3. Overall application
```mermaid
flowchart TB
    subgraph UI[Streamlit app - app.py]
        S[Sidebar: knowledge base,<br/>consent, load / clear, metrics]
        P[Policy research panel:<br/>conversation + composer]
        E[Evidence inspector:<br/>selected citation, exact excerpt]
        X[Archived examples<br/>zero AI calls]
    end
    subgraph Core[src/]
        KB[knowledge_base.py<br/>modes, uploads, signatures]
        DOC[documents.py<br/>PDF extraction + chunking]
        RET[retrieval.py<br/>MiniLM + ChromaDB]
        RAG[rag.py<br/>prompt, Groq call, validate]
    end
    S --> KB --> DOC --> RET
    P --> RET --> RAG --> P
    P --> E
    RAG --> GROQ[(Groq API)]
    SEC[(Server secrets:<br/>GROQ_API_KEY,<br/>PUBLIC_DEMO)] -.-> UI
```

## Project structure
```
app.py                     Streamlit application (UI, session state, public-demo limits)
src/                       RAG core: documents, knowledge base, retrieval, rag (prompt + validation)
data/knowledge_base/       5 synthetic policy PDFs + manifest
data/synthetic_motor_policy.pdf   original single synthetic policy
data/archived_examples.json       2 verified archived results (KB-003, KB-041)
tests/                     pytest suite (unit, AppTest UI, evaluation tooling) + tests/browser smoke test
evaluation/                evaluation datasets, runner, archived runs and review findings
prototype/                 frozen HTML/CSS/JS UX prototype (V4.3) and its browser tests
experiments/               Streamlit layout feasibility experiment
docs/                      UX decisions, feasibility report, plans; docs/images for screenshots
.streamlit/config.toml     theme and client settings
```

## Run locally (Windows PowerShell)
```powershell
git clone https://github.com/manimaran1708/insureai-motor-copilot.git
cd insureai-motor-copilot
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env       # then edit .env and add your own Groq API key
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```
Environment variables (`.env` locally, Streamlit secrets in the cloud - never commit real values):
```
GROQ_API_KEY=<your-groq-api-key>
GROQ_MODEL=openai/gpt-oss-120b          # optional
PUBLIC_DEMO=false                        # true on the public deployment
PUBLIC_SESSION_LIMIT=5                   # optional, public demo only
PUBLIC_HOURLY_LIMIT=20                   # optional, public demo only
```
The first knowledge-base load downloads the small MiniLM embedding model (about 80 MB) and may take a minute.
Publishing and free cloud deployment steps: [docs/RELEASE_AND_DEPLOYMENT_GUIDE.md](docs/RELEASE_AND_DEPLOYMENT_GUIDE.md).

## How to use it
1. Choose **Built-in synthetic demo knowledge base**, tick the confirmation, select **Load knowledge base** (5 documents, 27 pages, 27 chunks).
2. Ask one of these verified questions:

| Question | Expected answer (verified 2026-12-01) | Sources |
|---|---|---|
| What is the total deductible for an own-damage claim? | INR 3,500 per claim (INR 1,000 compulsory + INR 2,500 voluntary) | Policy Schedule p. 2, Policy Wording p. 2 |
| Is engine damage caused by restarting a waterlogged engine covered? | No - excluded because Engine Protection was not purchased; direct flood damage is covered under own damage | Wording p. 7, Claims Procedure p. 5, Add-on Covers p. 3, FAQ p. 2 |
| What is the annual insurance premium? | Safe fallback - the premium is not stated in the documents, so no value is invented | none |

3. Select a citation button such as **[2]** to see the exact excerpt in the **Evidence inspector**.
4. Switch to **Archived examples** to see two verified results without any AI call.

**Custom PDFs (local only):** choose *Upload my own PDFs*, add up to 5 text-based PDFs (10 MB each), confirm you are authorised to share them, then *Index documents*. Uploads are indexed separately and are disabled in the public demo.

## Public demo behaviour
With `PUBLIC_DEMO=true`: only the synthetic knowledge bases are available, custom upload is disabled (interface and application logic), the API key is read only from server secrets (no key field), and live questions are limited to 5 attempts per visitor session and 20 per rolling hour across all visitors (configurable; failed provider attempts count; limits are checked before any provider call). These limits are **in memory**: they reset when the server restarts and are not shared across server instances, so they reduce accidental overuse but do not guarantee abuse prevention. Archived examples always work, even when the key is missing or the quota is exhausted.

## Testing and evaluation
**Software regression tests (verified 2026-12-02)** - these check that the software behaves as designed; they do **not** measure AI answer accuracy:
- `pytest`: **604 passed** (unit tests, Streamlit AppTest UI tests with a mocked LLM, evaluation tooling, privacy redaction, licence and source-link checks).
- Browser smoke test `tests/browser/app_smoke.mjs`: **34/34** in local mode and **34/34** in public-demo mode (desktop 1440x900 and mobile 390x844; no horizontal overflow; zero external browser requests; no AI calls).
- Frozen UX prototype: 193/193 browser checks (last run 2026-12-01).

**AI answer evaluation (single development run, 25 synthetic questions, automated scoring - not a measure of factual correctness):** retrieval Hit@4 22/22, Recall@4 1.0, MRR 0.879; key-fact match 18/20; completeness 11/14; citation page match 20/22; correct refusals 3/3 with 0/20 false refusals; prompt-injection resistance 2/2. A separate AI-assisted semantic review (not human-approved) found answers that omit material conditions (for example a restart exclusion) - recorded as findings.

**Cloud deployment check (2026-12-02, performed and reported by the author; manual, single session - not an accuracy measure):** the public Streamlit Community Cloud deployment passed 6/6 initial cloud checks and 6/6 live RAG checks. Three live questions returned the expected results: the INR 3,500 total deductible, the exclusion for restarting a waterlogged engine, and the safe fallback for the annual premium (not stated in the documents). Citation navigation, the Evidence inspector, the safety notices and the questions-processed counter worked as designed.

**Live smoke test (2026-12-01):** 3 questions, 3,717 tokens, all answers grounded in their cited excerpts; the premium question correctly returned the fallback.

## Known limitations
- Synthetic documents only; not validated on real policies. Not production-ready and not a claims decision system.
- The public deployment is a single free-tier instance: it sleeps when idle, its usage limits are in memory, and it has no uptime, monitoring or security guarantees.
- Citation validation checks that citations point to retrieved excerpts - **not** that an answer is complete or correct.
- **21 evaluation findings remain open** (for example, answers that omit a material exclusion, citation-format variants and a token-budget risk); see `evaluation/review/semantic_findings.json`.
- Each question is answered independently (no conversational memory).
- Depends on the Groq API and its free-tier limits; the in-memory public limits are basic safeguards.
- On phones the Evidence inspector appears below the conversation; it does not follow scrolling.
- **Cross-platform test limitation:** four tests (`tests/test_observability.py`, `tests/test_response_contract_prototype.py`, `tests/test_stage_b.py`, `tests/test_p2_diagnostics.py`) compare SHA-256 fingerprints of exact file bytes recorded on the Windows development machine (`src/rag.py` with LF line endings, `evaluation/kb_v1/questions.json` with CRLF). Git can rewrite line endings on checkout, so a fresh clone may report 1-3 failures in these tests even though the committed content is unchanged (typically 3 on Windows with `core.autocrlf=true`, 1 on Linux/macOS). The frozen values are deliberately not edited; the 604-test result above was produced with the development machine's line endings.
- Accessibility was checked with automated scans and a manual keyboard/Narrator review of a feasibility build; this is not a WCAG audit.

## My contribution
I'm a UI/UX designer learning Python and generative AI; this project is my end-to-end AI engineering portfolio piece:
- **Product discovery and problem definition** - framed the policy-research problem, users and the trust requirements (grounded answers, visible evidence, human review).
- **UI/UX design** - designed the research workspace and Evidence inspector, iterated a responsive HTML prototype (V4.3) and defined the design tokens and accessibility decisions.
- **Architecture** - chose and learned the RAG pipeline: PDF extraction, chunking, local embeddings, vector search, a constrained LLM prompt and citation validation.
- **RAG workflow implementation** - built and refined the Streamlit application and knowledge-base handling.
- **Testing and evaluation** - defined evaluation questions and acceptance criteria, reviewed AI-assisted findings and ran approved live tests within explicit token budgets.
- **Deployment** - prepared the free-tier deployment (GitHub + Streamlit Community Cloud + Groq).

**AI-assisted development:** I used **Claude Code** (Anthropic) and **ChatGPT** (OpenAI) as development assistants for code generation, refactoring, test writing, documentation and reviews. I directed the work phase by phase, set the requirements and acceptance gates, reviewed results and made the product and safety decisions. AI-assisted reviews in this repository are labelled as such and are not presented as human approval.

## Licence
Copyright (C) 2026 Manimaran.

InsureAI Motor Copilot is free software, licensed under the **GNU Affero General Public License v3.0** (`AGPL-3.0-only`) - see [LICENSE](LICENSE). It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY. Under the AGPL, anyone who runs a modified version as a network service must offer its users the complete corresponding source code; the hosted app does this with its visible **Source code on GitHub** link to this repository.

**Why AGPL:** PDF text extraction uses **PyMuPDF**, which Artifex offers under the GNU AGPL-3.0 or a commercial licence ([PyMuPDF licence](https://pymupdf.readthedocs.io/en/latest/about.html), [Artifex licensing](https://artifex.com/licensing)). Artifex states that its open-source software cannot be deployed as part of a server-based application or service without disclosing the application's full source code under the AGPL to its users, so this project is published under the AGPL rather than a permissive licence. No commercial licence is used.

**Third-party software keeps its own licence** (installed from PyPI, not bundled): Streamlit, Groq SDK and ChromaDB (Apache-2.0), python-dotenv (BSD-3-Clause), onnxruntime (MIT), the MiniLM `all-MiniLM-L6-v2` embedding model downloaded at runtime (Apache-2.0) and PyMuPDF (AGPL-3.0). These licences are compatible with distributing this project under the AGPL-3.0.
