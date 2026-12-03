"""Compare split IDs, URL-level sources, normalized text and shared word spans."""
from evaluate import ROOT,read,norm
from itertools import combinations
from collections import Counter
import json
from urllib.parse import urlsplit,parse_qs
def document(url):
    parts=urlsplit(url)
    q={k.lower():v for k,v in parse_qs(parts.query).items()}
    for key in ('prid','relid'):
        if key in q:return (key,q[key][0])
    return (parts.hostname,parts.path.lower())
def spans(row):
    words=norm(row['input']).split()
    return {tuple(words[i:i+8]) for i in range(len(words)-7)}
def main():
    folder=ROOT/'data/splits'
    splits={k:[json.loads(line) for line in (folder/(k+'.jsonl')).read_text().splitlines()] for k in ('train','validation')}
    splits['test']=read(folder/'test.csv')
    sources={r['source_id']:document(r['source_url']) for r in read(ROOT/'data/sources.csv')}
    audit={}
    for split,rows in splits.items():
        texts=Counter(norm(r['input']) for r in rows)
        audit[split]={'rows':len(rows),'duplicate_ids':len(rows)-len({r['id'] for r in rows}),
                      'duplicate_inputs':sum(n-1 for n in texts.values()),
                      'invalid_summary_lengths':[r['id'] for r in rows if r['task']=='summarisation' and not 500<=len(r['input'].split())<=1500]}
    for left,right in combinations(splits,2):
        matches=[]
        for a in splits[left]:
            for b in splits[right]:
                shared=spans(a)&spans(b)
                exact=norm(a['input'])==norm(b['input'])
                same=sources[a['source_id']]==sources[b['source_id']]
                if exact or same or shared:matches.append(dict(ids=[a['id'],b['id']],exact=exact,same_source=same,shared_8grams=[' '.join(t) for t in sorted(shared)]))
        audit[left+' vs '+right]=matches
    (ROOT/'results/data_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2))
if __name__=='__main__':main()
