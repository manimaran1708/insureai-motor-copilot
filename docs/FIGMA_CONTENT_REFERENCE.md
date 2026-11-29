# Figma content reference - priority screens 01-04 (synthetic data only)

Generated 2026-11-29 **from the real sources**, not retyped. Strings come from `app.py` constants and literals (parsed, not
executed) and `src/knowledge_base.py`; document metadata from `data/knowledge_base/manifest.json` and the real chunking; the
answer and excerpts from the archived development run `evaluation/results/history/20261128T124208Z_p25-step0-baseline-kb-dev-D` (KB-003).
- **Excerpts:** recovered exactly by matching the archived evidence fingerprint. **No new answers were generated.**
- **Copy and paste:** strings contain typographic characters (U+2011 non-breaking hyphen, U+202F narrow no-break space), so copy
  them from this file rather than retyping.
- **Labels:** **EXISTING** = what the app shows today; **PROPOSED** = a Concept A interaction for the Figma design (not built).

## 1. Header and mandatory notices (EXISTING, verbatim)
- Title: "InsureAI Motor Copilot"
- Caption: "DOCUMENT INTELLIGENCE  /  MOTOR INSURANCE RESEARCH  /  MVP (not production)"
- Oversight banner, synthetic modes: "AI-assisted policy research using synthetic documents. Final claim decisions require authorized human review."
- Oversight banner, upload mode: "AI-assisted document research. Upload only documents you are authorized to share. Questions and retrieved excerpts are sent to the configured AI provider. Final claim decisions require authorized human review."
- Built-in data label: "Synthetic demonstration data - fictional policy MTR-DEMO-001. Not a real insurance contract."
- Under every generated answer: "AI-generated answers may omit relevant exclusions, conditions or limits. Review the cited excerpts and full policy wording before relying on an answer."
- Sources heading: "**Sources** - Citation validation checks source references, not factual accuracy or completeness."
- Per-answer caption: "AI-assisted research, not a claim decision. Retrieval + generation: <seconds> s" (archived example: 1.163 s)

## 2. Knowledge-base panel (sidebar) - EXISTING labels
- Panel heading: "Knowledge base"; selector label: "Documents"
  - mode option: "Built-in synthetic demo knowledge base (5 documents)"
  - mode option: "Original synthetic sample policy (1 document)"
  - mode option: "Upload my own PDFs"
- Confirmation checkbox: "I confirm these documents are safe to send to Groq (questions and retrieved excerpts are sent)."
- Primary button: "Load knowledge base" (synthetic modes) / "Index documents" (upload mode); secondary: "Clear index and answers"
- Upload field (upload mode only): "Approved PDFs (max 5, 10 MB each)"; note: "Uploaded documents are indexed on their own, never mixed with the built-in documents, and are not cleaned."
- Debug toggle: "Show retrieved evidence (debug)" (off by default)
- API key field (only if not configured): "Groq API key" (password field); model caption: "Model: openai/gpt-oss-120b (set GROQ_MODEL to override)"

## 3. Screen 01 - Initial workspace (EXISTING states)
- Assistant heading: "Policy assistant"; suggestions heading: "Try asking"
- Empty-state message: "Select a knowledge base in the sidebar, confirm, and load it to begin."
- Metrics before loading: Documents 0 | Pages 0 | Text chunks 0 | Questions answered 0
- Question input placeholder: "Ask a policy question" (max 1500 characters); **disabled** until ready.
- **Disabled-state explanations (EXISTING):**
  - no knowledge base: "Select a knowledge base in the sidebar, confirm, and load it to begin."
  - documents changed (stale): "The selected documents changed. Index them again before asking questions."
  - missing key: "Enter a Groq API key (or set GROQ_API_KEY) to generate answers."
  - invalid model setting: "The configured model ID (GROQ_MODEL) is not valid."
  - confirmation not ticked: *no explicit message today; the Load button and chat are simply disabled* - **PROPOSED:** show the reason.
- Suggested questions, built-in mode: "What is the IDV of the insured vehicle?"; "Is direct flood damage covered under MTR-DEMO-001?"; "Which add-on covers were purchased?"; "How soon must I notify an accident?"; "What is the annual premium?"
- Suggested questions, original mode: "What is the compulsory own-damage deductible?"; "What documents are required for a claim?"; "Does the policy cover flood-related engine damage?"; "What is the annual premium?"
- Suggestions caption: "Each question is independent. Sources can be inspected below each answer."
- **PROPOSED:** clickable suggestions (today they are plain text).

## 4. Screen 02 - Knowledge base ready (EXISTING values for the built-in mode)
- Indexing spinner: "Indexing in progress: extracting text and building embeddings..."; success: "Knowledge base ready."; repeat load: "Already indexed - nothing to rebuild."
- Metrics: Documents **5** | Pages **27** | Text chunks **27** | Questions answered **0**
- Document list (title, file, pages, chunks):

| Title | File | Pages | Chunks |
|---|---|---|---|
| Motor Policy Schedule | motor_policy_schedule.pdf | 4 | 4 |
| Motor Policy Wording | motor_policy_wording.pdf | 9 | 9 |
| Motor Add-on Covers | motor_addon_covers.pdf | 5 | 5 |
| Motor Claims Procedure | motor_claims_procedure.pdf | 5 | 5 |
| Motor Insurance FAQ | motor_insurance_faq.pdf | 4 | 4 |

- Policy (fictional): MTR-DEMO-001; all documents synthetic.
- Mode-switch notice: "The knowledge base selection changed, so the previous index and answers were cleared."
- **PROPOSED:** per-document status badges ("Indexed").

## 5. Screen 03 - Answer and evidence inspection (EXISTING archived content)
- Answering spinner: "Retrieving evidence and generating answer..."
- **Question (KB-003, dev):** "What is the total deductible for each own-damage claim?"
- **Validated answer (archived, verbatim):** "The total deductible for each own‑damage claim is INR 3,500 (INR 1,000 compulsory + INR 2,500 voluntary) [1][2]."
- Retrieved excerpts (4, in order): motor_policy_wording.pdf#2, motor_policy_schedule.pdf#2, motor_policy_wording.pdf#3, motor_policy_wording.pdf#4. **Accepted citations:** motor_policy_wording.pdf#2, motor_policy_schedule.pdf#2.
- Model openai/gpt-oss-120b; prompt v2; built-in knowledge base (Variant D).
- **Source cards** (EXISTING label format `[n] <title> - page <p>`; excerpt = exact chunk text):

### [1] Motor Policy Wording - page 2
File: `motor_policy_wording.pdf`

```text
Definitions (part 2) Partial loss and total loss Partial loss: damage that can be economically repaired. Total loss: the vehicle is stolen and not recovered, or the estimated cost of repair exceeds 75% of the IDV (a constructive total loss). Deductibles Compulsory deductible: the fixed part of each own-damage claim borne by the insured (INR 1,000 per claim for MTR-DEMO-001). Voluntary deductible: an additional amount the insured agreed to bear (INR 2,500 per claim for MTR-DEMO-001), applied in addition to the compulsory deductible. Depreciation The reduction applied to the cost of replacement parts in a partial-loss claim, unless the Zero Depreciation add-on applies. Consumables Items such as engine oil, coolant, brake fluid, nuts, bolts and clips that are used up during a repair. Network garage A repairer approved by the insurer for cashless repairs.
```

### [2] Motor Policy Schedule - page 2
File: `motor_policy_schedule.pdf`

```text
Sum insured and deductibles Insured declared value Insured declared value (IDV) of the vehicle: INR 600,000. The IDV is the maximum amount payable for a total loss or theft of the vehicle. Accessories Electrical and non-electrical accessories: none declared. No separate accessory sum insured applies. Deductibles Compulsory own-damage deductible: INR 1,000 per claim. Voluntary deductible: INR 2,500 per claim, in addition to the compulsory deductible. Total deductible for each own-damage claim: INR 3,500 (INR 1,000 compulsory plus INR 2,500 voluntary). No Claim Bonus No Claim Bonus (NCB) applied at inception: 20%.
```

- **PROPOSED interaction:** a citation selector `[1] [2]` under the answer shows the selected card in the evidence panel. The
  selection is keyed by (answer, citation ID). Default: `[1]` of the latest answer.
- Known display issue in other archived answers: duplicated markers such as `【2】【1】 [2] [1]` (SR-011). Design for it; do not hide citations.

## 6. Screen 04 - Fallback and no-evidence states (EXISTING)
- **Fallback** (the citation check rejected the answer, or the model abstained): info box "I could not establish an answer from the retrieved policy excerpts." + caption "The assistant only answers when it can cite the policy excerpts."
  - Example question with an archived fallback (KB-041, dev): "What is the annual premium for MTR-DEMO-001?"
- **No evidence:** info "No relevant policy excerpts were found for this question."
- Both still show the completeness notice and the "AI-assisted research, not a claim decision" caption, and **no source cards**.
- **PROPOSED:** evidence panel empty state, e.g. "No sources for this answer" (copy to be approved).

## 7. Error and validation messages (EXISTING, verbatim)
- **Answering errors (one red line):**
  - TIMEOUT: "The AI service did not respond in time. Please try again."
  - RATE_LIMIT: "The AI service is busy (rate limit reached). Please wait a minute and try again."
  - MODEL_UNAVAILABLE: "The configured AI model is not available. Check the GROQ_MODEL setting."
  - AUTH: "The API key was rejected. Check the GROQ_API_KEY setting."
  - CONNECTION: "Could not reach the AI service. Check the network connection."
  - FORMAT: "The answer could not be produced in a valid format. Please rephrase the question or try again."
  - UNEXPECTED: "Something went wrong while answering. Please try again."
- Indexing failure: "Indexing failed. Check that the PDFs contain selectable text and that the embedding model can be loaded."
- Empty question: "Please enter a question."; too long: "Questions are limited to 1500 characters."
- Upload validation: "Upload at least one PDF." / "Upload at most 5 PDFs." / "Each uploaded PDF needs a unique file name." /
  "<file> is not a PDF file." / "<file> is empty." / "<file> exceeds 10 MB." / "<file> does not look like a valid PDF." /
  "<file> could not be read as a PDF." / "<file>: No extractable text. Scanned PDFs need OCR (not included)."
- Built-in integrity: "Built-in document <file> is missing or has been modified."
