import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from audit import Ad, evaluate, parse_rule, read_ads


ROOT = Path(__file__).resolve().parent


class AuditTests(unittest.TestCase):
    def test_tie_range_matches_every_order_at_each_budget(self):
        rows = [
            Ad("10", Fraction(1), (Decimal(2),)),
            Ad("2", Fraction(1, 2), (Decimal(1),)),
            Ad("3", Fraction(1), (Decimal(1),)),
            Ad("4", Fraction(0), (Decimal(1),)),
            Ad("5", Fraction(0), (Decimal(0),)),
        ]
        for rule in [">=0.5", ">0.5"]:
            for budget in range(1, len(rows) + 1):
                with self.subTest(rule=rule, budget=budget):
                    result, = evaluate(rows, ["score"], [budget], [parse_rule(rule)], True)
                    possible = []
                    for tie in itertools.permutations(rows[1:4]):
                        queue = (rows[0], *tie, rows[4])[:budget]
                        if rule == ">=0.5":
                            possible.append(sum(ad.reference >= Fraction(1, 2) for ad in queue))
                        else:
                            possible.append(sum(ad.reference > Fraction(1, 2) for ad in queue))
                    self.assertEqual(result["tie_min_hits"], min(possible))
                    self.assertEqual(result["tie_max_hits"], max(possible))
                    self.assertEqual(result["hits"], possible[0])

    def test_numeric_tie_break_and_zero_positives(self):
        rows = [Ad("10", Fraction(0), (Decimal(1),)), Ad("2", Fraction(1), (Decimal(1),))]
        permissive, empty = [parse_rule(">=0.5"), parse_rule(">1")]
        numeric, no_positives = evaluate(rows, ["score"], [1], [permissive, empty], True)
        lexical, = evaluate(rows, ["score"], [1], [permissive], False)
        self.assertEqual(numeric["hits"], 1)
        self.assertEqual(lexical["hits"], 0)
        self.assertIsNone(no_positives["coverage"])

    def test_invalid_csv_is_rejected(self):
        for body in ["a,1,0,3\n", "a,1,2,NaN\n", "a,1,2,3\na,0,2,4\n", "a,1,2\n"]:
            with self.subTest(body=body), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "input.csv"
                path.write_text("id,positive,total,score\n" + body, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "CSV line"):
                    read_ads(path, "id", ["positive", "total"], ["score"], False)

    def test_synthetic_cli(self):
        command = [
            sys.executable, str(ROOT / "audit.py"), str(ROOT / "examples" / "synthetic.csv"),
            "--vote-columns", "votes_for_review", "votes_total",
            "--score", "current_score", "--score", "candidate_score",
            "--rule", ">=0.5", "--rule", ">0.5", "--format", "json",
        ]
        output = subprocess.run([*command, "--budget", "3"], check=True, capture_output=True, text=True)
        report = json.loads(output.stdout)
        self.assertEqual(report["items"], 8)
        self.assertEqual([result["hits"] for result in report["results"]], [2, 2, 1, 1])
        bad_budget = subprocess.run([*command, "--budget", "9"], capture_output=True, text=True)
        self.assertEqual(bad_budget.returncode, 2)
        self.assertIn("between 1 and 8", bad_budget.stderr)

    def test_offline_demo_reproduces_checked_in_report_from_another_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "demo.py")],
                cwd=directory, check=True, capture_output=True, text=True, encoding="utf-8",
            )
        expected = (ROOT / "examples" / "demo-report.md").read_text(encoding="utf-8")
        self.assertEqual(result.stdout, expected)


if __name__ == "__main__":
    unittest.main()
