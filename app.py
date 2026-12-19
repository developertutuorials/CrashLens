import argparse, json, os, io
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from engine import connect,ingest,issues,reset
from threading import Lock
LOCK=Lock()
DB=os.environ.get('CRASHLENS_DB','crashlens.sqlite')
class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200,kind='application/json'):
        body=json.dumps(data).encode() if kind=='application/json' else data
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        p=urlparse(self.path); q=parse_qs(p.query)
        if p.path=='/': return self.send(Path(__file__).with_name('index.html').read_bytes(),kind='text/html; charset=utf-8')
        with LOCK:
            db=connect(DB)
            try:
                if p.path=='/api/issues': return self.send(dict(issues=issues(db),imports=[dict(r) for r in db.execute('SELECT * FROM imports ORDER BY id DESC')]))
                if p.path.startswith('/api/issues/'):
                    id=p.path.split('/')[-1]; page=max(0,int(q.get('page',['0'])[0])); rows=[dict(r) for r in db.execute('SELECT * FROM reports WHERE issue=? ORDER BY time,id LIMIT 50 OFFSET ?',(id,page*50))]; return self.send(rows)
                self.send({'error':'Not found'},404)
            finally: db.close()
    def do_POST(self):
        if self.path not in ('/api/import','/api/reset'): return self.send({'error':'Not found'},404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size>100*1024*1024: return self.send({'error':'File exceeds 100 MB'},413)
            with LOCK:
                db=connect(DB)
                try:
                    if self.path=='/api/reset': reset(db); result={'ok':True}
                    else: result=ingest(db,io.StringIO(self.rfile.read(size).decode('utf-8-sig',errors='replace')),self.headers.get('X-Filename','reports.txt'))
                finally: db.close()
            self.send(result)
        except Exception as e: self.send({'error':str(e)},400)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000); p.add_argument('--db',default=DB); p.add_argument('--import-files',nargs='+'); args=p.parse_args(); global_db(args.db)
    if args.import_files:
        db=connect(DB)
        for path in args.import_files:
            with open(path,encoding='utf-8-sig',errors='replace') as f: print(path,ingest(db,f,Path(path).name),flush=True)
            from collections import Counter
            print('Issues:',len(issues(db)),dict(Counter(x['status'] for x in issues(db))),flush=True)
        db.close()
    else:
        print(f'Open http://127.0.0.1:{args.port}'); ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()
def global_db(path):
    global DB
    DB=path
if __name__=='__main__': main()
