"""Local-only browser frontend. No uploaded file is written to disk."""
import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from web_reader import analyse_pdf

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,status,content,kind):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        self.wfile.write(content)
    def do_GET(self):
        if self.path!='/':return self.send_error(404)
        self.send(200,Path(__file__).with_name('frontend.html').read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        url=urlsplit(self.path)
        if url.path!='/analyse':return self.send_error(404)
        host=f'127.0.0.1:{self.server.server_port}'
        if self.headers.get('Host')!=host or self.headers.get('Origin') not in (None,'http://'+host):
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=32*1024*1024:raise ValueError('Choose a PDF smaller than 32 MiB.')
            blob=self.rfile.read(size)
            if not blob.startswith(b'%PDF-'):raise ValueError('This file does not have a PDF header.')
            options=parse_qs(url.query)
            first=int(options.get('first',['1'])[0])
            last=options.get('last',[None])[0]
            result=analyse_pdf(blob,first,int(last) if last else None,options.get('qwen')==['1'])
            status=200
        except Exception as error:
            result={'error':str(error) or 'Unable to read this PDF.'};status=400
        self.send(status,json.dumps(result).encode(),'application/json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--no-browser',action='store_true');p.add_argument('--port',type=int,default=0)
    args=p.parse_args()
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print('Open '+url+'  (Ctrl+C to close)',flush=True)
        if not args.no_browser:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
