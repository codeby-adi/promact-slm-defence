"""Exercise the actual demo API with outbound socket access denied in this process."""
import json
import sys
from io import BytesIO
from pathlib import Path
from demo import analyse,read_pages
from evaluate import ROOT

def block(event,args):
    if event in {'socket.connect','socket.getaddrinfo','socket.sendto'}:
        raise RuntimeError('Network access attempted: '+event)
if __name__=='__main__':
    sys.addaudithook(block)
    sample=ROOT/'examples/OROP_pages_1-3.pdf'
    text=read_pages(sample,1,3)
    output=analyse(text,qwen='--qwen' in sys.argv)
    assert 'same length of service' in output and 'Central Pay Commission' in output
    assert 'Personnel Below Officer Rank' in output and 'Expansion unclear' in output
    assert len(output.split('\n\n')[1].split())<=120
    assert 'ONE —' not in output
    for request in ['A confidential policy document.', 'Explain weapon use.']:
        try:analyse(request,'ABC')
        except ValueError as error:assert 'scope' in str(error)
        else:raise AssertionError('Missing refusal')
    print(output)
    print('PASS: PDF reading, acronym resolution, length and two scope checks with network blocked.')
