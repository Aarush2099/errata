import unittest, json
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.web.app import app, windows
from src.validator.desk import evaluate
from src.validator import ROOT
from src.extractor import MODEL
from scripts.benchmark_report import breakdown


def bar(**changes):
    return dict(
        dict(
            source_type="figure",
            page=1,
            label="Mean confidence by zone (%)",
            reported_raw="83.4",
            reported_value=83.4,
            unit="number",
            metric="CONFIDENCE",
            column="Mean confidence by zone (%)",
            group_by="zone",
            group="East",
        ),
        **changes,
    )


class ChartFix(unittest.TestCase):
    def test_titles_and_half_ulp(self):
        for col in ("Mean confidence (%)", "Mean confidence by zone (%)", "Confidence"):
            for x, v in [("0.83432", "PASS"), ("0.8350", "DISCREPANCY")]:
                c = evaluate(
                    bar(column=col),
                    [
                        {"zone": "East", "confidence": x},
                        {"zone": "West", "confidence": "0.2"},
                    ],
                )
                self.assertEqual(c["verdict"], v)
                self.assertEqual(
                    c["expected_from_data"], "83.43%" if v == "PASS" else "83.50%"
                )

    def test_ambiguous_and_absent(self):
        for claim, row in [
            (bar(column="External benchmark (%)"), {"confidence": "0.834"}),
            (bar(), {"Confidence": "0.834", "confidence": "0.834"}),
            (bar(), {"confidence": "0.834", "zone": "East", "extra": ""}),
        ]:
            if "extra" in row:
                claim.update(unit="fraction")
            self.assertEqual(
                evaluate(claim, [dict({"zone": "East"}, **row)])["verdict"], "ABSTAIN"
            )

    def test_six_bars(self):
        rows = [dict(zone=z, confidence="0.83432", reference="0.724") for z in "ABC"]
        checks = [
            evaluate(
                bar(
                    group=z,
                    column=k,
                    metric=k,
                    label="Mean (%)",
                    reported_raw=x,
                    reported_value=x,
                ),
                rows,
            )
            for z in "ABC"
            for k, x in [
                ("confidence", "83.4"),
                ("reference", "76.4" if z == "B" else "72.4"),
            ]
        ]
        self.assertEqual(
            [c["verdict"] for c in checks],
            ["PASS"] * 3 + ["DISCREPANCY"] + ["PASS"] * 2,
        )

    def test_empty_strata(self):
        for v in ("PASS", "ABSTAIN"):
            self.assertEqual(
                breakdown([dict(verdict=v, truth={"verdict": v}, status="scored")])[
                    1:4
                ],
                ["n/a"] * 3,
            )

    @patch("src.web.app.request")
    def test_live_route_grounding(self, send):
        windows.clear()
        send.return_value = (
            {
                "model": MODEL,
                "usage": {"prompt_tokens": 10, "completion_tokens": 3},
                "choices": [
                    dict(
                        finish_reason="stop",
                        message=dict(content=json.dumps({"claims": [bar()]})),
                    )
                ],
            },
            1,
        )
        files = {
            "paper.pdf": ("p.pdf", (ROOT / "clean_control/paper.pdf").read_bytes()),
            "data.csv": (
                "d.csv",
                b"id,zone,confidence\n1,East,0.83432\n2,West,0.4\n3,West,0.6",
            ),
            "splits.json": ("s.json", b'{"train":[1],"val":[2],"test":[3],"seed":0}'),
        }
        response = TestClient(app).post(
            "/api/audit/live", files=files, headers={"X-Nebius-Api-Key": "test-marker"}
        )
        self.assertEqual(response.status_code, 200)
        prompt = json.loads(send.call_args.args[0])["messages"][0]["content"][0]["text"]
        self.assertIn("confidence", prompt)
        self.assertNotIn("0.83432", prompt)
        self.assertNotIn("East", prompt)
        self.assertEqual(response.json()["cards"][0]["expected_from_data"], "83.43%")

    def test_exact_localization(self):
        from scripts.chart_measure import localized
        from scripts.chart_pipeline import verify
        from unittest.mock import patch
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "data.csv").write_text(
                "id,zone,confidence,reference\n1,A,0.8,0.6\n2,B,0.8,0.6\n3,C,0.8,0.6\n"
            )
            (folder / "splits.json").write_text(
                json.dumps(dict(train=[1], val=[2], test=[3], seed=0))
            )
            figures = [
                bar(
                    group=z,
                    column=k,
                    metric="mean",
                    label="Mean (%)",
                    reported_raw=x,
                    unit="percent",
                )
                for z in "ABC"
                for k, x in [
                    ("confidence", "80.0%"),
                    ("reference", "64.0%" if z == "B" else "60.0%"),
                ]
            ]
            claims = figures + [
                dict(
                    page=1,
                    column="id",
                    metric="count",
                    source_type="table",
                    reported_raw="3",
                ),
                dict(
                    page=1,
                    column="confidence",
                    metric="mean",
                    source_type="table",
                    reported_raw="0.8",
                ),
            ]
            v, cards = verify(folder, claims)
            r = dict(verdict=v, findings=cards)
            truth = dict(claims=claims, planted=[1, "reference", "zone", "B"])
            self.assertTrue(localized(r, truth))
            cards[-5]["item"][2] = "Zone"
            self.assertTrue(localized(r, truth))
            cards[-3]["verdict"] = "DISCREPANCY"
            self.assertFalse(localized(r, truth))
            cards[-5]["verdict"] = "PASS"
            self.assertFalse(localized(r, truth))

    def test_header_only_and_cap(self):
        from scripts.run_phase3b import DEV, make_body, permitted, D, RESERVE

        body = json.loads(make_body(DEV / "D01", "vlm_deterministic"))
        prompt = body["messages"][0]["content"][0]["text"]
        self.assertIn("reliability", prompt)
        self.assertNotIn("4010", prompt)
        self.assertNotIn("truth", prompt.replace("ground truth", ""))
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
        self.assertFalse(permitted({"x": {"split": "dev-12"}}, "dev-12", RESERVE))

    def test_group_is_not_series(self):
        rows = [{"zone": "East", "confidence": "0.834"}]
        self.assertEqual(
            evaluate(bar(column="zone", metric="mean"), rows)["verdict"], "PASS"
        )
        for label in (
            "Mean (%)",
            "Mean external by zone (%)",
            "Mean confidence and reference by zone (%)",
        ):
            self.assertEqual(
                evaluate(bar(column="zone", metric="mean", label=label), rows)[
                    "verdict"
                ],
                "ABSTAIN",
            )
