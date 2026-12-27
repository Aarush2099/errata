import json, unittest, os, tempfile
from io import BytesIO
from unittest.mock import patch
from reportlab.pdfgen.canvas import Canvas
from fastapi.testclient import TestClient
from src.validator import ROOT
from src.validator.desk import evaluate, read_csv, integrity
from src.extractor.pages import pages, decode
from src.web.app import app, windows


def pdf(n):
    out = BytesIO()
    c = Canvas(out)
    for i in range(n):
        c.drawString(10, 100, str(i))
        c.showPage()
    c.save()
    return out.getvalue()


def claim(**kw):
    return dict(
        dict(
            page=1,
            source_type="table",
            label="Score",
            reported_value=2,
            reported_raw="2",
            unit="number",
            metric="mean",
            column="x",
        ),
        **kw,
    )


class Core(unittest.TestCase):
    def test_metrics(self):
        rows = read_csv(b"\xef\xbb\xbfx,a,b\n1,y,y\n3,n,y\n")
        for metric, value, unit in [
            ("n", 2, "number"),
            ("mean", 2, "number"),
            ("std", 1.41, "number"),
            ("accuracy", 50, "%"),
            ("macro_f1", 0.33, "fraction"),
            ("proportion", 0.5, "fraction"),
            ("ratio", 50, "%"),
        ]:
            c = claim(
                metric=metric,
                reported_value=value,
                reported_raw=str(value),
                unit=unit,
                column="x" if metric in ("n", "mean", "std") else "a",
                prediction="b",
                positive="y",
                denominator=2,
            )
            self.assertEqual(evaluate(c, rows)["verdict"], "PASS", metric)
        self.assertEqual(
            evaluate(claim(reported_value=3, reported_raw="3"), rows)["verdict"],
            "DISCREPANCY",
        )

    def test_unsafe_data(self):
        for data in [b"x,x\n1,2", b"x\nN/A", b"x\n--", b"x\nNaN", b"x\n", b"other\n1"]:
            self.assertEqual(evaluate(claim(), read_csv(data))["verdict"], "ABSTAIN")
        self.assertEqual(
            evaluate(claim(filter={"x": "0"}), [{"x": "2"}])["verdict"], "ABSTAIN"
        )

    def test_integrity(self):
        manifest = dict(train=[1], val=[2], test=[3], seed=0)
        rows = [{"id": str(i)} for i in (1, 2, 3)]
        rules = lambda: [
            c["rule_id"] for c in integrity(rows, manifest) if c["verdict"] != "PASS"
        ]
        self.assertEqual(rules(), [])
        for seed in [None, ""]:
            manifest["seed"] = seed
            self.assertIn("MISSING_SEED", rules())
        del manifest["seed"]
        self.assertIn("MISSING_SEED", rules())
        rows[0]["id"] = "4"
        self.assertIn("SPLIT_ROW_MISMATCH", rules())

    def test_pages_and_length(self):
        self.assertEqual(len(pages(pdf(4))), 4)
        with self.assertRaises(ValueError):
            pages(pdf(5))
        card = decode({"choices": [{"finish_reason": "length"}]}, 3)[1][0]
        self.assertEqual(
            (card["rule_id"], card["page"], card["verdict"]),
            ("EXTRACTION_TRUNCATED", 3, "ABSTAIN"),
        )


class API(unittest.TestCase):
    def setUp(self):
        windows.clear()
        self.client = TestClient(app)
        folder = ROOT / "clean_control"
        self.files = {
            k: (k, (folder / f).read_bytes())
            for k, f in [
                ("paper.pdf", "paper.pdf"),
                ("data.csv", "metrics.csv"),
                ("splits.json", "splits.json"),
            ]
        }
        self.headers = {"X-Nebius-Api-Key": "test-marker"}
        self.url = "/api/audit/live"

    @patch("src.web.app.request")
    def test_health_and_lock(self, send):
        for host, flag in [("127.0.0.1", "false"), ("0.0.0.0", "true")]:
            with patch.dict(os.environ, HOST=host, ERRATA_ALLOW_SERVER_KEY=flag,
                            ERRATA_SERVER_KEY="dummy"):
                response = self.client.get("/healthz")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {
                    "status": "ok", "model": "nvidia/Nemotron-3.5-Super-VL",
                    "server_key_enabled": False,
                })
                self.assertEqual(self.client.post(self.url, files=self.files).status_code, 429)
        send.assert_not_called()

    def test_preloads(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        samples = self.client.get("/api/samples").json()
        self.assertEqual(len(samples), 5)
        for case in samples:
            url = "/api/samples/" + case
            data = self.client.get(url).json()
            self.assertEqual(
                data["cards"], self.client.post(url + "/reverify").json()["cards"]
            )
            self.assertEqual(
                data["verdict"],
                "PASS"
                if case == "clean_control"
                else "ABSTAIN"
                if case.startswith("insufficient")
                else "DISCREPANCY",
            )
            for fmt in ["md", "json"]:
                self.assertEqual(
                    self.client.get(url + "/export?format=" + fmt).status_code, 200
                )
        self.assertIn(
            self.client.get("/api/samples/%2e%2e%2fsecret").status_code, [400, 404]
        )

    @patch("src.web.app.request")
    def test_upload(self, send):
        from src.extractor import MODEL

        send.return_value = (
            {
                "model": MODEL,
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "claims": [
                                        claim(
                                            metric="mean",
                                            column="macro_f1",
                                            reported_raw="84",
                                            reported_value=84,
                                        )
                                    ]
                                }
                            )
                        },
                    }
                ],
            },
            0.1,
        )
        self.files["paper.pdf"] = ("paper.pdf", pdf(2))
        response = self.client.post(self.url, files=self.files, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(send.call_count, 2)
        self.assertEqual(response.json()["cards"][1]["page"], 2)
        self.assertNotIn("test-marker", response.text)
        send.side_effect = RuntimeError("test-marker")
        response = self.client.post(self.url, files=self.files, headers=self.headers)
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("test-marker", response.text)

    @patch("src.web.app.request")
    def test_blocks(self, send):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(
                os.environ,
                ERRATA_SERVER_KEY="dummy",
                ERRATA_MAX_SERVER_SPEND_USD="0", HOST="localhost", ERRATA_ALLOW_SERVER_KEY="true",
                ERRATA_LEDGER=tmp + "/cost.db",
            ),
        ):
            self.assertEqual(
                self.client.post(self.url, files=self.files).status_code, 429
            )
        for content, status in [
            (b"not-pdf", 400),
            (b"x" * 5000001, 413),
            (pdf(5), 400),
        ]:
            self.files["paper.pdf"] = ("paper.pdf", content)
            self.assertEqual(
                self.client.post(
                    self.url, files=self.files, headers=self.headers
                ).status_code,
                status,
            )
        send.assert_not_called()

    @patch("src.web.app.request")
    def test_public_and_rate_limit(self, send):
        with patch.dict(os.environ, HOST="0.0.0.0", ERRATA_SERVER_KEY="dummy"):
            blocked = self.client.post(self.url, files=self.files)
            self.assertEqual(blocked.status_code, 429)
        self.files["paper.pdf"] = ("paper.pdf", b"bad")
        for i in range(4):
            self.assertEqual(
                self.client.post(self.url, files=self.files).status_code, 400
            )
        self.assertEqual(self.client.post(self.url, files=self.files).status_code, 429)
        send.assert_not_called()

    def test_persistent_budget(self):
        from src.web.app import ledger, D, HTTPException

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(
                os.environ,
                ERRATA_MAX_SERVER_SPEND_USD="1",
                ERRATA_LEDGER=tmp + "/cost.db",
            ),
        ):
            ledger(D(".8"))
            with self.assertRaises(HTTPException) as error:
                ledger(D(".3"))
            self.assertEqual(error.exception.status_code, 429)

    def test_rounding_and_units(self):
        for raw, expected in [("0.844", "PASS"), ("0.846", "DISCREPANCY")]:
            self.assertEqual(
                evaluate(
                    claim(reported_raw="0.84", reported_value=0.84, unit="fraction"),
                    [{"x": raw}],
                )["verdict"],
                expected,
            )
        self.assertEqual(
            evaluate(
                claim(reported_raw="84.2%", reported_value=84.2, unit="%"),
                [{"x": "0.842"}],
            )["verdict"],
            "PASS",
        )

    @patch("src.web.app.request")
    def test_live_truncation(self, send):
        from src.extractor import MODEL

        send.return_value = (
            {
                "model": MODEL,
                "usage": {"prompt_tokens": 20, "completion_tokens": 4096},
                "choices": [{"finish_reason": "length"}],
            },
            1,
        )
        data = self.client.post(self.url, files=self.files, headers=self.headers).json()
        self.assertEqual(data["cards"][0]["rule_id"], "EXTRACTION_TRUNCATED")
        self.assertEqual(data["cards"][0]["verdict"], "ABSTAIN")
        send.assert_called_once()
