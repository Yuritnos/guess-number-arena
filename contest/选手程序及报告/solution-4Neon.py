"""猜数游戏算法竞赛参赛程序 - Hybrid Precomputed 2-Ply Policy Trie + Fast Online Solver.

仅使用 Python 3.10+ 标准库，完全确定性，不依赖外部文件、随机数、时钟或跨局状态。
"""
import base64
import json
import math
import zlib
from itertools import combinations, permutations

# Compact zlib + base64 encoded precomputed policy trie for top/large/high-weight nodes
_TRIE_B64 = (
    "eNrVvUmyJTmOJboVkxjHACDY/g3kJEeWo5CSWklJ7b0A3qdUkjjkNY+Iar6ZuQ/06aOyAdHj4L/97R+/iEMQ/fO3v/+Pv9Hf/r//"
    "po9yzqXUlqI948+zqH9Sqvrkf/73v/8tfB6mqg/HS//xq1WyP794fu33r9Si/f15KD8Pa7S/Pw/jZ4AU5wHG2/r5ElPsnx/fKv5T"
    "//Grrk+fb5VU+vr+rn9/XqzpefFv42FL88fHvH7b5/0AEQwQ9wHSz8LS17f//rd8ebdGOLV//ColxlLH6f3+1XKyvz878LNbNRPa"
    "rhzJ79d/6JiJvu3O2JtUS303Z8x3O5/PD/l4Hq2m7eQ/vxGeH7ftx+kZSs/Gfb30rT183Shp/3q5f939OD8bFelPzir93Bf9U2sb"
    "h6UD5GWeP6eV8x9QS7i8WyO4RUazGYybwbEeqDBHcAg2h/SdXPLl3eou3njbdmh5+3PmeTvzvrnNH/eHc302/TlZ3k/j8zggTsfT"
    "8NPb/HfAF+0H9edca9G9+hXG85/XmYv+q40ndttHyBNr+9xVd1kTEWJuFClu5JwSAbLMBFnIf+gEvr8+zhq/nNzYPwuuymhTnvkT"
    "GSG36fieMXQdywfHZUC8iOBlSOkP3v3hW2SXpP7BPNJlHpUOLPzru9OsqVDupPK3QcwxK63lV7Z+jpnKShGFM+DejXL5kN5Dvf+l"
    "327Td98rYJK+TPyoVd5WNC5ATWNKP3TDXd4v7/LQICZlYb5Cyq52rlR0/T935d0sKsqXng18RX56Hv1c1pZz+ygqn++Hz3L1zX1S"
    "Ol29d7+6nhOebaFSp/fCmHx8xlx2S89Ef5R2zrA/filfd6FfzYf96qImlvDui96Rfv8feuAu7fpct6vaVMGJadsrfbukz8peCUit"
    "Tt8ae6iPqf6MPNbQt7aVwbCmTdM9a3HMZFwGzrwT+MML87TiTGmiz+ciTffrvTHbpRsTzok2Uf7w6dT/7qcxTeJnaEoRU+k8wpgK"
    "YlncIjNkWXxgWQzYEB9Y1h+8+8OyuOo86h/MI13mUfnAsr6+a2+X5y7xd5bFOi3eWRZ5lvWfesjls65H4UrKwl7x+Y1n0Z/zLPoX"
    "edYj33UDHM9i5VnseBb/Mc9iz7PI8yz+P8uz+A95Fnme1QbPYsCz2PMsxjxLHzPkWfwnPGuyV4m4NZX7aVDPf72/PTZSb/9EXTEG"
    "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"
)

_TRIE = json.loads(zlib.decompress(base64.b64decode(_TRIE_B64)).decode("ascii"))

_DIGITS = "0123456789"
_CAP_MULT = 0.80
_TAU = 0.0
_BASE_LEN_CAP = (0.0, 0.90, 1.55, 2.05, 2.45, 2.75, 2.95, 3.10, 3.20, 3.30)
_LEN_CAP = tuple(c * _CAP_MULT for c in _BASE_LEN_CAP)
_DUP_CAP = 3.20 * _CAP_MULT
_UNUSED_CAPS = {
    u: tuple(_LEN_CAP[m] for m in range(9, 0, -1) if not (u & (1 << m)))
    for u in range(0, 1024, 2)
}

# Precompute R lookup table for m=2..9: (m-1)-bit bigram match mask -> exact reply tuple
_R_LUT = {}
for _m in range(2, 10):
    _tbl = []
    for _bits in range(1 << (_m - 1)):
        _tup = tuple(
            sum(1 for _j in range(_m - _w + 1)
                if ((_bits >> _j) & ((1 << (_w - 1)) - 1)) == ((1 << (_w - 1)) - 1))
            for _w in range(_m, 1, -1)
        )
        _tbl.append(_tup)
    _R_LUT[_m] = tuple(_tbl)

_Y_PATS = {
    9: ((4, 2, 1, 1, 1), (3, 2, 2, 1, 1), (4, 2, 2, 1), (2, 2, 1, 1, 1, 1, 1), (1,) * 9),
    8: ((4, 2, 1, 1), (3, 2, 1, 1, 1), (2, 2, 1, 1, 1, 1), (1,) * 8),
    7: ((4, 2, 1), (3, 2, 1, 1), (2, 2, 1, 1, 1), (1,) * 7),
    6: ((3, 2, 1), (2, 2, 1, 1), (1,) * 6),
    5: ((2, 2, 1), (3, 1, 1), (1,) * 5),
    4: ((2, 1, 1), (1,) * 4),
    3: ((2, 1), (1,) * 3),
    2: ((1, 1),),
    1: ((1,),),
}

# Lazily initialized full target space + pure functional prefix-bucket cache
_INIT_DONE = False
_ALL_S = None
_ALL_M = None
_ALL_W = None
_ALL_WLW = None
_ALL_IDX = None
_LEVEL_BUCKETS = []  # index d -> (split_key, dict[reply_tuple, list[int]])
_TOP_CACHE = {}      # permanent cache for depth <= 2 split_key -> dict[reply, list[int]]


def _ensure_init():
    global _INIT_DONE, _ALL_S, _ALL_M, _ALL_W, _ALL_WLW, _ALL_IDX, _LEVEL_BUCKETS
    if _INIT_DONE:
        return
    all_s = []
    all_m = []
    all_w = []
    all_wlw = []
    for k in range(10):
        pool = _DIGITS.replace(str(k), "")
        w = math.factorial(9 - k)
        wlw = w * math.log2(w) if w > 1 else 0.0
        if k == 0:
            all_s.append("")
            all_m.append(0)
            all_w.append(w)
            all_wlw.append(wlw)
            continue
        for comb in combinations(pool, k):
            m = 0
            for ch in comb:
                m |= 1 << (ord(ch) - 48)
            ps = ["".join(p) for p in permutations(comb)]
            n_p = len(ps)
            all_s.extend(ps)
            all_m.extend([m] * n_p)
            all_w.extend([w] * n_p)
            all_wlw.extend([wlw] * n_p)
    _ALL_S = all_s
    _ALL_M = all_m
    _ALL_W = all_w
    _ALL_WLW = all_wlw
    _ALL_IDX = list(range(len(all_s)))
    _LEVEL_BUCKETS = [None] * 32
    _INIT_DONE = True


def _partition_cand(cand, kind, digits, cut):
    all_s = _ALL_S
    buckets = {}
    if kind == "Y":
        # Fast 1024-entry LUT on 10-bit digit mask
        cnts = [0] * 10
        for ch in digits:
            cnts[ord(ch) - 48] += 1
        items = [(1 << d, c) for d, c in enumerate(cnts) if c]
        lut = [0] * 1024
        for bit, c in items:
            for mm in range(1024):
                if mm & bit:
                    lut[mm] += c
        all_m = _ALL_M
        tup_lut = [(v,) for v in range(10)]
        for i in cand:
            key = tup_lut[lut[all_m[i]]]
            b = buckets.get(key)
            if b is None:
                buckets[key] = [i]
            else:
                b.append(i)
        return buckets

    if kind == "G":
        m = len(digits)
        if m == 1:
            d0 = digits[0]
            b0 = []
            b1 = []
            for i in cand:
                s = all_s[i]
                if s and s[0] == d0:
                    b1.append(i)
                else:
                    b0.append(i)
            if b0:
                buckets[(0,)] = b0
            if b1:
                buckets[(1,)] = b1
            return buckets
        for i in cand:
            s = all_s[i]
            lim = len(s)
            if m < lim:
                lim = m
            left = 0
            right = 0
            for j in range(lim):
                if s[j] == digits[j]:
                    if j < cut:
                        left += 1
                    else:
                        right += 1
            key = (left, right)
            b = buckets.get(key)
            if b is None:
                buckets[key] = [i]
            else:
                b.append(i)
        return buckets

    if kind == "R":
        m = len(digits)
        if m <= 1:
            buckets[()] = list(cand)
            return buckets
        bigrams = [digits[j:j + 2] for j in range(m - 1)]
        lut = _R_LUT[m]
        for i in cand:
            s = all_s[i]
            bits = 0
            for j, bg in enumerate(bigrams):
                if bg in s:
                    bits |= 1 << j
            key = lut[bits]
            b = buckets.get(key)
            if b is None:
                buckets[key] = [i]
            else:
                b.append(i)
        return buckets

    # kind == "L"
    for i in cand:
        s = all_s[i]
        tails = []
        for ch in digits:
            pos = s.find(ch)
            if pos < 0:
                continue
            # Inline binary/linear search (len(tails) <= 9)
            lo = 0
            hi = len(tails)
            while lo < hi:
                mid = (lo + hi) >> 1
                if tails[mid] < pos:
                    lo = mid + 1
                else:
                    hi = mid
            if lo == len(tails):
                tails.append(pos)
            else:
                tails[lo] = pos
        key = (len(tails),)
        b = buckets.get(key)
        if b is None:
            buckets[key] = [i]
        else:
            b.append(i)
    return buckets


def _get_cand(history):
    _ensure_init()
    d = len(history)
    if d == 0:
        return _ALL_IDX
    if d >= len(_LEVEL_BUCKETS):
        _LEVEL_BUCKETS.extend([None] * (d + 8 - len(_LEVEL_BUCKETS)))
    parent_key = tuple((h.kind, h.digits, h.cut, h.reply) for h in history[:-1])
    last = history[-1]
    split_key = (parent_key, last.kind, last.digits, last.cut)
    if d <= 2:
        bdict = _TOP_CACHE.get(split_key)
        if bdict is None:
            parent_cand = _get_cand(history[:-1])
            bdict = _partition_cand(parent_cand, last.kind, last.digits, last.cut)
            if len(_TOP_CACHE) < 128:
                _TOP_CACHE[split_key] = bdict
        return bdict[last.reply]
    cached = _LEVEL_BUCKETS[d]
    if cached is None or cached[0] != split_key:
        parent_cand = _get_cand(history[:-1])
        bdict = _partition_cand(parent_cand, last.kind, last.digits, last.cut)
        _LEVEL_BUCKETS[d] = (split_key, bdict)
    else:
        bdict = cached[1]
    return bdict[last.reply]


def _est_cost(H_b, u_next):
    rem = H_b
    cost = 0.0
    for c in _UNUSED_CAPS[u_next]:
        if rem <= 1e-9:
            return cost
        if rem < c:
            return cost + rem / c
        cost += 1.0
        rem -= c
    if rem > 1e-9:
        cost += 2.0 * (rem / _DUP_CAP)
    return cost


def _eval_split_score(buckets_w, tot_w, b_next, u_next):
    """buckets_w: list of (cnt, W_b, WLW_b, wmax_b)."""
    if len(buckets_w) <= 1:
        return -1e9
    log2 = math.log2
    if b_next <= 0:
        H = 0.0
        for _, W_b, _, _ in buckets_w:
            p = W_b / tot_w
            H -= p * log2(p)
        return H * 1e-4

    ev = 0.0
    min_next_c = 1.0 if _UNUSED_CAPS[u_next] else 2.0
    tau = _TAU
    exp = math.exp
    log1p = math.log1p
    for cnt, W_b, WLW_b, wmax_b in buckets_w:
        if cnt == 1:
            ev += W_b * b_next
            continue
        sub_v = ((b_next + 1.0) * wmax_b - W_b) / W_b
        if cnt == 2:
            vq = b_next - min_next_c
            if vq < 0.0:
                vq = 0.0
        else:
            H_b = log2(W_b) - WLW_b / W_b
            if H_b < 0.0:
                H_b = 0.0
            ec = _est_cost(H_b, u_next)
            diff = b_next - ec
            if tau > 0.0:
                ax = abs(diff) / tau
                vq = (diff if diff > 0.0 else 0.0) + tau * (log1p(exp(-ax)) if ax < 35.0 else 0.0)
            else:
                vq = diff if diff > 0.0 else 0.0
        ev += W_b * (sub_v if sub_v > vq else vq)
    return ev / tot_w


def _score_groups(groups, tot_w, b_next, u_next):
    # groups: dict[key -> [cnt, W, WLW, wmax]]
    return _eval_split_score(list(groups.values()), tot_w, b_next, u_next)


def _solve_pair(cand, bal, used):
    """Exact optimal decision for len(cand) == 2."""
    all_s = _ALL_S
    all_m = _ALL_M
    all_w = _ALL_W
    i0, i1 = cand[0], cand[1]
    if all_w[i1] > all_w[i0]:
        i0, i1 = i1, i0
    s0, s1 = all_s[i0], all_s[i1]
    w0, w1 = all_w[i0], all_w[i1]
    sub_ev = (bal * w0 - w1) / (w0 + w1) if bal > 0 else -1.0
    sub_cmd = "S -" if s0 == "" else f"S {s0}"

    # Check cheapest cost (1 or 2) to split s0 and s1!
    m0, m1 = all_m[i0], all_m[i1]
    diff_mask = m0 ^ m1
    can_len1_y = (diff_mask != 0)
    can_len1_g = (s0 == "" or s1 == "" or s0[0] != s1[0])
    unused_1 = not (used & 2)
    unused_ge2 = [m for m in range(2, 10) if not (used & (1 << m))]

    if unused_1 and (can_len1_y or can_len1_g):
        min_cost = 1
    elif unused_ge2:
        min_cost = 1
    else:
        min_cost = 2

    q_ev = max(0, bal - min_cost)
    if bal > 0 and sub_ev >= q_ev - 1e-12:
        return sub_cmd

    # Construct an exact 1-step splitting query of cost min_cost!
    if unused_1 and can_len1_g:
        d = s0[0] if s0 else s1[0]
        return f"G {d}"
    if unused_1 and can_len1_y:
        d = (diff_mask & -diff_mask).bit_length() - 1
        return f"Y {d}"

    m = unused_ge2[0] if unused_ge2 else 2
    if can_len1_y:
        d = str((diff_mask & -diff_mask).bit_length() - 1)
        return f"Y {d * m}"
    # Same digit set (len >= 2, permutations of each other): find first differing index
    diff_i = 0
    for j in range(len(s0)):
        if s0[j] != s1[j]:
            diff_i = j
            break
    if diff_i < m:
        # G of length m splits them!
        q = (s0[:m] if len(s0) >= m else s0 + "0" * (m - len(s0)))
        cut = max(1, m // 2)
        # Ensure s0 and s1 actually get different G replies!
        def g_rep(s):
            l = r = 0
            for j in range(min(len(s), m)):
                if s[j] == q[j]:
                    if j < cut: l += 1
                    else: r += 1
            return (l, r)
        if g_rep(s0) != g_rep(s1):
            return f"G {q} {cut}"
    # Guaranteed fallback: L of length m starting with s0[diff_i], s1[diff_i] + unused digit pad!
    # Pick a digit NOT in s0 (always exists since len(s0) <= 9 -> digit len(s0) not in s0!)
    absent = str(len(s0))
    return f"L {s0[diff_i]}{s1[diff_i]}{absent * (m - 2)}"


def _solve_small(cand, bal, used):
    n = len(cand)
    all_s = _ALL_S
    if n == 1:
        s = all_s[cand[0]]
        return "S -" if s == "" else f"S {s}"
    if n == 2:
        return _solve_pair(cand, bal, used)

    all_m = _ALL_M
    all_w = _ALL_W
    all_wlw = _ALL_WLW

    tot_w = 0.0
    wmax = -1.0
    best_i = cand[0]
    for i in cand:
        wi = all_w[i]
        tot_w += wi
        if wi > wmax:
            wmax = wi
            best_i = i

    sub_ev = ((bal + 1.0) * wmax - tot_w) / tot_w if bal > 0 else -1.0
    sub_s = all_s[best_i]
    sub_cmd = "S -" if sub_s == "" else f"S {sub_s}"
    if bal > 0 and sub_ev >= bal - 1.0 - 1e-9:
        return sub_cmd

    if bal <= 1:
        if bal == 1 and sub_ev > 0.0:
            return sub_cmd
        s_max = all_s[cand[0]]
        for i in cand:
            si = all_s[i]
            if len(si) > len(s_max):
                s_max = si
        ml = len(s_max)
        if ml == 1:
            return f"G {s_max}"
        return f"G {s_max} {ml >> 1}"

    best_score = sub_ev if (bal > 0 and sub_ev > 0.0) else -1e9
    best_cmd = sub_cmd if (bal > 0 and sub_ev > 0.0) else None

    unused = [m for m in range(9, 0, -1) if not (used & (1 << m))]
    if not unused:
        try_lens = [9]
    elif n <= 12:
        # Try top 2 and bottom 2 unused lengths (and check 1-step exact solve!)
        try_lens = list(dict.fromkeys(unused[:2] + unused[-2:]))
    elif n <= 25:
        try_lens = list(dict.fromkeys(unused[:2] + unused[-1:]))
    else:
        try_lens = unused[:2]

    # Check if masks vary
    m_first = all_m[cand[0]]
    has_y = False
    for i in cand:
        if all_m[i] != m_first:
            has_y = True
            break

    # Precompute small candidate arrays for ultra-fast evaluation
    cs = [all_s[i] for i in cand]
    cm = [all_m[i] for i in cand]
    cw = [all_w[i] for i in cand]
    cwlw = [all_wlw[i] for i in cand]

    # Precompute mask weights if has_y
    if has_y:
        mw_dict = {}
        for j in range(n):
            mj = cm[j]
            mw_dict[mj] = mw_dict.get(mj, 0.0) + cw[j]
        probs = [0.0] * 10
        for mj, wj in mw_dict.items():
            for d in range(10):
                if mj & (1 << d):
                    probs[d] += wj
        info_d = [d for d in range(10) if 1e-7 < probs[d] / tot_w < 1.0 - 1e-7]
        order_d = sorted(info_d, key=lambda d: abs(probs[d] / tot_w - 0.5))
    else:
        info_d = []
        order_d = []

    # Precompute positional weighted digit histograms for G
    max_len_c = max(len(s) for s in cs)
    pos_top = []
    pos_dummy = []
    log2 = math.log2
    for p_i in range(max_len_c):
        d_w = [0.0] * 10
        for j in range(n):
            sj = cs[j]
            if p_i < len(sj):
                d_w[ord(sj[p_i]) - 48] += cw[j]
        valids = []
        dum = None
        for d in range(10):
            wd = d_w[d]
            if wd == 0.0:
                if dum is None:
                    dum = d
            elif wd < tot_w - 1e-9:
                pr = wd / tot_w
                h2 = -(pr * log2(pr) + (1.0 - pr) * log2(1.0 - pr))
                valids.append((h2, d))
        valids.sort(reverse=True)
        pos_top.append([d for _, d in valids[:4]])
        pos_dummy.append(dum)

    def eval_Y_cmd(q_digits, b_next, u_next):
        cnts = [0] * 10
        for d in q_digits:
            cnts[d] += 1
        groups = {}
        for j in range(n):
            mj = cm[j]
            v = 0
            for d in range(10):
                c = cnts[d]
                if c and (mj & (1 << d)):
                    v += c
            g = groups.get(v)
            wj = cw[j]
            if g is None:
                groups[v] = [1, wj, cwlw[j], wj]
            else:
                g[0] += 1
                g[1] += wj
                g[2] += cwlw[j]
                if wj > g[3]:
                    g[3] = wj
        if len(groups) <= 1:
            return -1e9, 0
        return _score_groups(groups, tot_w, b_next, u_next), len(groups)

    def eval_G_cmd(q_str, cut, b_next, u_next):
        m_q = len(q_str)
        groups = {}
        if m_q == 1:
            d0 = q_str[0]
            for j in range(n):
                sj = cs[j]
                v = 1 if (sj and sj[0] == d0) else 0
                g = groups.get(v)
                wj = cw[j]
                if g is None:
                    groups[v] = [1, wj, cwlw[j], wj]
                else:
                    g[0] += 1
                    g[1] += wj
                    g[2] += cwlw[j]
                    if wj > g[3]:
                        g[3] = wj
        else:
            for j in range(n):
                sj = cs[j]
                lim = len(sj)
                if m_q < lim:
                    lim = m_q
                l = r = 0
                for k_i in range(lim):
                    if sj[k_i] == q_str[k_i]:
                        if k_i < cut:
                            l += 1
                        else:
                            r += 1
                v = l * 10 + r
                g = groups.get(v)
                wj = cw[j]
                if g is None:
                    groups[v] = [1, wj, cwlw[j], wj]
                else:
                    g[0] += 1
                    g[1] += wj
                    g[2] += cwlw[j]
                    if wj > g[3]:
                        g[3] = wj
        if len(groups) <= 1:
            return -1e9, 0
        return _score_groups(groups, tot_w, b_next, u_next), len(groups)

    def eval_R_cmd(q_str, b_next, u_next):
        m_q = len(q_str)
        bigrams = [q_str[k_i:k_i + 2] for k_i in range(m_q - 1)]
        lut = _R_LUT[m_q]
        groups = {}
        for j in range(n):
            sj = cs[j]
            bits = 0
            for k_i, bg in enumerate(bigrams):
                if bg in sj:
                    bits |= 1 << k_i
            v = lut[bits]
            g = groups.get(v)
            wj = cw[j]
            if g is None:
                groups[v] = [1, wj, cwlw[j], wj]
            else:
                g[0] += 1
                g[1] += wj
                g[2] += cwlw[j]
                if wj > g[3]:
                    g[3] = wj
        if len(groups) <= 1:
            return -1e9, 0
        return _score_groups(groups, tot_w, b_next, u_next), len(groups)

    def eval_L_cmd(q_str, b_next, u_next):
        groups = {}
        for j in range(n):
            sj = cs[j]
            tails = []
            for ch in q_str:
                pos = sj.find(ch)
                if pos < 0:
                    continue
                lo = 0
                hi = len(tails)
                while lo < hi:
                    mid = (lo + hi) >> 1
                    if tails[mid] < pos:
                        lo = mid + 1
                    else:
                        hi = mid
                if lo == len(tails):
                    tails.append(pos)
                else:
                    tails[lo] = pos
            v = len(tails)
            g = groups.get(v)
            wj = cw[j]
            if g is None:
                groups[v] = [1, wj, cwlw[j], wj]
            else:
                g[0] += 1
                g[1] += wj
                g[2] += cwlw[j]
                if wj > g[3]:
                    g[3] = wj
        if len(groups) <= 1:
            return -1e9, 0
        return _score_groups(groups, tot_w, b_next, u_next), len(groups)

    # Precompute bigram greedy path for R
    bg_w = {}
    for j in range(n):
        sj = cs[j]
        wj = cw[j]
        for k_i in range(len(sj) - 1):
            bg = sj[k_i:k_i + 2]
            bg_w[bg] = bg_w.get(bg, 0.0) + wj
    bg_h2 = {}
    best_bg = None
    best_bg_h = -1.0
    for bg, wd in bg_w.items():
        if 1e-7 < wd < tot_w - 1e-7:
            pr = wd / tot_w
            h2 = -(pr * log2(pr) + (1.0 - pr) * log2(1.0 - pr))
            bg_h2[bg] = h2
            if h2 > best_bg_h:
                best_bg_h = h2
                best_bg = bg

    def try_length(m):
        nonlocal best_score, best_cmd
        cost = 2 if (used & (1 << m)) else 1
        b_next = bal - cost if bal > cost else 0
        u_next = used | (1 << m)
        perfect = (cost == 1 and bal > 0)

        # 1) Y
        if has_y and order_d:
            tried_y = set()
            for wpat in _Y_PATS[m]:
                if len(order_d) >= len(wpat):
                    qd = []
                    for d, cnt in zip(order_d, wpat):
                        qd.extend([d] * cnt)
                    key = tuple(sorted(qd))
                    if key in tried_y:
                        continue
                    tried_y.add(key)
                    sc, nb = eval_Y_cmd(qd, b_next, u_next)
                    if sc > best_score:
                        best_score = sc
                        best_cmd = "Y " + "".join(chr(48 + d) for d in qd)
                        if perfect and nb == n:
                            return True
            if not tried_y:
                qd = [order_d[0]] * (m - 1) + [order_d[-1]] if len(order_d) >= 2 else [order_d[0]] * m
                sc, nb = eval_Y_cmd(qd, b_next, u_next)
                if sc > best_score:
                    best_score = sc
                    best_cmd = "Y " + "".join(chr(48 + d) for d in qd)
                    if perfect and nb == n:
                        return True

        # 2) G
        used_d = set()
        q1 = []
        q2 = []
        for p_i in range(m):
            if p_i < max_len_c:
                tops = pos_top[p_i]
                dum = pos_dummy[p_i]
                picked = None
                for d in tops:
                    if d not in used_d:
                        picked = d
                        used_d.add(d)
                        break
                if picked is None:
                    picked = tops[0] if tops else (dum if dum is not None else 0)
                q1.append(picked)
                q2.append(tops[0] if tops else (dum if dum is not None else 0))
            else:
                q1.append(0)
                q2.append(0)

        cuts = (0,) if m == 1 else tuple(range(1, m))
        best_gq = q1
        best_gc = cuts[len(cuts) // 2]
        best_gsc = -1e9
        for q_cand in (q1, q2):
            qs = "".join(chr(48 + d) for d in q_cand)
            for c in cuts:
                sc, nb = eval_G_cmd(qs, c, b_next, u_next)
                if sc > best_gsc:
                    best_gsc = sc
                    best_gq = list(q_cand)
                    best_gc = c
                    if sc > best_score:
                        best_score = sc
                        best_cmd = f"G {qs}" if m == 1 else f"G {qs} {c}"
                        if perfect and nb == n:
                            return True
        # Fast 1-pass coordinate ascent on G when n <= 28
        if n <= 28 and best_gsc > -1e8:
            q_cur = list(best_gq)
            for p_i in range(min(m, max_len_c)):
                opts = list(pos_top[p_i][:3])
                if pos_dummy[p_i] is not None and n <= 16:
                    opts.append(pos_dummy[p_i])
                if len(opts) <= 1:
                    continue
                orig = q_cur[p_i]
                for d in opts:
                    if d == orig:
                        continue
                    q_cur[p_i] = d
                    qs = "".join(chr(48 + x) for x in q_cur)
                    sc, nb = eval_G_cmd(qs, best_gc, b_next, u_next)
                    if sc > best_gsc + 1e-7:
                        best_gsc = sc
                        orig = d
                        if sc > best_score:
                            best_score = sc
                            best_cmd = f"G {qs}" if m == 1 else f"G {qs} {best_gc}"
                            if perfect and nb == n:
                                return True
                q_cur[p_i] = orig

        # 3) R (m >= 2)
        if m >= 2:
            r_inits = []
            for sj in (cs[0], cs[-1]):
                if len(sj) >= m:
                    r_inits.append(sj[len(sj) - m:])
                    r_inits.append(sj[:m])
            if best_bg is not None:
                qp = best_bg
                while len(qp) < m:
                    last_c = qp[-1]
                    first_c = qp[0]
                    rb_c, rb_h = "0", -1.0
                    lb_c, lb_h = "0", -1.0
                    for d_ch in _DIGITS:
                        hr = bg_h2.get(last_c + d_ch, -1.0)
                        if hr > rb_h:
                            rb_h = hr
                            rb_c = d_ch
                        hl = bg_h2.get(d_ch + first_c, -1.0)
                        if hl > lb_h:
                            lb_h = hl
                            lb_c = d_ch
                    if rb_h < 0 and lb_h < 0:
                        qp += _DIGITS[len(qp) % 10]
                    elif rb_h >= lb_h:
                        qp += rb_c
                    else:
                        qp = lb_c + qp
                r_inits.append(qp)
            seen_r = set()
            for qs in r_inits:
                if qs in seen_r or len(qs) != m:
                    continue
                seen_r.add(qs)
                sc, nb = eval_R_cmd(qs, b_next, u_next)
                if sc > best_score:
                    best_score = sc
                    best_cmd = f"R {qs}"
                    if perfect and nb == n:
                        return True

        # 4) L (m >= 2 and n <= 16)
        if m >= 2 and n <= 16:
            # Find variable digits (present in cs[0] and moving)
            l_inits = []
            for sj in (cs[0], cs[-1]):
                if len(sj) >= m:
                    l_inits.append(sj[len(sj) - m:])
            # Also for m == 2, test first differing pair of cs[0] vs cs[1]!
            if m == 2 and len(cs[0]) == len(cs[1]):
                for k_i in range(len(cs[0])):
                    if cs[0][k_i] != cs[1][k_i]:
                        l_inits.append(cs[0][k_i] + cs[1][k_i])
                        break
            for qs in l_inits:
                if len(qs) != m:
                    continue
                sc, nb = eval_L_cmd(qs, b_next, u_next)
                if sc > best_score:
                    best_score = sc
                    best_cmd = f"L {qs}"
                    if perfect and nb == n:
                        return True
        return False

    for m in try_lens:
        if try_length(m):
            return best_cmd

    # If reusing length 9 might beat current best (or no unused length split cand!)
    if 9 not in try_lens and (best_cmd is None or best_score < max(0.0, bal - 2.0)):
        try_length(9)

    if best_cmd is not None:
        return best_cmd

    # Guaranteed pairwise splitter fallback (impossible to stall!)
    return _solve_pair([cand[0], cand[1]], 0, used)


def decide(history):
    # 1) Ultra-fast O(1) lookup in precomputed 2-ply policy trie!
    node = _TRIE
    in_trie = True
    for h in history:
        r_key = ",".join(map(str, h.reply))
        nxt = node[1].get(r_key)
        if nxt is None:
            in_trie = False
            break
        node = nxt
    if in_trie:
        return node[0]

    # 2) Outside precomputed trie (small node, len(cand) < 120):
    cand = _get_cand(history)
    # Reconstruct exact balance and used length bitmask from history
    bal = 10
    used = 0
    for h in history:
        flag = 1 << len(h.digits)
        fee = 2 if (used & flag) else 1
        bal = bal - fee if bal > fee else 0
        used |= flag
    return _solve_small(cand, bal, used)
