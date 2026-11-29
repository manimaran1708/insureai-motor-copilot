# M1 manual UI check (owner, about 10 minutes)

The automated live test was an **application-path integration test** (Streamlit AppTest), not a browser test. This checklist
covers what only a browser shows. Every question you ask makes **one live Groq call**, so keep it to one or two questions, or skip
the question step entirely.

1. **Start** (PowerShell, in the project folder):
   `.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost`
   Your browser opens `http://localhost:8501`. If it does not, open that address yourself.
2. **First screen:** the yellow notice reads "AI-assisted policy research using synthetic documents. Final claim decisions require
   authorized human review." The caption says "MVP (not production)". No answers are shown yet.
3. **Load the knowledge base:**
   1. In the sidebar keep "Built-in synthetic demo knowledge base (5 documents)" and read the synthetic-data label below it.
   2. Tick the confirmation box and click **Load knowledge base**.
   3. Expected: a spinner, then "Knowledge base ready."; the sidebar lists 5 documents (4 + 9 + 5 + 5 + 4 pages); the metrics show
      Documents 5, Pages 27, Text chunks 27.
4. **No duplicate indexing:** click **Load knowledge base** again. Expected: "Already indexed - nothing to rebuild." with no spinner.
5. **One question (optional; 1 call):** for example "Which add-on covers were purchased under MTR-DEMO-001?".
   - Expected: the answer names Zero Depreciation and Consumables Cover.
   - Under the answer: "AI-assisted research, not a claim decision", the citation disclaimer, and expandable source cards titled
     like "[1] Motor Add-on Covers - page 1". Opening a card shows the file name and the exact excerpt.
6. **Debug toggle:** switch on "Show retrieved evidence (debug)". A "Retrieved evidence (debug)" expander appears. Switch it off again.
7. **Mode switch:**
   1. Select "Original synthetic sample policy (1 document)". Expected: "The knowledge base selection changed, so the previous index
      and answers were cleared."; the answers disappear.
   2. Load it: Documents 1, Pages 3.
   3. Select "Upload my own PDFs". The uploader appears and the built-in documents are not listed. Uploading a non-PDF or an empty
      file shows a short error.
8. **Error states (no call needed):**
   - **Empty question:** submit only spaces. Expected: "Please enter a question."
   - **Missing key:** visible only if `GROQ_API_KEY` is not set. Expected: "Enter a Groq API key..." and a disabled chat box.
   - **Wrong model:** set `GROQ_MODEL` to an invalid value, then restart. Expected: "The configured model ID (GROQ_MODEL) is not
     valid." and a disabled chat box. Restore the setting afterwards.
9. **Stop:** press `Ctrl+C` in the PowerShell window. Check that no "streamlit" process is left in Task Manager.

**Note anything that looks wrong**, with a screenshot. Known and expected: the answers may omit exclusions (for example the flood
restart exclusion); a valid citation does not guarantee a correct or complete answer.
