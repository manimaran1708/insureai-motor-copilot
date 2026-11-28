from collections import Counter
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import re
import fitz

@dataclass(frozen=True)
class Chunk:
    text: str
    file: str
    page: int


def _line_key(line):
    """Compare lines ignoring spacing and digits, so 'Page 3 of 9' matches 'Page 4 of 9'."""
    return re.sub(r'\d+', '#', ' '.join(line.split()))


def repeated_lines(pages, min_pages=3, share=0.6):
    """Keys of lines that appear on at least `share` of a document's pages (headers/footers).
    Documents with fewer than `min_pages` pages are never stripped."""
    if len(pages) < min_pages:
        return set()
    counts = Counter(key for lines in pages for key in {_line_key(l) for l in lines if l.strip()})
    threshold = max(2, ceil(share * len(pages)))
    return {key for key, count in counts.items() if count >= threshold}


def extract_chunks(name: str, content: bytes, size: int = 180, overlap: int = 35, strip_repeated: bool = False):
    """Extract page-local word windows; page numbers are one-based.
    strip_repeated=True removes lines repeated on most pages (headers/footers) before chunking (off by default)."""
    if not 0 <= overlap < size:
        raise ValueError('Invalid chunk size or overlap')
    if len(content) > 10 * 1024 * 1024:
        raise ValueError('PDF exceeds 10 MB')
    chunks = []
    with fitz.open(stream=content, filetype='pdf') as doc:
        if doc.needs_pass or len(doc) > 100:
            raise ValueError('Encrypted PDFs or PDFs over 100 pages are unsupported')
        page_lines = [page.get_text(sort=True).splitlines() for page in doc]
    remove = repeated_lines(page_lines) if strip_repeated else set()
    for number, lines in enumerate(page_lines, 1):
        words = ' '.join(l for l in lines if _line_key(l) not in remove).split()
        for start in range(0, len(words), size-overlap):
            chunks.append(Chunk(' '.join(words[start:start+size]), Path(name).name, number))
            if start+size >= len(words):
                break
    if not chunks:
        raise ValueError('No extractable text. Scanned PDFs need OCR (not included).')
    return chunks
