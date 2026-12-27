import unittest, json, csv, hashlib
from pathlib import Path
from collections import Counter
from scripts.aggregate_measure import DEV, V3, truth, localized, exact_gap
from scripts.chart_measure import V2
from scripts.aggregate_pipeline import verify, make_body, TEXT, VISION
from scripts.benchmark_pipeline import pdf_text


@unittest.skipUnless(V3.exists(), "Holdout has not been generated")
class V3Integrity(unittest.TestCase):
    def test_distinct_unseen_payloads(self):
        self.assertEqual(len(list(V3.iterdir())), 40)
        self.assertEqual(
            Counter(truth(f)["category"] for f in V3.iterdir()),
            dict(clean=10, table=8, split=8, figure_mismatch_bug=8, insufficient=6),
        )
        original = (
            list(V2.iterdir())
            + list(DEV.iterdir())
            + list((DEV.parent / "holdout-40").iterdir())
        )
        for key in ["title", "seed", "name", "data.csv", "paper.pdf", "splits.json"]:

            def val(f):
                if key == "name":
                    return f.name
                if key in ("title", "seed"):
                    return truth(f)[key]
                return hashlib.sha256((f / key).read_bytes()).hexdigest()

            before = {val(f) for f in original}
            after = {val(f) for f in V3.iterdir()}
            self.assertEqual(len(after), 40)
            self.assertFalse(before & after)

        def headers(f):
            with (f / "data.csv").open(encoding="utf-8-sig") as stream:
                return set(next(csv.reader(stream)))

        old = set.union(*(headers(f) for f in original))
        self.assertTrue(all(not old & headers(f) for f in V3.iterdir()))

    def test_eight_visual_only(self):
        figures = [
            p for p in V3.iterdir() if truth(p)["category"] == "figure_mismatch_bug"
        ]
        self.assertEqual(len(figures), 8)
        for folder in figures:
            self.assertNotIn(truth(folder)["bad"], pdf_text(folder / "paper.pdf"))

    def test_oracle_sanity(self):
        for folder in V3.iterdir():
            with self.subTest(case=folder.name):
                t = truth(folder)
                verdict, cards = verify(folder, t["claims"])
                self.assertEqual(verdict, t["verdict"])
                if t["gap"]:
                    self.assertTrue(exact_gap(dict(verdict=verdict, findings=cards), t))
                if t["planted"]:
                    self.assertTrue(localized(dict(verdict=verdict, findings=cards), t))

    def test_equal_settings_and_header_only(self):
        folder = V3 / "C01"
        a, b = [json.loads(make_body(folder, arm)) for arm in (TEXT, VISION)]
        for k in ["temperature", "model", "max_tokens", "chat_template_kwargs"]:
            self.assertEqual(a[k], b[k])
        prompt = b["messages"][0]["content"][0]["text"]
        self.assertIn("signal", prompt)
        self.assertNotIn("C01", prompt)
        self.assertNotIn("560013", prompt)
        self.assertNotIn("splits.json", prompt)
