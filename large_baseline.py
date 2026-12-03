"""Run the untrained 7B comparator on a free CUDA runtime after model preparation."""
import csv
from evaluate import ROOT,RESULTS,read
from model_runtime import generate
import torch
if __name__=='__main__':
    if not torch.cuda.is_available():raise SystemExit('Use a CUDA runtime with bitsandbytes installed.')
    path=RESULTS/'large_predictions.csv'
    if path.exists(): raise SystemExit('Output already exists. Move the earlier file first.')
    with path.open('x',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=['id','answer'])
        writer.writeheader()
        for row in read(ROOT/'data/splits/test.csv'):
            if row['task']=='acronym':
                system='Resolve the target acronym using the context. Return only its full form, without a label or explanation.'
                question=f"Context and question: {row['input']}\nTarget: {row['target']}"
                limit=40
            else:
                system='Summarise public documents using only facts supported by the passage. Preserve numbers, dates and qualifications.'
                question='Write a factual summary in at most 120 words.\n\n'+row['input']
                limit=220
            answer=generate([{'role':'system','content':system},{'role':'user','content':question}],limit,
                            model_path=ROOT/'models/large',adapter=False,nf4=True)
            writer.writerow({'id':row['id'],'answer':answer});stream.flush()
            print(row['id'],flush=True)
