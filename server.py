import json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from engine import solve
ROOT=Path(__file__).resolve().parent
PORT=int(os.environ.get('PORT','4334'))
LOCK=threading.BoundedSemaphore(2)
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data,ctype='application/json'):
        if isinstance(data,(dict,list)): data=json.dumps(data).encode()
        if isinstance(data,str):data=data.encode()
        self.send_response(status); self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(data)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def valid(self):
        allowed={f'localhost:{PORT}',f'127.0.0.1:{PORT}'}
        if self.headers.get('Host') not in allowed:return False
        origin=self.headers.get('Origin')
        return not origin or origin in {f'http://{h}' for h in allowed}
    def do_GET(self):
        if not self.valid():return self.reply(403,{'error':'Local origin required'})
        route=urlsplit(self.path).path
        if route=='/api/examples':return self.reply(200,{p.stem:json.loads(p.read_text()) for p in sorted((ROOT/'examples').glob('*.json'))})
        files={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
        if route not in files:return self.reply(404,{'error':'Not found'})
        name,ctype=files[route];self.reply(200,(ROOT/'web'/name).read_bytes(),ctype)
    def do_POST(self):
        if not self.valid():return self.reply(403,{'error':'Local origin required'})
        if self.path!='/api/solve':return self.reply(404,{'error':'Not found'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=100000:return self.reply(413,{'error':'Request must be 1–100000 bytes'})
            if not LOCK.acquire(blocking=False):return self.reply(429,{'error':'Solver busy; retry shortly'})
            try:
                s=json.loads(self.rfile.read(size));result=solve(s)
            finally:LOCK.release()
            self.reply(200,result)
        except (ValueError,TypeError,KeyError) as e:self.reply(400,{'error':str(e)})
        except Exception:self.reply(500,{'error':'Solver unavailable or exceeded its execution limit'})
if __name__=='__main__':
    print(f'RegionWeaver — http://localhost:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
