"""依次评测明确指定的参赛文件。每次使用新的输出目录，保留逐人 JSON 成绩。"""
import argparse
import csv
from pathlib import Path
import sys

from judge import FULL_LIMIT_SECONDS, duration_text, full_score_text, run


def cell(value):
    # 文件名和错误提示将作为普通文字由电子表格打开。
    value = str(value).replace("\r", " ").replace("\n", " ")
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def main():
    ap = argparse.ArgumentParser(description="依次全量评测参赛文件，写入 scores.csv")
    ap.add_argument("players", type=Path, nargs="+", help="明确列出的参赛程序")
    ap.add_argument("--out", type=Path, required=True, help="本轮新建的成绩目录")
    ap.add_argument("--seconds", type=float, choices=[FULL_LIMIT_SECONDS],
                    help="全量评测每份程序固定限时 600 秒，不可调整")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("成绩目录已存在，请为本次评测另取目录名")
    if len(set(p.name.casefold() for p in args.players)) != len(args.players):
        ap.error("请用不同的文件名区分选手")
    args.out.mkdir(parents=True)
    results, timed_out, failed = [], [], []
    for i, player in enumerate(args.players, 1):
        print(f"[{i}/{len(args.players)}] {player.name}", flush=True)
        file = args.out / f"score-{i:03d}.json"
        opts = argparse.Namespace(player=player, case=None, full=True, report=file,
                                  seconds=args.seconds)
        try:
            r = run(opts)
        except (ValueError, OSError, RuntimeError, KeyError, OverflowError) as exc:
            failed.append((player.name, str(exc)))
            print(f"未完成。{exc}", file=sys.stderr)
            continue
        if not r["valid"]:
            timed_out.append((r, file.name))
            print(f"超时。用时 {duration_text(r)} 秒，整份提交无效，不计分、不排名。", file=sys.stderr)
            continue
        results.append((r, file.name))
        print(full_score_text(r))
    # 全量评测分母固定，用整数分子决定名次和并列，显示精度不参与比较。
    results.sort(key=lambda pair: -pair[0]["weighted_points"])
    output = args.out / "scores.csv"
    with output.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["名次", "文件", "期望得分", "加权总分", "总权重", "正确率",
                    "平均猜测次数", "成绩文件", "评测状态", "用时（秒）"])
        prev = None
        for i, (r, file) in enumerate(results, 1):
            if r["weighted_points"] != prev:
                rank = i
            prev = r["weighted_points"]
            w.writerow([rank, cell(r["player"]), f"{r['expected_score']:.10f}", prev, r["total_weight"],
                        f"{r['accuracy']:.6%}", f"{r['mean_queries']:.6f}", file, "有效", duration_text(r)])
        for r, file in timed_out:
            w.writerow(["", cell(r["player"]), "", "", "", "", "", file, "无效（超时）", duration_text(r)])
        for name, err in failed:
            w.writerow(["", cell(name), "", "", "", "", "", "", cell("未完成。" + err), ""])
    print(f"有效 {len(results)} 份，超时无效 {len(timed_out)} 份，其他未完成 {len(failed)} 份。结果见 {output}")
    return 2 if timed_out or failed else 0


if __name__ == "__main__":
    sys.exit(main())
