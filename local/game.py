"""猜数游戏的规则、生成器与评测逻辑。这里只处理数据，不导入选手代码。"""
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from itertools import permutations
from math import factorial
from random import Random

DIGITS = "0123456789"
DENOMINATOR = factorial(10)


def valid_target(s):
    return (len(s) <= 9 and len(s) == len(set(s)) and str(len(s)) not in s
            and all(ch in DIGITS for ch in s))


def targets(per_length=None, seed=0):
    """参数为空时每个合法目标恰好枚举一次，抽测时每种长度独立抽相同局数。"""
    rng = Random(seed)
    for k in range(10):
        pool = DIGITS.replace(str(k), "")
        if per_length is None:
            yield from map("".join, permutations(pool, k))
        else:
            for _ in range(per_length):
                yield "".join(rng.sample(pool, k))


@dataclass(frozen=True)
class Action:
    kind: str
    digits: str
    cut: int = 0


def parse(line):
    fields = line.split()
    if len(fields) not in (2, 3) or fields[0] not in {"G", "Y", "R", "L", "S"}:
        raise ValueError("需要一条 G、Y、R、L 或 S 指令")
    kind, digits = fields[:2]
    if kind == "S" and digits == "-" and len(fields) == 2:
        return Action("S", "")
    if not digits.isascii() or not digits.isdigit():
        raise ValueError("数字串须由 0 至 9 组成，空序列只能用 S - 提交")
    if kind != "S" and not 1 <= len(digits) <= 9:
        raise ValueError("猜测长度应为 1 至 9")
    if kind == "G" and len(digits) > 1:
        if len(fields) != 3 or fields[2] not in tuple(str(i) for i in range(1, len(digits))):
            raise ValueError("分段绿的切点必须在两个相邻位置之间")
        return Action(kind, digits, int(fields[2]))
    if len(fields) != 2:
        raise ValueError("只有多位分段绿需要指定切点")
    return Action(kind, digits)


def make_hint(action):
    """先对本次猜测做一次准备，再对每个可能目标计算反馈。"""
    q, c = action.digits, action.cut
    if action.kind == "G":
        if not c:
            return lambda s: (int(s.startswith(q)),)

        def green(s):
            left = right = 0
            for i in range(min(len(s), len(q))):
                if s[i] == q[i]:
                    if i < c:
                        left += 1
                    else:
                        right += 1
            return left, right
        return green

    if action.kind == "Y":
        return lambda s: (sum(d in s for d in q),)

    if action.kind == "R":
        # 逐个起点取片段，不能用集合，因为内容相同也要分别计数。
        windows = [[q[j:j+w] for j in range(len(q)-w+1)]
                   for w in range(len(q), 1, -1)]
        return lambda s: tuple(sum(part in s for part in same_size)
                               for same_size in windows)

    if action.kind == "L":
        def lcs(s):
            # 目标没有重复数字。共同子序列对应猜测各位在目标中位置的严格递增子序列。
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
            return (len(tails),)
        return lcs
    raise ValueError("提交操作没有提示")


def debit(balance, used, length):
    flag = 1 << length
    fee = 2 if used & flag else 1
    return max(0, balance - fee), used | flag


@dataclass
class Row:
    games: int = 0
    correct: int = 0
    points: int = 0
    queries: int = 0


def evaluate(secrets, request, show=None, check_time=None, progress=None):
    """每个节点代表一份相同的公开历史。只发一次请求，再按提示分组。
    request 收到历史行组成的元组，拿不到秘密、剩余候选数、权重或其他分支的得分。
    """
    stats = [Row() for _ in range(10)]
    stack = [(secrets, (), 10, 0)]
    calls = 0
    while stack:
        if check_time:
            check_time()
        group, history, balance, used = stack.pop()
        calls += 1
        if progress and (calls <= 16 or calls % 1024 == 0):
            progress(sum(row.games for row in stats), calls)
        command = request(history)
        try:
            act = parse(command)
        except ValueError as exc:
            raise ValueError(f"第 {calls} 次请求返回非法指令 {command[:100]!r}。{exc}") from exc
        if act.kind == "S":
            for i, s in enumerate(group, 1):
                if check_time and i % 8192 == 0:
                    check_time()
                row = stats[len(s)]
                correct = (s == act.digits)
                points = balance if correct else -1
                row.games += 1
                row.correct += int(correct)
                row.points += points
                row.queries += len(history)
                if show:
                    show(f"{command}  ->  {'正确' if correct else '错误'}，本局 {points} 分")
            continue

        # 即使猜中、余额为零、或组内只剩一个目标，也必须等到算法主动提交。
        balance, used = debit(balance, used, len(act.digits))
        hint = make_hint(act)
        buckets = defaultdict(list)
        for i, s in enumerate(group, 1):
            if check_time and i % 8192 == 0:
                check_time()
            buckets[hint(s)].append(s)
        prefix = f"{act.kind} {act.digits} {act.cut}"
        for reply, cases in buckets.items():
            line = " ".join([prefix, *map(str, reply)])
            stack.append((cases, history + (line,), balance, used))
            if show:
                show(f"{command}  ->  {reply}，剩余 {balance} 分")
    return stats, calls


def summarize(rows, mode):
    data = []
    points = hits = questions = weight = cases = 0
    for k, r in enumerate(rows):
        if not r.games:
            continue
        mass = factorial(9 - k) if mode == "full" else 1
        if mode == "full" and r.games * mass != factorial(9):
            raise ValueError(f"长度 {k} 未完成枚举")
        data.append(dict(length=k, games=r.games, correct=r.correct, points=r.points,
                         queries=r.queries, weight_per_game=mass,
                         mean=r.points/r.games, accuracy=r.correct/r.games))
        cases += r.games
        points += mass * r.points
        hits += mass * r.correct
        questions += mass * r.queries
        weight += mass * r.games
    if mode == "full" and (weight != DENOMINATOR or cases != 986410):
        raise ValueError("全量枚举的目标数或总权重不一致")
    report = dict(mode=mode, cases=cases, weighted_points=points, total_weight=weight,
                  score=points/weight, accuracy=hits/weight, mean_queries=questions/weight,
                  per_length=data)
    if mode == "full":
        # 保留旧报告的 score 字段。只有全量评测才得到正式的期望得分。
        report["expected_score"] = report["score"]
    return report
