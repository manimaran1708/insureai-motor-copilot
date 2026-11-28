import pytest
from src.documents import Chunk
from src.retrieval import VectorIndex

def test_real_chroma_with_mock_embeddings():
    pytest.importorskip('chromadb')
    def embed(texts):
        return [[1.0,0.0] if 'collision' in t else [0.0,1.0] for t in texts]
    idx = VectorIndex([Chunk('collision','sample.pdf',2),Chunk('breakdown','sample.pdf',3)],embed)
    try:
        assert idx.search('collision',1)[0].page == 2
    finally:
        idx.close()


# Regression tests: the real MiniLM embedder returns NumPy float32 arrays, not lists of Python floats.
# list(v) on such an array yields numpy.float32 items, which ChromaDB rejected with ValueError.

def float32_embed(texts):
    np = pytest.importorskip('numpy')
    return [np.array([1.0,0.0] if 'collision' in t else [0.0,1.0], dtype=np.float32) for t in texts]

def plain_embed(texts):
    return [[1.0,0.0] if 'collision' in t else [0.0,1.0] for t in texts]

CHUNKS = [Chunk('collision','sample.pdf',2), Chunk('breakdown','sample.pdf',3)]

def test_indexing_accepts_numpy_float32_embeddings():
    pytest.importorskip('chromadb')
    idx = VectorIndex(CHUNKS, float32_embed)
    try:
        assert idx.collection.count() == 2
        assert idx.search('collision',1)[0].page == 2
    finally:
        idx.close()

def test_query_accepts_numpy_float32_embedding():
    pytest.importorskip('chromadb')
    idx = VectorIndex(CHUNKS, plain_embed)  # index with plain floats so only the query path is tested
    try:
        idx.embedder = float32_embed
        assert idx.search('collision',1)[0].page == 2
    finally:
        idx.close()
