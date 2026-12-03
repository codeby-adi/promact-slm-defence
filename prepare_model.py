"""One-time online download. No document is opened or sent."""
from argparse import ArgumentParser
from huggingface_hub import snapshot_download
from model_runtime import ROOT
if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--large-baseline',action='store_true')
    args=parser.parse_args()
    size='7B' if args.large_baseline else '0.5B'
    dest=ROOT/'models'/('large' if args.large_baseline else 'base')
    snapshot_download(f'Qwen/Qwen2.5-{size}-Instruct',local_dir=dest,
                      allow_patterns=['*.json','*.safetensors','*.txt','*.jinja','LICENSE*'])
    print('Prepared',dest)
