"""Prepare the browser runtime from the portable distribution or a clean CI build.

python runtime.py ../local [artifact-directory]
The optional directory contains the WASI build and its license notices.
"""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import ast, gzip, hashlib, io, json, sys
root=Path(__file__).resolve().parent
local=Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'local'
guest=local/'runtime/guest'
def leb(n):
    return bytes([n]) if n<128 else bytes([128|n&127])+leb(n>>7)
def read(f):
    x=shift=0
    while True:
        v=f.read(1)[0]
        x|=(v&127)<<shift
        if v<128:return x
        shift+=7

artifacts = Path(sys.argv[2]) if len(sys.argv)>2 else guest
binary=(artifacts/'python.wasm').read_bytes()
assert binary.startswith(b'\0asm\x01\0\0\0')
if artifacts == guest:
    assert hashlib.sha256(binary).hexdigest()=='a6638e52c8f2c29f46a2bc5be45a912ea0ba5cd7de05b2d6e60d54acf50335d1'
f=io.BytesIO(binary)
out=bytearray(f.read(8))
patched=False
while typ:=f.read(1):
    body=f.read(read(f))
    if typ==b'\x00':continue  # debug / custom sections
    if typ==b'\x05':
        mem=io.BytesIO(body)
        assert read(mem)==1
        flags,minimum=read(mem),read(mem)
        assert flags in (0,1)
        maximum=min(6144,read(mem)) if flags else 6144
        body=b'\1\1'+leb(minimum)+leb(maximum)
        patched=True
    out+=typ+leb(len(body))+body
assert patched
dest=root/'public/runtime'
dest.mkdir(parents=True,exist_ok=True)
def pack(name,data):
    content=gzip.compress(data,9,mtime=0)
    (dest/name).write_bytes(content)
    print(name,len(data),len(content))
print('WASM digest',hashlib.sha256(out).hexdigest())
pack('python.bin',out)
for dep in ('zlib','bzip2','xz','0BSD'):
    license_name = 'LICENSE-' + dep + '.txt'
    (dest/license_name).write_bytes((artifacts/license_name).read_bytes())
lib=io.BytesIO()
with ZipFile(lib,'w',ZIP_STORED) as z:
    src=guest/'lib/python3.13'
    for file in sorted(src.rglob('*.py')):
        z.writestr(ZipInfo(file.relative_to(src).as_posix()),file.read_bytes())
pack('library.bin',lib.getvalue())
(dest/'LICENSE.txt').write_bytes((guest/'LICENSE').read_bytes())
tree=ast.parse((local/'sandbox.py').read_text(encoding='utf8'))
script=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='GUEST')
(dest/'guest.js').write_text('export default '+json.dumps(script)+';\n',encoding='utf8')

