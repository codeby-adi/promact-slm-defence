"""Offline PDF / sentence demo. The default engine uses document evidence."""
import argparse
import re
from document import check_scope, read_pages
from model_runtime import SYSTEM, generate
from terms import explicit_expansion, find_terms, source_summary

def explain(text, term, qwen=False):
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9&/-]{0,14}', term):
        raise ValueError("Enter one acronym.")
    if not re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',text,re.I):
        raise ValueError("Term absent from the selected text.")
    expansion=explicit_expansion(text,term)
    if not expansion:
        if qwen:
            return generate([{'role':'system','content':SYSTEM},{'role':'user','content':
                f'Expand {term} and give a one-line meaning. Say unclear if insufficient evidence.\n\n{text}'}],80)
        return 'Expansion unclear in this passage.'
    sentences=re.split(r'(?<=[.!?])\s+',text)
    evidence=[s for s in sentences if expansion.casefold() in s.casefold() and 4<=len(s.split())<=90]
    context=next((s for s in evidence if re.search(r'\b(means|refers to|aimed at)\b',s,re.I)),next(iter(evidence),'No short context sentence found.'))
    return f'{expansion}\n  Source context: {context}'

def analyse(text, term=None, qwen=False):
    check_scope(text)
    if term: return explain(text,term,qwen)
    n=len(text.split())
    if not 500<=n<=1500:raise ValueError(f'Selected {n} words. Select 500–1500 for summary, or enter an acronym.')
    summary=source_summary(text)
    output=[f'Source summary ({len(summary.split())} words)',summary or 'No complete sentence found.']
    if qwen:
        draft=generate([{'role':'system','content':SYSTEM},{'role':'user','content':
            'Write a factual summary in at most 120 words.\n\n'+text}],220)
        output.extend([f'Qwen draft ({len(draft.split())} words; verify against source)',draft])
    terms=find_terms(re.sub(r'\b[A-Z]{2,5}(?=-\d)','',text))
    expansions={t:explicit_expansion(text,t) for t in terms}
    title={word.upper() for phrase in expansions.values() if phrase for word in re.findall('[A-Za-z]+',phrase)}
    output.append('Acronyms in the passage')
    for t in terms:
        if expansions[t] or t not in title:
            output.append(t+' — '+explain(text,t))
    return '\n\n'.join(output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',nargs='?');p.add_argument('--sentence')
    p.add_argument('--pages',type=int,nargs=2,default=(1,3))
    p.add_argument('--acronym');p.add_argument('--qwen',action='store_true')
    p.add_argument('--model',help='Local merged model folder (original Colab CLI compatibility).')
    a=p.parse_args()
    if bool(a.pdf)==bool(a.sentence):p.error('Supply either a PDF or --sentence.')
    if a.model:
        from model_runtime import generate as local_generate
        def generate(messages,limit):
            return local_generate(messages,limit,model_path=a.model,adapter=False)
    try:print(analyse(a.sentence or read_pages(a.pdf,*a.pages),a.acronym,a.qwen or bool(a.model)))
    except (ValueError,OSError,ImportError) as error:p.exit(1,str(error)+'\n')
