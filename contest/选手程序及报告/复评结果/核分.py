"""在复评结果目录运行 python 核分.py 。只读核验原件指纹和分项算术，不执行选手代码。"""
from pathlib import Path
from math import factorial, perm
from hashlib import sha256
from decimal import Decimal
import json
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
RAW = HERE/'核验记录'
ORDER = [
  ('6.3 Astra','solution-6.3A.py','6.3Astra.md'),
  ('Qwen4Max','solution-qwen4max.py','qwen4max_report.md'),
  ('Opus 5.5','solution-opus5.5.py','Opus5.5_report.md'),
  ('4Neon','solution-4Neon.py','4Neon_report.md'),
  ('dsf1017','solution-dsf1017.py','dsf1017_report.md'),
  ('GLM-5.4','solution-GLM5.4.py','GLM5.4_report.md'),
  ('DB2.1Lite','solution-DB2.1Lite.py','DB2.1Lite_report.md'),
  ('MiniMax M4',None,'MinimaxM4_report.md')]
DEN=factorial(10)

def check(cond, label):
    if not cond: raise ValueError(label)

def mini(md):
    lines=md.read_text(encoding='utf-8-sig').splitlines()
    rows=[]
    fields={}
    for line in lines:
        if not line.startswith('|'): continue
        a=[v.strip() for v in line.strip().strip('|').split('|')]
        if len(a)==2: fields[a[0]]=a[1]
        if len(a)!=4 or not a[0].isdigit() or len(rows)==10: continue
        k=int(a[0])
        n=int(a[1].replace(',',''))
        check(k==len(rows) and perm(9,k)==n and a[2]=='100%', 'MiniMax 分层')
        v=Decimal(a[3])
        points=round(v*n)
        check(f'{points/n:.7f}'==a[3] and n*Decimal('0.00000005')<Decimal('0.5'), 'MiniMax 舍入')
        rows.append(dict(length=k,games=n,correct=n,mean=points/n,points=points,
                         accuracy=1.0,weight_per_game=factorial(9-k)))
    check(len(rows)==10,'MiniMax 分层缺失')
    score=sum(r['points']*r['weight_per_game'] for r in rows)
    check([int(v.strip().replace(',','')) for v in fields['加权总分 / 总权重'].split('/')]==[score,DEN], 'MiniMax 总分')
    check(fields['期望得分']==f'{score/DEN:.10f}','MiniMax 期望得分')
    return dict(status='report',player=None,valid=True,mode='report',cases=sum(x['games'] for x in rows),
                weighted_points=score,expected_score=score/DEN,total_weight=DEN,accuracy=1.0,
                mean_queries=float(fields['平均猜测次数'].split()[0]),
                decisions=int(fields['决策请求数'].replace(',','')),elapsed_seconds=float(fields['用时'].split()[0]),
                per_length=rows)

def reconcile():
    manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
    for file,h in manifest.items():
        check(sha256((SOURCE/file).read_bytes()).hexdigest()==h, file+' 已变化')
    reports={}
    for idx,(name,program,md) in enumerate(ORDER,1):
        if not program:
            reports[name]=mini(SOURCE/md)
            continue
        p=RAW/f'score-{idx:03d}.json'
        if not p.exists():
            stop=json.loads((RAW/(program+'.protect.json')).read_text(encoding='utf-8-sig'))
            branch=json.loads((RAW/'cases.json').read_bytes())[program[9:-3]]
            check(stop['player']==program and stop['elapsed_s']<600 and branch['equivalent']>400, name+' 保护记录')
            reports[name]=dict(status='incomplete',player=program,valid=False,stop=stop,
                               reason=f"复评时进程在约 {stop['elapsed_s']:.0f} 秒后被保护性中止，当时进程专用内存约 {stop['process_mib']/1024:.2f} GiB。")
            continue
        r=json.loads(p.read_bytes())
        check(r['sha256']==manifest[program] and r['player']==program,name+' 参赛程序')
        check(r['mode']=='full' and r['time_limit_seconds']==600,name+' 时限')
        if r['status']=='timeout':
            check(not r['valid'] and r['elapsed_ns']>600*10**9 and 'weighted_points' not in r, name+' 超时')
        elif r['status']=='completed':
            check(r['valid'] and r['elapsed_ns']<=600*10**9,name+' 时间')
            rows=r['per_length']
            check(len(rows)==10 and r['cases']==sum(v['games'] for v in rows)==986410,name+' 局数')
            for k,row in enumerate(rows):
                check((row['length'],row['games'],row['weight_per_game'])==(k,perm(9,k),factorial(9-k)), name+' 权重')
                check(row['mean']==row['points']/row['games'] and row['accuracy']==row['correct']/row['games'],name+' 分层')
            def total(field):
                return sum(row[field]*factorial(9-k) for k,row in enumerate(rows))
            check(total('games')==r['total_weight']==DEN,name+' 分母')
            check(total('points')==r['weighted_points'],name+' 分子')
            check(total('points')/DEN==r['expected_score']==r['score'],name+' 均分')
            check(total('queries')/DEN==r['mean_queries'],name+' 猜测次数')
            check(total('correct')/DEN==r['accuracy'],name+' 正确率')
        else:
            check(r['status']=='incomplete' and r['valid'] is False and 'weighted_points' not in r,name+' 异常')
        reports[name]=r
    scored=sorted([n for n,v in reports.items() if v['valid']],key=lambda n:-reports[n]['weighted_points'])
    for n in scored:
        v=reports[n]
        v['rank']=1+sum(reports[j]['weighted_points']>v['weighted_points'] for j in scored)
    return {n:reports[n] for n in scored+[k for k in reports if k not in scored]}

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(errors='replace')
    for name,r in reconcile().items():
        if r['valid']:
            print(f"{r['rank']:2d}   {name:<13} {r['weighted_points']:>10,}  {r['expected_score']:.10f}  {r['status']}")
        else:
            print(f" —   {name:<13} {r['status']}")
    print("原件指纹与分项算术通过核验。MiniMax M4 采用报告值。")
