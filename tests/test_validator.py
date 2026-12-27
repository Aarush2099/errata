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
            dict(self.splits, val=["x", "x"]),
        ]:
            self.assertEqual(audit(claims(), self.rows, bad)["verdict"], "ABSTAIN")
