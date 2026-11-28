# Understand your MVP before the demo

1. `extract_chunks(name, content)`: a function receives a filename and PDF bytes. Each Chunk is a Python dataclass (a record with text, file and page). The word window overlaps the preceding window so nearby terms stay together.
2. `VectorIndex`: think of a library catalog. An embedding turns a piece of text into numbers representing semantic patterns. Chroma searches nearby vectors instead of only matching exact words. No model training is done here.
3. `index.search(question)`: creates a question vector with the same embedding model and returns up to four relevant passages. This is retrieval.
4. `messages(question, chunks)`: builds a system instruction plus JSON containing the question and numbered evidence. This is augmentation.
5. `ask(...)`: calls a hosted language model through the Groq SDK. The LLM generates a JSON answer. This is generation.
6. `validate(...)`: checks that sources exist and match the inline citation IDs. It cannot guarantee that the answer actually follows the cited evidence. Human evaluation is necessary.
7. Streamlit reruns Python on UI interaction. `session_state` retains the index and displayed history for the session; the cached embedding model avoids reinitializing it for each interaction.

## Practice sequence

- Read `documents.py`; explain parameter vs argument and the for loop.
- Print extracted chunks in a terminal and locate page metadata.
- Read `retrieval.py`; explain a class, method, vector and nearest-neighbor query.
- Read `rag.py`; explain dictionaries, JSON, API key, system/user roles and try/except.
- Run tests and add one new evaluation question.
- Change a synthetic policy term, re-index, and verify that the answer changes.

## Honest interview pitch

I developed an AI-assisted insurance research MVP integrating page-aware PDF extraction, local embeddings, Chroma vector retrieval and a hosted LLM. I am building my Python engineering skills and validating the system with documented test cases. This is a prototype, not a production claims decision engine.
