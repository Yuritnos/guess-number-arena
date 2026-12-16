"""Generate a clean player host package. Keep all databases and QA artifacts out."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
names=['app.py','game.py','arena.py','grade.py','sandbox.py','test_game.py','test_arena.py','ai.json','README.md','CREDITS.md','requirements.txt','开始游戏.cmd','局域网联机.cmd','停止服务.cmd']
dirs=['web','runtime/guest','vendor/waitress','vendor/waitress-3.0.2.dist-info','vendor/wasmtime','vendor/wasmtime-51.0.0.dist-info']
include=list(map(Path,names))
for d in dirs:
 assert Path(d).is_dir()
 include.extend(sorted(p for p in Path(d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')))
p=Path('dev/猜数字大赛_网页版.zip')
tmp=Path('dev/web-build.zip')
with ZipFile(tmp,'w',ZIP_DEFLATED,compresslevel=5) as z:
 for item in include:
  assert not item.is_symlink()
  z.write(item,'guess-number-web/'+item.as_posix())
with ZipFile(tmp) as z:
 assert z.testzip() is None
 assert not any('sqlite' in f and not f.startswith('guess-number-web/runtime/guest/') for f in z.namelist())
 for item in include:
  assert item.read_bytes()==z.read('guess-number-web/'+item.as_posix())
 print('bundle files',len(include))
if p.exists() and hashlib.sha256(p.read_bytes()).digest()!=hashlib.sha256(tmp.read_bytes()).digest():
 raise FileExistsError(p)
tmp.replace(p)
print('final',p.resolve(),p.stat().st_size)

