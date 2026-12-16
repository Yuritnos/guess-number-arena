"""猜数游戏 · 云服务器全量自测裁判（独立单文件，Python 3.10+）

    python3 judge_810.py solution.py --full
    python3 judge_810.py solution.py --full --report selftest.json
    python3 judge_810.py solution.py --case 17489
    python3 judge_810.py solution.py --per-length 100 --seed 42

全量自测固定 810 秒。单局与抽测沿用原有 600 秒上限。
所有结果仅供自测。主办方的正式全量评测仍以 600 秒为限。
JSON 报告中 self_test 为 true，valid 仅表示在本次自测时限内完成全量评测。
仅在可信环境中运行自己的程序。启动子进程不提供操作系统沙箱。
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from itertools import permutations
import json
from math import factorial, isfinite
from pathlib import Path
from random import Random
import subprocess
import sys
from threading import Event, Thread
from time import monotonic_ns

FULL_LIMIT_SECONDS = 810
OFFICIAL_LIMIT_SECONDS = 600
DEBUG_LIMIT_SECONDS = 600
NS_PER_SECOND = 1_000_000_000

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


def evaluate(secrets, request, show=None, check_time=None):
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
        # 保留旧报告的 score 字段。全量自测同时报告期望得分。
        report["expected_score"] = report["score"]
    return report

# Python 子进程使用与参赛包相同的交互接口。
WORKER_CODE = r'''import runpy
import sys
from typing import NamedTuple


class Step(NamedTuple):
    kind: str
    digits: str
    cut: int
    reply: tuple


def main():
    choose = runpy.run_path(sys.argv[1])["decide"]
    stream = sys.stdin.buffer
    for header in stream:
        history = []
        for _ in range(int(header)):
            kind, digits, cut, *values = stream.readline().decode("ascii").split()
            history.append(Step(kind, digits, int(cut), tuple(map(int, values))))
        answer = choose(history)
        if not isinstance(answer, str) or "\n" in answer or "\r" in answer:
            raise ValueError("decide(history) must return one line of text")
        print(answer, flush=True)


if __name__ == "__main__":
    main()
'''


class EvaluationTimeout(TimeoutError):
    """评测超过时限，丢弃本次全部分数。"""


class Clock:
    """同一份程序的中途检查、最终判定和报告共用一个起点。"""

    def __init__(self, seconds):
        self.limit_ns = round(seconds * NS_PER_SECOND)
        self.started_ns = monotonic_ns()

    def elapsed(self):
        return monotonic_ns() - self.started_ns

    def check(self):
        ns = self.elapsed()
        if ns > self.limit_ns:
            raise EvaluationTimeout
        return ns

    def watch(self, child, done):
        # 阻塞在读写管道时也能中止程序。若等待提前唤醒，重新核对同一个截止时间。
        while not done.is_set():
            left = self.limit_ns - self.elapsed()
            if left < 0:
                if child.poll() is None:
                    child.kill()
                return
            done.wait((left + 1) / NS_PER_SECOND)


def duration_text(report):
    seconds, ns = divmod(report["elapsed_ns"], NS_PER_SECOND)
    return f"{seconds}.{ns:09d}"


def full_score_text(report):
    return (f"加权总分 {report['weighted_points']:,}  "
            f"期望得分 {report['expected_score']:.10f}  "
            f"总权重 {report['total_weight']:,}")


@contextmanager
def contestant(path, clock):
    # 只把公开历史送入子进程。进程分离不提供操作系统沙箱。
    if path.suffix.lower() == ".py":
        command = [sys.executable, "-I", "-u", "-c", WORKER_CODE, str(path)]
    else:
        command = [str(path)]
    child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    done = Event()

    def request(history):
        # 一行记录历史条数，其后每行是一条已公开的猜测及反馈。
        text = "\n".join((str(len(history)), *history)) + "\n"
        try:
            child.stdin.write(text.encode("ascii"))
            child.stdin.flush()
            line = child.stdout.readline()
        except OSError as exc:
            clock.check()
            raise RuntimeError("选手进程中断，未生成成绩") from exc
        clock.check()
        if not line or not line.endswith(b"\n"):
            raise RuntimeError("选手程序提前退出，或返回了不完整的指令")
        return line.decode("ascii").strip()

    watcher = Thread(target=clock.watch, args=(child, done), daemon=True)
    try:
        clock.check()
        watcher.start()
        yield request
        clock.check()
    finally:
        done.set()
        if watcher.is_alive():
            watcher.join()
        if child.poll() is None:
            child.kill()
        child.wait()
        try:
            child.stdin.close()
        except BrokenPipeError:
            pass
        child.stdout.close()


def run(args):
    path = args.player.resolve(strict=True)
    if not path.is_file():
        raise ValueError("选手程序应为单个文件")
    if args.report and args.report.exists():
        raise ValueError("报告文件已存在，请改用新文件名以免覆盖")
    seconds = getattr(args, "seconds", None)
    if seconds is None:
        seconds = FULL_LIMIT_SECONDS if args.full else DEBUG_LIMIT_SECONDS
    if args.full and seconds != FULL_LIMIT_SECONDS:
        raise ValueError(f"全量自测固定限时 {FULL_LIMIT_SECONDS} 秒，不能调整")
    if not args.full and (not isfinite(seconds) or not 0 < seconds <= DEBUG_LIMIT_SECONDS):
        raise ValueError(f"调试时限须大于 0 且不超过 {DEBUG_LIMIT_SECONDS} 秒")
    if args.case is not None:
        target = "" if args.case == "-" else args.case
        if not valid_target(target):
            raise ValueError("目标不合法。长度应在 0 至 9 之间，数字不重复且不包含长度本身")
        mode, cases = "case", [target]
        print(f"单局核对，目标为 {target or '空序列'}，初始 10 分", flush=True)
    elif args.full:
        mode, cases = "full", targets()
        print(f"正在自测全部 986,410 个合法目标，限时 {FULL_LIMIT_SECONDS} 秒。", flush=True)
    else:
        if args.per_length <= 0:
            raise ValueError("每种长度至少抽一局")
        mode, cases = "sample", targets(args.per_length, args.seed)
        print(f"抽测每种长度 {args.per_length} 局，种子 {args.seed}。成绩仅为估计值。", flush=True)

    player_hash = sha256(path.read_bytes()).hexdigest()
    clock = Clock(seconds)
    try:
        with contestant(path, clock) as request:
            rows, calls = evaluate(cases, request, print if mode == "case" else None, clock.check)
        report = summarize(rows, mode)
        elapsed_ns = clock.check()  # 含进程清理和汇总，先判定再显示秒数。
    except EvaluationTimeout:
        elapsed_ns = clock.elapsed()
        report = dict(mode=mode, status="timeout")
    else:
        report.update(status="completed", decisions=calls)
    if mode == "full":
        report["valid"] = report["status"] == "completed"
    report.update(self_test=True, official_time_limit_seconds=OFFICIAL_LIMIT_SECONDS,
                  player=path.name, sha256=player_hash, time_limit_seconds=seconds,
                  elapsed_ns=elapsed_ns, elapsed_seconds=elapsed_ns / NS_PER_SECOND)
    if mode == "sample":
        report.update(seed=args.seed, per_length_samples=args.per_length)
    if mode == "case":
        report.update(target=target)
    if args.report:
        with args.report.open("x", encoding="utf-8") as output:
            json.dump(report, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
    return report


def main():
    p = argparse.ArgumentParser(
        description=f"猜数游戏独立自测裁判。全量自测 {FULL_LIMIT_SECONDS} 秒，正式评测 {OFFICIAL_LIMIT_SECONDS} 秒。",
        epilog="全量自测示例  python3 judge_810.py solution.py --full")
    p.add_argument("player", type=Path, help="选手 Python 文件，或实现文本协议的可执行程序")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--case", help="单局目标，空序列用 - 表示")
    group.add_argument("--per-length", type=int, default=100, help="每种长度的抽测局数，默认 100")
    group.add_argument("--full", action="store_true", help=f"枚举全部合法目标，限时 {FULL_LIMIT_SECONDS} 秒")
    p.add_argument("--seed", type=int, default=20261212, help="抽测使用的随机种子")
    p.add_argument("--report", type=Path, help="将自测结果写入新的 JSON 文件")
    p.add_argument("--seconds", type=float,
                   help=f"仅单局、抽测可缩短时限（上限 {DEBUG_LIMIT_SECONDS} 秒）。全量自测固定为 {FULL_LIMIT_SECONDS} 秒")
    args = p.parse_args()
    print(f"【仅供自测】正式全量评测由主办方另行执行，限时 {OFFICIAL_LIMIT_SECONDS} 秒。", flush=True)
    try:
        r = run(args)
    except (ValueError, OSError, RuntimeError, KeyError, OverflowError) as exc:
        print(f"自测未完成。{exc}", file=sys.stderr)
        return 2
    if r["status"] == "timeout":
        decision = "全量自测未完成，不保留本次分数" if r["mode"] == "full" else "本次调试已停止"
        print(f"超时。用时 {duration_text(r)} 秒，超过 {r['time_limit_seconds']:g} 秒。{decision}。",
              file=sys.stderr)
        if args.report:
            print(f"已写入超时记录 {args.report}")
        return 2
    if r["mode"] != "case":
        print("长度       局数       正确率         均分")
        for row in r["per_length"]:
            print(f"{row['length']:>3}  {row['games']:>10,}  {row['accuracy']:>11.4%}  {row['mean']:>12.7f}")
        if r["mode"] == "full":
            print(full_score_text(r))
        else:
            print(f"抽测均分 {r['score']:.10f}（期望得分的估计值）")
        print(f"加权正确率 {r['accuracy']:.6%}，平均猜测 {r['mean_queries']:.5f} 次")
    print(f"完成 {r['cases']:,} 局，共请求 {r['decisions']:,} 次决策，用时 {duration_text(r)} 秒")
    if r["mode"] == "full":
        print("全量自测完成。自测结果不计入正式排名。")
    if args.report:
        print(f"已写入 {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
