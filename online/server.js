// The build inlines engine.js, AI and the fixed public asset map above this module.
// Uploaded Python is never run here. Only a bounded binary decision log is accepted.
class RequestError extends Error {
  constructor(message,status=400){super(message);this.status=status}
}
function expect(test,message,status){if(!test)throw new RequestError(message,status)}
const json=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}});
const uuid=()=>crypto.randomUUID();
const stmt=(db,sql,...args)=>args.length?db.prepare(sql).bind(...args):db.prepare(sql);
async function ownerKey(request){
  const key=request.headers.get('X-Game-Session');
  expect(/^[a-f0-9]{64}$/.test(key||''),'浏览器标识无效，请重新打开此页。',401);
  const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key));
  return Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
}
function newGame(number=1){
  return {id:uuid(),number,secret:target(),score:10,used:0,history:[],result:null};
}
function fresh(){
  return {game:newGame(),stats:{played:0,wins:0,points:0,best:null,last:[]}};
}
function view(state){
  const {secret,...game}=state.game;
  return {game,stats:state.stats};
}
function move(s,a){
  const g=s.game,r=s.stats,d=a.digits;
  expect(a.id===g.id&&a.turn===g.history.length&&a.ended===!!g.result,'对局已更新，请重试。',409);
  if(a.kind==='new'){
    expect(g.result||a.confirmed===true,'请确认是否换题。');
    s.game=newGame(g.number+1);return;
  }
  expect(!g.result,'本局已经交卷。',409);
  expect(typeof d==='string'&&/^[0-9]{0,9}$/.test(d),'请使用最多 9 位数字。');
  if(a.kind==='S'){
    const correct=d===g.secret,points=correct?g.score:-1;
    g.result={correct,points,answer:g.secret,submission:d};
    r.played++;r.wins+=+correct;r.best=Math.max(r.best??-1,points);r.points+=points;
    r.last=[{number:g.number,points,answer:g.secret,submission:d,turns:g.history.length},...r.last.slice(0,19)];
  }else{
    const cut=a.cut??0;
    expect(g.history.length<512,'本局已达网页记录上限，请交卷或换题。');
    expect(['G','Y','R','L'].includes(a.kind)&&d&&Number.isInteger(cut)&&cut>=0&&cut<=8,'请检查提示与数字。');
    let act;
    try{act=parse(a.kind+' '+d+(cut?' '+cut:''))}catch(e){throw new RequestError(e.message)}
    const bit=1<<d.length,repeat=!!(g.used&bit),cost=Math.min(g.score,repeat?2:1);
    g.used|=bit;g.score-=cost;g.history.push({...act,reply:hint(g.secret,act),cost,repeat,balance:g.score});
  }
}
async function state(db,owner,action){
  let row=await stmt(db,'SELECT revision,payload FROM players WHERE owner=?',owner).first();
  if(!row){
    const start=fresh(),serialized=JSON.stringify(start);
    const result=await stmt(db,'INSERT OR IGNORE INTO players VALUES (?,0,?,?)',owner,serialized,Date.now()).run();
    if(result.meta.changes&&!action)return view(start);
    row=await stmt(db,'SELECT revision,payload FROM players WHERE owner=?',owner).first();
  }
  const s=JSON.parse(row.payload);
  if(action){
    move(s,action);
    const result=await stmt(db,'UPDATE players SET payload=?,updated=?,revision=revision+1 WHERE owner=? AND revision=?',JSON.stringify(s),Date.now(),owner,row.revision).run();
    expect(result.meta.changes,'另一页面更新了这局游戏。',409);
  }
  return view(s);
}
async function board(db,owner){
  const data=AI.map(row=>({...row,score:row.weighted_points/3628800}));
  const {results}=await stmt(db,'SELECT owner,id,name,report FROM entries ORDER BY points DESC,updated ASC LIMIT 500').all();
  for(const row of results)data.push({...JSON.parse(row.report),kind:'player',name:row.name,id:row.id,mine:row.owner===owner});
  data.sort((x,y)=>y.weighted_points-x.weighted_points);
  for(let i=0;i<data.length;i++)data[i].place=(i&&data[i].weighted_points===data[i-1].weighted_points)?data[i-1].place:i+1;
  return data;
}
async function begin(db,owner,data){
  const name=typeof data.name==='string'?data.name.normalize('NFKC').trim().replace(/\s+/g,' '):'';
  expect(/^[\p{L}\p{N}_.()+ ·-]{1,24}$/u.test(name)&&/[\p{L}\p{N}]/u.test(name),'请用 1～24 个字符命名，至少包含一个字母、汉字或数字。');
  const alias=name.toLowerCase();
  expect(!AI.some(a=>a.name.normalize('NFKC').toLowerCase()===alias),'请避开原赛选手的名字。');
  const row=await stmt(db,'SELECT owner FROM entries WHERE alias=?',alias).first();
  expect(!row||row.owner===owner,'此名称已被使用，请换个名字。',409);
  const id=uuid();
  const result=await stmt(db,'INSERT INTO tickets VALUES(?,?,?,?,?) ON CONFLICT(owner) DO UPDATE SET id=excluded.id,started=excluded.started,name=excluded.name,alias=excluded.alias WHERE tickets.started<=excluded.started-2000',owner,id,Date.now(),name,alias).run();
  expect(result.meta.changes,'请稍等两秒再尝试。',429);
  return {id,name};
}
async function finish(db,owner,request,id){
  expect(id&&id.length===36,'缺少本次评测编号。');
  const row=await stmt(db,'DELETE FROM tickets WHERE owner=? AND id=? RETURNING started,name,alias',owner,id).first();
  expect(row,'评测编号无效或被其他页面替换。',409);
  expect(Date.now()-row.started<=600000,'本次评测超过 600 秒。');
  const bytes=await bounded(request,12000000);
  expect(Date.now()-row.started<=600000,'本次评测超过 600 秒。');
  let result;
  try{result=verify(bytes)}catch(e){throw new RequestError(e.message)}
  result.elapsed=(Date.now()-row.started)/1000;
  const res=await stmt(db,'INSERT INTO entries VALUES(?,?,?,?,?,?,?) ON CONFLICT(alias) DO UPDATE SET id=excluded.id, name=excluded.name, report=excluded.report,points=excluded.points,updated=excluded.updated WHERE entries.owner=excluded.owner AND entries.points<excluded.points',row.alias,row.name,id,owner,JSON.stringify(result),result.weighted_points,Date.now()).run();
  if(!res.meta.changes){
    const other=await stmt(db,'SELECT owner FROM entries WHERE alias=?',row.alias).first();
    expect(other&&other.owner===owner,'此名称已被使用。',409);
  }
  return {result,message:res.meta.changes?'全量复算通过，成绩已保存。':'复算通过，榜单保留了之前的最高分。'};
}
async function bounded(request,limit){
  const declared=Number(request.headers.get('Content-Length')||0);
  expect(declared<=limit&&request.body,'请求过大或为空。',413);
  const reader=request.body.getReader(),bytes=new Uint8Array(declared||limit);
  let offset=0;
  for(;;){
    const {done,value}=await reader.read();
    if(done)break;
    if(offset+value.length>bytes.length){await reader.cancel();throw new RequestError('请求过大。',413)}
    bytes.set(value,offset);offset+=value.length;
  }
  return offset===bytes.length?bytes.buffer:bytes.buffer.slice(0,offset);
}
async function api(request,db,url){
  const path=url.pathname.slice(5);
  expect(request.headers.get('X-Game-Request')==='1','请从游戏页面访问。',403);
  const origin=request.headers.get('Origin');
  expect(!origin||new URL(origin).host===url.host,'请求来源不匹配。',403);
  const owner=await ownerKey(request);
  if(request.method==='GET'){
    if(path==='state')return json(await state(db,owner));
    if(path==='board')return json(await board(db,owner));
  }
  if(request.method==='POST'){
    if(path==='finish')return json(await finish(db,owner,request,url.searchParams.get('id')));
    let data;
    const raw=await bounded(request,4096);
    try{data=JSON.parse(new TextDecoder().decode(raw))}catch{throw new RequestError('数据格式无效。')}
    expect(data&&typeof data==='object','数据格式无效。');
    if(path==='play')return json(await state(db,owner,data));
    if(path==='begin')return json(await begin(db,owner,data));
    if(path==='withdraw'){
      const result=await stmt(db,'DELETE FROM entries WHERE owner=? AND id=?',owner,String(data.id)).run();
      expect(result.meta.changes,'成绩已变更，请刷新榜单。',409);
      return json({ok:true});
    }
  }
  return json({error:'没有此接口'},404);
}
function asset(request,path){
  if(path==='/')path='/index.html';
  if(!Object.hasOwn(ASSETS,path)||!['GET','HEAD'].includes(request.method))return new Response('Not Found',{status:404});
  const [mime,data]=ASSETS[path];
  const headers={'Content-Type':mime,'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
    'Cache-Control':path.startsWith('/images/')||path.endsWith('.bin')?'public, max-age=86400':'no-cache',
    'Content-Security-Policy':"default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'none'"};
  if(request.method==='HEAD')return new Response(null,{headers});
  const body=typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(data):Uint8Array.from(atob(data),c=>c.charCodeAt(0));
  return new Response(body,{headers});
}
export default {
  async fetch(request,env){
    try{
      const url=new URL(request.url);
      if(url.pathname.startsWith('/api/'))return await api(request,env.DB,url);
      return asset(request,url.pathname);
    }catch(e){
      if(e instanceof RequestError)return json({error:e.message},e.status);
      console.error('Request failed:',e.name,String(e.message).slice(0,180));
      return json({error:'服务暂时无法响应，请稍后重试。'},500);
    }
  }
};
