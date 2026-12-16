"""只读核对局面记录。复算每一次反馈并枚举九位排列，无需运行任何选手程序。"""
import json
from pathlib import Path
from itertools import permutations
from math import factorial
from functools import lru_cache

root = Path(__file__).resolve().parent / "核验记录"
def require(b):
    if not b: raise ValueError('局面校验失败')

def expected(k,q,c,s):
    if k=='G':
        hits=[int(a==b) for a,b in zip(q,s)]
        if c==0: return (sum(hits),)
        return (sum(hits[:c]),sum(hits[c:]))
    if k=='Y':return (sum(a in s for a in q),)
    if k=='L':
        # 用常规动态规划交叉验证。
        d=[0]*(len(s)+1)
        for a in q:
            t=[0]
            for j,b in enumerate(s):
                t.append(max(t[-1],d[j+1],d[j]+int(a==b)))
            d=t
        return (d[-1],)
    if k=='R':
        return tuple(sum(q[j:j+a] in s for j in range(len(q)-a+1)) for a in range(len(q),1,-1))
    raise ValueError(k)

def decode(line):
    k,q,cut,*rep=line.split()
    return (k,q,int(cut)),tuple(map(int,rep))

def check_sets():
    for name,t in json.loads((root/'cases.json').read_bytes()).items():
        s=t['secret']
        S=[''.join(p) for p in permutations('012345678')]
        require(s in S)
        for record,n in t['records']:
            a,r=decode(record)
            require(expected(*a,s)==r)
            if a[0]!='Y':  # 九位排列中每个数字的归属完全相同。
                S=[h for h in S if expected(*a,h)==r]
            require(len(S)==n)
        menu=t['menu']
        n=len(S)
        for spec in menu:
            r=expected(*spec,s)
            S=[h for h in S if expected(*spec,h)==r]
        require(len(S)==t['equivalent'] and s in S)
        if name=='GLM5.4':
            require(len(menu)==14 and len(S)>400 and t['records'][3][1]<=20000)
        else:
            require(len(menu)==6 and len(S)>200)
        print(name,s,n,len(S))

def verify25():
    a=json.loads((root/'qwen25.json').read_bytes())
    all_targets={''.join(t) for k in (1,2) for t in permutations('0123456789'.replace(str(k),''),k)
                 if expected('Y','023456789',0,t)==(1,)}
    require(len(a)==25 and {r[0] for r in a}==all_targets)
    trees=[{},{}]
    diff=0
    for target,old,new,orig,update in a:
        diff+=(new-old)*factorial(9-len(target))
        for i,(log,result) in enumerate(((orig,old),(update,new))):
            lens=set()
            prefix=()
            for line in log:
                move,feedback=decode(line)
                require(expected(*move,target)==feedback)
                require(trees[i].setdefault(prefix,move)==move)
                lens.add(len(move[1]))
                prefix+=(feedback,)
            require(trees[i].setdefault(prefix,('S',target))==('S',target))
            require(max(0,10-2*len(log)+len(lens))==result)
    require(diff==1008000)
    print('Qwen4Max',len(a),'+',diff,'=',diff/3628800)
if __name__=='__main__':
    check_sets()
    verify25()
