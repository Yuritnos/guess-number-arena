import {WASI,ConsoleStdout,File,PreopenDirectory} from './wasi/index.js';
import guest from './runtime/guest.js';
import {Match,parse,encode} from './engine.js';

const encoder=new TextEncoder(),decoder=new TextDecoder();
async function load(file){
  // Keep browsers with a cached pre-compression interpreter on the new ABI.
  const r=await fetch('/runtime/'+file+'.bin?rev=py31317-compression-1');
  if(!r.ok)throw Error('Python 运行环境下载失败，请检查网络后重试。');
  return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
export async function evaluate(source,full,update,assets){
  const [binary,lib]=assets||await Promise.all([load('python'),load('library')]);
  const code=encoder.encode(source),m=new Match(full);
  const trace=full?new DataView(new ArrayBuffer(12000000)):null;
  let pending=encoder.encode(String(code.length)+'\n'),offset=0,step=0,fragment='',errors='';
  class Input extends ConsoleStdout {
    fd_read(size){
      if(offset===pending.length){
        if(step===0){pending=code;step++}
        else if(step===1){pending=encoder.encode('0\n');step++}
        else return {ret:0,data:new Uint8Array()};
        offset=0;
      }
      const data=pending.subarray(offset,offset+size);
      offset+=data.length;
      return {ret:0,data};
    }
  }
  const accept=chunk=>{
    if(chunk.length>8192)throw Error('程序输出过长');
    fragment+=decoder.decode(chunk,{stream:true});
    if(fragment.length>1024)throw Error('指令输出过长');
    if(!fragment.includes('\n'))return;
    const text=fragment.trim();fragment='';
    if(text.startsWith('!'))throw Error(text.slice(1));
    if(step!==2||offset<pending.length)throw Error('请只通过 decide(history) 返回决策');
    const a=parse(text);
    if(full)encode(trace,m.calls,a);
    const line=m.step(a);
    if(m.calls%2048===0)update(m.completed);
    pending=encoder.encode(line||'');offset=0;
  };
  // Every decision is flushed to the verifier. End this single-use WASI process
  // at EOF, without running user atexit hooks or the C library's stdio shutdown.
  const program = 'from os import _exit as _finish\n'+guest+'\n_finish(0)\n';
  const wasi=new WASI(['/python.wasm','-B','-S','-c',program.replace(/[^\x00-\x7f]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))],
    ['PYTHONHOME=/','PYTHONHASHSEED=0','PYTHONUTF8=1'],[
      new Input(()=>{}),new ConsoleStdout(accept),
      new ConsoleStdout(b=>{if(errors.length<400)errors+=decoder.decode(b.subarray(0,400))}),
      new PreopenDirectory('/lib',new Map([['python313.zip',new File(lib,{readonly:true})]]))
    ],{debug:false});
  const {instance}=await WebAssembly.instantiate(binary,{wasi_snapshot_preview1:wasi.wasiImport});
  const exit=wasi.start(instance);
  if(exit||errors&&m.stack.length)throw Error(errors||'Python 运行中断');
  return {result:m.summary(),record:full?trace.buffer.slice(0,m.calls*5):null};
}
if(typeof self!=='undefined' && typeof document==='undefined'){
  self.onmessage=async ({data})=>{
    try{
      const outcome=await evaluate(data.source,data.full,cases=>postMessage({cases}));
      postMessage(outcome,outcome.record?[outcome.record]:[]);
    }catch(e){postMessage({error:String(e.message||e).slice(0,420)})}
  };
}
