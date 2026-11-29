"""Knowledge-base modes and app-support helpers for the Streamlit app (M1). No Streamlit, no network, no model calls.

Modes are kept strictly separate so documents are never mixed:
  builtin_kb - the five synthetic MTR-DEMO-001 documents (data/knowledge_base), Variant D layout cleaning (evaluated in Phase 2.4)
  original   - the original single synthetic policy PDF (data/synthetic_motor_policy.pdf), no cleaning (Variant A)
  upload     - user-supplied PDFs only, no cleaning (preprocessing stays off for uploads)
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from src.documents import extract_chunks
from src.rag import FALLBACK

ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT / 'data' / 'knowledge_base'
ORIGINAL_PDF = ROOT / 'data' / 'synthetic_motor_policy.pdf'
DEFAULT_MODEL = 'openai/gpt-oss-120b'
MAX_UPLOADS = 5
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_QUESTION_CHARS = 1500
VARIANT_D = {'strip_layout': True, 'layout_options': {'keep_disclaimer_copy': False}}
SAFE_EXTRACT_MESSAGES = {'PDF exceeds 10 MB', 'Encrypted PDFs or PDFs over 100 pages are unsupported',
                         'No extractable text. Scanned PDFs need OCR (not included).'}   # messages raised by extract_chunks


@dataclass(frozen=True)
class Mode:
    key: str
    label: str
    synthetic: bool
    cleaning: dict


MODES = {
    'builtin_kb': Mode('builtin_kb', 'Built-in synthetic demo knowledge base (5 documents)', True, VARIANT_D),
    'original': Mode('original', 'Original synthetic sample policy (1 document)', True, {}),
    'upload': Mode('upload', 'Upload my own PDFs', False, {}),
}


class KnowledgeBaseError(ValueError):
    """A user-correctable problem with the selected documents (message is safe to display)."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(kb_dir: Path = KB_DIR):
    """The built-in manifest, verified against the files on disk (presence, SHA-256)."""
    path = kb_dir / 'manifest.json'
    try:
        manifest = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise KnowledgeBaseError('The built-in knowledge base manifest is missing or unreadable.') from e
    docs = manifest.get('documents') or []
    if len(docs) != 5:
        raise KnowledgeBaseError('The built-in knowledge base must list exactly five documents.')
    for d in docs:
        f = kb_dir / d['file']
        if not f.is_file() or sha256(f.read_bytes()) != d['sha256']:
            raise KnowledgeBaseError(f'Built-in document {d["file"]} is missing or has been modified.')
    return manifest


def titles(manifest=None):
    manifest = manifest or load_manifest()
    return {d['file']: d['title'] for d in manifest['documents']}


def validate_uploads(uploads):
    """uploads: list of (name, bytes). Returns the same list if acceptable, else raises KnowledgeBaseError."""
    if not uploads:
        raise KnowledgeBaseError('Upload at least one PDF.')
    if len(uploads) > MAX_UPLOADS:
        raise KnowledgeBaseError(f'Upload at most {MAX_UPLOADS} PDFs.')
    names = [Path(n).name for n, _ in uploads]
    if len(set(n.lower() for n in names)) != len(names):
        raise KnowledgeBaseError('Each uploaded PDF needs a unique file name.')
    for name, data in uploads:
        if not name.lower().endswith('.pdf'):
            raise KnowledgeBaseError(f'{Path(name).name} is not a PDF file.')
        if not data:
            raise KnowledgeBaseError(f'{Path(name).name} is empty.')
        if len(data) > MAX_UPLOAD_BYTES:
            raise KnowledgeBaseError(f'{Path(name).name} exceeds 10 MB.')
        if not data[:1024].lstrip().startswith(b'%PDF-'):
            raise KnowledgeBaseError(f'{Path(name).name} does not look like a valid PDF.')
    return [(Path(n).name, d) for n, d in uploads]


def files_for(mode_key, uploads=None):
    """(name, bytes) for the selected mode only - built-in modes never include uploads, upload mode never includes built-ins."""
    if mode_key == 'builtin_kb':
        manifest = load_manifest()
        return [(d['file'], (KB_DIR / d['file']).read_bytes()) for d in manifest['documents']]
    if mode_key == 'original':
        return [(ORIGINAL_PDF.name, ORIGINAL_PDF.read_bytes())]
    if mode_key == 'upload':
        return validate_uploads(uploads or [])
    raise KnowledgeBaseError('Unknown knowledge base mode.')


def index_signature(mode_key, files):
    """Identifies an index: same mode + same file names and bytes -> same signature (no re-index); anything else -> stale."""
    h = hashlib.sha256(mode_key.encode())
    for name, data in files:
        h.update(b'\x00' + name.encode() + b'\x00' + sha256(data).encode())
    return h.hexdigest()


def build_chunks(mode_key, files):
    """Chunks for the mode, using the evaluated preprocessing only for the built-in synthetic knowledge base."""
    cleaning = MODES[mode_key].cleaning
    chunks, per_doc = [], []
    for name, data in files:
        try:
            doc_chunks = extract_chunks(name, data, **cleaning)
        except ValueError as e:                                     # unreadable / scanned / encrypted / too large
            known = str(e) in SAFE_EXTRACT_MESSAGES
            raise KnowledgeBaseError(f'{name}: {e}' if known else f'{name} could not be read as a PDF.') from e
        except Exception as e:                                      # corrupt file: never show parser internals
            raise KnowledgeBaseError(f'{name} could not be read as a PDF.') from e
        chunks.extend(doc_chunks)
        per_doc.append({'file': name, 'pages': len({c.page for c in doc_chunks}), 'chunks': len(doc_chunks)})
    return chunks, per_doc


def resolve_model(env_value):
    """GROQ_MODEL override or the tested default. Raises KnowledgeBaseError for an obviously invalid value (no auto-switching)."""
    model = (env_value or '').strip() or DEFAULT_MODEL
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:-]{0,99}', model):
        raise KnowledgeBaseError('The configured model ID (GROQ_MODEL) is not valid.')
    return model


ERROR_MESSAGES = {
    'TIMEOUT': 'The AI service did not respond in time. Please try again.',
    'RATE_LIMIT': 'The AI service is busy (rate limit reached). Please wait a minute and try again.',
    'MODEL_UNAVAILABLE': 'The configured AI model is not available. Check the GROQ_MODEL setting.',
    'AUTH': 'The API key was rejected. Check the GROQ_API_KEY setting.',
    'CONNECTION': 'Could not reach the AI service. Check the network connection.',
    'FORMAT': 'The answer could not be produced in a valid format. Please rephrase the question or try again.',
    'UNEXPECTED': 'Something went wrong while answering. Please try again.',
}


def classify_error(exc):
    """Safe category from the exception type, HTTP status and provider error code only (never the message text)."""
    name, status = type(exc).__name__, getattr(exc, 'status_code', None)
    body = getattr(exc, 'body', None)
    code = ''
    if isinstance(body, dict):
        err = body.get('error', body)
        code = str(err.get('code', '')) if isinstance(err, dict) else ''
    if name in ('APITimeoutError', 'TimeoutError', 'ReadTimeout'):
        kind = 'TIMEOUT'
    elif status == 429 or name == 'RateLimitError':
        kind = 'RATE_LIMIT'
    elif status == 404 or code in ('model_not_found', 'model_decommissioned'):
        kind = 'MODEL_UNAVAILABLE'
    elif status in (401, 403) or name in ('AuthenticationError', 'PermissionDeniedError'):
        kind = 'AUTH'
    elif name in ('APIConnectionError', 'ConnectionError'):
        kind = 'CONNECTION'
    elif status == 400 and code == 'json_validate_failed':
        kind = 'FORMAT'
    else:
        kind = 'UNEXPECTED'
    return kind, ERROR_MESSAGES[kind]


def answer_state(answer, sources, retrieved):
    """Existing semantics only: NO_EVIDENCE (nothing retrieved), FALLBACK (validate()/ask() returned FALLBACK), ANSWERED."""
    if not retrieved:
        return 'NO_EVIDENCE'
    if answer == FALLBACK and not sources:
        return 'FALLBACK'
    return 'ANSWERED'


_MD_SPECIAL = re.compile(r'([\\`*_{}\[\]()#+\-.!|<>~])')


def safe_markdown(text):
    """Escape Markdown so model or document text is shown literally (no links, images or formatting injected)."""
    return _MD_SPECIAL.sub(r'\\\1', str(text))


def source_cards(sources, title_map=None):
    """Display data for accepted sources: [n], document title, file, page, exact excerpt (wording unchanged)."""
    title_map = title_map or {}
    return [{'citation': f'[{i}]', 'id': i, 'document': title_map.get(c.file, c.file), 'file': c.file, 'page': c.page,
             'excerpt': c.text} for i, c in sources]
