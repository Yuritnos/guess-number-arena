"""正式时限的边界测试使用模拟时钟，另测真实阻塞进程。"""
import argparse
from contextlib import redirect_stdout, redirect_stderr
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import judge
import rank


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.player = self.folder / "example.py"
        self.player.write_text('def decide(history): return "S -"\n', encoding="ascii")
        self.options = argparse.Namespace(player=self.player, report=None, full=True,
                                          case=None, seconds=None)

    def timed_summary(self, elapsed):
        # 让计时点恰好落在最后的成绩汇总。此前各项操作由测试时钟计为 0。
        now = [1_200_000_123]
        def summary(rows, mode):
            now[0] += elapsed
            return dict(mode=mode, score=0.1, weighted_points=362880)
        with (patch.object(judge, "monotonic_ns", side_effect=lambda: now[0]),
              patch.object(judge, "evaluate", return_value=([], 1)),
              patch.object(judge, "summarize", side_effect=summary),
              redirect_stdout(io.StringIO())):
            return judge.run(self.options)

    def test_exactly_600_seconds_is_valid(self):
        for delta in (-1, 0):
            elapsed = 600_000_000_000 + delta
            report = self.timed_summary(elapsed)
            self.assertTrue(report["valid"])
            self.assertEqual(report["elapsed_ns"], elapsed)
            self.assertEqual(report["score"], 0.1)

    def test_one_nanosecond_over_discards_score(self):
        self.options.report = self.folder / "timeout.json"
        report = self.timed_summary(600_000_000_001)
        self.assertEqual(report, json.loads(self.options.report.read_text(encoding="utf-8")))
        self.assertFalse(report["valid"])
        self.assertEqual(report["status"], "timeout")
        self.assertEqual(judge.duration_text(report), "600.000000001")
        self.assertTrue({"score", "expected_score", "weighted_points", "per_length"}.isdisjoint(report))

    def test_startup_counts(self):
        now = [0]
        spawn = judge.subprocess.Popen
        def slow_start(*args, **kw):
            p = spawn(*args, **kw)
            now[0] += 600_000_000_001
            return p
        with (patch.object(judge, "monotonic_ns", side_effect=lambda: now[0]),
              patch.object(judge.subprocess, "Popen", side_effect=slow_start),
              patch.object(judge, "evaluate") as evaluate, redirect_stdout(io.StringIO())):
            report = judge.run(self.options)
            self.assertFalse(report["valid"])
            evaluate.assert_not_called()

    def test_contest_limit_is_fixed(self):
        for value in (0, 599.999, 600.0001, 1800, float("inf"), float("nan")):
            self.options.seconds = value
            with self.assertRaises(ValueError):
                judge.run(self.options)

    def test_blocked_process_stops(self):
        self.player.write_text('import time\ndef decide(history):\n    time.sleep(5)\n    return "S -"\n',
                               encoding="ascii")
        self.options.full = False
        self.options.case = "-"
        self.options.seconds = 0.4
        with redirect_stdout(io.StringIO()):
            report = judge.run(self.options)
        self.assertEqual(report["status"], "timeout")
        self.assertGreater(report["elapsed_ns"], 400_000_000)
        self.assertLess(report["elapsed_ns"], 5_000_000_000)
        self.assertNotIn("score", report)

    def test_batch_excludes_timeout_and_continues(self):
        dest = self.folder / "round"
        late = dict(player="late.py", valid=False, status="timeout", elapsed_ns=600_000_000_001)
        ok = dict(player="ok.py", valid=True, status="completed", elapsed_ns=600_000_000_000,
                  weighted_points=362880, total_weight=3628800, accuracy=0.1, mean_queries=0,
                  score=0.1, expected_score=0.1)
        argv = ["rank.py", "late.py", "ok.py", "--out", str(dest)]
        with (patch.object(rank.sys, "argv", argv), patch.object(rank, "run", side_effect=[late, ok]),
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
            self.assertEqual(rank.main(), 2)
        with (dest / "scores.csv").open(encoding="utf-8-sig", newline="") as f:
            first, second = list(csv.DictReader(f))
        self.assertEqual((first["名次"], first["文件"]), ("1", "ok.py"))
        self.assertEqual(second["评测状态"], "无效（超时）")
        self.assertEqual(second["用时（秒）"], "600.000000001")
        for field in ("名次", "加权总分", "正确率", "期望得分"):
            self.assertEqual(second[field], "")

    def test_identical_rankings_for_both_scores(self):
        dest = self.folder / "ties"
        points = [-1, 362881, 362880, 362881, 0]
        players = [f"p{i}.py" for i in range(len(points))]
        reports = [dict(player=name, valid=True, status="completed", elapsed_ns=i+1,
                        weighted_points=v, total_weight=3628800, accuracy=0.5,
                        mean_queries=4, expected_score=v/3628800, score=v/3628800)
                   for i, (name, v) in enumerate(zip(players, points))]
        argv = ["rank.py", *players, "--out", str(dest)]
        with (patch.object(rank.sys, "argv", argv), patch.object(rank, "run", side_effect=reports),
              redirect_stdout(io.StringIO())):
            self.assertEqual(rank.main(), 0)
        with (dest / "scores.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r["名次"]) for r in rows], [1, 1, 3, 4, 5])
        self.assertEqual([int(r["加权总分"]) for r in rows], sorted(points, reverse=True))
        expected = [float(r["期望得分"]) for r in rows]
        self.assertEqual([1 + sum(y > x for y in expected) for x in expected], [1, 1, 3, 4, 5])


if __name__ == "__main__":
    unittest.main()
