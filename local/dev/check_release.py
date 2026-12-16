import sys,zipfile,subprocess,urllib.request as u,time,http.cookiejar as cookies,json, tempfile
from pathlib import Path
root=Path.cwd().resolve()
assert root.name=='local'
port='17946'
url='http://127.0.0.1:'+port
opener=u.build_opener(u.ProxyHandler({}),u.HTTPCookieProcessor(cookies.CookieJar()))
def request(path,data=None):
    r=u.Request(url+path,json.dumps(data).encode('utf-8') if data is not None else None,headers={'X-Game-Request':'1','Content-Type':'application/json','Origin':url})
    with opener.open(r,timeout=9) as rd:
        raw=rd.read()
        if path.startswith('/api/'):return json.loads(raw)
        return raw
def start():
    proc=subprocess.Popen([sys.executable,'-B','-u','app.py','--port',port],cwd=here)
    for _ in range(70):
        if proc.poll()!=None:raise RuntimeError(proc.returncode)
        try:
            if request('/api/health')['ok']:return proc
        except OSError:time.sleep(.14)
    raise RuntimeError('startup failed')
def end(proc):
    subprocess.run([sys.executable,'-B','app.py','--port',port,'--stop'],check=True,cwd=here)
    assert proc.wait(timeout=7)==0
with tempfile.TemporaryDirectory(prefix='安装核验 ',dir=root/'dev') as test:
    assert Path(test).resolve().parent==root/'dev'
    with zipfile.ZipFile(root.parent/'downloads'/'猜数字大赛_网页版.zip') as z:
        assert all(n.startswith('guess-number-web/') and '..' not in n for n in z.namelist())
        z.extractall(test)
    here=Path(test)/'guess-number-web'
    assert not (here/'data').exists()
    proc=start()
    try:
        assert '猜数字大赛' in request('/').decode('utf8')
        assert len(request('/images/orbit.webp'))>25000
        b=request('/api/state')
        assert b['stats']['played']==0
        assert len(request('/api/board'))==8
        for mode in ['sample','full']:
            new=request('/api/submit',{'name':'测试程序','mode':mode,'source':request('/example.py').decode()})
            for count in range(60):
                j=request('/api/jobs')[0]
                if j['status'] in ('done','error'):break
                time.sleep(.45)
            assert j['status']=='done',j
            print(j['mode'],j['result']['cases'],j['result']['score'],flush=True)
        assert request('/api/board')[6]['weighted_points']==3326410
    finally:end(proc)
    proc=start()
    try:
        assert request('/api/board')[6]['mine']
        assert request('/api/state')['game']['id']==b['game']['id']
        assert request('/api/jobs')[0]['result']['weighted_points']==3326410
    finally:end(proc)
    print('clean unzip, self-test, full, rank and restart persistence OK')
