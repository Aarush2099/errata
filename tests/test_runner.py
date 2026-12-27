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
            patch.object(runner, "render", return_value="image"),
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
            patch.object(runner, "render", return_value="image"),
            patch.object(runner, "request", return_value=({}, 1)) as request,
            patch.object(runner.os, "getenv", return_value="dummy"),
            patch("sys.argv", ["run_spike.py", "--live", "--verified-free-usd", "2"]),
            redirect_stdout(io.StringIO()),
        ):
            with self.assertRaises(SystemExit):
                runner.main()
            request.assert_called_once()
