"""P3 - deterministic, evaluation-only qualifier detection (shadow mode). ITERATION 2.

Given a question, the final validated answer, the excerpts the model was shown and the accepted citation IDs, it lists
qualifying sentences (exclusions, conditions, deductibles, monetary limits, add-on status, eligibility, exceptions) from the
cited excerpts that look relevant to the question but are absent from - or contradicted by - the answer.

Guarantees:
- Read-only: never modifies the answer, never appends text, never generates policy facts. Quotes are exact substrings
  of the excerpt text (span recorded), with the excerpt's citation ID.
- Heuristic: every flag is POTENTIAL_MISSING_QUALIFIER, never a confirmed semantic failure; uncertainty is reported.
- Generic: no question IDs, expected answers, policy values or document-specific exceptions. The small lexicon below is
  general motor-insurance vocabulary; the noise patterns are generic page furniture (page numbers, disclaimers).
Not used by the application. Not imported by src/ or app.py.

Iteration 2 changes (protocol evaluation/phase25/p3_iter2_protocol.json): A credible-heading sections, B heading/header/footer
separated from the quoted body, C identifier-safe amounts and percentages, D stemming fix (loss) and depreciation synonyms,
E presence = anchored marker + amounts + causal conditions (+ subject), coverage only for confidence, F ranking and a cap.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

FLAG = 'POTENTIAL_MISSING_QUALIFIER'
ITERATION = 2

# ------------------------------------------------------------------ normalisation and tokens
_HYPHENS = dict.fromkeys(map(ord, '‐‑‒–—−'), '-')
STOP = set('''a an the and or of to in on at by for from with without as is are was were be been being this that these those it its
your you my i we our they their there here which who whom what when where while if then than so such any all each other
not no nor do does did done can could may might will would shall should has have had having about into over under after before
during per only also very more most less least same own up out off again just both either neither how why yes'''.split())
GENERIC = set('''policy policies insurance insur insurer cover covered covers coverage claim claims damage damages vehicle car motor
mtr demo 001 section page wording schedule fictional synthetic document sample addon add-on add brochure faq general information
apply applies applied applicable payable pay paid reimburse reimbursed reimbursement'''.split())

# generic motor-insurance concept groups (relevance + equivalent wording); no document-specific values
CONCEPTS = [
    {'flood', 'water', 'waterlog', 'waterlogg', 'inundat', 'inundation', 'submerg', 'submerged'},
    {'theft', 'stolen', 'steal', 'burglary'},
    {'fire', 'burn', 'burnt', 'burned'},
    {'collision', 'accident', 'crash', 'accidental'},
    {'tow', 'towing', 'roadside', 'breakdown', 'recovery'},
    {'restart', 'start', 'crank', 'ignit', 'ignition'},
    {'deductible', 'excess'},
    {'licence', 'license'},
    {'windscreen', 'windshield', 'glass'},
    {'depreciation', 'depreciat', 'dep'},                                    # D: zero-dep == zero depreciation
]
_CONCEPT_OF = {t: i for i, g in enumerate(CONCEPTS) for t in g}

# B: generic page furniture (page numbers, pipes, synthetic/sample disclaimers)
NOISE = re.compile(r'\|\s*page \d+ of \d+|\bpage \d+ of \d+\b|\bsynthetic\b|\bfictional\b|\bnot (?:a real )?insurance (?:advice|contract)\b'
                   r'|\bsample (?:insurer|policy)\b|\|', re.I)
DETERMINERS = set('the this that these those a an it its you your we our they their if when where for in on at after before any all each no'.split())
FUNCTION_BEFORE_CAP = set('the a an of in and or to by for from with under per this that our your its as at on'.split())


def norm(text):
    return re.sub(r'\s+', ' ', str(text).translate(_HYPHENS)).strip()


def stem(w):
    w = w.lower()
    for suf, repl in (('ies', 'y'), ('ing', ''), ('ed', ''), ('es', ''), ('s', '')):
        if suf == 's' and w.endswith(('ss', 'us', 'is')):                   # D: loss, glass, bonus, basis keep their s
            continue
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: len(w) - len(suf)] + repl
    return w


def tokens(text, pairs=False):
    """Word stems; hyphenated compounds are joined (water-logged -> waterlogged). With pairs=True (answer side, for
    matching only) the parts and every adjacent word pair are added too, so 'water logged' also matches 'waterlogged'."""
    raw = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", norm(text).lower().replace("'", ''))
    out = {stem(w.replace('-', '')) for w in raw}
    if pairs:
        parts = [p for w in raw for p in w.split('-')]
        out |= {stem(p) for p in parts} | {stem(a + b) for a, b in zip(parts, parts[1:])}
    return out


def topical(toks):
    return {t for t in toks if t not in STOP and t not in GENERIC and not t.isdigit() and len(t) > 2}


def concept_hits(a, b):
    """Terms of a that match b directly or through a shared concept group."""
    bc = {_CONCEPT_OF[t] for t in b if t in _CONCEPT_OF}
    return {t for t in a if t in b or (t in _CONCEPT_OF and _CONCEPT_OF[t] in bc)}


def amounts(text):
    """C: monetary/limit numbers, ignoring digits embedded in identifiers (ABC-123, A12). 4,321 == 4321; 25% kept as '25%'."""
    t = norm(text)
    nums = {m.replace(',', '') for m in re.findall(r'(?<![\w-])(\d{1,3}(?:,\d{3})+|\d{3,})(?![\w-]|%)', t)}
    pcts = {m + '%' for m in re.findall(r'(?<![\w-])(\d+(?:\.\d+)?)\s?%', t)}
    return nums | pcts


# ------------------------------------------------------------------ qualifier categories (transparent rules)
CATEGORY_RULES = {
    'EXCLUSION': r'\b(?:is|are|be|been|remain)s? excluded\b|\bexcludes\b|\bnot covered\b|\bnot payable\b|\bnot claimable\b|\bno cover\b',
    'EXCEPTION_RESTRICTION': r"\bdo(?:es)? not apply\b|\bdoesn't apply\b|\bnot applicable\b|\bdo(?:es)? not cover\b|\bexcept\b"
                             r"|\bapplies only\b|\bonly applies\b|\bdo(?:es)? not include\b|\bnot included\b",
    'ADDON_STATUS': r'\bnot purchased\b|\b(?:was|were|is|are) purchased\b|\bpurchased for\b|\bnot (?:taken|opted|bought)\b',
    'DEDUCTIBLE': r'\bdeductibles?\b|\bexcess\b',
    'MONETARY_LIMIT': r'\b(?:up to|maximum of|at most|limited to|capped at|not exceeding)\b[^.;]{0,25}?\d'
                      r'|\b(?:inr|rs\.?|usd|eur)\s?\d[\d,]*[^.;]{0,25}\bper (?:claim|year|policy year|day|event)\b',
    'COVERAGE_CONDITION': r'\bsubject to\b|\bonly (?:if|when|where|for|after|while)\b|\bprovided (?:that )?\b|\bas long as\b'
                          r'|\bunless\b|\bconditional on\b|\bon condition\b',
    'ELIGIBILITY': r'\bmust\b|\b(?:is|are) required\b|\brequires?\b|\beligible\b',
}
HIGH_RISK = {'EXCLUSION', 'EXCEPTION_RESTRICTION', 'ADDON_STATUS'}           # qualifiers that remove cover
CONTEXT_OK = {'EXCLUSION', 'EXCEPTION_RESTRICTION', 'COVERAGE_CONDITION'}    # A: add-on status lines need direct relevance
NEG_ADDON = r'\bnot purchased\b|\bnot (?:taken|opted|bought)\b|\bnot included\b'
# answer-side markers (equivalent wording, deterministic). E: the broad 'only' marker removed.
MARKERS = {
    'EXCLUSION': r'exclu|not covered|not payable|not claimable|no cover|isn\'?t covered|won\'?t be covered',
    'EXCEPTION_RESTRICTION': r"not apply|doesn'?t apply|not applicable|not cover|except|not included|does not include|doesn'?t include|not available",
    'ADDON_STATUS_NEG': r"not purchased|not bought|not included|not part of|does not include|doesn'?t include|not taken|not opted|without",
    'DEDUCTIBLE': r'deductible|excess',
    'COVERAGE_CONDITION': r'subject to|only if|only when|provided|as long as|unless|condition|depend|requires?|must',
    'ELIGIBILITY': r'must|required|requires?|need to|needs to|have to|has to|eligib',
}
NEGATIVE = r"\bnot\b|\bno\b|n't\b|exclu|never|without"
CAUSAL = r'\b(?:from|caused by|due to|resulting from|arising from|while|when|during|after)\b'
PREFIX_TRIGGERS = (r'\bsubject to\b|\bonly (?:if|when|where|for|after|while)\b|\bprovided\b|\bas long as\b|\bunless\b|\bup to\b'
                   r'|\bmaximum of\b|\blimited to\b|\bdo(?:es)? not apply to\b|\bdo(?:es)? not cover\b|\bmust\b|\bexcept\b')
POSTFIX_TRIGGERS = (r'\b(?:is|are|be|been|was|were)\s+(?:not\s+)?(?:excluded|purchased|included|covered|payable|claimable)\b'
                    r'|\bnot (?:taken|opted|bought)\b')
SEVERITY = {'EXCLUSION': 3, 'EXCEPTION_RESTRICTION': 3, 'ADDON_STATUS': 3, 'COVERAGE_CONDITION': 2, 'DEDUCTIBLE': 2,
            'MONETARY_LIMIT': 2, 'ELIGIBILITY': 1}
DEFAULT_CAP = 3


@dataclass
class Segment:
    excerpt_id: int
    file: str
    page: int
    start: int            # span of the BODY (quoted text) in the excerpt
    end: int
    text: str             # body: exact substring of the excerpt text
    heading: str          # fragment glued before the body (heading, header, footer), '' if none
    credible: bool        # heading looks like a real section heading
    section: object       # section number under a credible heading, None otherwise


def _boundaries(seg):
    """Offsets inside seg where a glued heading ends and a new sentence starts.
    Rule 1: a capitalised word directly after a lowercase content word ('...total loss Theft and total loss assessments').
    Rule 2 (A): a short Title-Case run at the start whose last word starts the sentence and whose heading words reappear in
    the first words of the sentence ('Accessories Accessories are...', 'Towing Reasonable towing charges...')."""
    words = list(re.finditer(r'\S+', seg))
    cuts = []
    for prev, w in zip(words, words[1:]):
        pw, cw = prev.group(), w.group()
        if (cw[:1].isupper() and not cw.isupper() and pw[:1].islower() and pw.lower().strip(',;:') not in FUNCTION_BEFORE_CAP
                and not re.search(r'[.;:!?,)]$', pw)):
            cuts.append(w.start())
    run = []
    for w in words[:7]:
        if w.group()[:1].isupper() and re.match(r'^[A-Za-z][A-Za-z-]*$', w.group()):
            run.append(w)
        else:
            break
    if 2 <= len(run) < len(words) and run[0].group().lower() not in DETERMINERS and words[len(run)].group()[:1].islower():
        head = {stem(x.group()) for x in run[:-1]} - STOP
        body_first = {stem(x.group()) for x in words[len(run) - 1: len(run) + 7]}
        if head & body_first:
            cuts.append(run[-1].start())
    return sorted(set(cuts))


def _credible(heading):
    words = heading.split()
    return (1 <= len(words) <= 8 and not NOISE.search(heading) and words[-1].lower() not in FUNCTION_BEFORE_CAP
            and not re.search(r'[.;!?]$', heading))


def segments(excerpt):
    """Sentence/clause segments. Sentences end at . ! ?; clauses split at ';'. A glued heading/header/footer fragment is
    separated from the body; only the body is quoted (exact span). Sections exist only under credible headings."""
    text = excerpt['text']
    out, section, counter = [], None, 0
    for m in re.finditer(r'[^.!?;]+(?:[.!?;]+|$)', text):
        raw = m.group()
        s = m.start() + (len(raw) - len(raw.lstrip()))
        seg = text[s:m.end()].rstrip()
        if not seg.strip():
            continue
        cuts = _boundaries(seg)
        body_off, heading, credible = 0, '', False
        if cuts:
            body_off = cuts[-1]
            prev = cuts[-2] if len(cuts) > 1 else 0
            heading = seg[prev:body_off].strip()
            credible = _credible(heading)
            if not credible:                                  # B: page furniture or long run-on prefix -> no section
                section = None
            else:
                counter += 1
                section = counter
            heading = seg[:body_off].strip() if not credible else heading
        noise = [n for n in NOISE.finditer(seg) if n.end() > body_off]
        if noise and noise[-1].end() < len(seg) - 1:          # B: furniture inside the body -> quote what follows it
            body_off = noise[-1].end()
            while body_off < len(seg) and seg[body_off] in ' -|':
                body_off += 1
            section = None
        body = seg[body_off:]
        if not body.strip() or (noise and not re.search(r'[a-z]{3}', body)):
            continue
        out.append(Segment(excerpt['id'], excerpt.get('file', ''), excerpt.get('page'), s + body_off, s + len(seg), body,
                           heading, credible, section))
    return out


def categories(text):
    low = norm(text).lower()
    return [c for c, rx in CATEGORY_RULES.items() if re.search(rx, low)]


def _qualifier_terms(text):
    """(qualifier terms, subject terms). Prefix triggers ('subject to X', 'up to X', 'does not apply to X'): X are the
    qualifier terms and the words before the trigger the subject. Postfix triggers ('X is excluded', 'X was not purchased'):
    the up-to-8 content words before the trigger are the qualifier terms."""
    low = norm(text).lower()
    m = re.search(PREFIX_TRIGGERS, low)
    if m:
        before_words = low[:m.start()].split()[-8:]
        return topical(tokens(low[m.end():])), topical(tokens(' '.join(before_words)))
    post = re.search(POSTFIX_TRIGGERS, low)
    head = low[:post.start()] if post else low
    return topical(tokens(' '.join(head.split()[-8:]))), set()


def _causal_terms(text):
    """Condition words between the first causal/conditional word ('from', 'caused by', 'while', ...) and the qualifier
    trigger ('is excluded'), e.g. 'from RESTARTING a waterlogged engine is excluded'. These must all appear in the answer."""
    low = norm(text).lower()
    m = re.search(CAUSAL, low)
    if not m:
        return set()
    t = re.search(POSTFIX_TRIGGERS, low[m.end():])
    span = low[m.end(): m.end() + t.start()] if t else re.split(r'[,;]', low[m.end():])[0]
    return topical(tokens(span))


def _answer_sentences(answer):
    return [s for s in re.split(r'(?<=[.!?;])\s+', norm(answer)) if s.strip()]


def _anchored(marker, anchor_terms, ans_sents):
    """E: the marker occurs in an answer sentence that also mentions at least one of the qualifier's own terms."""
    for s in ans_sents:
        if re.search(marker, s.lower()) and (not anchor_terms or concept_hits(anchor_terms, tokens(s, pairs=True))):
            return True
    return False


def rank_score(flag):
    sev = max((SEVERITY.get(c, 1) for c in flag['detail']['missing_categories'] or flag['categories']), default=1)
    return sev + {'HIGH': 2, 'MEDIUM': 1}.get(flag['relevance']['level'], 0) + {'HIGH': 2, 'MEDIUM': 1}.get(flag['confidence'], 0)


def cap_flags(flags, k=DEFAULT_CAP):
    """F: display cap - the top-k flags by rank (flags are already sorted). Evaluation must report capped and uncapped."""
    return list(flags[:k])


def check(question, answer, excerpts, cited_ids, *, include_uncited=False, meta=None):
    """Return {'flags': [...ranked...], 'advisories': [...], 'warnings': [...], 'stats': {...}}. Never mutates inputs."""
    meta = meta or {}
    warnings, flags, advisories = [], [], []
    by_id = {e['id']: e for e in excerpts or []}
    cited = []
    for c in cited_ids or []:
        if type(c) is int and c in by_id:
            if c not in cited:
                cited.append(c)
        else:
            warnings.append(f'citation ID {c!r} does not refer to a supplied excerpt; ignored')
    if not excerpts:
        warnings.append('no evidence excerpts supplied; nothing to check')
    scope = [(c, True) for c in cited] + ([(e['id'], False) for e in excerpts if e['id'] not in cited] if include_uncited else [])
    q_top = topical(tokens(question))
    ans_norm = norm(answer).lower()
    ans_toks = tokens(answer, pairs=True)
    ans_amounts = amounts(answer)
    ans_sents = _answer_sentences(answer)
    seen, examined, rejected = {}, 0, 0
    for eid, is_cited in scope:
        segs = segments(by_id[eid])
        for n, seg in enumerate(segs):
            cats = categories(seg.text)
            if seg.credible:
                cats += [c for c in categories(seg.heading) if c not in cats and c in ('EXCLUSION', 'EXCEPTION_RESTRICTION')]
            if not cats:
                continue
            examined += 1
            own = topical(tokens(seg.text + (' ' + seg.heading if seg.credible else '')))
            direct = concept_hits(own, q_top)
            context = set()
            if seg.section is not None:                                          # A: only under a credible heading
                section_text = ' '.join([seg.heading] + [s.text for s in segs if s.section == seg.section])
                context = concept_hits(topical(tokens(section_text)), q_top)
            if direct:
                relevance = {'level': 'HIGH', 'basis': 'DIRECT_TOPIC_OVERLAP', 'matched_terms': sorted(direct)}
            elif context and set(cats) & CONTEXT_OK:
                relevance = {'level': 'MEDIUM', 'basis': 'SAME_SECTION_CONTEXT', 'matched_terms': sorted(context),
                             'section_heading': seg.heading}
            else:
                rejected += 1
                continue
            # ---- E: is the qualifier already in the answer?
            q_terms, subj_terms = _qualifier_terms(seg.text)
            q_aligned = concept_hits(q_terms, q_top)                              # list items the question is about
            required_q = q_aligned or set()
            anchor = q_terms | subj_terms
            causal = _causal_terms(seg.text)
            coverage = len(concept_hits(q_terms, ans_toks)) / len(q_terms) if q_terms else 1.0
            subj_cov = len(concept_hits(subj_terms, ans_toks)) / len(subj_terms) if subj_terms else 1.0
            missing_causal = sorted(causal - concept_hits(causal, ans_toks))
            missing_required = sorted(required_q - concept_hits(required_q, ans_toks))
            missing_amounts = sorted(amounts(seg.text) - ans_amounts)
            reasons, per_cat = [], {}
            for cat in cats:
                if cat == 'ADDON_STATUS':
                    if not re.search(NEG_ADDON, norm(seg.text).lower()):
                        per_cat[cat] = 'INFORMATIONAL_POSITIVE_STATUS'          # purchased: not a cover-removing qualifier
                        continue
                    ok = _anchored(MARKERS['ADDON_STATUS_NEG'], q_terms, ans_sents)
                elif cat == 'MONETARY_LIMIT':
                    ok = not missing_amounts
                elif cat in ('EXCLUSION', 'EXCEPTION_RESTRICTION'):
                    ok = (_anchored(MARKERS[cat], anchor, ans_sents) and not missing_causal and not missing_required
                          and subj_cov >= 0.5)
                elif cat == 'DEDUCTIBLE':
                    ok = bool(re.search(MARKERS[cat], ans_norm)) and not missing_amounts
                else:
                    ok = _anchored(MARKERS[cat], anchor, ans_sents)
                per_cat[cat] = 'PRESENT' if ok else 'MISSING'
                if not ok:
                    reasons.append(cat)
            # ---- negation mismatch: the answer discusses the same terms with the opposite polarity
            clause_neg = bool(re.search(NEGATIVE, norm(seg.text).lower())) or 'EXCLUSION' in cats
            best = max(ans_sents, key=lambda s: len(concept_hits(anchor, tokens(s))), default='')
            best_hits = concept_hits(anchor, tokens(best)) if best else set()
            mismatch = (bool(set(cats) & HIGH_RISK) and bool(best)
                        and len(best_hits) >= max(2, 0.6 * len(anchor))
                        and clause_neg != bool(re.search(NEGATIVE, best.lower())))
            if not reasons and not mismatch:
                continue
            uncertainty = []
            if relevance['level'] != 'HIGH':
                uncertainty.append('relevance inferred from the section under a detected heading, not the sentence itself')
            if n == 0 and seg.text[:1].islower():
                uncertainty.append('sentence may be cut at the excerpt start (chunk boundary)')
            if n == len(segs) - 1 and not re.search(r'[.!?;]$', seg.text):
                uncertainty.append('sentence may be cut at the excerpt end (chunk boundary)')
            if coverage >= 0.5 and reasons:
                uncertainty.append('the answer mentions part of this qualifier; check whether the omitted part matters')
            if mismatch:
                uncertainty.append('answer discusses the same terms with opposite polarity (possible contradiction or paraphrase)')
            if not is_cited:
                uncertainty.append('excerpt was supplied but not cited by the answer')
            detail = {'missing_categories': reasons, 'per_category': per_cat, 'qualifier_terms': sorted(q_terms),
                      'answer_term_coverage': round(coverage, 2), 'missing_condition_terms': missing_causal,
                      'missing_question_aligned_terms': missing_required, 'missing_amounts': missing_amounts,
                      'negation_mismatch': mismatch}
            partial = (missing_causal or missing_amounts or missing_required) and coverage >= 0.5
            reason = 'NEGATION_MISMATCH' if mismatch and not reasons else 'PARTIAL_CONDITION_MISSING' if partial else 'QUALIFIER_NOT_IN_ANSWER'
            key = norm(seg.text).lower()
            if key in seen:                                                     # duplicate sentence (overlapping chunks)
                seen[key]['citation_ids'].append(eid)
                continue
            high_risk = bool(set(reasons) & HIGH_RISK) or (mismatch and bool(set(cats) & HIGH_RISK))
            confidence = ('HIGH' if relevance['level'] == 'HIGH' and reason == 'QUALIFIER_NOT_IN_ANSWER' and coverage < 0.5 and len(uncertainty) == 0
                          else 'MEDIUM' if relevance['level'] == 'HIGH' or reason == 'QUALIFIER_NOT_IN_ANSWER' else 'LOW')
            flag = {'label': FLAG, **{k: meta[k] for k in ('question_id', 'run') if k in meta},
                    'source_file': seg.file, 'source_page': seg.page, 'citation_id': eid, 'citation_ids': [eid], 'cited': is_cited,
                    'quote': seg.text, 'quote_span': [seg.start, seg.end], 'section_heading': seg.heading or None,
                    'heading_credible': seg.credible, 'categories': cats, 'high_risk': high_risk, 'relevance': relevance,
                    'missing_reason': reason, 'detail': detail, 'confidence': confidence, 'uncertainty': uncertainty}
            flag['rank_score'] = rank_score(flag)
            seen[key] = flag
            flags.append(flag)
    flags.sort(key=lambda f: (-f['rank_score'], f['citation_id'], f['quote_span'][0]))     # F: stable ranking
    for i, f in enumerate(flags, 1):
        f['rank'] = i
    # ---- add-on named in the answer as applying, but no purchase status anywhere in the evidence
    for name in sorted(set(re.findall(r'\b([A-Z][a-z]+(?: [A-Z][a-z]+)? (?:Cover|Protection|Assistance))\b', ' '.join(e['text'] for e in excerpts or [])))):
        low = name.lower()
        if low in ans_norm and re.search(r'\bcover(?:s|ed)?\b|\bpays?\b|\bapplies\b', ans_norm):
            has_status = any(low in norm(e['text']).lower() and re.search(r'purchased|not included', norm(e['text']).lower()) for e in excerpts)
            if not has_status:
                advisories.append({'label': 'NO_PURCHASE_EVIDENCE', 'add_on': name,
                                   'note': 'the answer relies on this add-on, but no supplied excerpt states whether it was purchased'})
    return {'flags': flags, 'advisories': advisories, 'warnings': warnings,
            'stats': {'scope_excerpts': len(scope), 'qualifier_segments_examined': examined, 'rejected_as_irrelevant': rejected}}
