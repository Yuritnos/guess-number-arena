"""猜数游戏参赛程序。

思路：维护与公开历史一致的目标候选集；每次用“期望剩余代价”贪心挑选下一条猜测。
猜测代价：首次使用某长度记 1，重复长度记 2（与计分规则 10 - 2q + d 一致）。
候选集按历史缓存，父局面由裁判的调用顺序决定；缓存缺失时从已缓存的祖先重新过滤。
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import islice, permutations
from math import factorial, log2

DIGITS = "0123456789"
ALPHA = 0.42  # 剩余代价估计：每组再花 ALPHA*log2(大小) 次猜测，至少 1 次


def _build():
    """枚举全部合法目标，同时预计算“位置-数字”掩码与数字集合掩码。"""
    targets, pm, mm = [], [], []
    for k in range(10):
        pool = DIGITS.replace(str(k), "")
        for p in permutations(pool, k):
            s = "".join(p)
            targets.append(s)
            m = u = 0
            for i in range(k):
                d = ord(s[i]) - 48
                m |= 1 << (10 * i + d)
                u |= 1 << d
            pm.append(m)
            mm.append(u)
    return targets, pm, mm


TARGETS, PM, MM = _build()
N = len(TARGETS)
ALL = tuple(range(N))
LEN = [len(t) for t in TARGETS]
# 各长度目标在全局下标中的区间 [START[k], START[k+1])，用于统计候选中各长度的数量。
START = [0]
for _k in range(10):
    START.append(START[-1] + factorial(9) // factorial(9 - _k))
# 正式计分：长度为 k 的目标每个权重 (9-k)!，十种长度总权相同。
WL = [362880, 40320, 5040, 720, 120, 24, 6, 2, 1, 1]


def _lcs(q, s):
    """与裁判一致：目标无重复数字，公共子序列对应位置的严格递增子序列。"""
    tails = []
    for d in q:
        pos = s.find(d)
        if pos < 0:
            continue
        i = bisect_left(tails, pos)
        if i == len(tails):
            tails.append(pos)
        else:
            tails[i] = pos
    return len(tails)


def _y_parts(q):
    """总黄反馈只取决于目标含有哪些数字。返回 (各数字重复次数, 惰性缓存)。"""
    mult = [0] * 10
    for ch in q:
        mult[ord(ch) - 48] += 1
    return mult, {}


def _y_value(mult, cache, mask):
    total = 0
    x = mask
    d = 0
    while x:
        if x & 1:
            total += mult[d]
        x >>= 1
        d += 1
    cache[mask] = total
    return total


_Y_EV = {}


def _ev(kind, q, c):
    """把一条猜测编译成“目标下标 -> 反馈元组”的函数。"""
    if kind == "Y":
        ev = _Y_EV.get(q)
        if ev is None:
            ev = _Y_EV[q] = _build_ev(kind, q, c)
        return ev
    return _build_ev(kind, q, c)


def _build_ev(kind, q, c):
    if kind == "G":
        left = right = 0
        for i in range(len(q)):
            b = 1 << (10 * i + ord(q[i]) - 48)
            if i < c:
                left |= b
            else:
                right |= b
        pm = PM
        if c:
            return lambda i: ((pm[i] & left).bit_count(), (pm[i] & right).bit_count())
        both = left | right
        return lambda i: ((pm[i] & both).bit_count(),)
    if kind == "Y":
        mm = MM
        mult, cache = _y_parts(q)
        get = cache.get
        return lambda i: (get(mm[i]) or _y_value(mult, cache, mm[i]),)
    if kind == "L":
        t = TARGETS
        return lambda i: (_lcs(q, t[i]),)
    t = TARGETS
    windows = [[q[j:j + w] for j in range(len(q) - w + 1)]
               for w in range(len(q), 1, -1)]
    return lambda i: tuple(sum(part in t[i] for part in ws) for ws in windows)


def _text(kind, q, c):
    if kind == "G":
        return "G " + q if not c else "G %s %d" % (q, c)
    return kind + " " + q


_POOL_SPEC = [
    ("Y", "012345678", 0), ("G", "001122001", 4), ("Y", "011222222", 0),
    ("G", "012345678", 4), ("L", "012345678", 0), ("Y", "344555555", 0),
    ("G", "000111222", 3), ("G", "01234567", 4), ("Y", "123456789", 0),
    ("L", "876543210", 0), ("G", "876543210", 4), ("Y", "677888888", 0),
    ("G", "000011112", 4), ("L", "123456789", 0), ("G", "001122334", 4),
    ("Y", "900111111", 0), ("G", "135792468", 4), ("G", "000111222", 6),
    ("Y", "001122334", 0), ("G", "123456789", 4), ("G", "012340001", 4),
    ("Y", "556677889", 0), ("G", "987654321", 4), ("L", "987654321", 0),
    ("G", "024681357", 4), ("Y", "122666666", 0), ("G", "001100112", 4),
    ("L", "024681357", 0), ("G", "456789012", 3), ("G", "908172635", 4),
    ("Y", "112233445", 0), ("G", "223344551", 4), ("G", "000000000", 4),
    ("G", "111111111", 4), ("G", "555566666", 4), ("G", "333344444", 4),
    ("R", "012345678", 0), ("R", "876543210", 0), ("R", "123456789", 0),
    ("G", "0123456", 3), ("Y", "0123456", 0), ("L", "0123456", 0),
    ("G", "012345", 3), ("Y", "012345", 0), ("L", "012345", 0),
    ("G", "01234", 2), ("Y", "01234", 0), ("L", "01234", 0), ("R", "01234", 0),
    ("G", "0123", 2), ("Y", "0123", 0), ("L", "0123", 0),
    ("G", "012", 1), ("Y", "012", 0), ("L", "012", 0), ("R", "012", 0),
    ("G", "01", 1), ("Y", "01", 0), ("L", "01", 0), ("R", "01", 0),
    ("G", "0", 0), ("Y", "0", 0), ("L", "0", 0),
]
# (反馈函数, 长度, 指令文本)
POOL = [(_ev(k, q, c), len(q), _text(k, q, c)) for k, q, c in _POOL_SPEC]
BIG_POOL = [p for p in POOL if p[1] >= 8 and not p[2].startswith("R ")]


def _f(m):
    """大小为 m 的候选组预计还需的代价。"""
    if m <= 1:
        return 0.0
    return 1.0 + ALPHA * log2(m / 2.0)


MIXED = 1.0  # 一个分组里混有不同长度时，至少还要多花约一次猜测才能分开
_FRESH = {}


_YPAT = {9: (6, 2, 1), 8: (5, 2, 1), 7: (4, 2, 1), 6: (4, 2), 5: (3, 2),
         4: (3, 1), 3: (2, 1), 2: (1, 1), 1: (1,)}  # 各长度下可唯一解码的重复次数


def _adaptive_y(sample, lengths, weights, used):
    """按候选的加权出现率挑最“接近对半分”的数字，为每种长度各造一条加权总黄猜测。"""
    w = [0.0] * 10
    total = 0.0
    targets = TARGETS
    for i in sample:
        wt = weights[lengths[i]]
        total += wt
        for ch in targets[i]:
            w[ord(ch) - 48] += wt
    order = sorted(range(10), key=lambda d: w[d] * (total - w[d]), reverse=True)
    out = []
    for length in (9, 8, 7, 6, 5, 4, 3, 2, 1):
        pat = _YPAT[length]
        q = "".join(str(order[j]) * pat[j] for j in range(len(pat)))
        out.append((_ev("Y", q, 0), 1 if not used >> length & 1 else 2, "Y " + q))
    return out


def _tiny(S, used):
    """候选不超过 6 个时的快速路径：找到一条一次就能全部分开的猜测就返回。"""
    n = len(S)
    targets = TARGETS
    step = max(1, n // 3)
    spare = None
    for t in S[::step][:3]:
        s = targets[t]
        m = len(s)
        if not m:
            continue
        cost = 1 if not used >> m & 1 else 2
        tries = []
        if m == 1:
            tries.append((_ev("G", s, 0), cost, "G " + s))
        else:
            c = m // 2
            tries.append((_ev("G", s, c), cost, "G %s %d" % (s, c)))
            tries.append((_ev("L", s, 0), cost, "L " + s))
            if m >= 3:
                tries.append((_ev("G", s, 1), cost, "G %s 1" % s))
            tries.append((_ev("G", s, m - 1), cost, "G %s %d" % (s, m - 1)))
            tries.append((_ev("R", s, 0), cost, "R " + s))
        for ev, cost, text in tries:
            if len({ev(i) for i in S}) == n:
                if cost == 1:
                    return text
                if spare is None:
                    spare = text
    return spare


def _choose(S, used):
    """从候选集 S 中挑一条猜测，使按 (9-k)! 加权的估计剩余代价最小。"""
    n = len(S)
    if n <= 6:
        quick = _tiny(S, used)
        if quick is not None:
            return quick
    targets = TARGETS
    cand = []
    if n <= 400:
        # 小组：把候选本身当作猜测，通常能把相似候选分开。
        picks = S[::max(1, n // 3)][:3]
        for t in picks:
            s = targets[t]
            m = len(s)
            if not m:
                continue
            cost = 1 if not used >> m & 1 else 2
            if m == 1:
                cand.append((_ev("G", s, 0), cost, "G " + s))
                continue
            c = m // 2
            cand.append((_ev("G", s, c), cost, "G %s %d" % (s, c)))
            cand.append((_ev("L", s, 0), cost, "L " + s))
            cand.append((_ev("R", s, 0), cost, "R " + s))
            if n <= 6 and m >= 3:
                cand.append((_ev("G", s, 1), cost, "G %s 1" % s))
    fr = _FRESH.get(used)
    if fr is None:
        fr = _FRESH[used] = ([(ev, 1, text) for ev, ln, text in POOL if not used >> ln & 1],
                             [(ev, 2, text) for ev, ln, text in POOL if used >> ln & 1])
    fresh, rest = fr
    if n <= 6:
        ad = _adaptive_y(S, LEN, WL, used)
    elif n <= 40:
        ad = _adaptive_y(S, LEN, WL, used)
    elif n <= 400:
        ad = _adaptive_y(S[::max(1, n // 24)], LEN, WL, used)
    else:
        ad = None
    if n > 400:
        pool = BIG_POOL if n > 20000 else BIG_POOL[:14]
        first = [(ev, 1 if not used >> ln & 1 else 2, text)
                 for ev, ln, text in pool]
        later = []
    elif n <= 6:
        first, later = cand, ad + fresh[:4] + rest[:2]
    else:
        first, later = ad + cand + fresh[:4], []

    # 抽样：短目标数量少但权重高，全部保留；其余等距抽样。各长度分别换算回真实数量。
    exact = n <= 40
    bounds = [bisect_left(S, x) for x in START]
    if exact:
        sample = S
    else:
        sample = S[:bounds[4]]
        tail = S[bounds[4]:]
        want = 24 if n <= 400 else (200 if n > 20000 else 100)
        sample = sample + tail[::max(1, len(tail) // max(1, want - len(sample)))]
    lengths = LEN
    weights = WL
    seen = [0] * 10
    for i in sample:
        seen[lengths[i]] += 1
    scale_k = [0.0] * 10
    wsum = 0.0
    for k in range(10):
        count = bounds[k + 1] - bounds[k]
        if seen[k]:
            scale_k[k] = count / seen[k]
        wsum += count * weights[k]

    if ad is None:
        first = _adaptive_y(sample, LEN, WL, used) + first
    best = None
    best_est = 1e18
    for items in (first, later):
        for ev, cost, text in items:
            acc = {}
            get = acc.get
            replies = set()
            add = replies.add
            for i in sample:
                r = ev(i)
                add(r)
                key = (r, lengths[i])
                acc[key] = get(key, 0) + 1
            if len(replies) == 1:
                continue  # 没有任何信息量的猜测不选
            if exact and cost == 1 and len(replies) == n:
                return text  # 一次代价 1 的猜测即可全部分开
            # 每个反馈下各长度的（真实）权重和，用来衡量“不同长度混在一起”的程度。
            wide = {}
            for (r, k), v in acc.items():
                wide[r] = wide.get(r, 0.0) + v * scale_k[k] * weights[k]
            total = 0.0
            for (r, k), v in acc.items():
                m = v * scale_k[k]
                own = m * weights[k]
                others = wide[r] - own
                penalty = 0.0
                if others > 0.5:
                    penalty = MIXED + min(2.0, ALPHA * log2(1.0 + others / weights[k]))
                total += own * (_f(m) + penalty)
            est = cost + total / wsum
            if est < best_est:
                best_est = est
                best = text
    if best is None:  # 理论上不会发生：退回到首个猜测
        best = first[0][2]
    return best


def _filter(S, item):
    """按最后一条反馈筛掉不一致的候选。"""
    kind, q, c, reply = item
    if kind == "G":
        left = right = 0
        for i in range(len(q)):
            b = 1 << (10 * i + ord(q[i]) - 48)
            if i < c:
                left |= b
            else:
                right |= b
        pm = PM
        if c:
            a, d = reply
            return [i for i in S if (pm[i] & left).bit_count() == a
                    and (pm[i] & right).bit_count() == d]
        a = reply[0]
        both = left | right
        return [i for i in S if (pm[i] & both).bit_count() == a]
    if kind == "Y":
        mm = MM
        mult, cache = _y_parts(q)
        a = reply[0]
        for i in S:
            if mm[i] not in cache:
                _y_value(mult, cache, mm[i])
        return [i for i in S if cache[mm[i]] == a]
    if kind == "L":
        t = TARGETS
        a = reply[0]
        return [i for i in S if _lcs(q, t[i]) == a]
    t = TARGETS
    windows = [[q[j:j + w] for j in range(len(q) - w + 1)]
               for w in range(len(q), 1, -1)]
    return [i for i in S
            if tuple(sum(part in t[i] for part in ws) for ws in windows) == reply]


_CACHE = {}   # 最近访问的深层局面 -> 候选集
_TOP = {}     # 浅层局面永久缓存，供缓存缺失时重新过滤
_TOP_DEPTH = 4


def decide(history):
    h = len(history)
    if h == 0:
        return _choose(ALL, 0)
    parent_key = tuple(history[:-1])
    parent = _CACHE.get(parent_key)
    if parent is not None:
        del _CACHE[parent_key]      # 按最近访问淘汰：父局面必须留到它的所有子局面处理完
        _CACHE[parent_key] = parent
        s = _filter(parent, history[-1])
    else:
        j = min(h - 1, _TOP_DEPTH)
        while j > 0 and _TOP.get(tuple(history[:j])) is None:
            j -= 1
        parent = ALL if j == 0 else _TOP[tuple(history[:j])]
        for item in history[j:h]:
            parent = _filter(parent, item)
        s = parent
    key = parent_key + (history[-1],)
    _CACHE[key] = s
    if len(_CACHE) > 8000:
        for old in list(islice(_CACHE, 4000)):
            del _CACHE[old]
    if h <= _TOP_DEPTH:
        _TOP[key] = s
    if len(s) == 1:
        t = TARGETS[s[0]]
        return "S -" if not t else "S " + t
    used = 0
    for item in history:
        used |= 1 << len(item.digits)
    return _choose(s, used)
