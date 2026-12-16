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

import judge_810 as judge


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

    def test_exactly_810_seconds_is_valid(self):
        for delta in (-1, 0):
            elapsed = 810_000_000_000 + delta
            report = self.timed_summary(elapsed)
            self.assertTrue(report["valid"])
            self.assertEqual(report["elapsed_ns"], elapsed)
            self.assertEqual(report["score"], 0.1)

    def test_one_nanosecond_over_discards_score(self):
        self.options.report = self.folder / "timeout.json"
        report = self.timed_summary(810_000_000_001)
        self.assertEqual(report, json.loads(self.options.report.read_text(encoding="utf-8")))
        self.assertFalse(report["valid"])
        self.assertEqual(report["status"], "timeout")
        self.assertEqual(judge.duration_text(report), "810.000000001")
        self.assertTrue({"score", "expected_score", "weighted_points", "per_length"}.isdisjoint(report))

    def test_startup_counts(self):
        now = [0]
        spawn = judge.subprocess.Popen
        def slow_start(*args, **kw):
            p = spawn(*args, **kw)
            now[0] += 810_000_000_001
            return p
        with (patch.object(judge, "monotonic_ns", side_effect=lambda: now[0]),
              patch.object(judge.subprocess, "Popen", side_effect=slow_start),
              patch.object(judge, "evaluate") as evaluate, redirect_stdout(io.StringIO())):
            report = judge.run(self.options)
            self.assertFalse(report["valid"])
            evaluate.assert_not_called()

    def test_contest_limit_is_fixed(self):
        for value in (0, 809.999, 810.0001, 1800, float("inf"), float("nan")):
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


    def test_over_600_and_under_810_is_on_time_for_selftest(self):
        for ns in (600_000_000_001,740_500_000_000):
            result = self.timed_summary(ns)
            self.assertTrue(result['valid'])
            self.assertTrue(result['self_test'])
            self.assertEqual(result['time_limit_seconds'],810)
            self.assertEqual(result['official_time_limit_seconds'],600)
            self.assertEqual(result['elapsed_ns'],ns)
