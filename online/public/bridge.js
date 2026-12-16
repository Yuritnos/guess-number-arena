'use strict';
// Browser credentials and reports stay here. Only the guest receives source text.
window.arenaBridge=(()=>{
 const key='gn-session-v1';
 let session=localStorage.getItem(key);
 if(!/^[0-9a-f]{64}$/.test(session||'')){
  session=Array.from(crypto.getRandomValues(new Uint8Array(32)),n=>n.toString(16).padStart(2,'0')).join('');
  localStorage.setItem(key,session);
 }
 let active=null,worker=null,timer=0,created=0,history=[];
 try{history=JSON.parse(localStorage.getItem('gn-results')||'[]')}catch{}
 const list=()=>{
  if(active)active.elapsed=(Date.now()-created)/1000;
  return structuredClone(active?[active,...history.slice(0,11)]:history);
 };
 function close(job,status,message,result){
  if(!active||job.id!==active.id)return;
  clearTimeout(timer);worker?.terminate();worker=null;
  history=[{...job,status,message,result},...history].slice(0,12);
  try{localStorage.setItem('gn-results',JSON.stringify(history))}catch{}
  active=null;
 }
 async function submit({mode,name,source}){
  if(active)throw Error('已有程序正在评测。');
  if(!source.trim()||source.includes('\0')||new Blob([source]).size>12*1024*1024)throw Error('请检查程序大小和编码。');
  if(!window.DecompressionStream||!window.WebAssembly||!window.Worker)throw Error('请使用新版 Edge、Chrome、Safari 或 Firefox 评测程序。');
  const full=mode==='full';
  const ticket=full?await api('begin',{name}):{id:crypto.randomUUID(),name:name||'未命名自测'};
  created=Date.now();
  const job={id:ticket.id,name:ticket.name,created,mode,status:'running',cases:0,total:full?986410:1000,elapsed:0};
  active=job;
  const fail=e=>close(job,'error',e.message||String(e));
  try{
   worker=new Worker('/runner.js',{type:'module'});
   worker.onerror=ev=>{ev.preventDefault();fail(Error(ev.message||'运行环境加载失败，请刷新后重试。'))};
   worker.onmessage=async({data})=>{
    if(active!==job)return;
    if(data.error)return fail(Error(data.error));
    if(!data.result){job.cases=data.cases;return}
    worker.terminate();worker=null;
    job.cases=job.total;
    const elapsed=(Date.now()-created)/1000;
    if(!full){close(job,'done','自测只供参考，不计入排名。',{...data.result,elapsed});return}
    job.verifying=true;
    try{
     const r=await fetch('/api/finish?id='+encodeURIComponent(ticket.id),{method:'POST',
      headers:{'Content-Type':'application/octet-stream','X-Game-Request':'1','X-Game-Session':session},body:data.record});
     const reply=await r.json();
     if(!r.ok)throw Error(reply.error||'复算未通过');
     if(reply.result.weighted_points!==data.result.weighted_points)throw Error('复算分数不一致。');
     close(job,'done',reply.message,reply.result);
    }catch(e){fail(e)}
   };
   timer=setTimeout(()=>{if(!job.verifying)fail(Error('超出 '+(full?600:30)+' 秒限制。'))},full?600000:30000);
   worker.postMessage({source,full});
  }catch(e){fail(e)}
  return ticket;
 }
 function cancel({id}){
  if(!active||id!==active.id)return;
  if(active.verifying)throw Error('已交卷，正在等待服务器复算。');
  close(active,'cancelled','本次评测已取消。');
 }
 window.addEventListener('beforeunload',e=>{if(active){e.preventDefault();e.returnValue=true}});
 return {session,submit,cancel,jobs:list};
})();
