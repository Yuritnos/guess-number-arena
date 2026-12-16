// The same decision-tree interpreter runs in the browser and in the verifying Worker.
const FAC=[1,1,2,6,24,120,720,5040,40320,362880];
const TYPES='SYRL';
const FULL=986410;
const rankDigit=ch=>ch.charCodeAt(0)-48;
function check(ok,why){if(!ok)throw Error(why)}
export function parse(line){
  const p=line.trim().split(/\s+/),[kind,digits]=p;
  if(kind==='S' && digits==='-' && p.length===2)return {kind,digits:'',cut:0};
  check(/^[SYRLG]$/.test(kind)&&typeof digits==='string'&&/^[0-9]+$/.test(digits),'指令应包含操作和数字串，空答案用 S -');
  check(kind==='S'||digits.length<=9,'猜测不能超过 9 位');
  if(kind==='G'&&digits.length>1){
    check(p.length===3&&/^[1-8]$/.test(p[2])&&+p[2]<digits.length,'分段绿需要有效切点');
    return {kind,digits,cut:+p[2]};
  }
  check(p.length===2,'只有多位分段绿需要切点');
  return {kind,digits:kind==='S'&&digits.length>9?'0000000000':digits,cut:0};
}
function command(a){return a.kind+' '+(a.digits||'-')+(a.cut?' '+a.cut:'')}

// A command takes exactly five bytes. The digit count keeps leading zeroes intact.
// An overlength submission always fails, encoded as length 10 with a zero value.
export function encode(view,n,a){
  const t=a.kind==='G'?4+a.cut:TYPES.indexOf(a.kind);
  view.setUint8(n*5,t*16+a.digits.length);
  view.setUint32(n*5+1,Number(a.digits),true);
}
function decode(view,n){
  const flag=view.getUint8(n*5),t=flag>>4,len=flag&15,value=view.getUint32(n*5+1,true);
  check(t<=12&&len<=10&&(len!==10||(!t&&!value))&&(len||!t)&&value<10**len,'决策记录无效');
  check(t<4||(t===4?len===1:t-4<len),'分段切点无效');
  return {kind:t>=4?'G':TYPES[t],cut:Math.max(t-4,0),digits:len?String(value).padStart(len,'0'):''};
}
function toRow(digits){
  let mask=0;
  const row=new Uint8Array(10);
  for(let i=0;i<digits.length;i++){let d=rankDigit(digits[i]);mask|=1<<d;row[i]=d+1}
  return [row,mask];
}
// Each target occupies 10 bytes. Zero terminates a row, digit d is stored as d+1.
function scorer(a,rows){
  const m=a.digits.length,q=Array.from(a.digits,c=>rankDigit(c)+1);
  if(a.kind==='Y')return (_,mask)=>{
    let s=0;for(let i=0;i<m;i++)s+=(mask>>(q[i]-1))&1;return s;
  };
  if(a.kind==='G')return start=>{
    let key=0;for(let i=0;i<m;i++)if(q[i]===rows[start+i])key+=i<a.cut?10:1;
    return key;
  };
  if(a.kind==='R')return start=>{
    let key=0;
    for(let i=0;i<m-1;i++){
      for(let j=start;rows[j+1];j++)if(rows[j]===q[i]){
        let p=1;
        for(let k=1;i+k<m&&rows[j+k]===q[i+k];k++){key+=p;p*=10}
        break;
      }
    }
    return key;
  };
  // Bit-parallel longest common subsequence, one bit per query position.
  const match=new Uint16Array(11);
  for(let i=0;i<m;i++)match[q[i]]|=1<<i;
  return start=>{
    let v=0;
    for(let j=start;rows[j];j++){let x=match[rows[j]]|v;v=x&~(x-((v<<1)|1))}
    let s=0;while(v){v&=v-1;s++}return s;
  };
}
function reply(a,key){
  if(a.kind==='G'&&a.cut)return [Math.floor(key/10),key%10];
  if(a.kind==='R')return a.digits.length<2?[]:Array.from(String(key).padStart(a.digits.length-1,'0'),Number);
  return [key];
}
export function hint(target,action){
  const [row,mask]=toRow(target);return reply(action,scorer(action,row)(0,mask));
}
function rand(n){
  const b=new Uint32Array(1),lim=4294967296-4294967296%n;
  do{crypto.getRandomValues(b)}while(b[0]>=lim);
  return b[0]%n;
}
export function target(k=rand(10)){
  let pool='0123456789'.replace(String(k),''),s='';
  while(s.length<k){const d=pool[rand(pool.length)];s+=d;pool=pool.replace(d,'')}
  return s;
}
export class Match{
  constructor(full){
    this.full=full;
    const N=full?FULL:1000;
    this.rows=new Uint8Array(N*10);
    this.mask=new Uint16Array(N);
    this.lens=new Uint8Array(N);
    this.next=new Int32Array(N);
    this.stats=FAC.map((_,k)=>({length:k,games:0,correct:0,points:0,queries:0,weight_per_game:full?FAC[9-k]:1}));
    this.calls=0;this.completed=0;this.work=0;
    this.stack=[{head:0,count:N,depth:0,used:0,balance:10,line:'0\n'}];
    const scratch=new Uint8Array(10);
    let n=0;
    const put=(row,mask,k)=>{
      this.rows.set(row,n*10);this.mask[n]=mask;this.lens[n]=k;this.next[n]=n+1;n++;
    };
    const walk=(k,i,mask)=>{
      if(i===k){put(scratch,mask,k);return}
      for(let d=0;d<=9;d++)if(d!==k&&!(mask&(1<<d))){
        scratch[i]=d+1;walk(k,i+1,mask|(1<<d));
      }
      scratch[i]=0;
    };
    for(let k=0;k<10;k++){
      if(full)walk(k,0,0);
      else for(let i=0;i<100;i++)put(...toRow(target(k)),k);
    }
    check(n===N,'目标枚举有误');
    this.next[n-1]=-1;
  }
  step(a){
    const g=this.stack.pop();
    check(g,'交卷后还有多余指令');
    if(!this.calls)this.first=command(a);
    this.calls++;
    this.work+=g.count;
    check(this.calls<=2400000&&g.depth<=512&&this.work<=32000000,'超出网页版决策上限，请检查循环或缩短决策树。');
    const {rows,mask,lens,next}=this;
    if(a.kind==='S'){
      const q=a.digits;
      for(let i=g.head;i>=0;i=next[i]){
        const k=lens[i],r=this.stats[k];
        let ok=k===q.length;
        for(let j=0;ok&&j<k;j++)ok=rows[i*10+j]===q.charCodeAt(j)-47;
        r.games++;r.queries+=g.depth;r.correct+=+ok;r.points+=ok?g.balance:-1;
      }
      this.completed+=g.count;
    }else{
      const bit=1<<a.digits.length,used=g.used|bit,depth=g.depth+1;
      const balance=Math.max(0,g.balance-(g.used&bit?2:1));
      const fn=scorer(a,rows),groups=new Map();
      for(let i=g.head;i>=0;){
        const key=fn(i*10,mask[i]),b=groups.get(key),j=next[i];
        if(b){next[b.tail]=i;b.tail=i;b.count++}
        else groups.set(key,{head:i,tail:i,count:1});
        next[i]=-1;i=j;
      }
      for(const [key,b] of groups){
        const line=[depth,a.kind,a.digits,a.cut,...reply(a,key)].join(' ')+'\n';
        this.stack.push({head:b.head,count:b.count,depth,used,balance,line});
      }
    }
    return this.stack.at(-1)?.line||null;
  }
  summary(){
    check(!this.stack.length,'尚有分支没有交卷');
    let points=0,queries=0,total=0,hits=0;
    for(const r of this.stats){
      const w=r.weight_per_game;
      check(r.games*w===(this.full?362880:100),'目标数不完整');
      r.accuracy=r.correct/r.games;r.mean=r.points/r.games;
      points+=r.points*w;queries+=r.queries*w;total+=r.games*w;hits+=r.correct*w;
    }
    return {mode:this.full?'full':'sample',cases:this.completed,weighted_points:points,total_weight:total,
      score:points/total,accuracy:hits/total,mean_queries:queries/total,per_length:this.stats,first:this.first,calls:this.calls};
  }
}
export function verify(buffer){
  check(buffer.byteLength&&buffer.byteLength<=12000000&&buffer.byteLength%5===0,'全量决策记录长度无效');
  const view=new DataView(buffer),m=new Match(true);
  for(let i=0;i<buffer.byteLength/5;i++)m.step(decode(view,i));
  return m.summary();
}
