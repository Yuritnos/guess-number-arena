"""Self-hosted guessing game. Run py -3 app.py --open for local play."""
from __future__ import annotations

import argparse
from http import HTTPStatus
from http.cookies import SimpleCookie, CookieError
from ipaddress import ip_address, ip_network
import json
import os
import re
import secrets
import socket
import sys
import _thread
import threading
import traceback
from urllib.request import build_opener, ProxyHandler
import webbrowser
from arena import ROOT, Arena, identity, Problem, encode

sys.path.insert(0,str(ROOT/'vendor'))
from waitress import create_server

WEB=ROOT/'web'
TYPES={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8',
       '.py':'text/plain; charset=utf-8','.webp':'image/webp','.svg':'image/svg+xml','.woff2':'font/woff2'}
ASSETS={'/'+p.relative_to(WEB).as_posix():p for p in WEB.rglob('*') if p.is_file() and
         p.suffix in TYPES and (p.suffix!='.py' or p.name=='example.py')}
MAX_BODY=26*1024*1024
PRIVATE=[ip_network(n) for n in ('127.0.0.0/8','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
def private(address):
    return any(ip_address(address) in block for block in PRIVATE)

class Request:
    def __init__(self,app,env):
        self.app=app
        self.env=env
        self.token=None
        self.method=env['REQUEST_METHOD']

    def reply(self,status,payload,content_type='application/json; charset=utf-8',cache=False):
        body=payload if isinstance(payload,bytes) else encode(payload).encode('utf-8')
        headers=[
            ('Content-Type',content_type),('Content-Length',str(len(body))),
            ('Cache-Control','public, max-age=86400' if cache else 'no-store'),
            ('Content-Security-Policy',"default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"),
            ('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),
            ('Cross-Origin-Resource-Policy','same-origin')]
        if self.token:
            extra='; Secure' if self.app.secure else ''
            headers.append(('Set-Cookie',f'gn_session={self.token}; HttpOnly; Path=/; SameSite=Strict; Max-Age=31536000{extra}'))
        return f'{status} {HTTPStatus(status).phrase}',headers,body

    def get_owner(self):
        c=SimpleCookie()
        try:
            c.load(self.env.get('HTTP_COOKIE',''))
        except CookieError:
            pass
        token=c['gn_session'].value if 'gn_session' in c else ''
        if not re.fullmatch(r'[a-f0-9]{64}',token):
            if self.method=='POST':
                raise Problem('请允许本网站使用 Cookie，并刷新后再试。',403)
            self.token=token=secrets.token_hex(32)
        return identity(token)

    def dispatch(self):
        env=self.env
        host=env.get('HTTP_HOST','').lower()
        if not host or host not in self.app.allowed:
            raise Problem('请使用启动时显示的访问地址。',403)
        if self.app.lan and not private(env['REMOTE_ADDR']):
            raise Problem('仅允许本机或局域网访问。',403)
        path=env['PATH_INFO']
        if self.method in ('HEAD','GET') and not path.startswith('/api/'):
            if path=='/':
                path='/index.html'
            asset=ASSETS.get(path)
            if not asset:
                raise Problem('没有这个页面。',404)
            return self.reply(200,asset.read_bytes(),TYPES[asset.suffix],asset.suffix in ('.webp','.woff2'))
        game=self.app.game
        if path=='/api/health' and self.method=='GET':
            return self.reply(200,{'service':'guess-number-arena','ok':True,'lan':self.app.lan})
        if env.get('HTTP_X_GAME_REQUEST')!='1':
            raise Problem('请通过游戏页面操作。',403)
        if env.get('HTTP_ORIGIN') not in (None,'http://'+host,'https://'+host):
            raise Problem('仅允许同站请求。',403)
        owner=self.get_owner()
        if self.method=='GET':
            if path=='/api/state':
                return self.reply(200,game.state(owner))
            if path=='/api/board':
                return self.reply(200,game.ranking(owner))
            if path=='/api/jobs':
                return self.reply(200,game.status(owner))
        if self.method=='POST':
            if env.get('CONTENT_TYPE','').split(';',1)[0].strip().lower()!='application/json':
                raise Problem('需要 JSON 格式。',415)
            size=int(env.get('CONTENT_LENGTH') or '-1')
            if not 0 < size <= (MAX_BODY if path=='/api/submit' else 2048):
                raise Problem('数据大小不符合要求。',413)
            data=json.loads(env['wsgi.input'].read(size).decode('utf-8'))
            if not isinstance(data,dict):
                raise Problem('参数格式错误。')
            if path=='/api/play':
                return self.reply(200,game.play(owner,data))
            if path=='/api/submit':
                return self.reply(202,game.submit(owner,data))
            if path=='/api/cancel' and isinstance(data.get('id'),str):
                return self.reply(200,game.cancel(owner,data['id']))
        raise Problem('未找到该操作。',404)

class GameApp:
    def __init__(self,hosts,lan=False,secure=False):
        self.allowed={h.lower() for h in hosts}
        self.lan=lan
        self.secure=secure

    def __call__(self,env,start_response):
        req=Request(self,env)
        try:
            status,headers,body=req.dispatch()
        except Problem as e:
            status,headers,body=req.reply(e.status,{'error':str(e)})
        except (json.JSONDecodeError,ValueError,UnicodeError,RecursionError):
            status,headers,body=req.reply(400,{'error':'请检查提交内容的格式和编码。'})
        except Exception:
            traceback.print_exc()
            status,headers,body=req.reply(500,{'error':'服务器暂时无法完成操作，请稍后重试。'})
        start_response(status,headers)
        return [] if req.method=='HEAD' else [body]

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--port',type=int,default=8787)
    cli.add_argument('--bind',default='127.0.0.1')
    cli.add_argument('--host',action='append',default=[],help='additional allowed Host header, including nonstandard port')
    cli.add_argument('--db',default=os.environ.get('GAME_DB',str(ROOT/'data'/'game.sqlite3')))
    cli.add_argument('--open',action='store_true')
    cli.add_argument('--stop',action='store_true',help='ask this copy of the web server to stop')
    cli.add_argument('--lan',action='store_true',help='listen for other players on a trusted private network')
    cli.add_argument('--secure',action='store_true',help='require secure cookies behind HTTPS reverse proxy')
    args=cli.parse_args()
    if not 1<=args.port<=65535:cli.error('invalid port')
    # Only the server operator can request a clean shutdown by local file.
    # This is never exposed as an HTTP action.
    control=ROOT/'data'/('running-'+str(args.port))
    if args.stop:
        if control.is_file():
            control.unlink()
            print('已通知这份游戏停止运行。')
        else:
            print('当前没有运行中的游戏。')
        return 0
    suffix='' if args.port==80 else ':'+str(args.port)
    local='http://127.0.0.1'+suffix+'/'
    hosts=['127.0.0.1'+suffix,'localhost'+suffix,*args.host]
    addresses=set()
    if args.lan:
        addresses={x[4][0] for x in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)
                   if not x[4][0].startswith('127.') and private(x[4][0])}
        if not addresses:
            print('未找到局域网 IPv4 地址，请连接 Wi-Fi 或网线后重试。')
            return 1
        hosts.extend(addr+suffix for addr in addresses)
        args.bind='0.0.0.0'
    if args.open:
        try:
            with build_opener(ProxyHandler({})).open(local+'api/health',timeout=.8) as r:
                other=json.load(r)
            if other.get('service')=='guess-number-arena':
                if args.lan and not other.get('lan'):
                    print('本机版正在运行。请先在本机版窗口按 Ctrl+C 关闭，再启动联机版。')
                    return 1
                webbrowser.open(local)
                return 0
        except (OSError, ValueError, AttributeError):
            pass
    app=GameApp(hosts,args.lan,args.secure)
    server=create_server(app,host=args.bind,port=args.port,threads=6,
                         max_request_body_size=MAX_BODY+1,inbuf_overflow=MAX_BODY+1,
                         channel_timeout=30,connection_limit=48,ident='Orbit')
    app.game=Arena(args.db)
    if not os.environ.get('GAME_DB'):
        control.parent.mkdir(parents=True,exist_ok=True)
        control.write_text(str(os.getpid()),encoding='ascii')
        def monitor():
            while control.exists():
                threading.Event().wait(0.7)
            _thread.interrupt_main()
        threading.Thread(target=monitor,daemon=True).start()
    print('猜数字大赛   '+local,flush=True)
    for addr in sorted(addresses):
        print('局域网入口   http://'+addr+suffix+'/')
    if args.lan: print('仅在可信的局域网内使用。其他玩家请访问上方同一台机器的地址。')
    print('游戏运行中，按 Ctrl+C 或双击「停止服务.cmd」退出。',flush=True)
    if args.open:webbrowser.open(local)
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
        app.game.close()
        if not os.environ.get('GAME_DB') and control.is_file():
            control.unlink(missing_ok=True)
    return 0

if __name__=='__main__':
    sys.exit(main())
