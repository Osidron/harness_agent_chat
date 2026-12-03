import json, sqlite3, time
from uuid import uuid4
from common import ROOT, digest
from .hooks import sanitize,sanitize_user

class Store:
    def __init__(self, path=None):
        path = path or ROOT / 'runtime/history.sqlite'
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.db() as c:
            c.executescript('CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,title TEXT,created REAL); CREATE TABLE IF NOT EXISTS messages(chat_id TEXT,role TEXT,content TEXT,skill_id TEXT,run_id TEXT,created REAL); CREATE TABLE IF NOT EXISTS pending(id TEXT PRIMARY KEY,chat_id TEXT,action TEXT,args TEXT,hash TEXT,state TEXT,result TEXT);')
            if 'deleted_at' not in {r[1] for r in c.execute('PRAGMA table_info(chats)')}:
                c.execute('ALTER TABLE chats ADD COLUMN deleted_at REAL')
    def db(self): return sqlite3.connect(self.path,timeout=10)
    def new(self):
        cid = uuid4().hex
        with self.db() as c: c.execute('INSERT INTO chats(id,title,created) VALUES(?,?,?)',(cid,'Новый чат',time.time()))
        return cid
    def chats(self):
        with self.db() as c:
            rows=c.execute("SELECT id,title,(SELECT content FROM messages WHERE chat_id=chats.id AND role='user' ORDER BY created LIMIT 1) FROM chats WHERE deleted_at IS NULL ORDER BY created DESC").fetchall()
        return [(cid,(json.loads(first)[:80] if title=='Новый чат' and first else title)) for cid,title,first in rows]
    def rename(self,cid,title):
        title=sanitize_user(title).strip()
        if not title or len(title)>120:raise ValueError('Название должно содержать от 1 до 120 символов.')
        with self.db() as c:
            if c.execute('UPDATE chats SET title=? WHERE id=? AND deleted_at IS NULL',(title,cid)).rowcount!=1:raise ValueError('Чат не найден.')
    def delete(self,cid):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT 1 FROM pending WHERE chat_id=? AND state='EXECUTING'",(cid,)).fetchone():raise ValueError('Дождитесь завершения операции в этом чате.')
            if c.execute('UPDATE chats SET deleted_at=? WHERE id=? AND deleted_at IS NULL',(time.time(),cid)).rowcount!=1:raise ValueError('Чат не найден.')
            c.execute("UPDATE pending SET state='DENIED' WHERE chat_id=? AND state='WAITING_HUMAN'",(cid,))
    def restore(self,cid):
        with self.db() as c:
            if c.execute('UPDATE chats SET deleted_at=NULL WHERE id=? AND deleted_at IS NOT NULL',(cid,)).rowcount!=1:raise ValueError('Удаленный чат не найден.')
    def add(self,cid,role,content,skill,run):
        if role=='user' and isinstance(content,str):content=sanitize_user(content)
        with self.db() as c: c.execute('INSERT INTO messages VALUES(?,?,?,?,?,?)',(cid,role,json.dumps(sanitize(content),ensure_ascii=False),skill,run,time.time()))
    def messages(self,cid):
        with self.db() as c: return [{'id':mid,'role':r,'content':json.loads(v),'skill_id':s,'run_id':run} for mid,r,v,s,run in c.execute('SELECT rowid,role,content,skill_id,run_id FROM messages WHERE chat_id=? ORDER BY created,rowid',(cid,))]
    def ask(self,cid,args):
        h = digest(args)
        with self.db() as c:
            row = c.execute('SELECT id FROM pending WHERE chat_id=? AND hash=? AND state="WAITING_HUMAN"',(cid,h)).fetchone()
            if row: return row[0]
            pid = uuid4().hex
            c.execute('INSERT INTO pending VALUES(?,?,?,?,?,?,?)',(pid,cid,'prepare_corpus_update',json.dumps(args),h,'WAITING_HUMAN',None))
        return pid
    def pending(self,cid):
        with self.db() as c: return [{'id':p,'args':json.loads(a),'state':s,'result':r} for p,a,s,r in c.execute('SELECT id,args,state,result FROM pending WHERE chat_id=?',(cid,))]
    def decide(self,cid,pid,approve,execute):
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            row = c.execute('SELECT args,hash,state,result FROM pending WHERE id=? AND chat_id=?',(pid,cid)).fetchone()
            if not row: raise ValueError('foreign pending')
            args,h,state,result = row
            if state != 'WAITING_HUMAN': return state
            args = json.loads(args)
            if digest(args) != h: raise ValueError('arguments changed')
            state = 'EXECUTING' if approve else 'DENIED'
            c.execute('UPDATE pending SET state=? WHERE id=?',(state,pid))
        if not approve: return state
        # A crash while EXECUTING is left visible and never automatically retried.
        try: result = execute(args); state = 'COMPLETE'
        except Exception as e: result = {'error_type':type(e).__name__}; state='TOOL_ERROR'
        with self.db() as c: c.execute('UPDATE pending SET state=?,result=? WHERE id=?',(state,json.dumps(sanitize(result)),pid))
        return state
