"""Integration checks against the same loopback HTTP server used on the laptop."""
import json
from http.client import HTTPConnection
from threading import Thread
from pathlib import Path
from http.server import HTTPServer
from io import BytesIO
from web_app import Handler
from web_reader import declared

def check(extra=None):
    server=HTTPServer(('127.0.0.1',0),Handler)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    def request(method,url,body=None,headers=None):
        connection=HTTPConnection('127.0.0.1',server.server_port,timeout=60)
        connection.request(method,url,body,headers or {})
        r=connection.getresponse();status=r.status;data=r.read();connection.close()
        return status,data
    try:
        status,html=request('GET','/')
        assert status==200 and b'type="file"' in html and b"onchange=" in html
        print('PASS: upload interface served on loopback.')
        files=[Path(__file__).resolve().parent/'examples/OROP_pages_1-3.pdf']
        if extra:files.append(Path(extra))
        for file in files:
            blob=file.read_bytes()
            status,body=request('POST','/analyse',blob);d=json.loads(body)
            assert status==200 and 0<len(d['summary'].split())<=120,d
            terms={row['term']:row for row in d['acronyms']}
            for k,v in [('OROP','One Rank, One Pension'),('PBOR','Personnel Below Officer Rank'),('CPC','Central Pay Commission')]:
                assert any(phrase==v and line for phrase,page,line in terms[k]['definitions'])
            assert not terms['RM']['definitions']
            assert not {'ONE','PENSION','WriteReadData','PRID'} & terms.keys()
            if file==files[0]:assert d['last']==3 and len(d['summary'].split())==69
            else:
                assert d['last']==8 and terms['DSWOs']['definitions'][0][0]=='District Sainik Welfare Officers'
            print(f"PASS: {file.name}, pages {d['first']}-{d['last']}, {len(d['summary'].split())} summary words; terms: {', '.join(terms)}")
        status,data=request('POST','/analyse?first=2&last=1',blob);assert status==400
        status,data=request('POST','/analyse',b'plain text');assert status==400
        status,data=request('POST','/analyse',blob,{'Origin':'https://unrelated.example'});assert status==403
        assert declared('Framework Agreement (FA). Financial Adviser (FA).','FA')==['Framework Agreement','Financial Adviser']
        assert declared('Acceptance of Necessity (AoN).','AoN')==['Acceptance of Necessity']
        print('PASS: invalid page range, invalid upload, cross-origin denial, mixed-case and ambiguous definitions.')
    finally:
        server.shutdown();thread.join();server.server_close()
if __name__=='__main__':
    import sys
    check(sys.argv[1] if len(sys.argv)>1 else None)
