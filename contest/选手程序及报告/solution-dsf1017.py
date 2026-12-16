"""猜数游戏参赛程序：自适应贪心决策树。

策略概要
--------
1. 开局固定用 Y 猜 023456789（缺数字 1）。反馈 r = |目标 ∩ {0,2,...,9}| = k - [1在目标中]，
   且 r=0 当且仅当目标为空序列（数字 1 不能作为长度 1 的目标）。因此空目标 1 次猜测后直接
   提交，得 9 分。
2. 之后每次猜测使用一个尚未用过的长度（第 d 次猜测用长度 9-d，保证每次只扣 1 分），
   在候选目标集合上贪心挑选信息量（加权熵）最大的 Y / G / L 指令，递归划分候选集合，
   直到候选唯一后提交。
3. 候选集合、余额、已用长度都按历史缓存；动作生成使用由历史哈希决定的确定性伪随机数，
   同样的历史必然得到同样的动作。
"""
from array import array
from bisect import bisect_left
from math import log2

DIGITS = "0123456789"

# ---------------------------------------------------------------- 目标全集
def _build_targets():
    import itertools
    codes = array('Q')
    masks = array('H')
    poss = array('Q')
    lens = array('B')
    nk = [0] * 10
    for k in range(10):
        pool = DIGITS.replace(str(k), "")
        before = len(codes)
        for perm in itertools.permutations(pool, k):
            code = 0
            mask = 0
            pos = 0xFFFFFFFFF  # 每个数字的位置，缺省用 15 表示不在目标中
            for i, ch in enumerate(perm):
                d = ord(ch) - 48
                code |= d << (4 * i)
                mask |= 1 << d
                pos |= i << (4 * d)
            for i in range(k, 9):
                code |= 15 << (4 * i)
            codes.append(code)
            masks.append(mask)
            poss.append(pos)
            lens.append(k)
        nk[k] = len(codes) - before
    return codes, masks, poss, lens, nk


CODE, MASK, POS, TLEN, NK = _build_targets()
WEIGHT = array('d')
for _k in range(10):
    w = 1.0 / (10.0 * NK[_k])
    WEIGHT.extend([w] * NK[_k])

NIB = [15 << (4 * i) for i in range(9)]
QPAD = [14 << (4 * i) for i in range(9)]  # 猜测串补位用 14，避免与目标的缺省 15 相等
ZEROMASK = 0x111111111
LOWMASK = [(1 << (4 * c)) - 1 for c in range(10)]


def _target_str(i):
    c = CODE[i]
    n = TLEN[i]
    return "".join(DIGITS[(c >> (4 * j)) & 15] for j in range(n))


# ---------------------------------------------------------------- 确定性随机数
class Rng:
    __slots__ = ("s",)

    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFFFFFFFFFF

    def next(self):
        self.s = (self.s * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (self.s >> 33) & 0x7FFFFFFF

    def randrange(self, n):
        return self.next() % n

    def between(self, lo, hi):
        return lo + self.next() % (hi - lo)

    def sample(self, n, k):
        arr = list(range(n))
        for i in range(k):
            j = i + self.randrange(n - i)
            arr[i], arr[j] = arr[j], arr[i]
        return arr[:k]


# ---------------------------------------------------------------- 提示计算
def _filter(cands, kind, digits, cut, rep):
    out = array('i')
    ap = out.append
    if kind == "Y":
        w = [0] * 10
        for ch in digits:
            w[ord(ch) - 48] += 1
        t = rep[0]
        if len(cands) > 128:
            tab = [0] * 1024
            for m in range(1, 1024):
                lb = m & -m
                tab[m] = tab[m ^ lb] + w[lb.bit_length() - 1]
            for i in cands:
                if tab[MASK[i]] == t:
                    ap(i)
        else:
            for i in cands:
                m = MASK[i]
                r = 0
                while m:
                    lb = m & -m
                    r += w[lb.bit_length() - 1]
                    m ^= lb
                if r == t:
                    ap(i)
        return out
    if kind == "G":
        q = 0
        for j, ch in enumerate(digits):
            q |= (ord(ch) - 48) << (4 * j)
        for j in range(len(digits), 9):
            q |= QPAD[j]
        if cut:
            lm = LOWMASK[cut]
            shift = 4 * cut
            for i in cands:
                x = CODE[i] ^ q
                z = ~(x | (x >> 1) | (x >> 2) | (x >> 3)) & ZEROMASK
                if ((z & lm).bit_count(), (z >> shift).bit_count()) == rep:
                    ap(i)
        else:
            for i in cands:
                x = CODE[i] ^ q
                z = ~(x | (x >> 1) | (x >> 2) | (x >> 3)) & ZEROMASK
                if ((z & 15) != 0,) == rep:
                    ap(i)
        return out
    if kind == "L":
        dl = [ord(ch) - 48 for ch in digits]
        t = rep[0]
        for i in cands:
            p0 = POS[i]
            tails = []
            for d in dl:
                p = (p0 >> (4 * d)) & 15
                if p < 15:
                    j = bisect_left(tails, p)
                    if j == len(tails):
                        tails.append(p)
                    else:
                        tails[j] = p
            if len(tails) == t:
                ap(i)
        return out
    raise ValueError("bad kind")


class Action:
    __slots__ = ("kind", "digits", "cut", "text", "length")

    def __init__(self, kind, digits, cut=0):
        self.kind = kind
        self.digits = digits
        self.cut = cut
        self.length = len(digits)
        if kind == "G" and cut:
            self.text = "G %s %d" % (digits, cut)
        else:
            self.text = "%s %s" % (kind, digits)


def _gen_actions(rng, L, cands=None):
    acts = []
    # Y：随机重量向量
    for _ in range(NY):
        w = [0] * 10
        for _ in range(L):
            w[rng.randrange(10)] += 1
        digits = "".join(DIGITS[d] * w[d] for d in range(10))
        acts.append(Action("Y", digits))
    # Y：把全部重量压在一个数字上
    for _ in range(NY2):
        d = rng.randrange(10)
        acts.append(Action("Y", DIGITS[d] * L))
    # G：随机排列 + 随机切点
    for _ in range(NG):
        if L == 1:
            acts.append(Action("G", DIGITS[rng.randrange(10)]))
        else:
            ds = rng.sample(10, L)
            digits = "".join(DIGITS[d] for d in ds)
            acts.append(Action("G", digits, rng.between(1, L)))
    # G：连续自然序数字
    for _ in range(NG2):
        if L >= 2:
            start = rng.randrange(11 - L)
            acts.append(Action("G", DIGITS[start:start + L], rng.between(1, L)))
    # L：随机排列
    for _ in range(NL):
        ds = rng.sample(10, L)
        acts.append(Action("L", "".join(DIGITS[d] for d in ds)))
    for _ in range(NL2):
        if L >= 2:
            start = rng.randrange(11 - L)
            acts.append(Action("L", DIGITS[start:start + L]))
    # 针对当前候选构造的指令：直接拿候选目标当猜测，能有效区分顺序差异
    if cands is not None:
        n = len(cands)
        if n <= CAND_ACT_LIMIT:
            step = max(1, n // NC)
            picked = 0
            for j in range(0, n, step):
                i = cands[j]
                s = _target_str(i)
                if len(s) > L:
                    s2 = s[:L]
                else:
                    s2 = s + "".join(DIGITS[rng.randrange(10)] for _ in range(L - len(s)))
                if len(set(s2)) > 1:
                    if L == 1:
                        acts.append(Action("G", s2))
                    else:
                        acts.append(Action("G", s2, rng.between(1, L)))
                if L >= 2:
                    acts.append(Action("L", s2))
                picked += 1
                if picked >= NC:
                    break
    return acts


def _buckets(action, cands, stride):
    buckets = {}
    kind = action.kind
    if kind == "Y":
        w = [0] * 10
        for ch in action.digits:
            w[ord(ch) - 48] += 1
        if len(cands) > 512:
            tab = [0] * 1024
            for m in range(1, 1024):
                lb = m & -m
                tab[m] = tab[m ^ lb] + w[lb.bit_length() - 1]
            for j in range(0, len(cands), stride):
                i = cands[j]
                r = tab[MASK[i]]
                b = buckets.get(r)
                if b is None:
                    buckets[r] = b = [0.0, 0]
                b[0] += WEIGHT[i]
                b[1] += 1
        else:
            for j in range(0, len(cands), stride):
                i = cands[j]
                m = MASK[i]
                r = 0
                while m:
                    lb = m & -m
                    r += w[lb.bit_length() - 1]
                    m ^= lb
                b = buckets.get(r)
                if b is None:
                    buckets[r] = b = [0.0, 0]
                b[0] += WEIGHT[i]
                b[1] += 1
        return buckets
    if kind == "G":
        q = 0
        for j, ch in enumerate(action.digits):
            q |= (ord(ch) - 48) << (4 * j)
        for j in range(len(action.digits), 9):
            q |= QPAD[j]
        cut = action.cut
        if cut:
            lm = LOWMASK[cut]
            shift = 4 * cut
            for j in range(0, len(cands), stride):
                i = cands[j]
                x = CODE[i] ^ q
                z = ~(x | (x >> 1) | (x >> 2) | (x >> 3)) & ZEROMASK
                r = ((z & lm).bit_count(), (z >> shift).bit_count())
                b = buckets.get(r)
                if b is None:
                    buckets[r] = b = [0.0, 0]
                b[0] += WEIGHT[i]
                b[1] += 1
        else:
            for j in range(0, len(cands), stride):
                i = cands[j]
                x = CODE[i] ^ q
                z = ~(x | (x >> 1) | (x >> 2) | (x >> 3)) & ZEROMASK
                r = ((z & 15) != 0,)
                b = buckets.get(r)
                if b is None:
                    buckets[r] = b = [0.0, 0]
                b[0] += WEIGHT[i]
                b[1] += 1
        return buckets
    if kind == "L":
        dl = [ord(ch) - 48 for ch in action.digits]
        for j in range(0, len(cands), stride):
            i = cands[j]
            p0 = POS[i]
            tails = []
            for d in dl:
                p = (p0 >> (4 * d)) & 15
                if p < 15:
                    k2 = bisect_left(tails, p)
                    if k2 == len(tails):
                        tails.append(p)
                    else:
                        tails[k2] = p
            r = (len(tails),)
            b = buckets.get(r)
            if b is None:
                buckets[r] = b = [0.0, 0]
            b[0] += WEIGHT[i]
            b[1] += 1
        return buckets
    raise ValueError


def _pick(cands, seed, L, stride, n_small):
    rng = Rng(seed)
    acts = _gen_actions(rng, L, cands)
    best = None
    best_h = -1.0
    for a in acts:
        buck = _buckets(a, cands, stride)
        if len(buck) == 1:
            continue
        tot = 0.0
        for w, c in buck.values():
            tot += w
        h = 0.0
        for w, c in buck.values():
            p = w / tot
            h -= p * log2(p)
        if h > best_h:
            best_h = h
            best = a
            if n_small and h >= log2(len(cands)) - 1e-9:
                break
    return best


def _choose(cands, seed, L):
    n = len(cands)
    n_small = n <= 4
    stride = 1
    if n > SAMPLE_CAP:
        stride = (n + SAMPLE_CAP - 1) // SAMPLE_CAP
    best = _pick(cands, seed, L, stride, n_small)
    if best is not None:
        return best
    # 当前长度无法区分时，换用其它长度（可能重复使用，代价 2 分）
    for L2 in FALLBACK_ORDER:
        if L2 == L:
            continue
        best = _pick(cands, seed ^ (L2 * 7919 + 13), L2, stride, n_small)
        if best is not None:
            return best
    return None


# ---------------------------------------------------------------- 状态与决策
_CACHE = {}
_STEP_KIND = {"Y": 0, "G": 1, "L": 2}
_ROOT_PART = None
_EMPTY_CANDS = array('i')


def _root_partition():
    """把所有目标按第一次固定 Y 猜测的反馈一次性分组（省去逐节点重复过滤）。"""
    global _ROOT_PART
    if _ROOT_PART is None:
        w = [0] * 10
        for ch in "023456789":
            w[ord(ch) - 48] += 1
        tab = [0] * 1024
        for m in range(1, 1024):
            lb = m & -m
            tab[m] = tab[m ^ lb] + w[lb.bit_length() - 1]
        buckets = {}
        mask = MASK
        for i in range(len(CODE)):
            r = tab[mask[i]]
            b = buckets.get(r)
            if b is None:
                buckets[r] = array('i', [i])
            else:
                b.append(i)
        _ROOT_PART = buckets
    return _ROOT_PART

NY = 5
NY2 = 0
NG = 4
NG2 = 0
NL = 1
NL2 = 1
NC = 3
CAND_ACT_LIMIT = 64
SAMPLE_CAP = 512
FALLBACK_ORDER = (9, 8, 7, 6, 5, 4, 3, 2, 1)
STOP_MAX = 4      # 候选数不超过此值且余额偏低时直接提交
STOP_BAL = 3      # 余额上限
STOP_MINLEN = 7   # 仅对长度 >= 7 的困难目标提前提交


def _keys(history):
    h = 0
    keys = []
    for st in history:
        e = _STEP_KIND.get(st.kind, 3)
        e = e * 11 + st.cut
        v = 0
        for ch in st.digits:
            v = v * 10 + (ord(ch) - 48)
        e = (e * 1000000007 + v) & 0xFFFFFFFFFFFF
        r = st.reply
        e = e * 131 + len(r)
        for x in r:
            e = e * 131 + x
        h = (h * 1000003 + e) & 0xFFFFFFFFFFFFFFFF
        keys.append(h)
    return keys


def decide(history):
    d = len(history)
    if d == 0:
        return "Y 023456789"
    keys = _keys(history)
    node_key = keys[-1]
    st = history[-1]
    if d == 1:
        if st.kind == "Y" and st.digits == "023456789":
            cands = _root_partition().get(st.reply[0], _EMPTY_CANDS)
        else:
            cands = _filter(array('i', range(len(CODE))), st.kind, st.digits, st.cut, st.reply)
        balance, used = 9, 1 << 9
    else:
        parent = _CACHE.get(keys[-2])
        if parent is None:
            cands = array('i', range(len(CODE)))
            balance, used = 10, 0
            for s2 in history:
                cands = _filter(cands, s2.kind, s2.digits, s2.cut, s2.reply)
                L0 = len(s2.digits)
                cost = 2 if (used >> L0) & 1 else 1
                balance = max(0, balance - cost)
                used |= 1 << L0
        else:
            cands, balance, used = parent
            cands = _filter(cands, st.kind, st.digits, st.cut, st.reply)
            L0 = len(st.digits)
            cost = 2 if (used >> L0) & 1 else 1
            balance = max(0, balance - cost)
            used |= 1 << L0
    n = len(cands)
    if n <= 1:
        if n == 0:
            return "S -"
        ans = _target_str(cands[0])
        return "S -" if ans == "" else "S " + ans
    # 困难目标（长度 >= 7）在余额偏低时提前提交，控制决策次数、保证 600 秒内完成
    if n <= STOP_MAX and balance <= STOP_BAL:
        hard = True
        for i in cands:
            if TLEN[i] < STOP_MINLEN:
                hard = False
                break
        if hard:
            best = cands[0]
            bw = -1.0
            for i in cands:
                if WEIGHT[i] > bw:
                    bw = WEIGHT[i]
                    best = i
            ans = _target_str(best)
            return "S -" if ans == "" else "S " + ans
    L = 9
    for cand_len in range(9, 0, -1):
        if not (used >> cand_len) & 1:
            L = cand_len
            break
    action = _choose(cands, node_key ^ (d << 40), L)
    if action is None:
        best = cands[0]
        bw = -1.0
        for i in cands:
            if WEIGHT[i] > bw:
                bw = WEIGHT[i]
                best = i
        ans = _target_str(best)
        return "S -" if ans == "" else "S " + ans
    _CACHE[node_key] = (cands, balance, used)
    return action.text
