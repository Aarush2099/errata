"""Compare completed receipts to local reference data only after scoring."""

import json
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DEV = BASE / "fixtures/benchmark_52/dev-12"
V2 = BASE / "fixtures/benchmark_v2/holdout_40_v2"


def truth(folder):
    return json.loads((folder / "truth.json").read_text())


def identity(item):
    if not item:
        return ()
    p, col, key, value = item
    return p, col.casefold(), key.casefold(), value


def localized(r, t):
    if r.get("verdict") != "DISCREPANCY":
        return False
    expected = {}
    target = []
    for c in t["claims"]:
        if c["source_type"] != "figure":
            continue
        item = (
            c["page"],
            c["column"],
            c.get("group_by", "zone"),
            c.get("group", c.get("zone")),
        )
        item = identity(item)
        expected[item] = D(c["reported_raw"].rstrip("%"))
        if t.get("planted"):
            if item == identity(t["planted"]):
                target.append(item)
        elif str(expected[item]) == t["bad"]:
            target.append(item)
    figures = [c for c in r["findings"] if c["source_type"] == "figure"]
    if len(target) != 1 or len(figures) != len(expected):
        return False
    if Counter(identity(c.get("item")) for c in figures) != Counter(expected.keys()):
        return False
    for c in figures:
        key = identity(c["item"])
        if c["verdict"] != ("DISCREPANCY" if key in target else "PASS"):
            return False
        if (
            not c["extracted_claim"].endswith("%")
            or D(c["extracted_claim"][:-1]) != expected[key]
        ):
            return False
    return True


def gate(state, prefix="b2_"):
    hits = fp = exact = 0
    for folder in sorted(DEV.iterdir()):
        r = state.get(prefix + folder.name + "_vlm_deterministic", {})
        t = truth(folder)
        hits += r.get("verdict") == t["verdict"]
        fp += t["verdict"] == "PASS" and r.get("verdict") == "DISCREPANCY"
        exact += t["category"] == "figure_mismatch_bug" and localized(r, t)
    return hits, fp, exact


def passed(state):
    hits, fp, exact = gate(state)
    return hits >= 11 and not fp and exact == 2
