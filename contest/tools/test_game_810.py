"""裁判自检。仅用标准库，运行 py -3 -m unittest -v。"""
from collections import Counter
from itertools import product
from math import factorial
from random import Random
import unittest

from judge_810 import debit, evaluate, make_hint, parse, summarize, targets, valid_target


def score(secret, commands):
    moves = iter(commands)
    rows, calls = evaluate([secret], lambda history: next(moves))
    return rows[len(secret)].points, calls


def hint(command, s):
    return make_hint(parse(command))(s)


def ordinary_lcs(a, b):
    previous = [0] * (len(b)+1)
    for x in a:
        row = [0]
        for i, y in enumerate(b):
            row.append(previous[i]+1 if x == y else max(previous[i+1], row[i]))
        previous = row
    return previous[-1]


class Rules(unittest.TestCase):
    def test_targets(self):
        counts = Counter()
        for s in targets():
            counts[len(s)] += 1
        self.assertEqual([counts[k] for k in range(10)],
                         [1, 9, 72, 504, 3024, 15120, 60480, 181440, 362880, 362880])
        self.assertEqual(sum(counts.values()), 986410)
        self.assertEqual(sum(n*factorial(9-k) for k, n in counts.items()), factorial(10))
        self.assertTrue(all(valid_target(s) for s in targets(20, 13)))
        self.assertTrue(valid_target("") and valid_target("0732"))
        self.assertFalse(any(valid_target(s) for s in ["1", "04x", "1234", "44", "0123456789"]))

    def test_word_example(self):
        moves = ["G 1048199 3", "Y 17704", "R 74817", "L 14789"]
        self.assertEqual([hint(m, "17489") for m in moves],
                         [(2, 1), (4,), (0, 0, 1, 3), (4,)])
        self.assertEqual(score("17489", moves+["S 17489"]), (4, 5))

    def test_empty_and_single(self):
        self.assertEqual(hint("G 0", "0"), (1,))
        self.assertEqual(hint("G 8", ""), (0,))
        self.assertEqual(hint("G 12345 4", ""), (0, 0))
        self.assertEqual(hint("R 0", ""), ())
        self.assertEqual(hint("R 0", "0"), ())
        self.assertEqual(hint("R 100", ""), (0, 0))
        self.assertEqual(hint("L 000", ""), (0,))
        self.assertEqual(hint("Y 77", ""), (0,))

    def test_repetitions_and_position(self):
        self.assertEqual(hint("G 073200 2", "0732"), (2, 2))
        self.assertEqual(hint("G 07 1", "0732"), (1, 1))
        self.assertEqual(hint("Y 7777", "0732"), (4,))
        self.assertEqual(hint("R 7474", "17489"), (0, 0, 2))
        self.assertEqual(hint("L 7777", "17489"), (1,))
        self.assertEqual(hint("R 17489", "17489"), (1, 2, 3, 4))

    def test_lcs_independent_check(self):
        rng = Random(7)
        for s in targets(80, 12):
            q = "".join(rng.choices("0123456789", k=rng.randint(1, 9)))
            self.assertEqual(hint("L "+q, s), (ordinary_lcs(q, s),))

    def test_scoring(self):
        self.assertEqual(score("", ["S -"]), (10, 1))
        self.assertEqual(score("0", ["S -"]), (-1, 1))
        self.assertEqual(score("0732", ["S 0732"]), (10, 1))
        self.assertEqual(score("0732", ["S 732"]), (-1, 1))
        self.assertEqual(score("0732", ["S 9999999999999"]), (-1, 1))
        self.assertEqual(score("0", ["G 0", "Y 0", "L 0", "S 0"]), (5, 4))
        self.assertEqual(score("0", ["G 0", "S 2"]), (-1, 2))
        self.assertEqual(score("0", ["G 0"] * 9 + ["S 0"]), (0, 10))
        self.assertEqual(score("0", ["G 0"] * 9 + ["S -"]), (-1, 10))
        for seq in product(range(1, 4), repeat=7):
            remaining, used = 10, 0
            for n in seq:
                remaining, used = debit(remaining, used, n)
            self.assertEqual(remaining, max(0, 10 - 2*len(seq) + len(set(seq))))

    def test_invalid_commands(self):
        for command in ("", "G 012", "G 0 1", "G 12 0", "G 12 2", "Y -", "Y 0123456789",
                        "R 1 1", "L 3 0", "Q 12", "S", "S 1 2", "Y １２", "S xyz"):
            with self.assertRaises(ValueError):
                parse(command)

    def test_correct_weighting(self):
        rows, calls = evaluate(targets(), lambda _: "S -")
        result = summarize(rows, "full")
        self.assertEqual((calls, result["cases"], result["weighted_points"], result["total_weight"]),
                         (1, 986410, 362880, 3628800))
        self.assertEqual(result["score"], 0.1)
        self.assertEqual(result["expected_score"], result["weighted_points"] / 3628800)
        self.assertEqual(result["score"], result["expected_score"])
        self.assertEqual(result["accuracy"], 0.1)

    def test_only_full_reports_have_official_expected_score(self):
        for mode in ("sample", "case"):
            rows, _ = evaluate(["", "0"], lambda _: "S -")
            report = summarize(rows, mode)
            self.assertNotIn("expected_score", report)
            self.assertEqual(report["score"], 4.5)

    def test_grouping_equals_separate_games(self):
        def player(history):
            if not history:
                return "Y 234"
            if history[0].endswith(" 0"):
                return "S -"
            moves = ["G 074 1", "R 17489", "L 007", "S 0732"]
            return moves[len(history)-1]
        games = list(targets(60, 19)) + ["0732", "0732"]
        combined, total = evaluate(games, player)
        self.assertLess(total, len(games))
        for k in range(10):
            separate = [evaluate([s], player)[0][k] for s in games if len(s) == k]
            for field in ("games", "points", "queries", "correct"):
                self.assertEqual(getattr(combined[k], field),
                                 sum(getattr(row, field) for row in separate))


if __name__ == "__main__":
    unittest.main()
