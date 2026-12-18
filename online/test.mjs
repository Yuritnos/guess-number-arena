import fs from 'node:fs';
import assert from 'node:assert/strict';
import {gunzipSync} from 'node:zlib';
import {parse,hint,verify} from './public/engine.js';
import {evaluate} from './public/runner.js';
const files=['python','library'].map(n=>gunzipSync(fs.readFileSync('public/runtime/'+n+'.bin')));
const sample=fs.readFileSync('public/example.py','utf8');
for(const [cmd,response] of [['G 1048199 3',[2,1]],['R 74817',[0,0,1,3]],['Y 17704',[4]],['L 14789',[4]],['R 1',[]],['G 1',[1]]]){
  assert.deepEqual(hint('17489',parse(cmd)),response);
}
assert.deepEqual(hint('12',parse('R 1212')),[0,0,2]);
assert.throws(()=>parse('G 012 3'));
for(const [source,score] of [[sample,3326410],['def decide(h):return "S -"',362880],['def decide(h):return "S 011"',-3628800]]){
  const {result,record}=await evaluate(source,true,()=>{},files);
  assert.equal(result.weighted_points,score);
  assert.deepEqual(verify(record),result);
  assert.throws(()=>verify(record.slice(0,-1)));
  console.log(result.first,result.calls,result.cases,result.score);
}
assert.equal((await evaluate(sample,false,()=>{},files)).result.cases,1000);
await assert.rejects(()=>evaluate('def decide(h): return "G 012 8"',false,()=>{},files));
// Test the actual packaged interpreter, not Node's native compression libraries.
const modules = `
import array,base64,binascii,bisect,collections,decimal,fractions,functools,hashlib
import heapq,itertools,json,math,operator,pickle,random,statistics,struct,typing
import bz2,gzip,io,lzma,zipfile,zlib
data = pickle.dumps({"first":"Y 023456789", "path":list(range(4096))}, protocol=5)
for mod in (zlib, gzip, bz2, lzma):
    assert mod.decompress(mod.compress(data)) == data
assert zlib.decompress(base64.b64decode("eJzLSM3JyQcABiwCFQ==")) == b"hello"
assert zlib.crc32(b'123456789') == 0xcbf43926
dr = zlib.decompressobj(wbits=-15)
co = zlib.compressobj(wbits=-15)
assert dr.decompress(co.compress(data)+co.flush())+dr.flush() == data
assert dr.eof
for fmt in (lzma.FORMAT_ALONE,lzma.FORMAT_XZ):
    compressed = lzma.compress(data,format=fmt)
    assert lzma.LZMADecompressor(format=fmt).decompress(compressed) == data
f = io.BytesIO()
with zipfile.ZipFile(f,'w') as z:
    for method in (zipfile.ZIP_DEFLATED,zipfile.ZIP_BZIP2,zipfile.ZIP_LZMA):
        z.writestr(str(method),data,compress_type=method)
with zipfile.ZipFile(f) as z:
    assert len(z.namelist())==3 and all(z.read(k)==data for k in z.namelist())
try:
    zlib.decompress(b'corrupted')
except zlib.error:
    pass
else:
    raise ValueError('corrupt zlib data accepted')
def decide(history):
    return 'S -'
`;
const compressed=await evaluate(modules,true,()=>{},files);
assert.equal(verify(compressed.record).weighted_points,362880);
console.log('Game, WASI, sample, full trace, native compression and ZIP passed.');
