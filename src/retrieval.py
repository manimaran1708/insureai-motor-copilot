from uuid import uuid4
from src.documents import Chunk


def to_float_lists(vectors):
    """Convert embeddings (NumPy arrays or plain lists) to lists of Python floats, which ChromaDB accepts."""
    return [[float(x) for x in v] for v in vectors]


class VectorIndex:
    def __init__(self, chunks, embedder):
        import chromadb
        self.embedder = embedder
        self.client = chromadb.EphemeralClient()
        self.name = 'policy_' + uuid4().hex
        self.collection = self.client.create_collection(self.name, embedding_function=None)
        self.count = len(chunks)
        try:
            for start in range(0, len(chunks), 100):
                batch = chunks[start:start+100]
                texts = [c.text for c in batch]
                self.collection.add(ids=[str(start+i) for i in range(len(batch))], documents=texts,
                    embeddings=to_float_lists(embedder(texts)),
                    metadatas=[{'file': c.file, 'page': c.page} for c in batch])
        except Exception:
            self.close()
            raise

    def search(self, question, k=4):
        result = self.collection.query(query_embeddings=to_float_lists(self.embedder([question])),
            n_results=min(k, self.count), include=['documents','metadatas'])
        return [Chunk(t, m['file'], m['page']) for t,m in zip(result['documents'][0], result['metadatas'][0])]

    def close(self):
        self.client.delete_collection(self.name)
