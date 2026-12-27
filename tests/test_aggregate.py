import json, unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.web.app import app, windows
from src.extractor import MODEL
from src.validator import ROOT
from src.validator.desk import evaluate
from src.extractor.grounded import instructions


def claim(**kw):
    return dict(
        dict(
            metric="mean",
            column="score",
            page=1,
            label="Table 1",
            source_type="table",
            unit="number",
            reported_raw="2",
            reported_value=2,
        ),
        **kw,
    )


class Aggregate(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(load=x, cohort=x, score=str(j + 1)) for j, x in enumerate("KLM")
        ]

    def test_aggregate(self):
        for x in ("All", " Overall ", "Total", "COMBINED", "full", "pooled", "*"):
            c = evaluate(claim(filter={"load": x, "cohort": "Overall"}), self.rows)
            self.assertEqual(c["verdict"], "PASS")
            self.assertIn("normalized_aggregate_filter", c["raw_evidence"])
        self.assertEqual(
            evaluate(claim(filter={"load": "All", "cohort": "K"}), self.rows)[
                "verdict"
            ],
            "DISCREPANCY",
        )

    def test_absent_filter(self):
        for k, v in [
            ("load", "Z"),
            ("cohort", "External"),
            ("missing", "All"),
            ("load", "All samples"),
        ]:
            c = evaluate(claim(filter={k: v}), self.rows)
            self.assertEqual(c["verdict"], "ABSTAIN")
            self.assertNotIn("normalized_aggregate_filter", c["raw_evidence"])

    def test_literal_all(self):
        self.rows[0]["load"] = "All"
        c = evaluate(claim(filter={"load": "All"}), self.rows)
        self.assertEqual(c["verdict"], "DISCREPANCY")
        self.assertNotIn("normalized_aggregate_filter", c["raw_evidence"])

    def test_count_extraction(self):
        self.assertIn("Samples", instructions(["id", "score"]))
        for m in ("Samples", "Count", "N", "n"):
            c = evaluate(claim(metric=m, filter={"load": "All"}), self.rows)
            self.assertEqual(c["verdict"], "DISCREPANCY")

    def test_count_never_invented(self):
        from scripts.aggregate_pipeline import verify
        from scripts.aggregate_measure import DEV

        folder = DEV / "D05"
        data = json.loads((folder / "truth.json").read_text())["claims"]
        for c in data:
            c.update(group="", group_by="")
        self.assertEqual(verify(folder, data)[0], "DISCREPANCY")
        v, cards = verify(folder, data[1:])
        self.assertIn("INCOMPLETE_TABLE", [c["rule_id"] for c in cards])
        self.assertEqual(v, "ABSTAIN")

    def test_wrong_gap_rejected(self):
        from scripts.aggregate_measure import DEV, truth, exact_gap
        from scripts.aggregate_pipeline import verify

        folder = DEV / "D11"
        t = truth(folder)
        v, cards = verify(folder, t["claims"])
        row = dict(verdict=v, findings=cards)
        self.assertTrue(exact_gap(row, t))
        missing = next(c for c in cards if c["verdict"] == "ABSTAIN")
        missing["gap"] = "empty_subgroup_filter"
        self.assertFalse(exact_gap(row, t))
        missing["gap"] = "unmapped_column"
        missing["evidence_claim"]["column"] = "wrong"
        self.assertFalse(exact_gap(row, t))

    @patch("src.web.app.request")
    def test_web_count(self, send):
        windows.clear()
        c = claim(metric="Samples", column="id", filter={"load": "All"})
        send.return_value = (
            {
                "model": MODEL,
                "usage": {"prompt_tokens": 10, "completion_tokens": 3},
                "choices": [
                    dict(
                        finish_reason="stop",
                        message=dict(content=json.dumps({"claims": [c]})),
                    )
                ],
            },
            1,
        )
        files = {
            "paper.pdf": ("p.pdf", (ROOT / "clean_control/paper.pdf").read_bytes()),
            "data.csv": ("d.csv", b"id,load\n1,K\n2,L\n3,M"),
            "splits.json": ("s.json", b'{"train":[1],"val":[2],"test":[3],"seed":0}'),
        }
        r = TestClient(app).post(
            "/api/audit/live", files=files, headers={"X-Nebius-Api-Key": "dummy"}
        )
        self.assertEqual(r.json()["cards"][0]["verdict"], "DISCREPANCY")
        self.assertIn(
            "normalized_aggregate_filter", r.json()["cards"][0]["raw_evidence"]
        )
