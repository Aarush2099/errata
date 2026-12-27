import json
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator


@cache
def schema(name):
    return json.loads(Path(__file__).with_name(name + ".json").read_text())


def check(name, data):
    json.dumps(data, allow_nan=False)
    Draft202012Validator(schema(name)).validate(data)
