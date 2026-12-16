'use strict';
const $ = id => document.getElementById(id);
const $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = v => Number(v).toLocaleString('en-US');
const pct = v => v == null ? '—' : (v*100).toFixed(2)+'%';
const seq = d => d ? '<span class="mono">'+esc(d)+'</span>' : '<span class="empty-seq">空序列</span>';
const K = {
 Y:['总黄','只看数字是否出现，位置不限。猜测里重复的数字逐次计数。'],
 G:['分段绿','从左对齐，分别统计切点两侧数字和位置都正确的个数。'],
 R:['连续片段','从整串到 2 位，分别统计在答案中连续出现的片段数，可重叠。'],
 L:['最长公共子序列','返回能按相同顺序匹配的最长位数，中间可以跳过数字。']
};
let game, stats, board=[], jobs=[], view='play', hint='Y', cut=0, busy=false, polling=0, filter='all';
let toastTimer, soundOn=false, audio, tipNum=0;
const noteList=[
 '目标有 <strong>0–9 位</strong>，数字不重复，也不含长度本身。比如 4 位的答案里一定没有 4。',
 '试试用总黄问 <strong>023456789</strong>。如果返回 0，答案一定为空，因为一位答案里不能有 1。',
 '换一种提示也要看长度。第二次问相同位数时，会比第一次<strong>多扣 1 分</strong>。',
 '不问也能交卷。保持输入框为空，点击<strong>提交答案</strong>，就能提交空序列。',
 '点击排行榜上的 AI，查看它的第一问。也可以把这一问<strong>填入当前对局</strong>，再决定要不要用。'
];
function localGet(k){try{return localStorage.getItem('gn-'+k)}catch{return null}}
function localSet(k,v){try{localStorage.setItem('gn-'+k,v)}catch{}}
function stars(el,n){
 let s=12348;
 const r=()=>(s=s*16807%2147483647)/2147483647;
 for(let i=0;i<n;i++){
  const t=document.createElement('span'),size=(r()>.91?2.6:1.45);
  t.style.cssText='top:'+100*r()+'%;left:'+r()*100+'%;height:'+size+'px;width:'+size+'px;--o:'+(r()*.56+.15)+';--delay:'+(-r()*5)+'s';
  el.append(t);
 }
}
stars(document.querySelector('.asterisms'),152);stars(document.querySelector('.stardust'),28);
function ping(freq=550,duration=.16,delay=0){
 if(!soundOn)return;
 try{
  audio=audio||new AudioContext();
  if(audio.state==='suspended')audio.resume();
  const at=audio.currentTime+delay,o=audio.createOscillator(), gain=audio.createGain();
  o.frequency.value=freq;gain.gain.setValueAtTime(.047,at);gain.gain.exponentialRampToValueAtTime(.0001,at+duration);
  o.connect(gain);gain.connect(audio.destination);o.start(at);o.stop(at+duration);
 }catch{}
}
function setSound(){
 $('sound').innerHTML=ico(soundOn?'speaker':'mute');
 $('sound').title=soundOn?'关闭音效':'开启音效';
 $('sound').setAttribute('aria-label',$('sound').title);
 $('sound').setAttribute('aria-pressed',soundOn);
}
soundOn=localGet('sound')==='on';setSound();
$('sound').onclick=()=>{soundOn=!soundOn;localSet('sound',soundOn?'on':'off');setSound();ping();};
function toast(msg,ms=2900){
 clearTimeout(toastTimer);$('toast').textContent=msg;$('toast').hidden=false;
 toastTimer=setTimeout(()=>$('toast').hidden=true,ms);
}
function modal(title,html,wide=false){
 $('modal-title').textContent=title;
 $('dialogBody').innerHTML=html;
 $('modal').classList.toggle('wide',wide);
 if(!$('modal').open)$('modal').showModal();
 $('modal').scrollTop=0;
}
function closeModal(){$('modal').close()}
$('close').onclick=closeModal;
$('modal').onclick=e=>{if(e.target===$('modal'))closeModal()};
async function api(url,data){
 if(['submit','jobs','cancel'].includes(url))return arenaBridge[url](data);
 let r;
 try{
  r=await fetch('/api/'+url,{method:data?'POST':'GET',headers:{'X-Game-Request':'1','X-Game-Session':arenaBridge.session,...(data?{'Content-Type':'application/json'}:{})},body:data?JSON.stringify(data):undefined,cache:'no-store'});
 }catch{ $('offline').hidden=false; throw Error('连接中断，请重试。') }
 let body;
 try{body=await r.json()}catch{throw Error('服务暂时不可用，请稍后再试。')}
 if(!r.ok){let error=new Error(body.error||'请求失败');error.status=r.status;throw error}
 $('offline').hidden=true;
 return body;
}
function showTip(){$('tip').innerHTML=noteList[tipNum]}
$('nextTip').onclick=()=>{tipNum=(tipNum+1)%noteList.length;showTip()};showTip();
function switchView(){
 const hash=location.hash.slice(1);
 view=['play','submit','rank'].includes(hash)?hash:'play';
 $$('.view').forEach(v=>v.hidden=v.id!==view);
 $$('nav a').forEach(a=>{
  const on=a.dataset.view===view;
  a.classList.toggle('active',on);
  if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
 });
 if($('modal').open) closeModal();
 window.scrollTo(0,0);
 if(game){
  if(view==='rank')fetchBoard();
  if(view==='submit')fetchJobs();
  if(view==='play')syncState();
 }
}
window.addEventListener('hashchange',switchView);
function current(){return $('digits').value}
function digitsSet(s){
 $('digits').value=s.replace(/[^0-9]/g,'').slice(0,9);
 const m=current().length;
 cut=Math.ceil(m/2);
 renderInput();
}
function fee(){
 const n=current().length;
 const again=n>0 && game && (game.used & (1<<n))!==0;
 return [Math.min(game?.score??10,again?2:1),again];
}
function renderInput(){
 const q=current(), m=q.length;
 const [charge,again]=fee();
 const hasCut=hint==='G'&&m>=2;
 $('cells').innerHTML=Array.from({length:9},(_,i)=>'<span class="cell '+(i<m?'typed':i===m?'next':'')+(hasCut&&i===cut-1?' cutAfter':'')+'">'+(q[i]||'')+'</span>').join('');
 $('fee').textContent=(charge?'−'+charge:'0')+' 分';
 $('feeNote').textContent=game?.score===0?'余分为 0，仍可提问':again?m+' 位已用过，重复长度加扣 1 分':'';
 $('ask').disabled=$('solve').disabled=busy||!game;
 $('clear').disabled=!m||busy;
 $('digits').disabled=busy;
 $('cutbar').hidden=!hasCut;
 if(hasCut){
  $('cutbar').innerHTML='<label for="split">切点</label><select id="split">'+Array.from({length:m-1},(_,j)=>'<option value="'+(j+1)+'" '+(cut===j+1?'selected':'')+'>第 '+(j+1)+' 位后</option>').join('')+'</select><span class="mono">'+q.slice(0,cut)+' <b>│</b> '+q.slice(cut)+'</span>';
  $('split').onchange=e=>{cut=Number(e.target.value);renderInput();$('split').focus()};
 }
 $('hintDesc').innerHTML=ico('info',16)+'<span>'+(hint==='G'&&m===1?'一位猜测无需切点，返回该数字是否在答案首位。':hint==='R'&&m===1?'一位猜测没有连续片段，反馈为空元组，仍会扣分。':K[hint][1])+'</span>';
}
$('digits').oninput=()=>digitsSet(current());
$('digits').onclick=()=>$('digits').setSelectionRange(current().length,current().length);
$('digits').onpaste=e=>{e.preventDefault();digitsSet(e.clipboardData.getData('text'))};
$('clear').onclick=()=>{digitsSet('');ping(280)};
$('keys').innerHTML=[...'1234567890','back'].map(n=>'<button data-key="'+n+'" aria-label="'+(n==='back'?'退格':n)+'">'+(n==='back'?ico('back',23):n)+'</button>').join('');
$('keys').onclick=e=>{const b=e.target.closest('button');if(b)keyed(b.dataset.key)};
function keyed(key){
 if(!game||game.result||busy)return;
 let q=current();
 if(key==='back')q=q.slice(0,-1);
 else if(q.length===9){toast('最多输入 9 位数字。');return}
 else q+=key;
 const k=document.querySelector('[data-key="'+key+'"]');
 k.classList.add('hit');setTimeout(()=>k.classList.remove('hit'),90);
 digitsSet(q);ping(key==='back'?290:445+Number(key)*35,.085);
}
$('modes').innerHTML=Object.entries(K).map(([k,v])=>'<button class="mode" data-hint="'+k+'">'+ico(k)+v[0]+'</button>').join('');
function selectHint(kind){
 hint=kind;
 $$('.mode').forEach(b=>{let chosen=b.dataset.hint===kind;b.classList.toggle('selected',chosen);b.setAttribute('aria-pressed',chosen)});
 renderInput();
}
$('modes').onclick=e=>{const b=e.target.closest('.mode');if(b&&!busy){selectHint(b.dataset.hint);ping(480)}};
window.addEventListener('keydown',e=>{
 if(view!=='play'||$('modal').open||busy||!game||game.result||e.isComposing||e.target.tagName==='SELECT')return;
 if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();submitAnswer();return}
 if(e.ctrlKey||e.altKey||e.metaKey)return;
 if(/^[0-9]$/.test(e.key)||e.key==='Backspace'){e.preventDefault();keyed(e.key==='Backspace'?'back':e.key);return}
 if(e.key==='Escape'){digitsSet('');return}
 if(K[e.key.toUpperCase()]){selectHint(e.key.toUpperCase());return}
 if(e.key==='Enter'&&(!['A','BUTTON'].includes(e.target.tagName)||e.target.closest('#keys,#modes'))){e.preventDefault();ask()}
});
document.addEventListener('paste',e=>{
 if(view==='play'&&!busy&&game&&!game.result&&!$('modal').open&&e.target!==$('digits')){
  const s=e.clipboardData.getData('text').trim();
  if(/^[0-9]{1,9}$/.test(s)){e.preventDefault();digitsSet(s)}
 }
});
function hintResult(h){
 const a=h.reply;
 if(h.kind==='Y')return a[0]+' 黄';
 if(h.kind==='G')return a.length===1?a[0]+' 绿':'左 '+a[0]+' · 右 '+a[1];
 if(h.kind==='L')return '长度 '+a[0];
 return a.length?'('+a.join(', ')+')':'() 无片段';
}
function logEntry(h,i){
 let shown=h.cut?h.digits.slice(0,h.cut)+'<b class="splitmark">│</b>'+h.digits.slice(h.cut):h.digits;
 let explain=h.kind==='R'&&h.reply.length?h.reply.map((x,j)=>(h.digits.length-j)+' 连 × '+x).join('，'):'';
 return '<div class="log-entry" data-hint="'+h.kind+'"><span class="log-id">'+(i<10?'0':'')+i+'</span><span class="hint-type">'+ico(h.kind,16)+K[h.kind][0]+'</span><button title="重新填入这组数字" class="mono refill" data-fill="'+(i-1)+'" '+(game.result?'disabled':'')+'>'+shown+'</button><span class="answer">'+hintResult(h)+'</span><span class="log-fee" title="'+(h.repeat?'重复长度':'首次使用该长度')+'">'+(h.cost?'−'+h.cost:'0')+' 分</span>'+(explain?'<span class="exp">'+explain+'</span>':'')+'</div>';
}
$('log').onclick=e=>{
 let b=e.target.closest('[data-fill]');
 if(!b||busy||game?.result)return;
 const h=game.history[+b.dataset.fill];setQuery(h.kind,h.digits,h.cut);
};
function setQuery(k,digits,split){
 digitsSet(digits);
 if(split)cut=split;
 selectHint(k);
 $('slots').scrollIntoView({block:'nearest',behavior:'smooth'});
}
function renderState(state,changed=false){
 const renew=game?.id!==state.game.id;
 const previous=game?.score;
 game=state.game;stats=state.stats;
 if(renew){digitsSet('');selectHint('Y')}
 if(changed)digitsSet('');
 $('round').textContent='第 '+game.number+' 局';
 $('roundCount').textContent=game.result?'已交卷 · '+game.history.length+' 问':'已提问 '+game.history.length+' 次';
 const points=game.result?game.result.points:game.score;
 $('point').textContent=points===-1?'−1':points;
 $('balance').textContent=game.result?'本局得分':'剩余分数';
 if(previous!==game.score){$('point').classList.remove('bump');void $('point').offsetHeight;$('point').classList.add('bump')}
 $('meter').innerHTML=Array.from({length:10},(_,i)=>'<b class="'+(i<points?'lit':'')+'"></b>').join('');
 $('restart').hidden=!!game.result;
 $('inputArea').hidden=!!game.result;
 $('endArea').hidden=!game.result;
 $('logCount').textContent=game.history.length;
 $('log').innerHTML=game.history.length?game.history.map((h,i)=>logEntry(h,i+1)).reverse().join(''):'<div class="empty">'+ico('clipboard',21)+'还没有提问记录，试着输入一组数字吧</div>';
 if(changed||renew)$('log').scrollTop=0;
 if(game.result){
  const r=game.result;
  $('endArea').innerHTML='<div class="finish '+(r.correct?'win':'lose')+'"><div class="result-icon">'+ico(r.correct?'trophy':'x',32)+'</div><h2>'+(r.correct?'猜对了！':'这次没猜中')+'</h2><p>隐藏序列 '+seq(r.answer)+'</p><p>你的答案 '+seq(r.submission)+'</p><button id="again" class="primary">'+ico('rotate')+'再玩一局</button></div>';
  $('again').onclick=()=>play('new');
 }else renderInput();
}
async function syncState(){
 try{const s=await api('state');if(!busy)renderState(s)}catch(e){$('offline').hidden=false;toast(e.message)}
}
async function play(kind){
 if(!game||busy)return;
 const digits=current();
 const action={id:game.id,turn:game.history.length,ended:!!game.result,kind,digits,
   cut:kind==='G'&&digits.length>=2?cut:0,confirmed:kind==='new'};
 busy=true;renderInput();closeModal();
 try{
  const s=await api('play',action);
  renderState(s,true);
  if(kind==='new'){ping(520);window.scrollTo({top:0,behavior:'smooth'});return}
  if(kind==='S'){
   if(game.result.correct){[523,659,784,1046].forEach((v,i)=>ping(v,.39,i*.1));celebrate()}
   else {ping(330);ping(247,.35,.13)}
   $('announcement').textContent=(game.result.correct?'猜对了！':'没猜中。')+'答案是 '+(game.result.answer||'空序列')+'，本局 '+game.result.points+' 分。';
   $('endArea').scrollIntoView({block:'nearest',behavior:'smooth'});
  }else{
   const h=game.history.at(-1);
   ping(570);ping(739,.19,.085);
   toast(K[h.kind][0]+'　'+hintResult(h)+'　·　剩余 '+game.score+' 分',2800);
   $('log').firstElementChild.classList.add('fresh');
  }
 }catch(e){toast(e.message,4000);if(e.status===409)renderState(await api('state'))}
 finally{busy=false;renderInput()}
}
function celebrate(){
 const box=document.createElement('div');box.className='burst';
 for(let i=0;i<34;i++){
  const b=document.createElement('b');b.style.cssText='--r:'+(Math.random()*360)+'deg;--d:'+(80+Math.random()*190)+'px;--a:'+(Math.random()*.25)+'s;background:'+['#ffd36c','#a594ff','#6cd4ff','#70e8c0'][i%4];box.append(b)
 }
 $('endArea').append(box);setTimeout(()=>box.remove(),1550);
}
function ask(){
 if(!current()){toast('请先输入一组数字。交空卷可直接点「提交答案」。');$('digits').focus();return}
 play(hint);
}
$('ask').onclick=ask;
function confirmBox(title,body,label,cb){
 modal(title,body+'<div class="actions"><button id="no" class="secondary">返回</button><button id="yes" class="primary">'+label+'</button></div>');
 $('no').onclick=closeModal;$('yes').onclick=cb;
}
function submitAnswer(){
 if(!game||busy||game.result)return;
 const d=current(), impossible=new Set(d).size!==d.length||d.includes(String(d.length));
 confirmBox('确认交卷','<div class="answer-preview">'+seq(d)+'</div><p>'+(d?'':'输入框为空，将提交空序列。')+'交卷只有一次机会。答对得 <strong>'+game.score+' 分</strong>，答错得 <strong>−1 分</strong>。</p>'+(impossible?'<p class="warn">这个答案违反了数字不重复、不能含长度本身的规则，提交后会得 −1 分。</p>':''),d?'确认提交':'提交空序列',()=>play('S'));
}
$('solve').onclick=submitAnswer;
$('restart').onclick=()=>{if(game&&!busy)confirmBox('换一题？','<p>本局会结束，不计入个人战绩。下一局从 10 分重新开始。</p>','确认换题',()=>play('new'))};
$('myStats').onclick=()=>{
 if(!stats)return;
 modal('我的战绩','<p>仅统计这个浏览器已交卷的手动对局，不计入算法榜。</p>'+metrics([['已交卷',stats.played],['答对',stats.wins],['平均分',stats.played?(stats.points/stats.played).toFixed(2):'—'],['最高分',stats.best??'—']])+'<h3>最近 20 局</h3>'+(stats.last.map(s=>'<div class="record"><span>第 '+s.number+' 局</span><span>答案 '+seq(s.answer)+'</span><span>'+s.turns+' 问</span><strong class="'+(s.points<0?'warn':'')+'">'+s.points+' 分</strong></div>').join('')||'<div class="empty">完成一局后就能看到战绩。</div>'));
};
selectHint('Y');
