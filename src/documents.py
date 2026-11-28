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


# --------------------------------------------------------------------------- Experiment 1C: layout-aware
# Signals of substantive policy content: a line containing any of these is NEVER removed, even in a margin.
SUBSTANTIVE = re.compile(
    r'(?:INR|Rs\.?|₹|\$|€|£)\s?\d|\d+(?:\.\d+)?\s?%|\d{1,3}(?:,\d{3})+|'
    r'\b(?:deductibles?|excess|exclu\w*|not covered|covered|coverage|cover is|limits?|limited|sum insured|premium|'
    r'waiting period|must|shall|required|liabilit\w*|IDV|no claim bonus|NCB|conditions?|warrant\w*|subject to)\b',
    re.IGNORECASE)
# Disclaimer wording: one copy is kept on the first page so the document still says it is synthetic.
DISCLAIMER = re.compile(r'not (?:a )?(?:real|actual) insurance|not (?:insurance|legal) advice|'
                        r'synthetic (?:document|only|data)|for illustration only|disclaimer', re.IGNORECASE)
PAGE_NUMBER = re.compile(r'\bpage\s*\d+(?:\s*(?:of|/)\s*\d+)?\b', re.IGNORECASE)


@dataclass(frozen=True)
class Line:
    text: str
    y0: float     # top of the line, as a share of page height (0 = top edge, 1 = bottom edge)
    y1: float
    x0: float     # left edge, as a share of page width


def layout_lines(page):
    """Text lines with page-relative positions, or None when layout information is unreliable."""
    width, height = page.rect.width, page.rect.height
    if not width or not height:
        return None
    try:
        blocks = page.get_text('dict')['blocks']
    except Exception:
        return None
    lines = []
    for block in blocks:
        if block.get('type') != 0:
            continue
        for line in block.get('lines', []):
            text = ''.join(span['text'] for span in line['spans']).strip()
            if text:
                x0, y0, _, y1 = line['bbox']
                lines.append(Line(text, y0 / height, y1 / height, x0 / width))
    return lines


def layout_boilerplate(pages, margin=0.10, share=0.6, min_pages=3, tolerance=0.02, keep_disclaimer_copy=True):
    """Decide which (page_index, line_index) to remove. A line is removed only when ALL hold:
    in the top/bottom margin; same text (digits ignored) in the same margin on >= share of pages;
    consistent position (spread <= tolerance); no substantive policy signal. Disclaimers keep their
    first occurrence. Anything else is kept. Returns (remove_set, report)."""
    report = {'status': 'applied', 'removed': [], 'kept': []}
    if len(pages) < min_pages:
        return set(), {**report, 'status': f'skipped: fewer than {min_pages} pages'}
    if any(p is None for p in pages):
        return set(), {**report, 'status': 'skipped: layout unavailable'}
    hits = {}
    for pi, lines in enumerate(pages):
        for li, line in enumerate(lines):
            zone = 'top' if line.y1 <= margin else 'bottom' if line.y0 >= 1 - margin else 'body'
            hits.setdefault((_line_key(line.text), zone), []).append((pi, li))
    threshold = max(2, ceil(share * len(pages)))
    remove = set()
    for (key, zone), positions in hits.items():
        page_count = len({pi for pi, _ in positions})
        if page_count < threshold:
            continue
        sample = pages[positions[0][0]][positions[0][1]].text
        entry = {'text': key, 'zone': zone, 'pages': page_count}
        if zone == 'body':
            report['kept'].append({**entry, 'reason': 'repeated in page body (never removed)'})
            continue
        ys = [pages[pi][li].y0 for pi, li in positions]
        if max(ys) - min(ys) > tolerance:
            report['kept'].append({**entry, 'reason': f'inconsistent position (spread {max(ys) - min(ys):.3f})'})
            continue
        if SUBSTANTIVE.search(PAGE_NUMBER.sub('', sample)):
            report['kept'].append({**entry, 'reason': 'substantive policy signal'})
            continue
        targets = sorted(positions)
        if DISCLAIMER.search(sample) and keep_disclaimer_copy:
            targets = targets[1:]                     # keep the first occurrence of a disclaimer
            entry['kept_first_occurrence'] = True
        remove.update(targets)
        entry['words_removed'] = sum(len(pages[pi][li].text.split()) for pi, li in targets)
        report['removed'].append(entry)
    return remove, report


def _layout_page_words(page_lines, layout, options):
    """Page words after layout-aware stripping; pages without removals keep their exact legacy text."""
    remove, _ = layout_boilerplate(layout, **options)
    result = []
    for pi, legacy in enumerate(page_lines):
        if not any(p == pi for p, _ in remove):
            result.append(' '.join(legacy).split())
            continue
        kept = sorted((line for li, line in enumerate(layout[pi]) if (pi, li) not in remove),
                      key=lambda l: (round(l.y0, 3), l.x0))
        result.append(' '.join(line.text for line in kept).split())
    return result


def boilerplate_report(content, **options):
    """What layout-aware stripping would remove, protect or keep (no chunking)."""
    with fitz.open(stream=content, filetype='pdf') as doc:
        layout = [layout_lines(page) for page in doc]
    return layout_boilerplate(layout, **options)[1]


def extract_chunks(name: str, content: bytes, size: int = 180, overlap: int = 35, strip_repeated: bool = False,
                   strip_layout: bool = False, layout_options: dict | None = None):
    """Extract page-local word windows; page numbers are one-based.
    Optional cleaning (both OFF by default):
      strip_repeated=True - Experiment 1A: remove lines repeated on most pages (kept for reproducibility).
      strip_layout=True   - Experiment 1C: conservative layout-aware removal of margin boilerplate."""
    if strip_repeated and strip_layout:
        raise ValueError('Choose one cleaning mode: strip_repeated or strip_layout')
    if not 0 <= overlap < size:
        raise ValueError('Invalid chunk size or overlap')
    if len(content) > 10 * 1024 * 1024:
        raise ValueError('PDF exceeds 10 MB')
    chunks = []
    with fitz.open(stream=content, filetype='pdf') as doc:
        if doc.needs_pass or len(doc) > 100:
            raise ValueError('Encrypted PDFs or PDFs over 100 pages are unsupported')
        page_lines = [page.get_text(sort=True).splitlines() for page in doc]
        layout = [layout_lines(page) for page in doc] if strip_layout else None
    if strip_layout:
        page_words = _layout_page_words(page_lines, layout, layout_options or {})
    else:
        remove = repeated_lines(page_lines) if strip_repeated else set()
        page_words = [' '.join(l for l in lines if _line_key(l) not in remove).split() for lines in page_lines]
    for number, words in enumerate(page_words, 1):
        for start in range(0, len(words), size-overlap):
            chunks.append(Chunk(' '.join(words[start:start+size]), Path(name).name, number))
            if start+size >= len(words):
                break
    if not chunks:
        raise ValueError('No extractable text. Scanned PDFs need OCR (not included).')
    return chunks
