"""Score the common, unchanged passages with one dependency-free metric definition."""
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parent
RESULTS=ROOT/'results'
def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))

def norm(text):
    return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',text).casefold()))

def overlaps(reference,answer):
    # No stemming. Word and bigram overlap use multiset intersection.
    a=re.findall('[a-z0-9]+',reference.lower());b=re.findall('[a-z0-9]+',answer.lower())
    scores=[]
    for n in (1,2):
        aa=Counter(tuple(a[i:i+n]) for i in range(len(a)-n+1))
        bb=Counter(tuple(b[i:i+n]) for i in range(len(b)-n+1))
        scores.append(2*sum((aa & bb).values())/max(1,aa.total()+bb.total()))
    # Longest common subsequence, one row of the DP table at a time.
    previous=[0]*(len(b)+1)
    for word in a:
        current=[0]
        for j,other in enumerate(b):
            current.append(previous[j]+1 if word==other else max(current[-1],previous[j+1]))
        previous=current
    return scores+[2*previous[-1]/max(1,len(a)+len(b))]

def main():
    dataset=read(ROOT/'data/splits/test.csv')
    assert len(dataset)==len(set(x['id'] for x in dataset))==100
    answers={}
    answers['Simple']={x['id']:('System for Pension Administration (Raksha)' if x['target'].upper()=='SPARSH' else 'Unknown acronym') if x['task']=='acronym'
                       else ' '.join(' '.join(re.split(r'(?<=[.!?])\s+',x['input'])[:3]).split()[:120]) for x in dataset}
    answers['Base']={r['id']:r['answer'] for r in read(RESULTS/'qwen_base_predictions.csv')}
    for mode in ['FP16','NF4']:
        predictions={r['id']:r[mode.lower()+'_answer'] for r in read(RESULTS/'acronym_precision_comparison.csv')}
        predictions.update({r['id']:r['answer'] for r in read(RESULTS/'summary_precision_comparison.csv') if r['model']==mode})
        answers[mode]=predictions
    large=RESULTS/'large_predictions.csv'
    if large.exists() and len(read(large))==100:
        answers['7B NF4']={r['id']:r['answer'] for r in read(large)}
    scores={}
    for mode,predictions in answers.items():
        acr=[];amb=[];summ=[];length=[]
        for r in dataset:
            if r['id']=='test-093':continue  # passage edited after original runs
            answer=predictions[r['id']]
            if r['task']=='acronym':
                exact=norm(answer)==norm(r['reference_expansion'])
                acr.append(exact)
                if r['ambiguous'].lower()=='true':amb.append(exact)
            else:
                summ.append(overlaps(r['reference_meaning_or_summary'],answer))
                length.append(0<len(answer.split())<=120)
        scores[mode]=dict(exact=sum(acr),n=len(acr),ambiguous=sum(amb),ambiguous_n=len(amb),
                          summary_n=len(summ),within_limit=sum(length),rouge=list(map(mean,zip(*summ))))
    (RESULTS/'scores.json').write_text(json.dumps(scores,indent=2))
    print(json.dumps(scores,indent=2))
if __name__=='__main__':main()
