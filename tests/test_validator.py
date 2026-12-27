import unittest

from fixtures.expected import claims
from src.schemas import check
from src.validator import ROOT, audit, read_data


class Validator(unittest.TestCase):
    def setUp(self):
        self.rows, self.splits = read_data(ROOT / "clean_control")

    def test_five(self):
        for case, cs, expected, rule in [
            ("clean_control", claims(), "PASS", None),
            ("table_arithmetic_bug", claims(mean=87), "DISCREPANCY", "MEAN_F1"),
            ("split_leakage_bug", claims(), "DISCREPANCY", "SPLIT_LEAKAGE"),
            (
                "figure_mismatch_bug",
                claims(chart=95),
                "DISCREPANCY",
                "FIGURE_DATA_MISMATCH",
            ),
            (
                "insufficient_evidence_abstain",
                claims(extra=True),
                "ABSTAIN",
                "EXTERNAL",
            ),
        ]:
            with self.subTest(case=case):
                report = audit(cs, *read_data(ROOT / case))
                check("ErrataReport", report)
                self.assertEqual(report["verdict"], expected)
                issues = [x for x in report["cards"] if x["verdict"] != "PASS"]
                self.assertEqual([x["rule"] for x in issues], [rule] if rule else [])
                if rule == "SPLIT_LEAKAGE":
                    self.assertIn("id001", issues[0]["evidence"]["detail"])
                if rule == "MEAN_F1":
                    self.assertIn("84", issues[0]["evidence"]["detail"])

    def verdict(self, **changes):
        cs = claims()
        for c in cs:
            c["value"] = changes.get(c["field"], c["value"])
        return audit(cs, self.rows, self.splits)["verdict"]

    def test_rules(self):
        for field, value in {
            "n_test": 201,
            "runs": 4,
            "seeds": [1],
            "evaluation": "micro",
        }.items():
            with self.subTest(field=field):
                self.assertEqual(self.verdict(**{field: value}), "DISCREPANCY")

    def test_rounding(self):
        self.rows[0]["macro_f1"] = "82.014"
        self.assertEqual(self.verdict(), "PASS")
        self.rows[0]["macro_f1"] = "82.015"
        self.assertEqual(self.verdict(), "DISCREPANCY")

    def test_missing_seed(self):
        for v in ["", "NaN", None]:
            self.rows[0]["seed"] = v
            self.assertEqual(self.verdict(), "ABSTAIN")

    def test_nan(self):
        self.rows[0]["accuracy"] = "NaN"
        self.assertEqual(self.verdict(), "ABSTAIN")

    def test_manifest(self):
        for bad in [
            None,
            {},
            dict(self.splits, test="bad"),
        ]:
            self.assertEqual(audit(claims(), self.rows, bad)["verdict"], "ABSTAIN")

    def test_percent_precision(self):
        for raw, reported, expected in [
            ("0.842", "84.2%", "PASS"),
            ("84.2%", 0.842, "PASS"),
            ("0.844", 0.84, "PASS"),
            ("0.846", 0.84, "DISCREPANCY"),
            ("0.845", 0.84, "DISCREPANCY"),
            ("0.844", "0.840", "DISCREPANCY"),
        ]:
            with self.subTest(raw=raw, reported=reported):
                for row in self.rows:
                    row["macro_f1"] = raw
                self.assertEqual(self.verdict(mean_f1=reported), expected)

    def test_normalized_duplicates(self):
        for group in ("train", "val", "test"):
            with self.subTest(group=group):
                report = audit(
                    claims(), self.rows, dict(self.splits, **{group: [101, " 101 "]})
                )
                self.assertIn(
                    "SPLIT_DUPLICATE",
                    [
                        c["rule"]
                        for c in report["cards"]
                        if c["verdict"] == "DISCREPANCY"
                    ],
                )
        self.splits.update(train=[101], val=[" 101 "], test=["101"])
        result = audit(claims(), self.rows, self.splits)
        card = next(c for c in result["cards"] if c["rule"] == "SPLIT_LEAKAGE")
        self.assertEqual(card["verdict"], "DISCREPANCY")
        for pair in ["train/val", "train/test", "val/test"]:
            self.assertIn(pair + ": 1", card["evidence"]["detail"])

    def test_missing_claims(self):
        for cs in [[], None, [None]]:
            self.assertEqual(audit(cs, self.rows, self.splits)["verdict"], "ABSTAIN")
        for v in [None, "unreadable", "", float("nan")]:
            self.assertEqual(self.verdict(mean_f1=v), "ABSTAIN")

    def test_unmapped_column(self):
        for row in self.rows:
            row["other"] = row.pop("accuracy")
        self.assertEqual(self.verdict(), "ABSTAIN")
