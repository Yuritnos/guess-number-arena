"""本地裁判。示例用法为 py -3 judge.py player.py --case 17489。"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys
from threading import Thread, Event
from time import monotonic_ns

from game import evaluate, summarize, targets, valid_target

HERE = Path(__file__).resolve().parent
FULL_LIMIT_SECONDS = 600
NS_PER_SECOND = 1_000_000_000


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
        command = [sys.executable, "-I", "-u", str(HERE / "worker.py"), str(path)]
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
        seconds = FULL_LIMIT_SECONDS
    if args.full and seconds != FULL_LIMIT_SECONDS:
        raise ValueError(f"全量评测固定限时 {FULL_LIMIT_SECONDS} 秒，不能调整")
    if not isfinite(seconds) or not 0 < seconds <= FULL_LIMIT_SECONDS:
        raise ValueError(f"调试时限须大于 0 且不超过 {FULL_LIMIT_SECONDS} 秒")
    if args.case is not None:
        target = "" if args.case == "-" else args.case
        if not valid_target(target):
            raise ValueError("目标不合法。长度应在 0 至 9 之间，数字不重复且不包含长度本身")
        mode, cases = "case", [target]
        print(f"单局核对，目标为 {target or '空序列'}，初始 10 分", flush=True)
    elif args.full:
        mode, cases = "full", targets()
        print(f"正在评测全部 986,410 个合法目标，整份提交限时 {FULL_LIMIT_SECONDS} 秒。", flush=True)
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
    report.update(player=path.name, sha256=player_hash, time_limit_seconds=seconds,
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
    p = argparse.ArgumentParser(description="猜数游戏算法竞赛本地裁判")
    p.add_argument("player", type=Path, help="选手 Python 文件，或实现文本协议的可执行程序")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--case", help="单局目标，空序列用 - 表示")
    group.add_argument("--per-length", type=int, default=100, help="每种长度的抽测局数，默认 100")
    group.add_argument("--full", action="store_true", help="完整枚举并按题目分布精确计分")
    p.add_argument("--seed", type=int, default=20261212, help="抽测使用的随机种子")
    p.add_argument("--report", type=Path, help="将成绩写入新的 JSON 文件")
    p.add_argument("--seconds", type=float, help="仅单局、抽测可缩短时限。全量评测固定为 600 秒")
    args = p.parse_args()
    try:
        r = run(args)
    except (ValueError, OSError, RuntimeError, KeyError, OverflowError) as exc:
        print(f"评测未完成。{exc}", file=sys.stderr)
        return 2
    if r["status"] == "timeout":
        decision = "整份提交无效，不计分、不排名" if r["mode"] == "full" else "本次调试已停止"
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
        print("全量评测通过，提交有效。")
    if args.report:
        print(f"已写入 {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
