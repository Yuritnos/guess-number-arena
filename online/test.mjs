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
console.log('Game, WASI, sample, full run and trace verification passed.');
