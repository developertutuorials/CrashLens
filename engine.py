import re, sqlite3, hashlib, json, uuid
from datetime import datetime, timezone
from collections import defaultdict
from difflib import SequenceMatcher
from functools import lru_cache
HEADER=re.compile(r'^=== report\s+(\S+)\s+===\s*$')
FRAME=re.compile(r'^\s*at\s+([^\s(]+)',re.M)
CAUSE=re.compile(r'^\s*Caused by:\s*(\S+?)(?::\s*([^\n]*))?\s*$',re.M)
LIB=('java.','javax.','android.','androidx.','kotlin.','kotlinx.','sun.','dalvik.','com.android.','libcore.','org.apache.','com.squareup.','okhttp3.')
def blocks(lines):
    block=[]
    for line in lines:
        if line.startswith('=== report') and block:
            yield ''.join(block); block=[]
        if line.strip() or block: block.append(line)
    if block: yield ''.join(block)
def parse(block):
    lines=block.splitlines(); h=HEADER.fullmatch(lines[0]) if lines else None
    if not h: return None
    meta={}; i=1
    while i<len(lines) and lines[i].strip():
        k,sep,v=lines[i].partition(':')
        if not sep or k not in ('time','release','user','device','crashed','issue_id'): break
        meta[k]=v.strip(); i+=1
    trace='\n'.join(lines[i:]).strip()
    if not all(meta.get(k) for k in ('time','release','device','crashed')) or meta['crashed'] not in ('yes','no') or not trace or not FRAME.search(trace): return None
    try:
        t=datetime.fromisoformat(meta['time'].replace('Z','+00:00'))
        if t.tzinfo is None: return None
        meta['time']=t.astimezone(timezone.utc).isoformat()
    except ValueError: return None
    return dict(meta,id=h[1],trace=trace)
def normalize(s):
    s=re.sub(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b','<uuid>',s,flags=re.I)
    s=re.sub(r'\b0x[0-9a-f]+|(?<=@)[0-9a-f]+\b','<hex>',s,flags=re.I)
    s=re.sub(r'(?<=[?&])([\w-]+)=[^&\s]+',r'\1=<value>',s)
    s=re.sub(r'\b\d{4}-\d\d-\d\d(?:T[\d:]+)?\b|\b\d{1,2}/\d{1,2}/\d{4}\b','<date>',s)
    s=re.sub(r'\b\d+\b', '<n>',s)
    return ' '.join(s.lower().split())
@lru_cache(maxsize=20000)
def features(trace):
    causes=list(CAUSE.finditer(trace)); part=trace[causes[-1].start():] if causes else trace
    head=part.splitlines()[0].strip().removeprefix('Caused by: ')
    typ,_,msg=head.partition(':'); frames=FRAME.findall(part) or FRAME.findall(trace)
    app=[f for f in frames if not f.startswith(LIB)]
    chosen=tuple((app or frames)[:4]); context=tuple(frames[:3]); return typ,normalize(msg),chosen,context

def ratio(a,b): return SequenceMatcher(None,a,b,autojunk=False).ratio()
def similarity(a,b):
    if a[0]!=b[0]: return 0
    msg=ratio(a[1],b[1]); frames=ratio(a[2],b[2]); context=ratio(a[3],b[3]); top=bool(a[2] and b[2] and a[2][0]==b[2][0])
    if top and msg>=.55: return .85+.15*msg
    if a[1] and a[1]==b[1] and len(a[1])>=22 and context>=.33: return .88
    return .45*frames+.35*msg+.20*context
class Grouper:
    def __init__(self,mode='hybrid'):
        self.mode=mode; self.exact={}; self.candidates=defaultdict(list)
    def add(self,f,issue):
        if f not in self.exact:
            self.exact[f]=issue; 
            if sum(1 for _, i in self.candidates[f[0]] if i == issue) < 8: self.candidates[f[0]].append((f,issue))
    def assign(self,trace):
        f=features(trace) if self.mode!='raw' else (trace,'',(),())
        if f in self.exact: return self.exact[f],f
        scores={}
        if self.mode=='hybrid':
            for old,issue in self.candidates[f[0]]:
                scores[issue]=max(scores.get(issue,0),similarity(f,old))
        ranked=sorted(scores.items(),key=lambda x:(-x[1],x[0])); issue=ranked[0][0] if ranked and ranked[0][1]>=.80 and (len(ranked)==1 or ranked[0][1]-ranked[1][1]>=.035) else str(uuid.uuid4())
        self.add(f,issue); return issue,f
SCHEMA='''CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY,name TEXT,added INTEGER,duplicates INTEGER,invalid INTEGER); CREATE TABLE IF NOT EXISTS issues(id TEXT PRIMARY KEY,title TEXT); CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,issue TEXT REFERENCES issues(id),batch INTEGER REFERENCES imports(id),time TEXT,release TEXT,user TEXT,device TEXT,crashed TEXT,trace TEXT); CREATE INDEX IF NOT EXISTS report_issue ON reports(issue,batch); CREATE TABLE IF NOT EXISTS signatures(signature TEXT PRIMARY KEY,issue TEXT REFERENCES issues(id));'''
def connect(path):
    db=sqlite3.connect(path); db.row_factory=sqlite3.Row; db.execute('PRAGMA foreign_keys=ON'); db.executescript(SCHEMA); return db
def ingest(db,lines,name):
    g=Grouper()
    for row in db.execute('SELECT * FROM signatures ORDER BY rowid'):
        f=json.loads(row['signature']); g.add((f[0],f[1],tuple(f[2]),tuple(f[3])),row['issue'])
    counts=dict(added=0,duplicates=0,invalid=0)
    with db:
        batch=db.execute('INSERT INTO imports(name,added,duplicates,invalid) VALUES(?,0,0,0)',(name,)).lastrowid
        for block in blocks(lines):
            r=parse(block)
            if not r: counts['invalid']+=1; continue
            if db.execute('SELECT 1 FROM reports WHERE id=?',(r['id'],)).fetchone(): counts['duplicates']+=1; continue
            issue,f=g.assign(r['trace']); title=f[0].split('.')[-1]+(' — '+f[2][0].split('.')[-2]+'.'+f[2][0].split('.')[-1] if f[2] and '.' in f[2][0] else '')
            db.execute('INSERT OR IGNORE INTO issues VALUES(?,?)',(issue,title)); db.execute('INSERT OR IGNORE INTO signatures VALUES(?,?)',(json.dumps(f),issue)); db.execute('INSERT INTO reports VALUES(?,?,?,?,?,?,?,?,?)',(r['id'],issue,batch,r['time'],r['release'],r.get('user') or None,r['device'],r['crashed'],r['trace'])); counts['added']+=1
        db.execute('UPDATE imports SET added=?,duplicates=?,invalid=? WHERE id=?',(*counts.values(),batch))
    return counts

def issues(db):
    # Duplicate-only attempts stay in import history and are skipped for lifecycle calculations.
    periods=db.execute('SELECT id FROM imports WHERE added > 0 OR duplicates = 0 ORDER BY id DESC LIMIT 2').fetchall()
    batch,previous=([row['id'] for row in periods]+[0,0])[:2]
    sql='''SELECT i.id,i.title,COUNT(*) reports,COUNT(DISTINCT user) users,MIN(time) first_seen,MAX(time) last_seen,GROUP_CONCAT(DISTINCT release) releases,MIN(batch) first_batch,MAX(batch) last_batch,MAX(CASE WHEN batch=? THEN 1 ELSE 0 END) previous,COUNT(CASE WHEN batch=? THEN 1 END) current_reports,COUNT(DISTINCT CASE WHEN batch=? THEN user END) current_users,COUNT(DISTINCT CASE WHEN batch=? AND crashed='yes' THEN user END) crash_users FROM reports r JOIN issues i ON i.id=r.issue GROUP BY i.id'''
    out=[]
    for row in db.execute(sql,(previous,batch,batch,batch)):
        d=dict(row); d['status']='quiet' if d['last_batch']!=batch else 'new' if d['first_batch']==batch else 'ongoing' if d['previous'] else 'back'; d['score']=d['current_users']+2*d['crash_users']; out.append(d)
    return sorted(out,key=lambda d:(-d['score'],-d['current_reports'],d['id']))
def reset(db):
    with db:
        for t in ('reports','signatures','issues','imports'): db.execute('DELETE FROM '+t)
