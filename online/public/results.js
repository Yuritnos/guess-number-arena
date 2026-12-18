'use strict';
function metrics(rows){return '<div class="metrics">'+rows.map(([label,v])=>'<div><small>'+label+'</small><strong>'+esc(v)+'</strong></div>').join('')+'</div>'}
function method(){
 modal('排行榜怎么算？','<p>每种长度各有 10% 的抽中概率。每道题的权重为 <code>(9 − k)!</code>，其中 k 是答案长度。</p><p>裁判穷举全部 <strong>986,410</strong> 个合法目标，单局得分乘以权重后相加，得到加权总分。</p><div class="explain">期望得分 = 加权总分 ÷ 3,628,800</div><p>它也等于 10 种长度各自平均分的算术平均。排序使用未经舍入的加权总分，同分并列，用时不参与排名。</p><p>例如只交空卷，10% 的题得 10 分，其余得 −1 分，期望值是 0.1。快速自测和手动单局不入榜。</p><p>AI 使用原赛成绩。玩家程序由浏览器运行，服务器复算决策记录。豆包和 GLM 按原赛裁定记 0 分。玩家可以随时提交，600 秒内完成全量评测才有资格上榜。</p>');
}
$('scoring').onclick=$('rankMethod').onclick=method;
function instructions(){
 modal('玩法说明','<div class="intro-rule"><h3>猜出一串藏起来的数字</h3><p>先从 0 到 9 等概率抽出长度 <b>k</b>，拿走数字 k，再从余下 9 个数字中不放回地依次抽 k 个。长度也保密，k 为 0 时答案为空。前导 0 有效。</p></div><h3>每次提问，四选一</h3><p>输入 1–9 位数字，可以重复。以答案 <code>17489</code> 为例。</p>'+examples()+'<h3>计分和交卷</h3><p>初始 10 分，提问扣 1 分。只要本局用过相同的猜测长度，再多扣 1 分。扣至 0 分后仍可提问。</p><p>把最终答案填进输入框，点「提交答案」。输入框留空可以交空卷。交卷不扣分，只有一次机会，答错一律得 −1 分。猜测恰好等于答案也要手动交卷。</p><p class="desktop-note">快捷键　数字键输入，退格键删除，回车提问，Ctrl + 回车交卷。点击历史数字可以重新填入。</p><button class="primary widebtn" id="understood">知道了</button>',true);
 $('understood').onclick=closeModal;
}
function examples(){
 const demo=[
 ['Y','17704','4','猜测的每一位只要出现在答案里就计数，两个 7 都算。'],
 ['G','104│8199','2 │ 1','从左对齐，在第 3 位后切开。两段分别数位置也对的数字，超长部分忽略。一位猜测不设切点。'],
 ['R','74817','(0, 0, 1, 3)','从 5 连数到 2 连。三连有 748，二连有 74、48、17。重叠和重复的起点分别计。一位时返回空元组。'],
 ['L','14789','4','按原顺序选取，可以跳过数字。两串都能取到 1489，最长为 4。']
 ];
 return '<div class="examples">'+demo.map(([k,d,r,p])=>'<div data-hint="'+k+'"><div class="hint-type">'+ico(k,17)+K[k][0]+'</div><code>'+d+' → '+r+'</code><p>'+p+'</p></div>').join('')+'</div>';
}
$('guide').onclick=instructions;
$('apiHelp').onclick=()=>modal('Python 参赛接口','<p>单个 UTF-8 的 .py 文件。函数 <code>decide(history)</code> 只返回一条字符串指令，不读写标准输入输出。</p><pre>def decide(history):\n    if not history:\n        return "Y 023456789"\n    h = history[-1]\n    if h.reply == (0,):\n        return "S -"\n    return "S 012345678"</pre><h3>历史记录</h3><p>首次传入空列表，之后每条记录是具名元组。字段为 <code>h.kind</code>（G、Y、R、L）、<code>h.digits</code>（数字串）、<code>h.cut</code>（左侧长度，无切点为 0）及 <code>h.reply</code>（整数元组，单个反馈也是元组）。</p><p>目标 17489 时，下面四种猜测的返回值分别为 (4,)、(2, 1)、(0, 0, 1, 3)、(4,)。</p>'+examples()+'<p>多位分段绿返回 <code>G 1048199 3</code>，用末尾的整数标出切点。单个数字用 <code>G 1</code>。最终提交 <code>S 17489</code> 或 <code>S -</code>，即使余分为零也要提交。</p><h3>运行环境</h3><p>裁判合并相同历史，每次相同输入应给出相同指令。支持常用算法库，如 itertools、collections、math、bisect、heapq 和 array。内置决策树可用 base64、struct、pickle、json 读取，也支持 zlib、lzma、bz2、gzip 和 zipfile。请仅反序列化自己生成的可信数据。无法访问网络和本机文件，不提供第三方包。</p><p>调试和全量评测都在 WASI 环境进行。评测时请保持本页打开。正式评测限 600 秒，程序名及成绩对其他玩家可见，源码不展示。</p><a class="secondary" href="/example.py" download="solution.py">下载示例程序</a>',true);

function avatar(r){
 return r.kind==='ai'?'<span class="avatar" data-id="'+r.id+'"></span>':'<span class="avatar human">'+ico('code')+'</span>';
}
function medal(place){
 return '<span class="rank-num '+(place<=3?'medal m'+place:'')+'">'+place+'</span>';
}
function who(r,short){
 let title=esc(r.name),tag=r.kind==='ai'?esc(r.env)+' · '+esc(r.effort):r.mine?'我的程序':'玩家程序';
 if(short&&r.id==='deepseek'){title='DeepSeek';tag='V4.1 Flash 1214'}
 else if(short&&r.kind==='ai')tag='';
 return '<span class="who">'+avatar(r)+'<span class="mname">'+title+(tag?'<small>'+tag+'</small>':'')+'</span></span>';
}
function renderBoard(){
 $('preview').innerHTML=board.slice(0,8).map((r,i)=>'<button type="button" class="preview-row" data-idx="'+i+'">'+medal(r.place)+who(r,true)+'<span class="score-text">'+r.score.toFixed(4)+'</span></button>').join('');
 renderTable();
}
function renderTable(){
 $('ranking').innerHTML=board.map((r,i)=>{
  if(filter!=='all'&&filter!==r.kind)return '';
  return '<button class="rankline '+(r.mine?'mine':'')+'" data-idx="'+i+'">'+medal(r.place)+who(r,false)+'<span class="first-cmd">'+esc(r.first)+'</span><span class="score-text">'+r.score.toFixed(6)+'</span><span>'+fmt(r.weighted_points)+'</span><span>'+pct(r.accuracy)+'</span><span>'+(r.mean_queries==null?'—':r.mean_queries.toFixed(3))+'</span>'+ico('next',16)+'</button>';
 }).join('')||'<div class="empty">还没有玩家上榜。<a href="#submit" class="link">提交第一个程序 '+ico('arrow')+'</a></div>';
}
async function fetchBoard(){
 try{board=await api('board');renderBoard()}catch(e){toast(e.message)}
}
$('refreshRank').onclick=async()=>{await fetchBoard();if($('offline').hidden)toast('排行榜已刷新')};
$('rankTabs').onclick=e=>{const b=e.target.closest('[data-filter]');if(!b)return;
 filter=b.dataset.filter;$$('#rankTabs button').forEach(l=>l.classList.toggle('selected',l===b));renderTable()};
function perLength(r){
 if(!r.per_length)return '';
 return '<h3>各长度表现</h3><div class="performance"><div><span>长度</span><span>题目数</span><span>均分</span><span>正确率</span></div>'+r.per_length.map(l=>'<div><span>'+(l.length||'空')+'</span><span>'+fmt(l.games)+'</span><span>'+l.mean.toFixed(4)+'</span><span>'+pct(l.accuracy)+'</span></div>').join('')+'</div>';
}
function detail(r){
 let text='<div class="person">'+avatar(r)+'<div><strong>'+esc(r.name)+'</strong><p>第 '+r.place+' 名 · '+(r.kind==='ai'?'AI 选手 · '+esc(r.env)+' / '+esc(r.effort):r.mine?'我的程序':'玩家程序')+'</p></div></div>';
 text+=metrics([['期望得分',r.score.toFixed(7)],['加权总分',fmt(r.weighted_points)],['加权正确率',r.accuracy==null?'—':(r.accuracy*100).toFixed(5)+'%'],['平均提问次数',r.mean_queries==null?'—':r.mean_queries.toFixed(4)]]);
 const [k,d,split]=r.first.split(/\s+/);
 text+='<h3>首个操作</h3><div class="first">'+(K[k]?'<span class="hint-type" data-hint="'+k+'">'+ico(k,18)+K[k][0]+'</span>':'直接交卷')+'<code>'+esc(r.first)+'</code></div>';
 if(r.hint_mix?.length){
  const data=['G','Y','R','L'].map((key,j)=>[key,r.hint_mix[j]]);
  text+='<h3>四种提示使用占比</h3><div class="mix">'+data.map(([key,v])=>'<b data-hint="'+key+'" style="width:'+v+'%"></b>').join('')+'</div><div class="legend">'+data.map(([key,v])=>'<span data-hint="'+key+'"><b></b>'+K[key][0]+' '+v.toFixed(2)+'%</span>').join('')+'</div>';
 }else if(r.kind==='ai'){
  text+='<p>'+(r.id==='minimax'?'没有整局提示使用统计。':'原赛两位选手并列第七，按 0 分记录。')+'</p>';
 }
 if(K[k]&&game&&!game.result){
  text+='<button class="secondary widebtn" id="borrow">将首问填入当前对局</button>';
 }
 text+=perLength(r);
 if(r.mine)text+='<button class="secondary widebtn" id="withdraw">撤下我的成绩</button>';
 modal('选手详情',text);
 if($('withdraw'))$('withdraw').onclick=()=>confirmBox('撤下成绩？','<p>将从公开榜单撤下这份成绩，并释放程序名称。</p>','确认撤下',async()=>{
  try{await api('withdraw',{id:r.id});closeModal();await fetchBoard();toast('已从榜单撤下。')}catch(e){toast(e.message)}
 });
 if($('borrow'))$('borrow').onclick=()=>{
  function use(){closeModal();location.hash='#play';setQuery(k,d,+split||0);toast('已填入首问，尚未扣分。')}
  if(current())confirmBox('填入首问','<p>将替换当前输入的数字，不会扣分或清空提问记录。</p>','填入首问',use);
  else use();
 };
}
$('preview').onclick=$('ranking').onclick=e=>{const b=e.target.closest('[data-idx]');if(b)detail(board[+b.dataset.idx])};

let codeMode='upload', fileCode='', reading=false, uploadSerial=0, sending=false;
const maxBytes=12*1024*1024;
$('name').value=localGet('name')||'';
function codeTab(mode){
 codeMode=mode;
 $$('#codeTabs button').forEach(b=>b.classList.toggle('selected',b.dataset.mode===mode));
 $('editorArea').hidden=mode!=='paste';$('uploadArea').hidden=mode!=='upload';
 notice('');
}
function notice(msg){$('submitNotice').textContent=msg;$('submitNotice').hidden=!msg}
$('codeTabs').onclick=e=>{const b=e.target.closest('[data-mode]');if(b)codeTab(b.dataset.mode)};
async function acceptFile(f){
 if(!f)return;
 const serial=++uploadSerial;
 fileCode='';reading=false;
 $('fileTitle').textContent='点击上传或拖入 .py 文件';$('fileHelp').textContent='单个 UTF-8 文件，最大 12 MiB';
 $('drop').classList.remove('loaded');
 if(!f.name.toLowerCase().endsWith('.py'))return notice('请上传 Python 源文件，扩展名必须是 .py。');
 if(!f.size||f.size>maxBytes)return notice('文件为空或大于 12 MiB。');
 try{
  reading=true;
  const code=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());
  if(serial!==uploadSerial)return;
  if(!code.trim()||code.includes('\0'))throw Error();
  fileCode=code;
  $('fileTitle').textContent=f.name;
  $('fileHelp').textContent=(f.size/1024).toFixed(1)+' KiB · 点击更换文件';
  $('drop').classList.add('loaded');notice('');
 }catch{if(serial===uploadSerial)notice('文件必须是非空的 UTF-8 Python 源码。')}
 finally{if(serial===uploadSerial)reading=false}
}
$('file').onchange=e=>{acceptFile(e.target.files[0]);e.target.value=''};
['dragover','dragleave','drop'].forEach(ev=>$('drop').addEventListener(ev,e=>{
 e.preventDefault();$('drop').classList.toggle('hover',ev==='dragover');
 if(ev==='drop'){if(e.dataTransfer.files.length!==1)return notice('一次只能上传一个程序。');acceptFile(e.dataTransfer.files[0])}
}));
async function example(){
 try{
  const r=await fetch('/example.py');if(!r.ok)throw Error();
  $('editor').value=await r.text();codeTab('paste');$('editor').scrollTop=0;
  toast('已载入短题示例，可直接自测。');
 }catch{notice('示例载入失败，请重试。')}
}
$('loadExample').onclick=()=>{
 if($('editor').value.trim())return confirmBox('载入示例','<p>将替换编辑区内的代码，已选择的本地文件不受影响。</p>','载入示例',()=>{closeModal();example()});
 example();
};
$('editor').onkeydown=e=>{
 if(e.key==='Tab'){e.preventDefault();e.target.setRangeText('    ',e.target.selectionStart,e.target.selectionEnd,'end')}
};
function activeJob(){return jobs.some(j=>j.status==='running'||j.status==='queued')}
function disableRun(){
 const locked=sending||activeJob();
 $('sample').disabled=$('full').disabled=locked;
 $('navdot').hidden=!locked;
}
function startJob(mode){
 if(sending||activeJob())return;
 notice('');
 const name=$('name').value.trim();
 const code=codeMode==='paste'?$('editor').value:fileCode;
 if(reading)return notice('文件还在读取中。');
 if(!code.trim())return notice('请先上传程序、粘贴代码，或载入示例。');
 if(new Blob([code]).size>maxBytes)return notice('程序超过 12 MiB。');
 if(mode==='full'&&!name){$('name').focus();return notice('请先给程序取一个用于上榜的名称。')}
 if(mode==='full'){
  confirmBox('确认参加全量评测','<p>程序 <strong>'+esc(name)+'</strong> 将接受 986,410 道题的测试，限时 600 秒。程序在浏览器中运行，限时含加载和上传决策记录的时间。服务器复算后公开名称、首个操作和成绩。请保持本页打开。</p><p>当前浏览器可用同名程序反复参赛，只保留最高分。清除网站数据后，需换一个名字参加比赛。</p>','确认参赛',()=>{closeModal();runJob(name,code,mode)});
 }else runJob(name,code,mode);
}
$('sample').onclick=()=>startJob('sample');$('full').onclick=()=>startJob('full');
async function runJob(name,source,mode){
 sending=true;disableRun();
 try{
  await api('submit',{name,source,mode});localSet('name',name);
  await fetchJobs();
  $('myJobs').scrollIntoView({behavior:'smooth',block:'nearest'});
 }catch(e){notice(e.message);if(e.status===409)fetchJobs()}
 finally{sending=false;disableRun()}
}
function renderJobs(){
 const status={running:'评测中',queued:'排队中',cancelled:'已取消',error:'未通过',done:'评测完成'};
 $('jobs').innerHTML=jobs.map((j,i)=>{
  const title=j.mode==='full'?'全量':'自测';
  let out='<div class="job '+j.status+'"><div class="job-head"><strong>'+esc(j.name)+'</strong><span class="tag">'+title+'</span><span class="spacer"></span><span class="status">'+status[j.status]+'</span></div>';
  if(j.status==='queued'||j.status==='running'){
   out+='<div class="progress"><b style="width:'+Math.max(1,j.cases/j.total*100)+'%"></b></div><div class="job-foot"><span>'+(j.status==='running'?'已结算 '+fmt(j.cases)+' / '+fmt(j.total)+' · '+j.elapsed.toFixed(1)+' 秒':'前方还有 '+j.ahead+' 份程序')+'</span><button data-cancel="'+j.id+'" class="link">取消评测</button></div>';
  }else if(j.result){
   const r=j.result;
   out+='<div class="job-summary"><span>'+(j.mode==='full'?'期望得分':'抽测均分')+' <b>'+r.score.toFixed(6)+'</b></span><span>'+(j.mode==='full'?'加权总分 '+fmt(r.weighted_points):'抽测 '+fmt(r.cases)+' 局')+'</span><span>'+r.elapsed.toFixed(2)+' 秒</span></div>';
   out+='<div class="job-foot"><span>'+esc(j.message||'自测成绩仅供参考，不计入排名。')+'</span><button class="link" data-report="'+i+'">详情 '+ico('next')+'</button></div>';
  }else{out+='<p>'+esc(j.message)+'</p>'}
  return out+'</div>';
 }).join('')||'<div class="empty">'+ico('terminal')+'还没有记录。载入示例，试一次快速自测。</div>';
 disableRun();
}
$('jobs').onclick=async e=>{
 const b=e.target.closest('button');
 if(!b)return;
 if(b.dataset.cancel){
  try{await api('cancel',{id:b.dataset.cancel})}catch(e){toast(e.message)}
  await fetchJobs();
 }else if(b.dataset.report){
  const j=jobs[Number(b.dataset.report)],r=j.result,full=j.mode==='full';
  modal('评测详情','<h3>'+esc(j.name)+'</h3><p>'+new Date(j.created).toLocaleString('zh-CN')+' · '+fmt(r.cases)+' 局 · '+r.elapsed.toFixed(3)+' 秒</p>'+metrics([[full?'期望得分':'抽测均分',r.score.toFixed(8)],[full?'加权总分':'抽测总分',fmt(r.weighted_points)],['正确率',pct(r.accuracy)],['平均提问次数',r.mean_queries.toFixed(3)]])+'<p>'+esc(j.message||'自测不参与排名。')+'</p>'+perLength(r)+(full?'<a class="secondary widebtn" href="#rank">查看排行榜</a>':''));
 }
};
let jobEpoch=0;
async function fetchJobs(){
 const epoch=++jobEpoch;
 clearTimeout(polling);
 try{
  const data=await api('jobs');if(epoch!==jobEpoch)return;
  const was=activeJob();
  const justFinished=data[0]?.status==='done'&&jobs[0]?.id!==data[0].id&&sending;
  jobs=data;renderJobs();
  if((was||justFinished)&&!activeJob()){
   if(jobs[0]?.status==='done'){ping(785);toast('评测完成 · '+jobs[0].name);if(jobs[0].mode==='full')fetchBoard()}
   else if(jobs[0]?.status==='error')toast('本次评测未通过，详见评测记录。');
  }
  if(activeJob())polling=setTimeout(fetchJobs,850);
 }catch(e){if(epoch===jobEpoch){polling=setTimeout(fetchJobs,4000);toast(e.message)}}
}
async function boot(){
 await syncState();
 if(!game)return;
 await Promise.all([fetchBoard(),fetchJobs()]);
}
$('retry').onclick=boot;
switchView();boot();
document.addEventListener('visibilitychange',()=>{
 if(!document.hidden&&game){
  if(view==='play'&&!busy&&!$('modal').open)syncState();
  if(view!=='submit')fetchBoard();
  fetchJobs();
 }
});
