from dataclasses import dataclass
from pathlib import Path
import fitz

@dataclass(frozen=True)
class Chunk:
    text: str
    file: str
    page: int


def extract_chunks(name: str, content: bytes, size: int = 180, overlap: int = 35):
    """Extract page-local word windows; page numbers are one-based."""
    if not 0 <= overlap < size:
        raise ValueError('Invalid chunk size or overlap')
    if len(content) > 10 * 1024 * 1024:
        raise ValueError('PDF exceeds 10 MB')
    chunks = []
    with fitz.open(stream=content, filetype='pdf') as doc:
        if doc.needs_pass or len(doc) > 100:
            raise ValueError('Encrypted PDFs or PDFs over 100 pages are unsupported')
        for number, page in enumerate(doc, 1):
            words = page.get_text(sort=True).split()
            for start in range(0, len(words), size-overlap):
                chunks.append(Chunk(' '.join(words[start:start+size]), Path(name).name, number))
                if start+size >= len(words):
                    break
    if not chunks:
        raise ValueError('No extractable text. Scanned PDFs need OCR (not included).')
    return chunks
