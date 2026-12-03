"""Build a page-cited result from all selected PDF pages in memory."""
import re
from io import BytesIO
from document import page_texts
from terms import find_terms, explicit_expansion, source_summary
from model_runtime import generate, SYSTEM

def key(phrase):
    return " ".join(re.findall(r"[a-z0-9]+", phrase.casefold()))

def declared(text, term):
    """Keep different explicit meanings separately, including on the same page."""
    declarations = []
    initials_target = term[:-1] if term.endswith('s') else term
    for match in re.finditer(r"\(([^()]{1,120})\)", text):
        inside = match[1].strip()
        before = text[:match.start()].rstrip()
        if inside == term:
            words = list(re.finditer(r"[A-Za-z]+", before[-180:]))
            tail = before[-180:]
            for start in reversed(range(len(words))):
                phrase = tail[words[start].start():].strip()
                if re.search(r"[.!?;:()]", phrase): break
                tokens = re.findall(r"[A-Za-z]+", phrase)
                variants = [tokens, [w for w in tokens if w.lower() not in ('of','for','the','and','in')]]
                if any(''.join(w[0] for w in v).lower() == initials_target.lower() for v in variants):
                    declarations.append(phrase)
                    break
        elif re.search(r'\b'+re.escape(term)+r'$',before):
            tokens=re.findall(r'[A-Za-z]+',inside)
            if ''.join(w[0] for w in tokens).lower()==initials_target.lower():declarations.append(inside)
    return declarations

def context(text, phrase, term):
    sentences=re.split(r'(?<=[.!?])\s+',text)
    matches=[s for s in sentences if key(phrase) in key(s)]
    if not matches:
        matches=[s for s in sentences if re.search(r'\b'+re.escape(term)+r'\b',s)]
    if not matches:return ''
    return min(matches,key=lambda s:(not bool(re.search(r'\b(means|aimed at|refers to)\b',s,re.I)),len(s)))

def analyse_pdf(blob,first=1,last=None,qwen=False):
    pages=page_texts(BytesIO(blob),first,last)
    # Bibliography URLs and trailing publisher initials are not document terms.
    pages=[re.sub(r'\b[A-Z]{2}/[A-Z]{2}\s*$', '', page) if '://' in page else page for page in pages]
    pages=[re.sub(r'https?://\S+', ' ', page) for page in pages]
    text=' '.join(pages)
    occurrences={}
    for page,part in enumerate(pages,first):
        cleaned=re.sub(r'\b[A-Z]{2,5}(?=-\d+(?:-\d+){2})','',part)
        for term in find_terms(cleaned):
            occurrences.setdefault(term,[]).append(page)
    rows=[]
    title_words=set()
    for term,numbers in occurrences.items():
        definitions={}
        for page in numbers:
            part=pages[page-first]
            for phrase in declared(part,term):
                definitions.setdefault(key(phrase),(phrase,page,context(part,phrase,term)))
        if not definitions:
            # A full title can appear on a different page from its abbreviation.
            for page,part in enumerate(pages,first):
                phrase=explicit_expansion(part,term)
                if phrase:
                    definitions.setdefault(key(phrase),(phrase,page,context(part,phrase,term)))
        for phrase,page,line in definitions.values():
            title_words.update(w.upper() for w in key(phrase).split())
        rows.append(dict(term=term,pages=numbers,definitions=list(definitions.values())))
    rows=[r for r in rows if r['definitions'] or r['term'] not in title_words]
    summary=source_summary(text)
    # Short notices may contain only short sentences.
    substantive=[(n,part) for n,part in enumerate(pages,first) if len(part.split())>35]
    if len(substantive)>3:
        # Cover early, middle and later material rather than repeating a definition.
        chosen=[]
        budget=120
        for index in (0,len(substantive)//2,len(substantive)-1):
            page,part=substantive[index]
            candidates=re.split(r'(?<=[.!?])\s+',part)
            candidates=[s for s in candidates if 8<=len(s.split())<=min(52,budget) and s.endswith(('.','!','?'))
                        and s[0].isupper() and not any(c in s for c in ('•','●','://'))]
            if candidates:
                candidate=max(candidates,key=lambda line:sum(cue in line.lower() for cue in
                    ('is aimed at','means ','scheme','pension','procurement','approved','implemented')))
                chosen.append(candidate)
                budget-=len(candidate.split())
        if chosen:summary=' '.join(chosen)
    if not summary:
        sentences=re.split(r'(?<=[.!?])\s+',text)
        summary=' '.join(s for s in sentences if s.endswith(('.','!','?')) and 2<=len(s.split())<=120)
        if len(summary.split())>120:summary=next(s for s in sentences if s.endswith(('.','!','?')) and 2<=len(s.split())<=120)
    result=dict(summary=summary,acronyms=rows,words=len(text.split()),first=first,last=first+len(pages)-1,
                blank=[n for n,s in enumerate(pages,first) if not s.strip()])
    if qwen:
        if not 500<=result['words']<=1500:
            result['model_note']='Choose pages containing 500–1,500 words for the optional model draft.'
        else:
            try:
                result['draft']=generate([{'role':'system','content':SYSTEM},{'role':'user','content':
                    'Summarise this passage in at most 120 words using only its facts.\n\n'+text}],220)
            except (ImportError,OSError,ValueError,RuntimeError) as error:
                result['model_note']=f'Local model unavailable: {error}'
    return result
