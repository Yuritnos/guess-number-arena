"""End-to-end tests use temporary files only and never load contestant code on the host."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch
from time import monotonic, sleep
import json
from io import BytesIO

import arena
import app
import grade
from game import targets, valid_target
ROOT = Path(__file__).resolve().parent
EXAMPLE = (ROOT/'web/example.py').read_bytes()
EMPTY = b"def decide(history):return 'S -'"

class ArenaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.a=arena.Arena(Path(self.tmp.name)/'qa.sqlite3')
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.a.close)

    def move(self,g,kind,digits='',cut=0):
        return self.a.play('me',dict(id=g['id'],turn=len(g['history']),ended=bool(g['result']),
                                      digits=digits,kind=kind,cut=cut,confirmed=True))['game']

    def test_standard_compression(self):
        source=b"""
import zlib,lzma,bz2,gzip,zipfile
data=b'guess-number'
for mod in (zlib,lzma,bz2,gzip):
    assert mod.decompress(mod.compress(data))==data
def decide(history):return 'S -'
"""
        result=grade.grade(source,'sample',Event())
        self.assertEqual(result['cases'],1000)

    def test_shuffled(self):
        for _ in range(100):
            self.assertTrue(valid_target(arena.generate_secret()))

    def test_manual(self):
        with patch('arena.generate_secret',return_value='17489'):
            g=self.a.state('me')['game']
        self.assertNotIn('secret',g)
        original=g
        for k,d,c,reply,points in [('G','1048199',3,[2,1],9), ('Y','17704',0,[4],8),
                                   ('R','74817',0,[0,0,1,3],6), ('L','14789',0,[4],4)]:
            g=self.move(g,k,d,c)
            self.assertEqual(g['history'][-1]['reply'],reply)
            self.assertEqual(g['score'],points)
            self.assertIsNone(g['result'])
            self.assertEqual(self.a.state('me')['game'],g)
        with self.assertRaises(arena.Problem):self.move(original,'Y','1')
        g=self.move(g,'S','17489')
        self.assertEqual(g['result']['points'],4)
        with self.assertRaises(arena.Problem):self.move(g,'S','17489')
        self.assertEqual(self.a.state('other')['stats']['played'],0)
        self.assertEqual(self.a.state('me')['stats']['played'],1)

    def test_short_and_empty(self):
        with patch('arena.generate_secret',return_value=''):
            g=self.a.state('me')['game']
            g=self.move(g,'S')
            self.assertEqual(g['result']['points'],10)
        with patch('arena.generate_secret',return_value='0732'):
            g=self.move(g,'new')
        for k,d,c in [('Y','',0),('G','03',0),('G','03',2),('L','1',1),('G','2',1),('S','九',0)]:
            with self.assertRaises(arena.Problem): self.move(g,k,d,c)
        g=self.move(g,'G','0')
        self.assertEqual(g['history'][-1]['reply'],[1])
        for _ in range(10):
            g=self.move(g,'R','7')
        self.assertEqual(g['score'],0)
        self.assertEqual(g['history'][-1]['reply'],[])
        self.assertEqual(self.move(g,'S','732')['result']['points'],-1)

    def test_scoreboard(self):
        scores=self.a.ranking('me')
        self.assertEqual([r['place'] for r in scores],[1,2,3,4,5,6,7,7])
        self.assertEqual([r['weighted_points'] for r in scores],
                         [15423055,14166192,14147423,11434703,8703441,5864719,0,0])
        self.assertEqual(scores[3]['name'],'DeepSeek V4.1 Flash 1214')
        for r in scores:self.assertEqual(r['score'],r['weighted_points']/3628800)
        for n in ['GLM 5.4','GPT-6.3 Astra','<>','A'*25]:
            with self.assertRaises(arena.Problem):arena.player_name(n)

    def test_upload(self):
        def submit(src,name='星辰',mode='full'):
            self.a.submit('me',dict(name=name,mode=mode,source=src.decode(),weighted_points=36288000))
            self.a.tasks.join()
            return self.a.status('me')[0]
        self.assertEqual(submit(EMPTY,mode='sample')['result']['cases'],1000)
        self.assertEqual(len(self.a.ranking('me')),8)
        r=submit(EXAMPLE)
        self.assertEqual(r['status'],'done',r['message'])
        self.assertEqual(r['result']['cases'],986410)
        self.assertEqual(r['result']['weighted_points'],3326410)
        self.assertEqual([i['correct'] for i in r['result']['per_length']],[1,9,72,0,0,0,0,0,0,1])
        self.assertEqual(self.a.ranking('me')[6]['place'],7)
        self.assertEqual(self.a.ranking('me')[6]['mine'],True)
        self.assertEqual(self.a.ranking('other')[6]['mine'],False)
        self.assertEqual(self.a.status('other'),[])
        self.assertNotIn('source',self.a.ranking('me')[6])
        with self.assertRaises(arena.Problem):
            self.a.submit('other',dict(name='星辰',mode='full',source=EMPTY.decode()))
        self.assertEqual(submit(EMPTY)['result']['score'],0.1)
        self.assertEqual(self.a.ranking('me')[6]['weighted_points'],3326410)
        self.assertEqual(submit(b'def decide(h): return "G 13"')['status'],'error')
        self.assertEqual(self.a.ranking('me')[6]['weighted_points'],3326410)
        self.assertEqual(submit(EMPTY,'平局一')['result']['score'],.1)
        self.assertEqual(submit(EMPTY,'平局二')['result']['score'],.1)
        self.assertEqual([i['place'] for i in self.a.ranking('me')][-5:],[7,8,8,10,10])

    def test_private_api(self):
        api=app.GameApp(['127.0.0.1:8080'])
        api.game=self.a
        def request(path,**env):
            default=dict(REQUEST_METHOD='GET',PATH_INFO=path,HTTP_HOST='127.0.0.1:8080',HTTP_X_GAME_REQUEST='1')
            return app.Request(api,{**default,**env}).dispatch()
        s,h,b=request('/api/state')
        self.assertNotIn('secret',json.loads(b)['game'])
        self.assertIn('HttpOnly',dict(h)['Set-Cookie'])
        for path in ['/data/game.sqlite3','/app.py','/../arena.py','/runtime/guest/python.wasm','/api/score']:
            with self.assertRaises(arena.Problem):request(path)
        with self.assertRaises(arena.Problem):request('/api/state',HTTP_HOST='other.local')
        with self.assertRaises(arena.Problem):request('/api/state',HTTP_ORIGIN='https://other.local')
        with self.assertRaises(arena.Problem):request('/api/play',REQUEST_METHOD='POST')
        with self.assertRaises(arena.Problem):request('/api/state',HTTP_X_GAME_REQUEST='')

    def test_cancel(self):
        code='def decide(h):\n    while True: pass'
        req=dict(source=code,name='cancel',mode='sample')
        jid=self.a.submit('me',req)['id']
        second=self.a.submit('other',req)['id']
        with self.assertRaises(arena.Problem): self.a.cancel('other',jid)
        self.a.cancel('other',second)
        sleep(.2)
        self.a.cancel('me',jid)
        self.a.tasks.join()
        for who in ('me','other'):
            self.assertEqual(self.a.status(who)[0]['status'],'cancelled')

    def test_limits(self):
        t=monotonic()
        with patch.dict(grade.LIMIT,full=1.5):
            with self.assertRaisesRegex(grade.GradingError,'超过'):
                grade.grade(b'def decide(h):\n while True:pass','full',Event())
        self.assertLess(monotonic()-t,7)
        self.assertEqual(grade.LIMIT['full'],600)
        self.assertEqual(len(self.a.ranking('me')),8)

    def test_guest(self):
        code=b'''from itertools import permutations
from bisect import bisect_left
from math import factorial
import os,sys
assert sys.platform == 'wasi'
assert 'USERPROFILE' not in os.environ
assert not os.path.exists("ai.json")
assert not os.path.exists("app.py")
assert not os.path.exists('data')
def decide(h):
    if not h: return 'Y 11'
    assert h[0].kind=='Y' and h[0].digits=='11' and type(h[0].reply)==tuple
    if len(h)==1:return 'G 12 1'
    assert h[1].cut == 1 and len(h[1].reply)==2
    return 'S -'
'''
        report=grade.grade(code,'sample',Event())
        self.assertEqual(report['cases'],1000)
        self.assertEqual(report['mean_queries'],2)
        self.assertAlmostEqual(report['score'],-.2)

if __name__=='__main__':unittest.main()
