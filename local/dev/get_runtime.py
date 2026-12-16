from pathlib import Path
import urllib.request as u,hashlib,zipfile,shutil
url="https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.13.17/python-3.13.17-wasi_sdk-24.zip"
digest="ceec2512d4bf2d2377a4791603e9879329c9b6aa0e7514a19ef827cdefe3b274"
dest=Path('runtime')
dest.mkdir(exist_ok=True)
archive=dest/'cpython-wasi.zip'
if not archive.exists():
 print('fetch',url)
 with u.urlopen(u.Request(url,headers={'User-agent':'python-package'}),timeout=75) as resp, archive.with_suffix('.part').open('wb') as f:shutil.copyfileobj(resp,f)
 if hashlib.sha256(archive.with_suffix('.part').read_bytes()).hexdigest()!=digest:raise ValueError("invalid WASI download")
 archive.with_suffix('.part').replace(archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()==digest
with zipfile.ZipFile(archive) as z:
 print([(a.filename,a.file_size) for a in z.infolist() if a.filename.count('/')<2 or a.filename.endswith(('.wasm','.zip'))][:24],len(z.infolist()))
