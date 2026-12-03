"""Repeat the original two-example supervised LoRA procedure to a new directory."""
from argparse import ArgumentParser
import json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from peft import LoraConfig,get_peft_model
from model_runtime import ROOT,BASE
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():p.error('Choose a new directory to preserve prior results.')
    device='cuda' if torch.cuda.is_available() else 'cpu'
    torch.manual_seed(42)
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    model=get_peft_model(AutoModelForCausalLM.from_pretrained(BASE,local_files_only=True),
                         LoraConfig(task_type='CAUSAL_LM',r=8,lora_alpha=16,target_modules=['q_proj','v_proj'])).to(device)
    model.train();model.config.use_cache=False
    optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=0.0002)
    for line in (ROOT/'data/splits/train.jsonl').read_text().splitlines():
        ex=json.loads(line);question=ex['input']
        if ex['task']=='summarisation':
            question='Summarise the passage in at most 120 words using only its facts.\n\n'+question
        prompt=tok.apply_chat_template([{'role':'user','content':question}],tokenize=False,add_generation_prompt=True)
        prefix=tok.encode(prompt,add_special_tokens=False)
        answer=tok.encode(ex['output'],add_special_tokens=False)+[tok.eos_token_id]
        tokens=torch.tensor([prefix+answer],device=device)
        labels=torch.tensor([[-100]*len(prefix)+answer],device=device)
        optimizer.zero_grad()
        loss=model(input_ids=tokens,labels=labels).loss
        if not torch.isfinite(loss):raise RuntimeError('Non-finite loss')
        loss.backward();optimizer.step()
        print(ex['id'],loss.item())
    model.save_pretrained(args.output)
