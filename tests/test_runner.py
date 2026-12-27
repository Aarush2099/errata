import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import run_spike as runner


class Runner(unittest.TestCase):
    def test_mock_batch_and_lock(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(runner, "BASE", Path(folder)),
            patch.object(runner, "request") as request,
            patch.object(runner.os, "getenv", return_value="dummy"),
            patch("sys.argv", ["run_spike.py", "--live", "--verified-free-usd", "2"]),
            redirect_stdout(io.StringIO()) as output,
        ):
            request.side_effect = [
                (
                    {
                        "model": runner.MODEL,
                        "usage": {"prompt_tokens": 100, "completion_tokens": 200},
                        "choices": [
                            {
                                "finish_reason": "stop",
                                "message": {"content": json.dumps({"claims": cs})},
                            }
                        ],
                    },
                    1,
                )
                for _, _, cs in runner.cases()
            ]
            runner.main()
            self.assertIn("Verdicts 5/5", output.getvalue())
            with self.assertRaises(SystemExit):
                runner.main()
            self.assertEqual(request.call_count, 5)
            for call in request.call_args_list:
                self.assertNotIn("metrics.csv", call.args[0])
                self.assertNotIn("clean_control", call.args[0])

    def test_missing_usage_stops(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(runner, "BASE", Path(folder)),
            patch.object(runner, "request", return_value=({}, 1)) as request,
            patch.object(runner.os, "getenv", return_value="dummy"),
            patch("sys.argv", ["run_spike.py", "--live", "--verified-free-usd", "2"]),
            redirect_stdout(io.StringIO()),
        ):
            with self.assertRaises(SystemExit):
                runner.main()
            request.assert_called_once()

    def test_reserve(self):
        self.assertLess(runner.reserve(5), 1)
        self.assertFalse(runner.allowed(runner.D("1.99"), 1, runner.D("2")))
        self.assertTrue(runner.allowed(runner.D("0"), 5, runner.D("2")))

    def test_chart_is_visual(self):
        runner.check_chart()

    def test_payload_and_rates(self):
        body = json.loads(runner.payload("image"))
        self.assertEqual(body["model"], "nvidia/Nemotron-3.5-Super-VL")
        self.assertEqual(body["temperature"], 0)
        self.assertEqual(body["max_tokens"], 4096)
        text, image = body["messages"][0]["content"]
        self.assertEqual(text["text"], runner.PROMPT)
        self.assertEqual(image["image_url"]["url"], "data:image/png;base64,image")
        self.assertEqual(runner.cost(1000, 100, 500), runner.D("0.000270"))

    def test_sanitized_failure(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(runner, "BASE", Path(folder)),
            patch.object(
                runner, "request", side_effect=RuntimeError("HTTP sensitive-marker")
            ) as send,
            patch.object(runner.os, "getenv", return_value="dummy"),
            patch("sys.argv", ["run_spike.py", "--live", "--verified-free-usd", "2"]),
            redirect_stdout(io.StringIO()) as output,
        ):
            with self.assertRaises(SystemExit) as error:
                runner.main()
            self.assertNotIn(
                "sensitive-marker", str(error.exception) + output.getvalue()
            )
            send.assert_called_once()
