import unittest, json, hashlib
from collections import Counter
from pathlib import Path
from scripts.benchmark_pipeline import SYSTEMS, make_body, pdf_text, verify
from src.validator.desk import read_csv
from src.schemas import check

ROOT = Path("fixtures/benchmark_52")


class Benchmark(unittest.TestCase):
    def test_split_payloads(self):
        for split, counts in [
            ("dev-12", [3, 3, 2, 2, 2]),
            ("holdout-40", [10, 8, 8, 8, 6]),
        ]:
            cases = list((ROOT / split).iterdir())
            self.assertEqual(len(cases), sum(counts))
            cats = Counter(
                json.loads((p / "truth.json").read_text())["category"] for p in cases
            )
            self.assertEqual(
                cats,
                dict(
                    zip(
                        [
                            "clean",
                            "table",
                            "split",
                            "figure_mismatch_bug",
                            "insufficient",
                        ],
                        counts,
                    )
                ),
            )
        for key in ["name", "paper.pdf", "data.csv", "splits.json", "title", "seed"]:
            values = set()
            for p in ROOT.glob("*-*/*"):
                val = (
                    p.name
                    if key == "name"
                    else json.loads((p / "truth.json").read_text())[key]
                    if key in ["title", "seed"]
                    else hashlib.sha256((p / key).read_bytes()).hexdigest()
                )
                self.assertNotIn(val, values)
                values.add(val)
            self.assertEqual(len(values), 52)

    def test_visual_only_2_dev_8_holdout(self):
        for split, count in [("dev-12", 2), ("holdout-40", 8)]:
            seen = 0
            for p in (ROOT / split).iterdir():
                truth = json.loads((p / "truth.json").read_text())
                if truth["category"] == "figure_mismatch_bug":
                    self.assertNotIn(truth["bad"], pdf_text(p / "paper.pdf"), p.name)
                    seen += 1
            self.assertEqual(seen, count)

    def test_truth_and_cards(self):
        for p in ROOT.glob("*-*/*"):
            with self.subTest(case=p.name):
                truth = json.loads((p / "truth.json").read_text())
                n = len(read_csv((p / "data.csv").read_bytes()))
                self.assertTrue(20 <= n <= 120)
                v, cards = verify(p, truth["claims"])
                for c in cards:
                    check("IssueCard", c)
                self.assertEqual(v, truth["verdict"], p.name)
                if truth["category"] == "figure_mismatch_bug":
                    self.assertEqual(
                        [
                            c["source_type"]
                            for c in cards
                            if c["verdict"] == "DISCREPANCY"
                        ],
                        ["figure"],
                    )

    def test_blind_inputs(self):
        for system in SYSTEMS:
            body = json.loads(make_body(ROOT / "dev-12/D01", system))
            self.assertEqual(body["temperature"], 0)
            content = body["messages"][0]["content"]
            self.assertNotIn("truth.json", str(content))
            self.assertNotIn("figure_mismatch_bug", str(content))
            if system == SYSTEMS[0]:
                self.assertIsInstance(content, str)
                self.assertIn("id,zone", content)
            else:
                self.assertNotIn("id,zone", content[0]["text"])
                self.assertEqual(content[1]["type"], "image_url")

    def test_unknown_reservation_and_resume(self):
        import tempfile
        from unittest.mock import patch
        from scripts import run_benchmark as runner
        from decimal import Decimal as D

        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(runner, "OUT", Path(temp)),
        ):
            row = dict(id="D01_text_only_llm", split="dev-12", status="reserved")
            runner.append(Path(temp) / "reservations.jsonl", row)
            self.assertFalse(runner.permitted(runner.history(), "dev-12", D(".75")))
            runner.append(
                Path(temp) / "dev-12_text_only_llm.jsonl",
                dict(row, status="scored", cost_usd=".01"),
            )
            self.assertTrue(runner.permitted(runner.history(), "dev-12", D(".75")))
            self.assertEqual(len(runner.history()), 1)

    def test_length_regression_equal_budgets(self):
        from scripts.run_benchmark import prefix

        for system in SYSTEMS:
            req = json.loads(make_body(ROOT / "dev-12/D03", system))
            self.assertEqual(req["max_tokens"], 12288)
            self.assertIs(req["chat_template_kwargs"]["enable_thinking"], False)
        self.assertEqual(prefix("dev-12"), "cal2_")
        self.assertEqual(prefix("holdout-40"), "")
