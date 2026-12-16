"""猜数游戏硬件计时。用 Python 3.10+ 运行，全部文件都在本地临时目录中。"""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import zipfile

def main():
    parser = argparse.ArgumentParser(description="用同版裁判对 986,410 个目标执行固定负载，估算测试等待时间差。")
    parser.add_argument("--rounds", type=int, help="重复次数。默认混合提示 3 次，快速示例 5 次。")
    parser.add_argument("--quick", action="store_true", help="仅运行随包演示，交互很少。")
    parser.add_argument("--minutes", type=float, default=20.0, help="本机一小时内只等测试、未同时做其他事情的分钟数，默认 20。")
    parser.add_argument("--local", type=float, help="以指定的本机中位秒数替换随包参考值。")
    a = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("请用 Python 3.10 或更高版本。")
    if a.rounds is None:
        a.rounds = 5 if a.quick else 3
    if not 1 <= a.rounds <= 20 or not 0 <= a.minutes <= 60:
        parser.error("重复次数应在 1 至 20 之间，等待分钟数应在 0 至 60 之间。")
    if a.local is not None and not (math.isfinite(a.local) and a.local > 0):
        parser.error("本机的中位秒数必须是正数。")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    sample = "player.py" if a.quick else "mix.py"
    workload = "随包演示" if a.quick else "固定六次猜测，四种提示"
    with tempfile.TemporaryDirectory(prefix="guess_time_") as tmp:
        work = Path(tmp)
        with zipfile.ZipFile(sys.argv[0]) as z:
            for name in ("game.py", "worker.py", "judge.py", sample):
                (work / name).write_bytes(z.read("src/" + name))
            baseline = json.loads(z.read("reference.json"))[sample]
        reference = a.local or statistics.median(baseline["seconds"])
        print("本次环境", platform.system(), platform.machine(), platform.python_implementation(), platform.python_version())
        print(f"{workload}，每遍枚举 986,410 个目标，调用决策函数 {baseline['calls']:,} 次。")
        print("用于比较裁判的运行时间。固定动作不执行选手算法的搜索或预计算。")
        if a.local is None:
            print("参考环境为 i5-7200U、Windows 10、Python 3.13.7。")
        print(f"本机参考中位数 {reference:.3f} 秒。", flush=True)
        times = []
        for i in range(a.rounds):
            report = work / ("run%d.json" % i)
            print(f"正在测第 {i+1}/{a.rounds} 遍……", flush=True)
            p = subprocess.run([sys.executable, "-B", "judge.py", sample, "--full", "--report", report.name],
                               cwd=work, env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
            if p.returncode or not report.exists():
                print(p.stdout)
                raise SystemExit("本次运行未完成，无法估算补时。")
            r = json.loads(report.read_bytes())
            if (r.get("status"),r.get("cases"),r.get("decisions"),r.get("weighted_points")) != (
                "completed",986410,baseline["calls"],baseline["points"]):
                raise SystemExit("结果和参考负载不一致，停止比较。")
            secs = r["elapsed_ns"] / 1e9
            times.append(secs)
            print(f"用时 {secs:.3f} 秒。", flush=True)
    med = statistics.median(times)
    ratio = med / reference
    extra = a.minutes * max(0, ratio - 1)
    print(f"中位数 {med:.3f} 秒，耗时为本机的 {ratio:.3f} 倍，耗时变化 {ratio-1:+.1%}。")
    if len(times) < 3 or max(times) > min(times) * 1.25:
        print("测试次数较少或耗时波动明显。建议在代表性负载下重复测试后再决定。")
    if a.quick:
        print("演示只需 26 次交互。估计补时请去掉 --quick 参数运行。")
    else:
        print(f"假设 60 分钟里本机有 {a.minutes:g} 分钟只能等待测试，这台机器可参考补时 {extra:.1f} 分钟。")
        print("仅估算开发阶段的等待差。正式评测仍由主办方统一进行。")

if __name__ == "__main__":
    main()
