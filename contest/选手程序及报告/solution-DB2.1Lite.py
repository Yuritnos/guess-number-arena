"""猜数游戏参赛程序 v5。

接口：decide(history) 返回一条指令字符串。
要点：
- 固定首问，初始化预分桶；
- 父候选集按查询“一次性分区”，兄弟节点直接查表，避免重复扫描；
- 候选样本上按预期剩余规模贪心选查询，候选较小时用候选自身做 G 猜测；
- 候选唯一时提交。
"""
from bisect import bisect_left
from itertools import permutations
from random import Random

DIGITS = "0123456789"


def _build():
    strings, masks = [], []
    for k in range(10):
        pool = DIGITS.replace(str(k), "")
        for p in permutations(pool, k):
            s = "".join(p)
            strings.append(s)
            m = 0
            for ch in p:
                m |= 1 << (ord(ch) - 48)
            masks.append(m)
    return strings, masks


TARGETS, MASKS = _build()
N = len(TARGETS)


# ---------- 反馈 ----------
def _rep_G(q, cut, s):
    if not cut:
        return (int(s.startswith(q)),)
    l = r = 0
    for i in range(min(len(s), len(q))):
        if s[i] == q[i]:
            if i < cut:
                l += 1
            else:
                r += 1
    return (l, r)


def _rep_L(q, s):
    tails = []
    for ch in q:
        pos = s.find(ch)
        if pos < 0:
            continue
        i = bisect_left(tails, pos)
        if i == len(tails):
            tails.append(pos)
        else:
            tails[i] = pos
    return (len(tails),)


def _rep_R(q, s):
    m = len(q)
    wins = [[q[j:j + w] for j in range(m - w + 1)]
            for w in range(m, 1, -1)]
    return tuple(sum(part in s for part in w) for w in wins)


def _reply(kind, q, cut, s, mask):
    if kind == "G":
        return _rep_G(q, cut, s)
    if kind == "Y":
        qm = 0
        for ch in q:
            qm |= 1 << (ord(ch) - 48)
        return ((mask & qm).bit_count(),)
    if kind == "L":
        return _rep_L(q, s)
    return _rep_R(q, s)


# ---------- 固定首问预分桶 ----------
FIRST_Q, FIRST_CUT = "012345678", 4


def _make_root():
    buckets = {}
    for i in range(N):
        r = _rep_G(FIRST_Q, FIRST_CUT, TARGETS[i])
        buckets.setdefault(r, []).append(i)
    return buckets


ROOT = _make_root()
_cache = {}
_part_cache = {}


def _buckets(parent, kind, q, cut):
    """对父集按查询做一次性分区，缓存后返回 {reply: [idx]}。"""
    part_key = (id(parent), kind, q, cut)
    part = _part_cache.get(part_key)
    if part is not None:
        return part
    part = {}
    if kind == "Y":
        qm = 0
        for ch in q:
            qm |= 1 << (ord(ch) - 48)
        for i in parent:
            r = ((MASKS[i] & qm).bit_count(),)
            part.setdefault(r, []).append(i)
    elif kind == "G":
        for i in parent:
            r = _rep_G(q, cut, TARGETS[i])
            part.setdefault(r, []).append(i)
    elif kind == "L":
        for i in parent:
            r = _rep_L(q, TARGETS[i])
            part.setdefault(r, []).append(i)
    else:
        for i in parent:
            r = _rep_R(q, TARGETS[i])
            part.setdefault(r, []).append(i)
    _part_cache[part_key] = part
    return part


def _get(key):
    if key in _cache:
        return _cache[key]
    if not key:
        res = list(range(N))
    elif len(key) == 1:
        res = ROOT.get(key[0][3], [])
    else:
        parent = _get(key[:-1])
        kind, q, cut, reply = key[-1]
        part = _buckets(parent, kind, q, cut)
        res = part.get(reply, [])
    _cache[key] = res
    return res


# ---------- 查询池 ----------
def _pool():
    pool = []
    for q in ("012345678", "123456789", "01234", "56789", "02468", "13579",
              "012345", "5678901"[:7], "0369", "147", "258"):
        pool.append(("Y", q, 0))
    for q in ("012345678", "123456789", "987654321", "246801357",
              "314159265"[:9], "802461357"):
        pool.append(("G", q, len(q) // 2))
    return pool


POOL = _pool()


def _score(kind, q, cut, sample):
    buckets = {}
    for i in sample:
        r = _reply(kind, q, cut, TARGETS[i], MASKS[i])
        buckets[r] = buckets.get(r, 0) + 1
    n = len(sample)
    return sum(v * v for v in buckets.values()) / n


def _pick(cand):
    pool = list(POOL)
    if len(cand) <= 200:
        for i in cand[:6]:
            q = TARGETS[i]
            if len(q) >= 2:
                pool.append(("G", q, len(q) // 2))
            elif len(q) == 1:
                pool.append(("G", q, 0))
    sample = cand if len(cand) <= 120 else Random(42).sample(cand, 120)
    best = None
    best_val = float("inf")
    for kind, q, cut in pool:
        val = _score(kind, q, cut, sample)
        if val < best_val:
            best_val = val
            best = (kind, q, cut)
    return best


def decide(history):
    if not history:
        return "G 012345678 4"
    key = tuple((h.kind, h.digits, h.cut, h.reply) for h in history)
    cand = _get(key)
    if len(cand) <= 1:
        if not cand:
            return "S -"
        d = TARGETS[cand[0]]
        return f"S {d}" if d else "S -"
    kind, q, cut = _pick(cand)
    if kind == "G":
        return f"G {q} {cut}" if cut else f"G {q}"
    return f"{kind} {q}"
