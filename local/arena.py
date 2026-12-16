"""Game state, durable rankings and a single-file-at-a-time grading queue."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from queue import Queue
import re
import secrets
import sqlite3
from contextlib import contextmanager
import threading
import time
import traceback
import unicodedata
import uuid

from game import DIGITS, DENOMINATOR, debit, make_hint, parse
from grade import grade, GradingError, Interrupted, MAX_SOURCE, LIMIT, SAMPLES

ROOT = Path(__file__).resolve().parent
AI = json.loads((ROOT/'ai.json').read_text('utf-8'))
RAND = secrets.SystemRandom()

def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)

class Problem(Exception):
    def __init__(self, msg, status=400):
        self.status = status
        super().__init__(msg)

def identity(key):
    return hashlib.sha256(key.encode('ascii')).hexdigest()

def generate_secret():
    k = RAND.randrange(10)
    return ''.join(RAND.sample(DIGITS.replace(str(k), ''), k))

def new_round(serial=1):
    return dict(id=uuid.uuid4().hex, number=serial, score=10, used=0,
                secret=generate_secret(), history=[], result=None)

def public_game(g):
    return {k:v for k,v in g.items() if k != "secret"}

def player_name(value):
    if not isinstance(value, str):
        raise Problem('请填写程序名称。')
    name = ' '.join(unicodedata.normalize('NFKC',value).split())
    if not re.fullmatch(r'[\w一-鿿 .()+\-·]{1,24}',name) or not any(c.isalnum() for c in name):
        raise Problem('名称需为 1 至 24 个字符，可用中英文、数字、空格、点、括号和短横线。')
    key = name.casefold()
    if key in {a['name'].casefold() for a in AI}:
        raise Problem('该名称已用于 AI 选手，请换个名称。')
    return name,key

def game_view(row):
    return dict(game=public_game(json.loads(row['game'])), stats=json.loads(row['stats']))

class Arena:
    def __init__(self, database):
        self.path = Path(database)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lock = threading.RLock()
        self.tasks = Queue()
        self.active = {}
        with self.db() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS players (
                    owner TEXT PRIMARY KEY, game TEXT NOT NULL, stats TEXT NOT NULL, updated INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, key TEXT NOT NULL,
                    mode TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL,
                    result TEXT, message TEXT NOT NULL DEFAULT '');
                CREATE INDEX IF NOT EXISTS mine ON jobs(owner, created DESC);
                CREATE TABLE IF NOT EXISTS leaders (
                    key TEXT PRIMARY KEY, name TEXT NOT NULL, owner TEXT NOT NULL, job TEXT NOT NULL,
                    points INTEGER NOT NULL, result TEXT NOT NULL, updated INTEGER NOT NULL);
            """)
            db.execute("UPDATE jobs SET status='error',message='服务重启，评测中断，请重新提交。' WHERE status IN ('queued','running')")
        self.worker = threading.Thread(target=self._serve,daemon=True,name='wasi-queue')
        self.worker.start()

    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=8)
        db.row_factory=sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def state(self, owner):
        with self.db() as db:
            row=db.execute("SELECT * FROM players WHERE owner=?",(owner,)).fetchone()
            if row is None:
                stats=dict(played=0,wins=0,points=0,best=None,last=[])
                db.execute('INSERT OR IGNORE INTO players VALUES(?,?,?,?)',
                           (owner,encode(new_round()),encode(stats),int(time.time())))
                row=db.execute("SELECT * FROM players WHERE owner=?",(owner,)).fetchone()
            return game_view(row)

    def play(self, owner, data):
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("SELECT * FROM players WHERE owner=?",(owner,)).fetchone()
            if row is None:
                raise Problem("请刷新页面以恢复对局。",409)
            g=json.loads(row['game'])
            stats=json.loads(row['stats'])
            if (g['id']!=data.get('id') or len(g['history'])!=data.get('turn')
                    or bool(g['result'])!=data.get('ended')):
                raise Problem('对局已在其他页面更新，已为你同步。',409)
            kind=data.get('kind')
            if kind=='new':
                if not g['result'] and not data.get('confirmed'):
                    raise Problem('本局尚未结束，请先确认换题。')
                g=new_round(g['number']+1)
            elif g['result'] is not None:
                raise Problem('本局已经交卷，请开始下一局。',409)
            else:
                digits=data.get('digits')
                if not isinstance(digits,str) or not re.fullmatch('[0-9]{0,9}',digits):
                    raise Problem('请输入最多 9 位数字。')
                if kind=='S':
                    ok=digits==g['secret']
                    score=g['score'] if ok else -1
                    g['result']=dict(correct=ok,points=score,answer=g['secret'],submission=digits)
                    stats['played']+=1
                    stats['wins']+=int(ok)
                    stats['points']+=score
                    stats['best']=max(-1 if stats['best'] is None else stats['best'],score)
                    stats['last']=[dict(number=g['number'],points=score,answer=g['secret'],
                                        submission=digits,turns=len(g['history']))]+stats['last'][:19]
                elif kind in ('G','Y','R','L'):
                    if not digits:
                        raise Problem('请先输入 1 到 9 位数字。')
                    cut=data.get('cut',0)
                    if type(cut)!=int or not 0<=cut<=8:
                        raise Problem('切点须位于两个数字之间。')
                    try:
                        act=parse(f'{kind} {digits}'+(' '+str(cut) if cut else ''))
                    except ValueError as e:
                        raise Problem(str(e)) from e
                    reply=make_hint(act)(g['secret'])
                    before=g['score']
                    repeat=bool(g['used'] & (1<<len(digits)))
                    g['score'],g['used']=debit(before,g['used'],len(digits))
                    g['history'].append(dict(kind=kind,digits=digits,cut=cut,reply=list(reply),
                                    cost=before-g['score'],repeat=repeat,balance=g['score']))
                else:
                    raise Problem('未知的操作。')
            db.execute('UPDATE players SET game=?,stats=?,updated=? WHERE owner=?',
                       (encode(g),encode(stats),int(time.time()),owner))
            return dict(game=public_game(g),stats=stats)

    def ranking(self, owner):
        with self.db() as db:
            people=[]
            for row in db.execute('SELECT * FROM leaders ORDER BY updated, key'):
                r=json.loads(row['result'])
                people.append({**{k:r[k] for k in ['first','accuracy','mean_queries','weighted_points','elapsed','per_length']},
                               'kind':'player','name':row['name'],'id':row['job'],'mine':row['owner']==owner})
        ranked=sorted([dict(a) for a in AI]+people,key=lambda v:-v['weighted_points'])
        last=None
        for index,item in enumerate(ranked,1):
            w=item['weighted_points']
            if w!=last:
                place=index
            item['place']=place
            item['score']=w/DENOMINATOR
            last=w
        return ranked

    def submit(self,owner,data):
        mode=data.get('mode')
        if not isinstance(mode,str) or mode not in LIMIT:
            raise Problem('请指定自测或全量评测。')
        name,key=player_name(data.get('name','') or ('未命名自测' if mode=='sample' else ''))
        code=data.get('source')
        if not isinstance(code,str) or not code.strip() or '\0' in code:
            raise Problem('请上传 UTF-8 编码的 .py 文件或粘贴 Python 源码。')
        try:
            source=code.encode('utf-8')
        except UnicodeError:
            raise Problem('程序须为 UTF-8 编码。')
        if len(source)>MAX_SOURCE:
            raise Problem('请提交不超过 12 MiB 的单个 .py 文件。')
        job=uuid.uuid4().hex
        with self.lock:
            if any(v['owner']==owner for v in self.active.values()):
                raise Problem('你还有一份程序在评测，可以等它结束或先取消。',409)
            if len(self.active)>=5:
                raise Problem('评测队列已满，稍后再试。',429)
            if mode=='full' and any(v['key']==key and v['mode']=='full' for v in self.active.values()):
                raise Problem('该名称正在参赛，请换个名称。',409)
            with self.db() as db:
                if mode=='full' and db.execute('SELECT 1 FROM leaders WHERE key=? AND owner!=?',(key,owner)).fetchone():
                    raise Problem('该程序名已被占用。请更换名称后再上榜。',409)
                db.execute("INSERT INTO jobs(id,owner,name,key,mode,status,created) VALUES(?,?,?,?,?,'queued',?)",
                           (job,owner,name,key,mode,time.time_ns()))
            self.active[job]=dict(owner=owner,mode=mode,key=key,source=source,stop=threading.Event(),
                                  started=None,cases=0,calls=0)
            self.tasks.put(job)
        return {'id':job}

    def status(self,owner):
        with self.lock, self.db() as db:
            rows=db.execute('SELECT id,name,mode,status,created,message,result FROM jobs WHERE owner=? ORDER BY created DESC LIMIT 12',(owner,))
            items=[]
            for row in rows:
                item=dict(row)
                item['created']//=1000000
                if item['result']:
                    item['result']=json.loads(item['result'])
                curr=self.active.get(item['id'])
                if curr:
                    start=curr['started']
                    item.update(cases=curr['cases'],decisions=curr['calls'],
                                ahead=list(self.active).index(item['id']),
                                total=986410 if item['mode']=='full' else SAMPLES*10,
                                elapsed=round(time.monotonic()-start,1) if start is not None else 0)
                items.append(item)
            return items

    def cancel(self,owner,job):
        with self.lock:
            live=self.active.get(job)
            if not live or live['owner']!=owner:
                raise Problem('这次评测已结束或不存在。',404)
            live['stop'].set()
            if live['started'] is None:
                with self.db() as db:
                    db.execute("UPDATE jobs SET status='cancelled',message='已取消排队。' WHERE id=?",(job,))
                del self.active[job]
        return {'ok':True}

    def _serve(self):
        while True:
            job=self.tasks.get()
            if job is None:
                self.tasks.task_done()
                return
            try:
                self._run(job)
            except Exception:
                traceback.print_exc()
                with self.lock, self.db() as db:
                    self.active.pop(job,None)
                    db.execute("UPDATE jobs SET status='error',message='评测未能完成，请稍后再试。' WHERE id=?",(job,))
            finally:
                self.tasks.task_done()

    def _run(self,job):
        with self.lock, self.db() as db:
            task=self.active.get(job)
            if task is None:
                return
            task['started']=time.monotonic()
            db.execute("UPDATE jobs SET status='running' WHERE id=?",(job,))
        def progress(cases,calls):
            task['cases']=cases
            task['calls']=calls
        report=None
        status='done'
        message=''
        try:
            report=grade(task.pop('source'),task['mode'],task['stop'],progress)
        except Interrupted as e:
            status,message='cancelled',str(e)
        except GradingError as e:
            status,message='error',str(e)
        with self.lock, self.db() as db:
            if task['stop'].is_set():
                report,status,message=None,'cancelled','已取消评测。'
            if report and task['mode']=='full':
                if report['cases']!=986410 or report['total_weight']!=DENOMINATOR:
                    raise ValueError("incomplete results")
                row=db.execute("SELECT * FROM jobs WHERE id=?",(job,)).fetchone()
                cur=db.execute("""INSERT INTO leaders VALUES(?,?,?,?,?,?,?)
                    ON CONFLICT(key) DO UPDATE SET points=excluded.points,result=excluded.result,
                    updated=excluded.updated,job=excluded.job,name=excluded.name
                    WHERE excluded.owner=leaders.owner AND excluded.points>leaders.points""",
                    (row['key'],row['name'],row['owner'],job,report['weighted_points'],encode(report),int(time.time())))
                message='本次成绩已计入排行榜。' if cur.rowcount else '未超过同名程序的最佳成绩，榜单保留原成绩。'
            db.execute('UPDATE jobs SET status=?,result=?,message=? WHERE id=?',
                       (status,encode(report) if report else None,message,job))
            self.active.pop(job,None)

    def close(self):
        with self.lock:
            for task in self.active.values():
                task['stop'].set()
            self.tasks.put(None)
        self.worker.join(timeout=3)
